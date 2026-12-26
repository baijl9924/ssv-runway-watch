"""Tests for Prometheus exporter, webhook payload builder, dashboard rendering, and CLI."""

import json
from pathlib import Path

from ssv_runway_watch.cli import main
from ssv_runway_watch.dashboard import write_site_bundle
from ssv_runway_watch.exporters import build_webhook_payload, format_prometheus_metrics


def _sample_feed() -> dict:
    return {
        "schemaVersion": "1.0.0",
        "generatedAt": "2026-12-26T08:00:00Z",
        "sources": {
            "ssvApiBase": "https://api.ssv.network/api/v4/mainnet",
            "ssvNetworkViews": "0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4",
            "ethereumRpc": "https://ethereum-rpc.publicnode.com",
            "blockNumber": 26713255,
            "blockTimestamp": 1798272800,
        },
        "protocolParams": {
            "contract": "0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4",
            "rpc": "https://ethereum-rpc.publicnode.com",
            "blockNumber": 26713255,
            "blockTimestamp": 1798272800,
            "version": "v2.0.0",
            "ethNetworkFeeWei": "3366600000",
            "ssvNetworkFeeWei": "2423010000000",
            "ethLiquidationThresholdBlocks": 42960,
            "ssvLiquidationThresholdBlocks": 100240,
            "ethMinimumLiquidationCollateralWei": "324862599900000",
            "ssvMinimumLiquidationCollateralWei": "385795451000000000",
            "minimumOperatorEthFeeWei": "10000000",
            "operatorFeeIncreaseLimitBps": 1000,
            "maximumOperatorEthFeeWei": "5336500000",
            "maximumOperatorSsvFeeWei": "9566080000000",
            "validatorsPerOperatorLimit": 3000,
            "networkValidatorsCount": 47933,
            "totalStakedSsvWei": "5265494578130991896267154",
            "stakingEthPoolBalanceWei": "226105196372146600000",
            "operatorFeeDeclarePeriodSeconds": 1209600,
            "operatorFeeExecutePeriodSeconds": 604800,
        },
        "networkStats": {
            "stakingAprPct": 23.7766,
            "stakingAprProjectedPct": 24.5605,
            "totalActiveClusters": 3,
            "ethClusters": 2,
            "ssvClusters": 1,
            "totalEffectiveBalanceEth": 26431,
            "totalEthRailEffectiveBalanceEth": 26399,
            "activeOperators": 2,
        },
        "summary": {
            "clustersLiquidatable": 0,
            "clustersCriticalUnder7d": 2,
            "clustersWarningUnder30d": 2,
            "ethUnder7d": 1,
            "ethUnder30d": 1,
            "ssvUnder7d": 1,
            "ssvUnder30d": 1,
            "atRiskEffectiveBalanceEth7d": 26303,
            "atRiskEffectiveBalanceEth30d": 26303,
            "operatorsWithFlags": 2,
            "operatorsPerfBelow98": 1,
            "operatorsDeclaredFee": 1,
            "operatorsNearCapacity": 1,
            "crossChecksPassed": "2/2",
            "dip62ProposedEthNetworkFeeWei": "3111900000",
            "dip62MedianRunwayGainDays": 0.45,
            "dip62AnnualEthSavedAllClusters": 1.25,
        },
        "concentration": {
            "totalOperatorValidatorSeats": 3220,
            "hhi": 8678.0,
            "top5SharePct": 100.0,
            "top10SharePct": 100.0,
            "effectiveOperatorCount": 1.15,
            "elClients": {"Besu": 92.89, "Geth": 7.11},
            "clClients": {"Lighthouse": 100.0},
        },
        "onChainCrossChecks": [
            {
                "clusterDbId": 2853,
                "rail": "eth",
                "computedBurnRateWei": "8615712567840",
                "onChainBurnRateWei": "8615712567840",
                "burnRateExactMatch": True,
                "onChainBalanceWei": "643985873279400000",
                "computedIsLiquidatable": False,
                "onChainIsLiquidatable": False,
                "isLiquidatableMatch": True,
            }
        ],
        "operators": [
            {
                "id": 8,
                "name": "CryptoManufaktur",
                "isPrivate": False,
                "status": "Active",
                "validatorsCount": 229,
                "capacityPct": 7.63,
                "effectiveBalanceEth": 7328,
                "ethFeeWei": "1778800000",
                "ssvFeeWei": "382640000000",
                "feeDeclaration": {"state": "none", "declaredFeeWei": "0", "deltaPct": 0.0, "approvalBeginTs": 0, "approvalEndTs": 0},
                "performance24h": 0.0,
                "performance30d": 65.719,
                "elClient": "Geth",
                "clClient": "Lighthouse",
                "location": "US",
                "severity": "critical",
                "riskFlags": ["perf_24h_below_90", "perf_30d_below_90"],
            },
            {
                "id": 318,
                "name": "P2P_org EtherFi FRA #2",
                "isPrivate": True,
                "status": "Active",
                "validatorsCount": 2991,
                "capacityPct": 99.7,
                "effectiveBalanceEth": 95712,
                "ethFeeWei": "1778800000",
                "ssvFeeWei": "0",
                "feeDeclaration": {"state": "expired", "declaredFeeWei": "1950000000", "deltaPct": 9.62, "approvalBeginTs": 100, "approvalEndTs": 200},
                "performance24h": 100.0,
                "performance30d": 99.996,
                "elClient": "Besu",
                "clClient": "Lighthouse",
                "location": "Germany",
                "severity": "warning",
                "riskFlags": ["capacity_near_limit", "fee_declaration_expired"],
            },
        ],
        "clusters": [
            {
                "id": 1438,
                "clusterId": "0x00a3032ec10635c4918c845e3cceb304daf6c2212a9144ab453fff14a0d2016a",
                "ownerAddress": "0x5E33db0b37622F7E6b2f0654aA7B985D854EA9Cb",
                "name": "",
                "rail": "ssv",
                "validatorCount": 1,
                "effectiveBalanceEth": 32,
                "operators": [5, 9, 10, 21],
                "operatorFeesWei": ["573960000000", "0", "191320000000", "382640000000"],
                "assessment": {
                    "rail": "ssv",
                    "asset": "SSV",
                    "balanceWei": "461721747900000000",
                    "balanceFormatted": 0.461722,
                    "burnRateWeiPerBlock": "3570930000000",
                    "liquidationThresholdWei": "385795451000000000",
                    "minimumCollateralWei": "385795451000000000",
                    "ltpBlocks": 100240,
                    "isLiquidatable": False,
                    "runwayBlocks": 29060,
                    "runwayDays": 4.059,
                    "depletionBlocks": 129300,
                    "depletionDays": 18.059,
                    "annualBurnWei": "9332268462000000000",
                    "annualBurnFormatted": 9.332268,
                    "status": "critical",
                },
                "dip62Simulation": None,
                "operatorRiskAlertCount": 0,
            },
            {
                "id": 2853,
                "clusterId": "0xe5b8f4c90d2d8e75c5a71c1087a55951e58604c5b6b053cde256e297e001cd0b",
                "ownerAddress": "0xC6108744c9D5db8b30f8004053a16D5683cD3489",
                "name": "",
                "rail": "eth",
                "validatorCount": 13,
                "effectiveBalanceEth": 26303,
                "operators": [80, 425, 688, 737],
                "operatorFeesWei": ["1778800000"] * 4,
                "assessment": {
                    "rail": "eth",
                    "asset": "ETH",
                    "balanceWei": "643985873279400000",
                    "balanceFormatted": 0.643986,
                    "burnRateWeiPerBlock": "8615712567840",
                    "liquidationThresholdWei": "370130911914400000",
                    "minimumCollateralWei": "324862599900000",
                    "ltpBlocks": 42960,
                    "isLiquidatable": False,
                    "runwayBlocks": 31785,
                    "runwayDays": 4.439,
                    "depletionBlocks": 74745,
                    "depletionDays": 10.439,
                    "annualBurnWei": "22516303224793056000",
                    "annualBurnFormatted": 22.516303,
                    "status": "critical",
                },
                "dip62Simulation": None,
                "operatorRiskAlertCount": 0,
            },
            {
                "id": 9999,
                "clusterId": "0x" + "ab" * 32,
                "ownerAddress": "0x1111111111111111111111111111111111111111",
                "name": "Healthy Test Cluster",
                "rail": "eth",
                "validatorCount": 1,
                "effectiveBalanceEth": 32,
                "operators": [1, 2, 3, 4],
                "operatorFeesWei": ["1778800000"] * 4,
                "assessment": {
                    "rail": "eth",
                    "asset": "ETH",
                    "balanceWei": str(5 * 10**16),
                    "balanceFormatted": 0.05,
                    "burnRateWeiPerBlock": "10481800000",
                    "liquidationThresholdWei": "450298128000000",
                    "minimumCollateralWei": "324862599900000",
                    "ltpBlocks": 42960,
                    "isLiquidatable": False,
                    "runwayBlocks": 4727213,
                    "runwayDays": 660.225,
                    "depletionBlocks": 4770173,
                    "depletionDays": 666.225,
                    "annualBurnWei": "27393136120000000",
                    "annualBurnFormatted": 0.027393,
                    "status": "healthy",
                },
                "dip62Simulation": None,
                "operatorRiskAlertCount": 0,
            },
        ],
    }


def _write_feed(tmp_path: Path) -> Path:
    path = tmp_path / "feed.json"
    path.write_text(json.dumps(_sample_feed()), encoding="utf-8")
    return path


def test_prometheus_exporter_contains_required_metrics():
    prom = format_prometheus_metrics(_sample_feed())
    assert "# TYPE ssv_runway_snapshot_block gauge" in prom
    assert "ssv_runway_snapshot_block 26713255" in prom
    assert 'ssv_network_fee_wei{rail="eth"} 3366600000' in prom
    assert 'ssv_network_fee_wei{rail="ssv"} 2423010000000' in prom
    assert 'ssv_cluster_runway_days{cluster_id="2853",rail="eth"' in prom
    assert 'ssv_operator_concentration_hhi 8678.0' in prom


def test_webhook_payload_structure():
    feed = _sample_feed()
    payload = build_webhook_payload(
        generated_at=feed["generatedAt"],
        block_number=26713255,
        max_days=7.0,
        at_risk_clusters=feed["clusters"][:2],
    )
    assert payload["count"] == 2
    assert "cluster #1438" in payload["text"]
    assert payload["content"] == payload["text"]
    assert len(payload["clusters"]) == 2


def test_cli_check_exit_codes(tmp_path: Path, capsys):
    feed_path = _write_feed(tmp_path)

    # Healthy cluster -> exit 0
    assert main(["check", "--feed", str(feed_path), "--cluster", "9999", "--min-days", "30", "--json"]) == 0
    out_ok = json.loads(capsys.readouterr().out)
    assert out_ok["assessment"]["status"] == "healthy"

    # Healthy cluster with absurd threshold -> exit 1 (warning)
    assert main(["check", "--feed", str(feed_path), "--cluster", "9999", "--min-days", "1000"]) == 1
    capsys.readouterr()

    # Critical cluster (<7d) -> exit 2
    assert main(["check", "--feed", str(feed_path), "--cluster", "2853", "--min-days", "30", "--json"]) == 2
    out_crit = json.loads(capsys.readouterr().out)
    assert out_crit["assessment"]["status"] == "critical"

    # Lookup by owner:ops works
    assert main(["check", "--feed", str(feed_path), "--cluster", "0x5e33db0b37622f7e6b2f0654aa7b985d854ea9cb:21,10,9,5"]) == 2
    capsys.readouterr()

    # Missing cluster -> exit 2
    assert main(["check", "--feed", str(feed_path), "--cluster", "404404"]) == 2
    capsys.readouterr()


def test_cli_check_simulation_flags(tmp_path: Path, capsys):
    feed_path = _write_feed(tmp_path)
    code = main([
        "check",
        "--feed", str(feed_path),
        "--cluster", "2853",
        "--simulate-eth-network-fee", "3111900000",
        "--simulate-op-fee", "80=2000000000",
        "--json",
    ])
    assert code == 2
    data = json.loads(capsys.readouterr().out)
    assert data["simulated"] is True
    assert data["assessment"]["burnRateWeiPerBlock"] != "8615712567840"


def test_cli_scan_risk_filtering_and_exit_codes(tmp_path: Path, capsys):
    feed_path = _write_feed(tmp_path)
    assert main(["scan-risk", "--feed", str(feed_path), "--max-days", "7", "--rail", "ssv", "--json"]) == 2
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 1
    assert data["clusters"][0]["id"] == 1438

    assert main(["scan-risk", "--feed", str(feed_path), "--max-days", "1", "--rail", "all", "--json"]) == 0
    empty = json.loads(capsys.readouterr().out)
    assert empty["count"] == 0


def test_cli_operators_filters(tmp_path: Path, capsys):
    feed_path = _write_feed(tmp_path)
    assert main(["operators", "--feed", str(feed_path), "--min-perf", "98", "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["count"] == 1
    assert data["operators"][0]["id"] == 8

    assert main(["operators", "--feed", str(feed_path), "--only-declared", "--json"]) == 1
    decl = json.loads(capsys.readouterr().out)
    assert decl["operators"][0]["id"] == 318


def test_render_site_bundle_outputs_all_assets(tmp_path: Path):
    feed = _sample_feed()
    out_dir = tmp_path / "site"
    paths = write_site_bundle(feed, out_dir)
    assert paths["html"].exists()
    assert paths["css"].exists()
    assert paths["js"].exists()
    html = paths["html"].read_text(encoding="utf-8")
    assert 'name="color-scheme" content="light dark"' in html
    assert 'id="embedded-feed"' in html
    assert 'command="--sort"' in html
    css = paths["css"].read_text(encoding="utf-8")
    assert "light-dark(" in css
    assert "forced-colors: active" in css
    assert "@container" in css
