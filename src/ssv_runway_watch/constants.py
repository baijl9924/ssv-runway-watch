"""Protocol constants verified against ssvlabs/ssv-network and Mainnet SSVNetworkViews."""

# Ethereum Mainnet contracts (https://docs.ssv.network/developers/smart-contracts)
SSV_NETWORK_MAINNET = "0xDD9BC35aE942eF0cFa76930954a156B3fF30a4E1"
SSV_NETWORK_VIEWS_MAINNET = "0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4"
SSV_TOKEN_MAINNET = "0x9D65fF81a3c488d585bBfb0Bfe3c7707c7917f54"

# Default public data sources (zero API keys required)
DEFAULT_API_BASE = "https://api.ssv.network/api/v4/mainnet"
DEFAULT_RPC_URLS = (
    "https://ethereum-rpc.publicnode.com",
    "https://eth.drpc.org",
    "https://1rpc.io/eth",
)

# Exact constants from contracts/libraries/SSVCoreTypes.sol
VERSION_SSV = 0
VERSION_ETH = 1
BPS_DENOMINATOR = 10_000
DEDUCTED_DIGITS = 10_000_000      # 1e7 (legacy SSV packed scale)
ETH_DEDUCTED_DIGITS = 100_000     # 1e5 (ETH v2 packed scale)
DEFAULT_EB_PER_VALIDATOR_ETH = 32
WEI_PER_ETH = 10**18

# Official time constants from DIP-50 §13c / DIP-62
BLOCKS_PER_YEAR = 2_613_400
BLOCKS_PER_DAY = BLOCKS_PER_YEAR // 365  # 7160 exactly

# Active governance reference values (DIP-62, https://forum.ssv.network/t/2209)
DIP62_PROPOSED_ETH_NETWORK_FEE_WEI = 3_111_900_000
DIP62_CURRENT_ETH_NETWORK_FEE_WEI = 3_366_600_000

# Verified Operator Program threshold (https://forum.ssv.network/t/2148)
VO_MIN_PERFORMANCE_30D = 98.0

# Feed schema metadata
FEED_SCHEMA_VERSION = "1.0.0"
