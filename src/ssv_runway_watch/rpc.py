"""Zero-dependency Ethereum JSON-RPC client and SSVNetworkViews reader."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from .constants import DEFAULT_RPC_URLS, SSV_NETWORK_VIEWS_MAINNET
from .keccak import (
    decode_bool,
    decode_string,
    decode_uint,
    encode_cluster_call,
    encode_uint,
    function_selector,
)


class RpcError(RuntimeError):
    """Raised when all configured Ethereum RPC endpoints fail."""


class EthereumRpcClient:
    """Minimal JSON-RPC client with automatic endpoint failover."""

    def __init__(
        self,
        rpc_urls: tuple[str, ...] | list[str] = DEFAULT_RPC_URLS,
        timeout: int = 20,
    ) -> None:
        self.rpc_urls = tuple(rpc_urls)
        self.timeout = timeout
        self.active_rpc: str | None = None

    def call(self, method: str, params: list[Any]) -> Any:
        payload = json.dumps(
            {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        ).encode("utf-8")
        errors: list[str] = []
        ordered = (
            [self.active_rpc] + [u for u in self.rpc_urls if u != self.active_rpc]
            if self.active_rpc
            else list(self.rpc_urls)
        )
        for url in ordered:
            req = urllib.request.Request(
                url,
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "ssv-runway-watch/0.1",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                if "error" in body:
                    errors.append(f"{url}: {body['error']}")
                    continue
                self.active_rpc = url
                return body["result"]
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError) as exc:
                errors.append(f"{url}: {exc}")
        raise RpcError("All RPC endpoints failed: " + "; ".join(errors))

    def eth_block_number(self) -> int:
        return int(self.call("eth_blockNumber", []), 16)

    def eth_get_block_timestamp(self, block_number: int) -> int:
        blk = self.call("eth_getBlockByNumber", [hex(block_number), False])
        return int(blk["timestamp"], 16)

    def eth_call(self, to: str, data: str, block_tag: str | int = "latest") -> str:
        tag = hex(block_tag) if isinstance(block_tag, int) else block_tag
        return str(self.call("eth_call", [{"to": to, "data": data}, tag]))


class SSVViewsReader:
    """Read-only wrapper over Mainnet SSVNetworkViews."""

    def __init__(
        self,
        rpc: EthereumRpcClient,
        views_address: str = SSV_NETWORK_VIEWS_MAINNET,
    ) -> None:
        self.rpc = rpc
        self.views_address = views_address

    def _call_zero_arg(self, signature: str, block_tag: str | int = "latest") -> str:
        return self.rpc.eth_call(
            self.views_address,
            "0x" + function_selector(signature),
            block_tag=block_tag,
        )

    def get_protocol_params(self, block_number: int | None = None) -> dict[str, Any]:
        block = block_number if block_number is not None else self.rpc.eth_block_number()
        block_ts = self.rpc.eth_get_block_timestamp(block)
        # Use "latest" for archive-free public RPCs; snapshot stays within a few seconds of tip.
        fee_periods_hex = self._call_zero_arg("getOperatorFeePeriods()")
        return {
            "contract": self.views_address,
            "rpc": self.rpc.active_rpc,
            "blockNumber": block,
            "blockTimestamp": block_ts,
            "version": decode_string(self._call_zero_arg("getVersion()")),
            "ethNetworkFeeWei": str(decode_uint(self._call_zero_arg("getNetworkFee()"))),
            "ssvNetworkFeeWei": str(decode_uint(self._call_zero_arg("getNetworkFeeSSV()"))),
            "ethLiquidationThresholdBlocks": decode_uint(
                self._call_zero_arg("getLiquidationThresholdPeriod()")
            ),
            "ssvLiquidationThresholdBlocks": decode_uint(
                self._call_zero_arg("getLiquidationThresholdPeriodSSV()")
            ),
            "ethMinimumLiquidationCollateralWei": str(
                decode_uint(self._call_zero_arg("getMinimumLiquidationCollateral()"))
            ),
            "ssvMinimumLiquidationCollateralWei": str(
                decode_uint(self._call_zero_arg("getMinimumLiquidationCollateralSSV()"))
            ),
            "minimumOperatorEthFeeWei": str(
                decode_uint(self._call_zero_arg("getMinimumOperatorEthFee()"))
            ),
            "operatorFeeIncreaseLimitBps": decode_uint(
                self._call_zero_arg("getOperatorFeeIncreaseLimit()")
            ),
            "maximumOperatorEthFeeWei": str(
                decode_uint(self._call_zero_arg("getMaximumOperatorFee()"))
            ),
            "maximumOperatorSsvFeeWei": str(
                decode_uint(self._call_zero_arg("getMaximumOperatorFeeSSV()"))
            ),
            "validatorsPerOperatorLimit": decode_uint(
                self._call_zero_arg("getValidatorsPerOperatorLimit()")
            ),
            "networkValidatorsCount": decode_uint(
                self._call_zero_arg("getNetworkValidatorsCount()")
            ),
            "totalStakedSsvWei": str(decode_uint(self._call_zero_arg("totalStaked()"))),
            "stakingEthPoolBalanceWei": str(
                decode_uint(self._call_zero_arg("stakingEthPoolBalance()"))
            ),
            "operatorFeeDeclarePeriodSeconds": decode_uint(fee_periods_hex, 0),
            "operatorFeeExecutePeriodSeconds": decode_uint(fee_periods_hex, 1),
        }

    def get_operator_declared_fee(self, operator_id: int) -> dict[str, Any]:
        data = "0x" + function_selector("getOperatorDeclaredFee(uint64)") + encode_uint(operator_id)
        hex_res = self.rpc.eth_call(self.views_address, data)
        return {
            "isFeeDeclared": decode_bool(hex_res, 0),
            "feeWei": decode_uint(hex_res, 1),
            "approvalBeginTs": decode_uint(hex_res, 2),
            "approvalEndTs": decode_uint(hex_res, 3),
        }

    def get_operator_fee(self, operator_id: int, rail: str = "eth") -> int:
        sig = "getOperatorFee(uint64)" if rail == "eth" else "getOperatorFeeSSV(uint64)"
        data = "0x" + function_selector(sig) + encode_uint(operator_id)
        return decode_uint(self.rpc.eth_call(self.views_address, data))

    def cross_check_cluster(
        self,
        *,
        owner: str,
        operator_ids: list[int],
        cluster_state: dict[str, Any],
        rail: str,
    ) -> dict[str, Any]:
        suffix = "" if rail == "eth" else "SSV"
        bal_sig = f"getBalance{suffix}(address,uint64[],(uint32,uint64,uint64,bool,uint256))"
        burn_sig = f"getBurnRate{suffix}(address,uint64[],(uint32,uint64,uint64,bool,uint256))"
        liq_sig = f"isLiquidatable{suffix}(address,uint64[],(uint32,uint64,uint64,bool,uint256))"

        balance_wei = decode_uint(
            self.rpc.eth_call(
                self.views_address,
                encode_cluster_call(bal_sig, owner, operator_ids, cluster_state),
            )
        )
        burn_wei = decode_uint(
            self.rpc.eth_call(
                self.views_address,
                encode_cluster_call(burn_sig, owner, operator_ids, cluster_state),
            )
        )
        is_liq = decode_bool(
            self.rpc.eth_call(
                self.views_address,
                encode_cluster_call(liq_sig, owner, operator_ids, cluster_state),
            )
        )
        out: dict[str, Any] = {
            "onChainBalanceWei": str(balance_wei),
            "onChainBurnRateWei": str(burn_wei),
            "onChainIsLiquidatable": is_liq,
        }
        if rail == "eth":
            eb_sig = "getEffectiveBalance(address,uint64[],(uint32,uint64,uint64,bool,uint256))"
            out["onChainEffectiveBalance"] = decode_uint(
                self.rpc.eth_call(
                    self.views_address,
                    encode_cluster_call(eb_sig, owner, operator_ids, cluster_state),
                )
            )
        return out
