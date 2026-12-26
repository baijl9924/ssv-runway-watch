# ssv-runway-watch

Zero-dependency Python CLI, Prometheus exporter, machine-readable JSON feed, and static dashboard for SSV Network Ethereum Mainnet clusters and operators.

Live dashboard: https://baijl9924.github.io/ssv-runway-watch/
Live JSON feed: https://baijl9924.github.io/ssv-runway-watch/feed.json
Live Prometheus feed: https://baijl9924.github.io/ssv-runway-watch/metrics.prom

## Why this exists

SSV Network now operates two accounting rails after DIP-50: ETH-denominated clusters billed by Effective Balance (vUnits), and legacy SSV-denominated clusters that cannot top up or register new validators. MonitorSSV covers hosted web ranking and exited-validator views well; `ssv-runway-watch` fills the complementary headless automation gap for operators, integrators, and governance participants:

- Exact integer Solidity-parity math mirroring `ClusterLib.sol` and `SSVCoreTypes.sol` across both ETH v2 and legacy SSV rails.
- Pure-Python Keccak-256 and ABI calls that read protocol parameters and cross-check sampled cluster burn rates directly against Mainnet `SSVNetworkViews` (`0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4`).
- Built-in fee-change simulation for DIP-62 (`3366600000` to `3111900000` wei ETH per block per 32 ETH) and arbitrary operator fee hikes.
- Active operator audit covering Verified Operator 98% 30-day effectiveness thresholds, on-chain `getOperatorDeclaredFee` execution windows, validators-per-operator capacity limits, HHI concentration, and EL/CL client shares.
- Zero third-party runtime dependencies (Python 3.11+ standard library only) with deterministic CLI exit codes (`0` healthy, `1` warning, `2` critical or error).

## Quickstart

```bash
pip install git+https://github.com/baijl9924/ssv-runway-watch.git
```

Generate a live Mainnet snapshot, Prometheus textfile, and static dashboard:

```bash
ssv-runway-watch snapshot --out docs/feed.json --prom-out docs/metrics.prom --site-dir docs --cross-check 8
```

Gate a specific cluster in CI or cron (accepts DB id, `0x` clusterId, or `owner:op1,op2,op3,op4`):

```bash
ssv-runway-watch check --feed docs/feed.json --cluster 2853 --min-days 30
ssv-runway-watch check --feed docs/feed.json --cluster 2853 --min-days 30 --simulate-eth-network-fee 3111900000
```

Scan all clusters below a runway threshold and optionally send a JSON webhook alert:

```bash
ssv-runway-watch scan-risk --feed docs/feed.json --max-days 30 --rail all
ssv-runway-watch scan-risk --feed docs/feed.json --max-days 7 --webhook https://hooks.example.org/ssv
```

Audit active operators:

```bash
ssv-runway-watch operators --feed docs/feed.json --min-perf 98
ssv-runway-watch operators --feed docs/feed.json --only-declared
ssv-runway-watch operators --feed docs/feed.json --min-capacity-pct 90
```

Serve Prometheus `/metrics` locally:

```bash
ssv-runway-watch serve-metrics --feed docs/feed.json --port 9108
```

## Testing

```bash
pip install -e ".[dev]"
pytest -v
```

## Data sources

- SSV Network public API v4: `https://api.ssv.network/api/v4/mainnet`
- Ethereum Mainnet `SSVNetworkViews`: `0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4`
- Public RPC failover list: `ethereum-rpc.publicnode.com`, `eth.drpc.org`, `1rpc.io/eth` (override via `--rpc`)

Hourly GitHub Actions workflows refresh `feed.json`, `metrics.prom`, and the GitHub Pages dashboard automatically.

## License

MIT
