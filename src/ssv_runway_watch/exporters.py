"""Prometheus text exposition and webhook payload exporters."""

from __future__ import annotations

import json
import urllib.request
from typing import Any


def _esc_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def format_prometheus_metrics(feed: dict[str, Any], max_cluster_series: int = 50) -> str:
    """Render Prometheus text exposition format (0.0.4) from a feed.json snapshot."""
    s = feed["summary"]
    ns = feed["networkStats"]
    p = feed["protocolParams"]
    conc = feed["concentration"]
    block = feed["sources"]["blockNumber"]

    lines = [
        "# HELP ssv_runway_snapshot_block Ethereum mainnet block number of the latest snapshot.",
        "# TYPE ssv_runway_snapshot_block gauge",
        f"ssv_runway_snapshot_block {block}",
        "# HELP ssv_network_fee_wei Network fee per block per 32 ETH (eth) or validator (ssv).",
        "# TYPE ssv_network_fee_wei gauge",
        f'ssv_network_fee_wei{{rail="eth"}} {p["ethNetworkFeeWei"]}',
        f'ssv_network_fee_wei{{rail="ssv"}} {p["ssvNetworkFeeWei"]}',
        "# HELP ssv_liquidation_threshold_blocks Minimum runway blocks required before liquidation.",
        "# TYPE ssv_liquidation_threshold_blocks gauge",
        f'ssv_liquidation_threshold_blocks{{rail="eth"}} {p["ethLiquidationThresholdBlocks"]}',
        f'ssv_liquidation_threshold_blocks{{rail="ssv"}} {p["ssvLiquidationThresholdBlocks"]}',
        "# HELP ssv_active_clusters_total Active clusters with at least one validator.",
        "# TYPE ssv_active_clusters_total gauge",
        f'ssv_active_clusters_total{{rail="eth"}} {ns["ethClusters"]}',
        f'ssv_active_clusters_total{{rail="ssv"}} {ns["ssvClusters"]}',
        "# HELP ssv_clusters_at_risk Count of clusters below runway thresholds.",
        "# TYPE ssv_clusters_at_risk gauge",
        f'ssv_clusters_at_risk{{rail="eth",window="liquidatable"}} {sum(1 for c in feed["clusters"] if c["rail"]=="eth" and c["assessment"]["status"]=="liquidatable")}',
        f'ssv_clusters_at_risk{{rail="eth",window="7d"}} {s["ethUnder7d"]}',
        f'ssv_clusters_at_risk{{rail="eth",window="30d"}} {s["ethUnder30d"]}',
        f'ssv_clusters_at_risk{{rail="ssv",window="7d"}} {s["ssvUnder7d"]}',
        f'ssv_clusters_at_risk{{rail="ssv",window="30d"}} {s["ssvUnder30d"]}',
        "# HELP ssv_at_risk_effective_balance_eth Total ETH-rail effective balance in at-risk clusters.",
        "# TYPE ssv_at_risk_effective_balance_eth gauge",
        f'ssv_at_risk_effective_balance_eth{{window="7d"}} {s["atRiskEffectiveBalanceEth7d"]}',
        f'ssv_at_risk_effective_balance_eth{{window="30d"}} {s["atRiskEffectiveBalanceEth30d"]}',
        "# HELP ssv_operator_concentration_hhi Herfindahl-Hirschman Index across active operators.",
        "# TYPE ssv_operator_concentration_hhi gauge",
        f'ssv_operator_concentration_hhi {conc["hhi"]}',
        "# HELP ssv_operator_flagged_total Active operators matching risk flags.",
        "# TYPE ssv_operator_flagged_total gauge",
        f'ssv_operator_flagged_total{{reason="perf_below_98_30d"}} {s["operatorsPerfBelow98"]}',
        f'ssv_operator_flagged_total{{reason="declared_fee"}} {s["operatorsDeclaredFee"]}',
        f'ssv_operator_flagged_total{{reason="capacity_above_90pct"}} {s["operatorsNearCapacity"]}',
        "# HELP ssv_dip62_annual_eth_saved Estimated annual ETH saved under DIP-62 fee cut.",
        "# TYPE ssv_dip62_annual_eth_saved gauge",
        f'ssv_dip62_annual_eth_saved {s["dip62AnnualEthSavedAllClusters"]}',
        "# HELP ssv_cluster_runway_days Exact runway days remaining until liquidation threshold.",
        "# TYPE ssv_cluster_runway_days gauge",
    ]

    for c in feed["clusters"][:max_cluster_series]:
        rd = c["assessment"]["runwayDays"]
        if rd is None:
            continue
        owner = _esc_label(c["ownerAddress"])
        lines.append(
            f'ssv_cluster_runway_days{{cluster_id="{c["id"]}",rail="{c["rail"]}",owner="{owner}"}} {rd}'
        )

    lines.append("# HELP ssv_cluster_effective_balance_eth Cluster effective balance in ETH.")
    lines.append("# TYPE ssv_cluster_effective_balance_eth gauge")
    for c in feed["clusters"][:max_cluster_series]:
        owner = _esc_label(c["ownerAddress"])
        lines.append(
            f'ssv_cluster_effective_balance_eth{{cluster_id="{c["id"]}",rail="{c["rail"]}",owner="{owner}"}} {c["effectiveBalanceEth"]}'
        )

    return "\n".join(lines) + "\n"


def build_webhook_payload(
    *,
    generated_at: str,
    block_number: int,
    max_days: float,
    at_risk_clusters: list[dict[str, Any]],
) -> dict[str, Any]:
    """Build a structured JSON webhook payload compatible with generic HTTP/Slack/Discord hooks."""
    top = at_risk_clusters[:10]
    lines = [
        f"SSV Runway Watch alert ({generated_at}, block {block_number}): "
        f"{len(at_risk_clusters)} cluster(s) below {max_days:g} days."
    ]
    for c in top:
        rd = c["assessment"]["runwayDays"]
        lines.append(
            f"- cluster #{c['id']} [{c['rail'].upper()}] {c['effectiveBalanceEth']} ETH EB: "
            f"{rd}d ({c['assessment']['status']})"
        )
    text = "\n".join(lines)
    return {
        "text": text,
        "content": text,
        "generatedAt": generated_at,
        "blockNumber": block_number,
        "maxDays": max_days,
        "count": len(at_risk_clusters),
        "clusters": [
            {
                "id": c["id"],
                "rail": c["rail"],
                "ownerAddress": c["ownerAddress"],
                "effectiveBalanceEth": c["effectiveBalanceEth"],
                "runwayDays": c["assessment"]["runwayDays"],
                "status": c["assessment"]["status"],
            }
            for c in top
        ],
    }


def post_webhook(url: str, payload: dict[str, Any], timeout: int = 15) -> int:
    """POST JSON alert payload to a webhook endpoint; returns HTTP status code."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        method="POST",
        headers={"Content-Type": "application/json", "User-Agent": "ssv-runway-watch/0.1"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return int(resp.status)
