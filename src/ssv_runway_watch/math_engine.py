"""Exact integer Solidity-parity accounting engine for SSV Network v2 (ETH & legacy SSV rails).

Matches contracts/libraries/ClusterLib.sol and contracts/libraries/SSVCoreTypes.sol
from ssvlabs/ssv-network bit-for-bit.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .constants import (
    BLOCKS_PER_DAY,
    BLOCKS_PER_YEAR,
    BPS_DENOMINATOR,
    DEDUCTED_DIGITS,
    DEFAULT_EB_PER_VALIDATOR_ETH,
    ETH_DEDUCTED_DIGITS,
    VO_MIN_PERFORMANCE_30D,
    WEI_PER_ETH,
)


def eb_to_vunits(effective_balance_eth: int, validator_count: int = 0) -> int:
    """Convert cluster effective balance (whole ETH) to vUnits using Solidity ceiling division.

    Mirrors ClusterLib.ebToVUnits / ClusterLib.getVUnits.
    If effective_balance_eth is 0 and validator_count > 0, defaults to 32 ETH per validator.
    """
    if effective_balance_eth <= 0:
        if validator_count > 0:
            return validator_count * BPS_DENOMINATOR
        return 0
    numerator = effective_balance_eth * BPS_DENOMINATOR
    return (numerator - 1) // DEFAULT_EB_PER_VALIDATOR_ETH + 1


def vunits_to_eb(v_units: int) -> int:
    """Convert vUnits back to whole ETH effective balance using floor division."""
    if v_units <= 0:
        return 0
    return (v_units * DEFAULT_EB_PER_VALIDATOR_ETH) // BPS_DENOMINATOR


def compute_burn_rate_eth_wei(
    v_units: int,
    operator_fees_eth_wei: list[int] | tuple[int, ...],
    network_fee_eth_wei: int,
) -> int:
    """Exact ETH wei burned per block (matches SSVNetworkViews.getBurnRate)."""
    if v_units <= 0:
        return 0
    unit_rate = sum(int(f) for f in operator_fees_eth_wei) + int(network_fee_eth_wei)
    if unit_rate <= 0:
        return 0
    return (unit_rate * int(v_units)) // BPS_DENOMINATOR


def compute_liquidation_threshold_eth_wei(
    v_units: int,
    operator_fees_eth_wei: list[int] | tuple[int, ...],
    network_fee_eth_wei: int,
    liquidation_threshold_period_blocks: int,
    minimum_liquidation_collateral_wei: int,
) -> int:
    """Exact ETH liquidation threshold in wei (matches ClusterLib.isLiquidatableWithVUnits)."""
    if v_units <= 0:
        return 0
    rate_packed = (
        sum(int(f) for f in operator_fees_eth_wei) + int(network_fee_eth_wei)
    ) // ETH_DEDUCTED_DIGITS
    threshold_units = (
        int(liquidation_threshold_period_blocks) * rate_packed * int(v_units)
    ) // BPS_DENOMINATOR
    dynamic_threshold = threshold_units * ETH_DEDUCTED_DIGITS
    return max(int(minimum_liquidation_collateral_wei), dynamic_threshold)


def compute_burn_rate_ssv_wei(
    validator_count: int,
    operator_fees_ssv_wei: list[int] | tuple[int, ...],
    network_fee_ssv_wei: int,
) -> int:
    """Exact legacy SSV wei burned per block (matches SSVNetworkViews.getBurnRateSSV)."""
    if validator_count <= 0:
        return 0
    unit_rate = sum(int(f) for f in operator_fees_ssv_wei) + int(network_fee_ssv_wei)
    if unit_rate <= 0:
        return 0
    return unit_rate * int(validator_count)


def compute_liquidation_threshold_ssv_wei(
    validator_count: int,
    operator_fees_ssv_wei: list[int] | tuple[int, ...],
    network_fee_ssv_wei: int,
    liquidation_threshold_period_blocks: int,
    minimum_liquidation_collateral_wei: int,
) -> int:
    """Exact legacy SSV liquidation threshold in wei (matches ClusterLib.isLiquidatable)."""
    if validator_count <= 0:
        return 0
    rate_packed = (
        sum(int(f) for f in operator_fees_ssv_wei) + int(network_fee_ssv_wei)
    ) // DEDUCTED_DIGITS
    dynamic_threshold = (
        int(liquidation_threshold_period_blocks)
        * rate_packed
        * int(validator_count)
        * DEDUCTED_DIGITS
    )
    return max(int(minimum_liquidation_collateral_wei), dynamic_threshold)


def classify_runway_status(
    *,
    is_liquidated: bool,
    validator_count: int,
    is_liquidatable: bool,
    runway_days: float | None,
) -> str:
    """Assign deterministic human- and machine-readable risk bucket."""
    if is_liquidated:
        return "liquidated"
    if validator_count <= 0:
        return "inactive"
    if is_liquidatable:
        return "liquidatable"
    if runway_days is None:
        return "zero_burn"
    if runway_days < 7.0:
        return "critical"
    if runway_days < 30.0:
        return "warning"
    if runway_days < 90.0:
        return "elevated"
    return "healthy"


@dataclass(frozen=True)
class RunwayAssessment:
    rail: str
    asset: str
    balance_wei: int
    burn_rate_wei_per_block: int
    liquidation_threshold_wei: int
    minimum_collateral_wei: int
    ltp_blocks: int
    is_liquidatable: bool
    runway_blocks: int | None
    runway_days: float | None
    depletion_blocks: int | None
    depletion_days: float | None
    annual_burn_wei: int
    status: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "rail": self.rail,
            "asset": self.asset,
            "balanceWei": str(self.balance_wei),
            "balanceFormatted": round(self.balance_wei / WEI_PER_ETH, 6),
            "burnRateWeiPerBlock": str(self.burn_rate_wei_per_block),
            "liquidationThresholdWei": str(self.liquidation_threshold_wei),
            "minimumCollateralWei": str(self.minimum_collateral_wei),
            "ltpBlocks": self.ltp_blocks,
            "isLiquidatable": self.is_liquidatable,
            "runwayBlocks": self.runway_blocks,
            "runwayDays": round(self.runway_days, 3) if self.runway_days is not None else None,
            "depletionBlocks": self.depletion_blocks,
            "depletionDays": round(self.depletion_days, 3) if self.depletion_days is not None else None,
            "annualBurnWei": str(self.annual_burn_wei),
            "annualBurnFormatted": round(self.annual_burn_wei / WEI_PER_ETH, 6),
            "status": self.status,
        }


def assess_cluster_runway(
    *,
    rail: str,
    balance_wei: int,
    validator_count: int,
    effective_balance_eth: int,
    operator_fees_wei: list[int] | tuple[int, ...],
    network_fee_wei: int,
    ltp_blocks: int,
    min_collateral_wei: int,
    is_liquidated: bool = False,
    blocks_per_day: int = BLOCKS_PER_DAY,
) -> RunwayAssessment:
    """Compute exact runway metrics for either an ETH v2 or legacy SSV cluster."""
    rail_norm = rail.lower()
    if rail_norm not in ("eth", "ssv"):
        raise ValueError(f"Unsupported rail: {rail}")
    asset = "ETH" if rail_norm == "eth" else "SSV"
    bal = max(0, int(balance_wei))

    if rail_norm == "eth":
        v_units = eb_to_vunits(int(effective_balance_eth), int(validator_count))
        burn = compute_burn_rate_eth_wei(v_units, operator_fees_wei, network_fee_wei)
        threshold = compute_liquidation_threshold_eth_wei(
            v_units, operator_fees_wei, network_fee_wei, ltp_blocks, min_collateral_wei
        )
    else:
        burn = compute_burn_rate_ssv_wei(int(validator_count), operator_fees_wei, network_fee_wei)
        threshold = compute_liquidation_threshold_ssv_wei(
            int(validator_count), operator_fees_wei, network_fee_wei, ltp_blocks, min_collateral_wei
        )

    liquidatable = (
        False
        if validator_count <= 0 or is_liquidated
        else bal < threshold
    )

    if validator_count <= 0 or is_liquidated:
        runway_blocks: int | None = 0
        runway_days: float | None = 0.0
        depletion_blocks: int | None = 0
        depletion_days: float | None = 0.0
    elif burn == 0:
        runway_blocks = None
        runway_days = None
        depletion_blocks = None
        depletion_days = None
    elif liquidatable:
        runway_blocks = 0
        runway_days = 0.0
        depletion_blocks = bal // burn
        depletion_days = depletion_blocks / blocks_per_day
    else:
        runway_blocks = (bal - threshold) // burn
        runway_days = runway_blocks / blocks_per_day
        depletion_blocks = bal // burn
        depletion_days = depletion_blocks / blocks_per_day

    status = classify_runway_status(
        is_liquidated=is_liquidated,
        validator_count=validator_count,
        is_liquidatable=liquidatable,
        runway_days=runway_days,
    )

    return RunwayAssessment(
        rail=rail_norm,
        asset=asset,
        balance_wei=bal,
        burn_rate_wei_per_block=burn,
        liquidation_threshold_wei=threshold,
        minimum_collateral_wei=int(min_collateral_wei),
        ltp_blocks=int(ltp_blocks),
        is_liquidatable=liquidatable,
        runway_blocks=runway_blocks,
        runway_days=runway_days,
        depletion_blocks=depletion_blocks,
        depletion_days=depletion_days,
        annual_burn_wei=burn * BLOCKS_PER_YEAR,
        status=status,
    )


def simulate_eth_fee_delta(
    *,
    balance_wei: int,
    validator_count: int,
    effective_balance_eth: int,
    operator_fees_eth_wei: list[int] | tuple[int, ...],
    current_network_fee_wei: int,
    proposed_network_fee_wei: int,
    ltp_blocks: int,
    min_collateral_wei: int,
    blocks_per_day: int = BLOCKS_PER_DAY,
) -> dict[str, Any]:
    """Compare cluster runway before and after an ETH network fee update (e.g. DIP-62)."""
    before = assess_cluster_runway(
        rail="eth",
        balance_wei=balance_wei,
        validator_count=validator_count,
        effective_balance_eth=effective_balance_eth,
        operator_fees_wei=operator_fees_eth_wei,
        network_fee_wei=current_network_fee_wei,
        ltp_blocks=ltp_blocks,
        min_collateral_wei=min_collateral_wei,
        blocks_per_day=blocks_per_day,
    )
    after = assess_cluster_runway(
        rail="eth",
        balance_wei=balance_wei,
        validator_count=validator_count,
        effective_balance_eth=effective_balance_eth,
        operator_fees_wei=operator_fees_eth_wei,
        network_fee_wei=proposed_network_fee_wei,
        ltp_blocks=ltp_blocks,
        min_collateral_wei=min_collateral_wei,
        blocks_per_day=blocks_per_day,
    )
    delta_days = (
        round(after.runway_days - before.runway_days, 3)
        if before.runway_days is not None and after.runway_days is not None
        else None
    )
    delta_annual_eth = round((after.annual_burn_wei - before.annual_burn_wei) / WEI_PER_ETH, 6)
    return {
        "beforeRunwayDays": round(before.runway_days, 3) if before.runway_days is not None else None,
        "afterRunwayDays": round(after.runway_days, 3) if after.runway_days is not None else None,
        "deltaRunwayDays": delta_days,
        "beforeStatus": before.status,
        "afterStatus": after.status,
        "deltaAnnualEth": delta_annual_eth,
        "annualBurnReductionPct": (
            round(((before.annual_burn_wei - after.annual_burn_wei) / before.annual_burn_wei) * 100.0, 3)
            if before.annual_burn_wei > 0
            else 0.0
        ),
    }


def classify_fee_declaration(
    *,
    is_declared: bool,
    declared_fee_wei: int,
    current_eth_fee_wei: int,
    approval_begin_ts: int,
    approval_end_ts: int,
    now_ts: int,
) -> dict[str, Any]:
    """Classify an operator fee declaration against current timestamp and ETH fee rail."""
    if not is_declared or declared_fee_wei == 0:
        return {
            "state": "none",
            "declaredFeeWei": "0",
            "deltaPct": 0.0,
            "approvalBeginTs": 0,
            "approvalEndTs": 0,
        }
    if approval_end_ts > 0 and now_ts > approval_end_ts:
        state = "expired"
    elif approval_begin_ts > 0 and now_ts < approval_begin_ts:
        state = "cooling_down"
    elif approval_begin_ts > 0 and now_ts <= approval_end_ts:
        state = "executable_now"
    else:
        state = "declared_unknown_window"

    # Detect legacy SSV-scale declaration artifacts (e.g. > 10x max ETH fee scale).
    scale_mismatch = current_eth_fee_wei > 0 and declared_fee_wei > current_eth_fee_wei * 10
    delta_pct = (
        round(((declared_fee_wei - current_eth_fee_wei) / current_eth_fee_wei) * 100.0, 2)
        if current_eth_fee_wei > 0 and not scale_mismatch
        else None
    )
    if scale_mismatch:
        state = f"{state}_legacy_scale"

    return {
        "state": state,
        "declaredFeeWei": str(declared_fee_wei),
        "deltaPct": delta_pct,
        "approvalBeginTs": approval_begin_ts,
        "approvalEndTs": approval_end_ts,
    }


def assess_operator_risk(
    *,
    validators_count: int,
    validators_limit: int,
    perf_24h: float | None,
    perf_30d: float | None,
    fee_declaration_state: str,
    fee_delta_pct: float | None,
) -> tuple[str, list[str], float]:
    """Return (severity, risk_flags, capacity_pct) for an active SSV operator."""
    flags: list[str] = []
    severity = "ok"
    capacity_pct = (
        round((validators_count / validators_limit) * 100.0, 2)
        if validators_limit > 0
        else 0.0
    )

    def bump(level: str) -> None:
        nonlocal severity
        order = {"ok": 0, "info": 1, "warning": 2, "critical": 3}
        if order[level] > order[severity]:
            severity = level

    if perf_24h is not None and perf_24h < 90.0 and validators_count > 0:
        flags.append("perf_24h_below_90")
        bump("critical")
    elif perf_24h is not None and perf_24h < VO_MIN_PERFORMANCE_30D and validators_count > 0:
        flags.append("perf_24h_below_98")
        bump("warning")

    if perf_30d is not None and perf_30d < 90.0 and validators_count > 0:
        flags.append("perf_30d_below_90")
        bump("critical")
    elif perf_30d is not None and perf_30d < VO_MIN_PERFORMANCE_30D and validators_count > 0:
        flags.append("perf_30d_below_98_vo")
        bump("warning")

    if validators_count > 0 and capacity_pct >= 98.0:
        flags.append("capacity_near_limit")
        bump("warning")
    elif validators_count > 0 and capacity_pct >= 90.0:
        flags.append("capacity_above_90")
        bump("info")

    if fee_declaration_state == "executable_now":
        flags.append("fee_executable_now")
        bump("warning" if (fee_delta_pct or 0) > 0 else "info")
    elif fee_declaration_state == "cooling_down":
        flags.append("fee_cooling_down")
        bump("warning" if (fee_delta_pct or 0) > 0 else "info")
    elif fee_declaration_state.startswith("expired"):
        flags.append("fee_declaration_expired")
        bump("info")

    return severity, flags, capacity_pct


def compute_concentration_metrics(
    operators: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute validator-share concentration (HHI, top-5/top-10) and EL/CL client shares."""
    active = [op for op in operators if int(op.get("validatorsCount", 0)) > 0]
    total_seats = sum(int(op["validatorsCount"]) for op in active)
    if total_seats <= 0:
        return {
            "totalOperatorValidatorSeats": 0,
            "hhi": 0.0,
            "top5SharePct": 0.0,
            "top10SharePct": 0.0,
            "effectiveOperatorCount": 0.0,
            "elClients": {},
            "clClients": {},
        }

    shares = sorted(
        (int(op["validatorsCount"]) / total_seats for op in active),
        reverse=True,
    )
    hhi = sum((s * 100.0) ** 2 for s in shares)
    el_counts: dict[str, int] = {}
    cl_counts: dict[str, int] = {}
    for op in active:
        seats = int(op["validatorsCount"])
        el = (op.get("elClient") or "Unknown").strip() or "Unknown"
        cl = (op.get("clClient") or "Unknown").strip() or "Unknown"
        el_counts[el] = el_counts.get(el, 0) + seats
        cl_counts[cl] = cl_counts.get(cl, 0) + seats

    def to_pct_map(counts: dict[str, int]) -> dict[str, float]:
        return {
            k: round((v / total_seats) * 100.0, 2)
            for k, v in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
        }

    return {
        "totalOperatorValidatorSeats": total_seats,
        "hhi": round(hhi, 2),
        "top5SharePct": round(sum(shares[:5]) * 100.0, 2),
        "top10SharePct": round(sum(shares[:10]) * 100.0, 2),
        "effectiveOperatorCount": round(10_000.0 / hhi, 2) if hhi > 0 else 0.0,
        "elClients": to_pct_map(el_counts),
        "clClients": to_pct_map(cl_counts),
    }
