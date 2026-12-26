"""Builds a verified, machine-readable feed.json snapshot from Mainnet RPC + SSV API v4."""

from __future__ import annotations

import datetime as dt
from typing import Any

from .api import SSVApiClient
from .constants import (
    DEFAULT_API_BASE,
    DEFAULT_RPC_URLS,
    DIP62_PROPOSED_ETH_NETWORK_FEE_WEI,
    FEED_SCHEMA_VERSION,
)
from .math_engine import (
    assess_cluster_runway,
    assess_operator_risk,
    classify_fee_declaration,
    compute_concentration_metrics,
    simulate_eth_fee_delta,
)
from .rpc import EthereumRpcClient, RpcError, SSVViewsReader


def _parse_int(value: Any, default: int = 0) -> int:
    if value is None or value == "":
        return default
    return int(value)


def _format_operator_record(
    raw: dict[str, Any],
    *,
    validators_limit: int,
    declared_onchain: dict[str, Any] | None,
    now_ts: int,
) -> dict[str, Any]:
    op_id = _parse_int(raw.get("id"))
    eth_fee_wei = _parse_int(raw.get("eth_fee"))
    ssv_fee_wei = _parse_int(raw.get("fee"))
    api_declared = _parse_int(raw.get("declared_fee"))

    if declared_onchain is not None:
        is_decl = bool(declared_onchain["isFeeDeclared"])
        decl_fee = int(declared_onchain["feeWei"])
        begin_ts = int(declared_onchain["approvalBeginTs"])
        end_ts = int(declared_onchain["approvalEndTs"])
    else:
        is_decl = api_declared > 0
        decl_fee = api_declared
        begin_ts = 0
        end_ts = 0

    decl_info = classify_fee_declaration(
        is_declared=is_decl,
        declared_fee_wei=decl_fee,
        current_eth_fee_wei=eth_fee_wei,
        approval_begin_ts=begin_ts,
        approval_end_ts=end_ts,
        now_ts=now_ts,
    )

    perf = raw.get("performance") or {}
    perf_24h = float(perf["24h"]) if perf.get("24h") is not None else None
    perf_30d = float(perf["30d"]) if perf.get("30d") is not None else None
    validators_count = _parse_int(raw.get("validators_count"))

    severity, risk_flags, capacity_pct = assess_operator_risk(
        validators_count=validators_count,
        validators_limit=validators_limit,
        perf_24h=perf_24h,
        perf_30d=perf_30d,
        fee_declaration_state=decl_info["state"],
        fee_delta_pct=decl_info["deltaPct"],
    )

    return {
        "id": op_id,
        "name": (raw.get("name") or f"Operator {op_id}").strip(),
        "isPrivate": bool(raw.get("is_private")),
        "status": raw.get("status") or "Unknown",
        "validatorsCount": validators_count,
        "capacityPct": capacity_pct,
        "effectiveBalanceEth": _parse_int(raw.get("effective_balance")),
        "ethFeeWei": str(eth_fee_wei),
        "ssvFeeWei": str(ssv_fee_wei),
        "feeDeclaration": decl_info,
        "performance24h": round(perf_24h, 3) if perf_24h is not None else None,
        "performance30d": round(perf_30d, 3) if perf_30d is not None else None,
        "elClient": (raw.get("eth1_node_client") or "Unknown").strip() or "Unknown",
        "clClient": (raw.get("eth2_node_client") or "Unknown").strip() or "Unknown",
        "location": (raw.get("location") or "Unknown").strip() or "Unknown",
        "severity": severity,
        "riskFlags": risk_flags,
    }


def collect_snapshot(
    *,
    api_base: str = DEFAULT_API_BASE,
    rpc_urls: tuple[str, ...] | list[str] = DEFAULT_RPC_URLS,
    cross_check_count: int = 8,
    dip62_eth_network_fee_wei: int = DIP62_PROPOSED_ETH_NETWORK_FEE_WEI,
) -> dict[str, Any]:
    """Collect live Mainnet protocol parameters, operators, clusters, and cross-checks."""
    api = SSVApiClient(base_url=api_base)
    rpc = EthereumRpcClient(rpc_urls=rpc_urls)
    views = SSVViewsReader(rpc)

    params = views.get_protocol_params()
    now_ts = int(params["blockTimestamp"])
    apr_info = api.fetch_apr_current()
    raw_operators = api.fetch_active_operators()
    raw_clusters = api.fetch_non_liquidated_clusters()

    # Fetch on-chain declared-fee execution windows for operators showing a declaration.
    op_declared_map: dict[int, dict[str, Any]] = {}
    for op in raw_operators:
        if _parse_int(op.get("declared_fee")) > 0:
            op_id = _parse_int(op.get("id"))
            try:
                op_declared_map[op_id] = views.get_operator_declared_fee(op_id)
            except RpcError:
                pass

    validators_limit = int(params["validatorsPerOperatorLimit"])
    operators = [
        _format_operator_record(
            op,
            validators_limit=validators_limit,
            declared_onchain=op_declared_map.get(_parse_int(op.get("id"))),
            now_ts=now_ts,
        )
        for op in raw_operators
    ]
    op_by_id = {op["id"]: op for op in operators}

    # Cache missing/deleted operator fee lookups (e.g. legacy SSV cluster referencing exited op).
    fallback_fees: dict[tuple[int, str], int] = {}

    def resolve_op_fee(op_id: int, rail: str) -> int:
        rec = op_by_id.get(op_id)
        if rec is not None:
            return int(rec["ethFeeWei"] if rail == "eth" else rec["ssvFeeWei"])
        key = (op_id, rail)
        if key not in fallback_fees:
            try:
                fallback_fees[key] = views.get_operator_fee(op_id, rail=rail)
            except RpcError:
                fallback_fees[key] = 0
        return fallback_fees[key]

    eth_net_fee = int(params["ethNetworkFeeWei"])
    ssv_net_fee = int(params["ssvNetworkFeeWei"])
    eth_ltp = int(params["ethLiquidationThresholdBlocks"])
    ssv_ltp = int(params["ssvLiquidationThresholdBlocks"])
    eth_mlc = int(params["ethMinimumLiquidationCollateralWei"])
    ssv_mlc = int(params["ssvMinimumLiquidationCollateralWei"])

    cluster_records: list[dict[str, Any]] = []
    for raw in raw_clusters:
        val_count = _parse_int(raw.get("validatorCount"))
        if val_count <= 0:
            continue
        is_eth = bool(raw.get("migrated"))
        rail = "eth" if is_eth else "ssv"
        op_ids = [int(x) for x in (raw.get("operators") or [])]
        op_fees = [resolve_op_fee(op_id, rail) for op_id in op_ids]
        bal_wei = _parse_int(raw.get("currentBalance"))
        if bal_wei == 0:
            bal_wei = _parse_int(raw.get("ethBalance" if is_eth else "balance"))
        eb_eth = _parse_int(raw.get("effectiveBalance"))

        assessment = assess_cluster_runway(
            rail=rail,
            balance_wei=bal_wei,
            validator_count=val_count,
            effective_balance_eth=eb_eth,
            operator_fees_wei=op_fees,
            network_fee_wei=eth_net_fee if is_eth else ssv_net_fee,
            ltp_blocks=eth_ltp if is_eth else ssv_ltp,
            min_collateral_wei=eth_mlc if is_eth else ssv_mlc,
            is_liquidated=bool(raw.get("isLiquidated")),
        )

        dip62 = (
            simulate_eth_fee_delta(
                balance_wei=bal_wei,
                validator_count=val_count,
                effective_balance_eth=eb_eth,
                operator_fees_eth_wei=op_fees,
                current_network_fee_wei=eth_net_fee,
                proposed_network_fee_wei=dip62_eth_network_fee_wei,
                ltp_blocks=eth_ltp,
                min_collateral_wei=eth_mlc,
            )
            if is_eth
            else None
        )

        op_risk_names = [
            op_by_id[oid]["severity"]
            for oid in op_ids
            if oid in op_by_id and op_by_id[oid]["severity"] != "ok"
        ]
        cluster_records.append(
            {
                "id": _parse_int(raw.get("id")),
                "clusterId": raw.get("clusterId") or "",
                "ownerAddress": raw.get("ownerAddress") or "",
                "name": (raw.get("name") or "").strip(),
                "rail": rail,
                "validatorCount": val_count,
                "effectiveBalanceEth": eb_eth,
                "operators": op_ids,
                "operatorFeesWei": [str(f) for f in op_fees],
                "apiRunwayDays": raw.get("runway"),
                "checkpointState": {
                    "validatorCount": val_count,
                    "networkFeeIndex": str(raw.get("networkFeeIndex") or "0"),
                    "index": str(raw.get("index") or "0"),
                    "active": bool(raw.get("active", True)),
                    "balance": str(raw.get("ethBalance" if is_eth else "balance") or "0"),
                },
                "assessment": assessment.to_dict(),
                "dip62Simulation": dip62,
                "operatorRiskAlertCount": len(op_risk_names),
            }
        )

    # Sort tightest runway first (liquidatable -> 0 days -> shortest finite runway -> zero_burn).
    def sort_key(rec: dict[str, Any]) -> tuple[int, float, int]:
        rd = rec["assessment"]["runwayDays"]
        if rd is None:
            return (2, float("inf"), rec["id"])
        return (0 if rec["assessment"]["isLiquidatable"] else 1, float(rd), rec["id"])

    cluster_records.sort(key=sort_key)

    # Live on-chain cross-check on highest-risk ETH & legacy SSV clusters.
    eth_candidates = [c for c in cluster_records if c["rail"] == "eth"][: max(0, cross_check_count - 2)]
    ssv_candidates = [c for c in cluster_records if c["rail"] == "ssv"][: min(2, cross_check_count)]
    cross_checks: list[dict[str, Any]] = []
    for rec in eth_candidates + ssv_candidates:
        try:
            onchain = views.cross_check_cluster(
                owner=rec["ownerAddress"],
                operator_ids=rec["operators"],
                cluster_state=rec["checkpointState"],
                rail=rec["rail"],
            )
            computed_burn = int(rec["assessment"]["burnRateWeiPerBlock"])
            onchain_burn = int(onchain["onChainBurnRateWei"])
            burn_match = computed_burn == onchain_burn
            liq_match = bool(rec["assessment"]["isLiquidatable"]) == bool(onchain["onChainIsLiquidatable"])
            cross_checks.append(
                {
                    "clusterDbId": rec["id"],
                    "rail": rec["rail"],
                    "ownerAddress": rec["ownerAddress"],
                    "operators": rec["operators"],
                    "computedBurnRateWei": str(computed_burn),
                    "onChainBurnRateWei": str(onchain_burn),
                    "burnRateExactMatch": burn_match,
                    "onChainBalanceWei": onchain["onChainBalanceWei"],
                    "computedIsLiquidatable": bool(rec["assessment"]["isLiquidatable"]),
                    "onChainIsLiquidatable": bool(onchain["onChainIsLiquidatable"]),
                    "isLiquidatableMatch": liq_match,
                    "onChainEffectiveBalance": onchain.get("onChainEffectiveBalance"),
                }
            )
        except Exception as exc:
            cross_checks.append(
                {
                    "clusterDbId": rec["id"],
                    "rail": rec["rail"],
                    "error": str(exc),
                }
            )

    # Aggregate summary metrics.
    def count_status(rail: str | None, status_set: set[str]) -> int:
        return sum(
            1
            for c in cluster_records
            if (rail is None or c["rail"] == rail) and c["assessment"]["status"] in status_set
        )

    eth_clusters = [c for c in cluster_records if c["rail"] == "eth"]
    ssv_clusters = [c for c in cluster_records if c["rail"] == "ssv"]
    at_risk_eb_eth_7d = sum(
        c["effectiveBalanceEth"]
        for c in eth_clusters
        if c["assessment"]["status"] in {"liquidatable", "critical"}
    )
    at_risk_eb_eth_30d = sum(
        c["effectiveBalanceEth"]
        for c in eth_clusters
        if c["assessment"]["status"] in {"liquidatable", "critical", "warning"}
    )
    dip62_gains = [
        c["dip62Simulation"]["deltaRunwayDays"]
        for c in eth_clusters
        if c["dip62Simulation"] and c["dip62Simulation"]["deltaRunwayDays"] is not None
    ]
    dip62_annual_eth_saved = round(
        sum(
            -c["dip62Simulation"]["deltaAnnualEth"]
            for c in eth_clusters
            if c["dip62Simulation"]
        ),
        4,
    )

    concentration = compute_concentration_metrics(operators)
    flagged_operators = [op for op in operators if op["severity"] != "ok"]
    verified_burn_matches = sum(1 for x in cross_checks if x.get("burnRateExactMatch"))
    verified_total = sum(1 for x in cross_checks if "burnRateExactMatch" in x)

    generated_at = dt.datetime.fromtimestamp(now_ts, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return {
        "schemaVersion": FEED_SCHEMA_VERSION,
        "generatedAt": generated_at,
        "sources": {
            "ssvApiBase": api_base,
            "ssvNetworkViews": params["contract"],
            "ethereumRpc": params["rpc"],
            "blockNumber": params["blockNumber"],
            "blockTimestamp": now_ts,
        },
        "protocolParams": params,
        "networkStats": {
            "stakingAprPct": round(float(apr_info.get("apr") or 0.0), 4),
            "stakingAprProjectedPct": round(float(apr_info.get("aprProjected") or 0.0), 4),
            "totalActiveClusters": len(cluster_records),
            "ethClusters": len(eth_clusters),
            "ssvClusters": len(ssv_clusters),
            "totalEffectiveBalanceEth": int(apr_info.get("totalEffectiveBalance") or 0),
            "totalEthRailEffectiveBalanceEth": int(apr_info.get("totalETHEffectiveBalance") or 0),
            "activeOperators": len(operators),
        },
        "summary": {
            "clustersLiquidatable": count_status(None, {"liquidatable"}),
            "clustersCriticalUnder7d": count_status(None, {"liquidatable", "critical"}),
            "clustersWarningUnder30d": count_status(None, {"liquidatable", "critical", "warning"}),
            "ethUnder7d": count_status("eth", {"liquidatable", "critical"}),
            "ethUnder30d": count_status("eth", {"liquidatable", "critical", "warning"}),
            "ssvUnder7d": count_status("ssv", {"liquidatable", "critical"}),
            "ssvUnder30d": count_status("ssv", {"liquidatable", "critical", "warning"}),
            "atRiskEffectiveBalanceEth7d": at_risk_eb_eth_7d,
            "atRiskEffectiveBalanceEth30d": at_risk_eb_eth_30d,
            "operatorsWithFlags": len(flagged_operators),
            "operatorsPerfBelow98": sum(1 for op in operators if "perf_30d_below_98_vo" in op["riskFlags"] or "perf_30d_below_90" in op["riskFlags"]),
            "operatorsDeclaredFee": sum(1 for op in operators if op["feeDeclaration"]["state"] != "none"),
            "operatorsNearCapacity": sum(1 for op in operators if op["capacityPct"] >= 90.0),
            "crossChecksPassed": f"{verified_burn_matches}/{verified_total}",
            "dip62ProposedEthNetworkFeeWei": str(dip62_eth_network_fee_wei),
            "dip62MedianRunwayGainDays": (
                round(sorted(dip62_gains)[len(dip62_gains) // 2], 3) if dip62_gains else 0.0
            ),
            "dip62AnnualEthSavedAllClusters": dip62_annual_eth_saved,
        },
        "concentration": concentration,
        "onChainCrossChecks": cross_checks,
        "operators": operators,
        "clusters": cluster_records,
    }
