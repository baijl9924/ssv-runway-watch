"""Tests for Solidity ClusterLib bit-parity runway and risk accounting."""

import pytest

from ssv_runway_watch.constants import (
    BLOCKS_PER_DAY,
    DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
    DIP62_PROPOSED_ETH_NETWORK_FEE_WEI,
)
from ssv_runway_watch.math_engine import (
    assess_cluster_runway,
    assess_operator_risk,
    classify_fee_declaration,
    classify_runway_status,
    compute_burn_rate_eth_wei,
    compute_burn_rate_ssv_wei,
    compute_concentration_metrics,
    compute_liquidation_threshold_eth_wei,
    compute_liquidation_threshold_ssv_wei,
    eb_to_vunits,
    simulate_eth_fee_delta,
    vunits_to_eb,
)


def test_eb_to_vunits_ceiling_and_default():
    assert eb_to_vunits(32, 1) == 10_000
    assert eb_to_vunits(96, 3) == 30_000
    assert eb_to_vunits(26_303, 13) == 8_219_688
    assert eb_to_vunits(0, 4) == 40_000
    assert eb_to_vunits(0, 0) == 0


def test_vunits_to_eb_floor():
    assert vunits_to_eb(10_000) == 32
    assert vunits_to_eb(8_219_688) == 26_303


def test_mainnet_cluster_2853_exact_burn_rate_parity():
    # Verified live against Mainnet SSVNetworkViews.getBurnRate on block 26713255+.
    v_units = eb_to_vunits(26_303, 13)
    burn = compute_burn_rate_eth_wei(
        v_units,
        [1_778_800_000, 1_778_800_000, 1_778_800_000, 1_778_800_000],
        DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
    )
    assert burn == 8_615_712_567_840


def test_mainnet_cluster_2568_exact_burn_rate_parity():
    v_units = eb_to_vunits(96, 3)
    burn = compute_burn_rate_eth_wei(
        v_units,
        [1_778_800_000] * 4,
        DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
    )
    assert burn == 31_445_400_000


def test_eth_threshold_uses_mlc_floor_when_burn_is_low():
    threshold = compute_liquidation_threshold_eth_wei(
        v_units=10_000,
        operator_fees_eth_wei=[0, 0, 0, 0],
        network_fee_eth_wei=10_000_000,
        liquidation_threshold_period_blocks=42_960,
        minimum_liquidation_collateral_wei=324_862_599_900_000,
    )
    assert threshold == 324_862_599_900_000


def test_eth_threshold_uses_dynamic_ltp_when_larger_than_mlc():
    threshold = compute_liquidation_threshold_eth_wei(
        v_units=30_000,
        operator_fees_eth_wei=[1_778_800_000] * 4,
        network_fee_eth_wei=DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
        liquidation_threshold_period_blocks=42_960,
        minimum_liquidation_collateral_wei=324_862_599_900_000,
    )
    assert threshold == 42_960 * 31_445_400_000
    assert threshold > 324_862_599_900_000


def test_eth_threshold_truncates_sub_packed_digits():
    # Packed ETH scale is 100_000 wei; values below 100_000 wei pack to 0 in Solidity.
    threshold = compute_liquidation_threshold_eth_wei(
        v_units=10_000,
        operator_fees_eth_wei=[99_999, 0, 0, 0],
        network_fee_eth_wei=0,
        liquidation_threshold_period_blocks=42_960,
        minimum_liquidation_collateral_wei=1_000,
    )
    assert threshold == 1_000


def test_ssv_burn_and_threshold_exact_math():
    burn = compute_burn_rate_ssv_wei(
        validator_count=4,
        operator_fees_ssv_wei=[382_640_000_000] * 4,
        network_fee_ssv_wei=2_423_010_000_000,
    )
    assert burn == (4 * 382_640_000_000 + 2_423_010_000_000) * 4
    threshold = compute_liquidation_threshold_ssv_wei(
        validator_count=4,
        operator_fees_ssv_wei=[382_640_000_000] * 4,
        network_fee_ssv_wei=2_423_010_000_000,
        liquidation_threshold_period_blocks=100_240,
        minimum_liquidation_collateral_wei=385_795_451_000_000_000,
    )
    assert threshold == 100_240 * burn


def test_assess_cluster_zero_burn_infinite_runway():
    res = assess_cluster_runway(
        rail="eth",
        balance_wei=10**16,
        validator_count=1,
        effective_balance_eth=32,
        operator_fees_wei=[0, 0, 0, 0],
        network_fee_wei=0,
        ltp_blocks=42_960,
        min_collateral_wei=10**14,
    )
    assert res.runway_blocks is None
    assert res.runway_days is None
    assert res.is_liquidatable is False
    assert res.status == "zero_burn"


def test_assess_cluster_liquidatable_boundary():
    op_fees = [1_778_800_000] * 4
    burn = 31_445_400_000
    threshold = 42_960 * burn
    just_below = assess_cluster_runway(
        rail="eth",
        balance_wei=threshold - 1,
        validator_count=3,
        effective_balance_eth=96,
        operator_fees_wei=op_fees,
        network_fee_wei=DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
        ltp_blocks=42_960,
        min_collateral_wei=324_862_599_900_000,
    )
    assert just_below.is_liquidatable is True
    assert just_below.runway_blocks == 0
    assert just_below.status == "liquidatable"

    at_threshold = assess_cluster_runway(
        rail="eth",
        balance_wei=threshold,
        validator_count=3,
        effective_balance_eth=96,
        operator_fees_wei=op_fees,
        network_fee_wei=DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
        ltp_blocks=42_960,
        min_collateral_wei=324_862_599_900_000,
    )
    assert at_threshold.is_liquidatable is False
    assert at_threshold.runway_blocks == 0
    assert at_threshold.status == "critical"


def test_assess_cluster_exact_runway_days():
    op_fees = [1_778_800_000] * 4
    burn = 10_481_800_000
    threshold = 42_960 * burn
    bal = threshold + 10 * BLOCKS_PER_DAY * burn
    res = assess_cluster_runway(
        rail="eth",
        balance_wei=bal,
        validator_count=1,
        effective_balance_eth=32,
        operator_fees_wei=op_fees,
        network_fee_wei=DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
        ltp_blocks=42_960,
        min_collateral_wei=324_862_599_900_000,
    )
    assert res.runway_blocks == 10 * BLOCKS_PER_DAY
    assert res.runway_days == pytest.approx(10.0)
    assert res.status == "warning"


def test_assess_cluster_invalid_rail_raises():
    with pytest.raises(ValueError):
        assess_cluster_runway(
            rail="btc",
            balance_wei=1,
            validator_count=1,
            effective_balance_eth=32,
            operator_fees_wei=[0] * 4,
            network_fee_wei=0,
            ltp_blocks=10,
            min_collateral_wei=0,
        )


def test_classify_status_liquidated_and_inactive():
    assert classify_runway_status(is_liquidated=True, validator_count=1, is_liquidatable=True, runway_days=0.0) == "liquidated"
    assert classify_runway_status(is_liquidated=False, validator_count=0, is_liquidatable=False, runway_days=0.0) == "inactive"
    assert classify_runway_status(is_liquidated=False, validator_count=1, is_liquidatable=False, runway_days=45.0) == "elevated"
    assert classify_runway_status(is_liquidated=False, validator_count=1, is_liquidatable=False, runway_days=120.0) == "healthy"


def test_dip62_simulation_extends_runway_and_reduces_annual_burn():
    sim = simulate_eth_fee_delta(
        balance_wei=5 * 10**17,
        validator_count=10,
        effective_balance_eth=320,
        operator_fees_eth_wei=[1_778_800_000] * 4,
        current_network_fee_wei=DIP62_CURRENT_ETH_NETWORK_FEE_WEI,
        proposed_network_fee_wei=DIP62_PROPOSED_ETH_NETWORK_FEE_WEI,
        ltp_blocks=42_960,
        min_collateral_wei=324_862_599_900_000,
    )
    assert sim["afterRunwayDays"] > sim["beforeRunwayDays"]
    assert sim["deltaRunwayDays"] > 0
    assert sim["deltaAnnualEth"] < 0
    assert sim["annualBurnReductionPct"] > 2.0


def test_fee_declaration_states_and_legacy_scale_detection():
    # Expired window
    d_exp = classify_fee_declaration(
        is_declared=True,
        declared_fee_wei=1_950_000_000,
        current_eth_fee_wei=1_778_800_000,
        approval_begin_ts=100,
        approval_end_ts=200,
        now_ts=300,
    )
    assert d_exp["state"] == "expired"
    assert d_exp["deltaPct"] == pytest.approx(9.62)

    # Cooling down
    d_cool = classify_fee_declaration(
        is_declared=True,
        declared_fee_wei=1_950_000_000,
        current_eth_fee_wei=1_778_800_000,
        approval_begin_ts=500,
        approval_end_ts=700,
        now_ts=300,
    )
    assert d_cool["state"] == "cooling_down"

    # Executable now
    d_exec = classify_fee_declaration(
        is_declared=True,
        declared_fee_wei=1_950_000_000,
        current_eth_fee_wei=1_778_800_000,
        approval_begin_ts=200,
        approval_end_ts=500,
        now_ts=300,
    )
    assert d_exec["state"] == "executable_now"

    # Legacy scale mismatch (e.g. old SSV fee declaration)
    d_leg = classify_fee_declaration(
        is_declared=True,
        declared_fee_wei=101_010_000_000,
        current_eth_fee_wei=1_778_800_000,
        approval_begin_ts=100,
        approval_end_ts=200,
        now_ts=300,
    )
    assert d_leg["state"] == "expired_legacy_scale"
    assert d_leg["deltaPct"] is None


def test_assess_operator_risk_flags():
    sev, flags, cap = assess_operator_risk(
        validators_count=2991,
        validators_limit=3000,
        perf_24h=95.0,
        perf_30d=97.0,
        fee_declaration_state="executable_now",
        fee_delta_pct=9.6,
    )
    assert sev == "warning"
    assert cap == pytest.approx(99.7)
    assert "capacity_near_limit" in flags
    assert "perf_24h_below_98" in flags
    assert "perf_30d_below_98_vo" in flags
    assert "fee_executable_now" in flags

    sev_crit, flags_crit, _ = assess_operator_risk(
        validators_count=100,
        validators_limit=3000,
        perf_24h=0.0,
        perf_30d=65.0,
        fee_declaration_state="none",
        fee_delta_pct=0.0,
    )
    assert sev_crit == "critical"
    assert "perf_24h_below_90" in flags_crit
    assert "perf_30d_below_90" in flags_crit


def test_compute_concentration_metrics():
    ops = [
        {"validatorsCount": 500, "elClient": "Geth", "clClient": "Lighthouse"},
        {"validatorsCount": 500, "elClient": "Besu", "clClient": "Prysm"},
    ]
    m = compute_concentration_metrics(ops)
    assert m["totalOperatorValidatorSeats"] == 1000
    assert m["hhi"] == pytest.approx(5000.0)
    assert m["effectiveOperatorCount"] == pytest.approx(2.0)
    assert m["elClients"]["Geth"] == pytest.approx(50.0)
    assert m["clClients"]["Prysm"] == pytest.approx(50.0)


def test_compute_concentration_empty():
    m = compute_concentration_metrics([])
    assert m["totalOperatorValidatorSeats"] == 0
    assert m["hhi"] == 0.0
