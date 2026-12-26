"""Command-line interface for ssv-runway-watch.

Exit codes:
  0: healthy / command succeeded
  1: warning (below threshold or flagged items matched)
  2: critical (liquidatable, under 7 days, or fatal input/RPC error)
"""

from __future__ import annotations

import argparse
import http.server
import json
import sys
from pathlib import Path
from typing import Any

from .collector import collect_snapshot
from .constants import DEFAULT_API_BASE, DEFAULT_RPC_URLS
from .dashboard import write_site_bundle
from .exporters import build_webhook_payload, format_prometheus_metrics, post_webhook
from .math_engine import assess_cluster_runway


def _load_feed(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _parse_op_fee_overrides(items: list[str] | None) -> dict[int, int]:
    overrides: dict[int, int] = {}
    for item in items or []:
        if "=" not in item:
            raise ValueError(f"Expected op_id=wei format, got: {item}")
        op_id_s, wei_s = item.split("=", 1)
        overrides[int(op_id_s.strip())] = int(wei_s.strip())
    return overrides


def _find_cluster(feed: dict[str, Any], target: str) -> dict[str, Any] | None:
    needle = target.strip().lower()
    for c in feed.get("clusters") or []:
        if str(c["id"]) == needle or c.get("clusterId", "").lower() == needle:
            return c
    if ":" in needle:
        owner_part, ops_part = needle.split(":", 1)
        want_ops = sorted(int(x) for x in ops_part.split(",") if x.strip())
        for c in feed.get("clusters") or []:
            if c.get("ownerAddress", "").lower() == owner_part and sorted(c.get("operators") or []) == want_ops:
                return c
    return None


def cmd_snapshot(args: argparse.Namespace) -> int:
    rpc_urls = tuple(args.rpc) if args.rpc else DEFAULT_RPC_URLS
    feed = collect_snapshot(
        api_base=args.api_base,
        rpc_urls=rpc_urls,
        cross_check_count=args.cross_check,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(feed, indent=2) + "\n", encoding="utf-8")

    if args.prom_out:
        prom_path = Path(args.prom_out)
        prom_path.parent.mkdir(parents=True, exist_ok=True)
        prom_path.write_text(format_prometheus_metrics(feed), encoding="utf-8")

    if args.site_dir:
        write_site_bundle(feed, args.site_dir)

    s = feed["summary"]
    ns = feed["networkStats"]
    print(
        f"Snapshot saved to {out_path} (block {feed['sources']['blockNumber']}, "
        f"{ns['totalActiveClusters']} clusters [{ns['ethClusters']} ETH, {ns['ssvClusters']} SSV], "
        f"{ns['activeOperators']} ops, {s['clustersCriticalUnder7d']} <7d, "
        f"{s['clustersWarningUnder30d']} <30d, cross-check {s['crossChecksPassed']})"
    )
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    feed = _load_feed(args.feed)
    cluster = _find_cluster(feed, args.cluster)
    if cluster is None:
        print(f"Cluster not found in feed: {args.cluster}", file=sys.stderr)
        return 2

    p = feed["protocolParams"]
    rail = cluster["rail"]
    overrides = _parse_op_fee_overrides(args.simulate_op_fee)
    op_fees = [
        overrides.get(op_id, int(fee))
        for op_id, fee in zip(cluster["operators"], cluster["operatorFeesWei"])
    ]
    net_fee = int(
        args.simulate_eth_network_fee
        if args.simulate_eth_network_fee is not None and rail == "eth"
        else (p["ethNetworkFeeWei"] if rail == "eth" else p["ssvNetworkFeeWei"])
    )
    ltp = int(p["ethLiquidationThresholdBlocks"] if rail == "eth" else p["ssvLiquidationThresholdBlocks"])
    mlc = int(
        p["ethMinimumLiquidationCollateralWei"]
        if rail == "eth"
        else p["ssvMinimumLiquidationCollateralWei"]
    )

    result = assess_cluster_runway(
        rail=rail,
        balance_wei=int(cluster["assessment"]["balanceWei"]),
        validator_count=int(cluster["validatorCount"]),
        effective_balance_eth=int(cluster["effectiveBalanceEth"]),
        operator_fees_wei=op_fees,
        network_fee_wei=net_fee,
        ltp_blocks=ltp,
        min_collateral_wei=mlc,
    )
    payload = {
        "clusterDbId": cluster["id"],
        "clusterId": cluster["clusterId"],
        "ownerAddress": cluster["ownerAddress"],
        "operators": cluster["operators"],
        "effectiveBalanceEth": cluster["effectiveBalanceEth"],
        "minDays": args.min_days,
        "simulated": bool(args.simulate_eth_network_fee is not None or overrides),
        "assessment": result.to_dict(),
    }

    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        rd_str = "infinite" if result.runway_days is None else f"{result.runway_days:.2f} days ({result.runway_blocks} blocks)"
        print(
            f"Cluster #{cluster['id']} [{rail.upper()}] owner={cluster['ownerAddress']} "
            f"EB={cluster['effectiveBalanceEth']} ETH | balance={result.balance_wei / 1e18:.6f} {result.asset} | "
            f"runway={rd_str} | status={result.status}"
        )

    if result.is_liquidatable or (result.runway_days is not None and result.runway_days < 7.0):
        return 2
    if result.runway_days is not None and result.runway_days < args.min_days:
        return 1
    return 0


def cmd_scan_risk(args: argparse.Namespace) -> int:
    feed = _load_feed(args.feed)
    p = feed["protocolParams"]
    ltp_eth = int(p["ethLiquidationThresholdBlocks"])
    mlc_eth = int(p["ethMinimumLiquidationCollateralWei"])

    matches: list[dict[str, Any]] = []
    for c in feed.get("clusters") or []:
        if args.rail != "all" and c["rail"] != args.rail:
            continue
        if args.simulate_eth_network_fee is not None and c["rail"] == "eth":
            res = assess_cluster_runway(
                rail="eth",
                balance_wei=int(c["assessment"]["balanceWei"]),
                validator_count=int(c["validatorCount"]),
                effective_balance_eth=int(c["effectiveBalanceEth"]),
                operator_fees_wei=[int(x) for x in c["operatorFeesWei"]],
                network_fee_wei=int(args.simulate_eth_network_fee),
                ltp_blocks=ltp_eth,
                min_collateral_wei=mlc_eth,
            )
            rd = res.runway_days
            status = res.status
            entry = {**c, "assessment": res.to_dict()}
        else:
            rd = c["assessment"]["runwayDays"]
            status = c["assessment"]["status"]
            entry = c

        if status == "liquidatable" or (rd is not None and rd <= args.max_days):
            matches.append(entry)

    webhook_status: int | None = None
    if args.webhook and matches:
        hook_payload = build_webhook_payload(
            generated_at=feed["generatedAt"],
            block_number=int(feed["sources"]["blockNumber"]),
            max_days=args.max_days,
            at_risk_clusters=matches,
        )
        webhook_status = post_webhook(args.webhook, hook_payload)

    if args.json:
        print(
            json.dumps(
                {
                    "blockNumber": feed["sources"]["blockNumber"],
                    "maxDays": args.max_days,
                    "rail": args.rail,
                    "count": len(matches),
                    "webhookStatus": webhook_status,
                    "clusters": matches[: args.limit],
                },
                indent=2,
            )
        )
    else:
        print(f"Found {len(matches)} cluster(s) at or below {args.max_days:g} days (rail={args.rail}):")
        for c in matches[: args.limit]:
            rd = c["assessment"]["runwayDays"]
            print(
                f"  #{c['id']:>5} [{c['rail'].upper():>3}] {c['effectiveBalanceEth']:>6} ETH EB | "
                f"{rd:>6.2f} d | {c['assessment']['status']:<12} | ops={c['operators']}"
            )
        if webhook_status is not None:
            print(f"Webhook delivered (HTTP {webhook_status})")

    if any(c["assessment"]["status"] in ("liquidatable", "critical") for c in matches):
        return 2
    if matches:
        return 1
    return 0


def cmd_operators(args: argparse.Namespace) -> int:
    feed = _load_feed(args.feed)
    selected: list[dict[str, Any]] = []
    for op in feed.get("operators") or []:
        if args.only_declared and op["feeDeclaration"]["state"] == "none":
            continue
        if args.min_perf is not None:
            p30 = op.get("performance30d")
            if p30 is None or p30 >= args.min_perf:
                if not args.only_declared and args.min_capacity_pct is None:
                    continue
        if args.min_capacity_pct is not None and op["capacityPct"] < args.min_capacity_pct:
            continue
        selected.append(op)

    if args.json:
        print(json.dumps({"count": len(selected), "operators": selected[: args.limit]}, indent=2))
    else:
        print(f"Matched {len(selected)} operator(s):")
        for op in selected[: args.limit]:
            print(
                f"  #{op['id']:>4} {op['name'][:26]:<26} | {op['severity']:<8} | "
                f"vals={op['validatorsCount']:>4} ({op['capacityPct']:>5.1f}%) | "
                f"24h={op['performance24h']} 30d={op['performance30d']} | "
                f"decl={op['feeDeclaration']['state']}"
            )
    return 1 if any(op["severity"] in ("warning", "critical") for op in selected) else 0


def cmd_render_site(args: argparse.Namespace) -> int:
    feed = _load_feed(args.feed)
    paths = write_site_bundle(feed, args.out_dir)
    if args.prom_out:
        prom_path = Path(args.prom_out)
        prom_path.parent.mkdir(parents=True, exist_ok=True)
        prom_path.write_text(format_prometheus_metrics(feed), encoding="utf-8")
    print(f"Rendered static dashboard to {paths['html']}")
    return 0


def cmd_serve_metrics(args: argparse.Namespace) -> int:
    feed_path = Path(args.feed)

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path.startswith("/healthz"):
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(b"ok\n")
                return
            if self.path.startswith("/metrics"):
                try:
                    feed = json.loads(feed_path.read_text(encoding="utf-8"))
                    body = format_prometheus_metrics(feed).encode("utf-8")
                    self.send_response(200)
                    self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except Exception as exc:
                    msg = f"error: {exc}\n".encode("utf-8")
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(msg)
                return
            self.send_response(404)
            self.end_headers()

        def log_message(self, fmt: str, *log_args: Any) -> None:
            return

    server = http.server.ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving Prometheus metrics on http://{args.host}:{args.port}/metrics (feed={feed_path})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ssv-runway-watch",
        description="SSV Network dual-rail cluster runway monitor, DIP-62 simulator, and Prometheus exporter.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_snap = sub.add_parser("snapshot", help="Fetch live Mainnet snapshot and write feed.json.")
    p_snap.add_argument("--out", default="docs/feed.json")
    p_snap.add_argument("--prom-out", default="docs/metrics.prom")
    p_snap.add_argument("--site-dir", default="")
    p_snap.add_argument("--api-base", default=DEFAULT_API_BASE)
    p_snap.add_argument("--rpc", action="append", default=[])
    p_snap.add_argument("--cross-check", type=int, default=8)
    p_snap.set_defaults(func=cmd_snapshot)

    p_check = sub.add_parser("check", help="Check a single cluster runway (exit 0/1/2).")
    p_check.add_argument("--feed", default="docs/feed.json")
    p_check.add_argument("--cluster", required=True, help="DB id, 0x clusterId, or owner:op1,op2,op3,op4")
    p_check.add_argument("--min-days", type=float, default=30.0)
    p_check.add_argument("--simulate-eth-network-fee", type=int, default=None)
    p_check.add_argument("--simulate-op-fee", action="append", default=[])
    p_check.add_argument("--json", action="store_true")
    p_check.set_defaults(func=cmd_check)

    p_scan = sub.add_parser("scan-risk", help="List clusters at or below a runway threshold.")
    p_scan.add_argument("--feed", default="docs/feed.json")
    p_scan.add_argument("--max-days", type=float, default=30.0)
    p_scan.add_argument("--rail", choices=("all", "eth", "ssv"), default="all")
    p_scan.add_argument("--simulate-eth-network-fee", type=int, default=None)
    p_scan.add_argument("--webhook", default="")
    p_scan.add_argument("--limit", type=int, default=25)
    p_scan.add_argument("--json", action="store_true")
    p_scan.set_defaults(func=cmd_scan_risk)

    p_ops = sub.add_parser("operators", help="Inspect operator fee declarations, performance, and capacity.")
    p_ops.add_argument("--feed", default="docs/feed.json")
    p_ops.add_argument("--min-perf", type=float, default=None)
    p_ops.add_argument("--only-declared", action="store_true")
    p_ops.add_argument("--min-capacity-pct", type=float, default=None)
    p_ops.add_argument("--limit", type=int, default=30)
    p_ops.add_argument("--json", action="store_true")
    p_ops.set_defaults(func=cmd_operators)

    p_site = sub.add_parser("render-site", help="Generate static GitHub Pages bundle from feed.json.")
    p_site.add_argument("--feed", default="docs/feed.json")
    p_site.add_argument("--out-dir", default="docs")
    p_site.add_argument("--prom-out", default="")
    p_site.set_defaults(func=cmd_render_site)

    p_serve = sub.add_parser("serve-metrics", help="Serve Prometheus /metrics from feed.json.")
    p_serve.add_argument("--feed", default="docs/feed.json")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=9108)
    p_serve.set_defaults(func=cmd_serve_metrics)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
