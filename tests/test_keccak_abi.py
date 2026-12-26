"""Tests for pure-Python Ethereum Keccak-256 and minimal ABI codecs."""

import pytest

from ssv_runway_watch.keccak import (
    decode_bool,
    decode_string,
    decode_uint,
    encode_address,
    encode_cluster_call,
    encode_owner_ops_call,
    encode_uint,
    function_selector,
    keccak256,
)


def test_keccak256_empty_vector():
    assert keccak256(b"").hex() == "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470"


def test_keccak256_abc_vector():
    assert keccak256(b"abc").hex() == "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45"


def test_keccak256_multiblock_rate_boundary():
    # Exactly 136 bytes crosses Keccak-256 block rate boundary.
    digest = keccak256(b"a" * 136)
    assert len(digest) == 32
    assert digest.hex() != keccak256(b"a" * 135).hex()


def test_known_erc20_and_ssv_selectors():
    assert function_selector("transfer(address,uint256)") == "a9059cbb"
    assert function_selector("balanceOf(address)") == "70a08231"
    assert len(function_selector("getNetworkFee()")) == 8


def test_encode_uint_and_bounds():
    assert encode_uint(0) == "0" * 64
    assert encode_uint(255) == "0" * 62 + "ff"
    with pytest.raises(ValueError):
        encode_uint(-1)
    with pytest.raises(ValueError):
        encode_uint(1 << 256)


def test_encode_address_validation():
    encoded = encode_address("0xafE830B6Ee262ba11cce5F32fDCd760FFE6a66e4")
    assert len(encoded) == 64
    assert encoded.endswith("afe830b6ee262ba11cce5f32fdcd760ffe6a66e4")
    with pytest.raises(ValueError):
        encode_address("0x1234")


def test_decode_uint_bool_and_string():
    assert decode_uint("0x" + encode_uint(42960)) == 42960
    assert decode_bool("0x" + encode_uint(1)) is True
    assert decode_bool("0x" + encode_uint(0)) is False
    raw = "v2.0.0".encode("utf-8")
    payload = "0x" + encode_uint(32) + encode_uint(len(raw)) + raw.hex().ljust(64, "0")
    assert decode_string(payload) == "v2.0.0"


def test_decode_truncated_raises():
    with pytest.raises(ValueError):
        decode_uint("0x1234", 0)
    with pytest.raises(ValueError):
        decode_string("0x" + encode_uint(32) + encode_uint(100) + "00")


def test_encode_cluster_call_layout():
    cluster = {
        "validatorCount": 3,
        "networkFeeIndex": "3098786970",
        "index": "3131862008",
        "active": True,
        "balance": "54828024032000000",
    }
    data = encode_cluster_call(
        "getBurnRate(address,uint64[],(uint32,uint64,uint64,bool,uint256))",
        "0x546892857a0328101379572dB7E2a8e88DDBBA69",
        [12, 18, 83, 674],
        cluster,
    )
    body = data[10:]
    # 7 head words + 1 array length word + 4 operator ID words = 12 words (768 hex chars).
    assert len(body) == 12 * 64
    assert decode_uint(body, 1) == 224  # offset 7 * 32
    assert decode_uint(body, 2) == 3    # validatorCount
    assert decode_uint(body, 7) == 4    # operatorIds.length
    assert decode_uint(body, 11) == 674


def test_encode_owner_ops_call_layout():
    data = encode_owner_ops_call(
        "getClusterAssetType(address,uint64[])",
        "0x3187a42658417a4d60866163A4534Ce00D40C0C8",
        [1, 2, 3, 4],
    )
    body = data[10:]
    assert len(body) == 7 * 64
    assert decode_uint(body, 1) == 64
    assert decode_uint(body, 2) == 4
