"""Pure-Python Ethereum Keccak-256 (0x01 padding) and minimal ABI codecs."""

from __future__ import annotations

_ROUND_CONSTANTS = (
    0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
    0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
    0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
    0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
    0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
    0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008,
)

_ROTATIONS = (
    (0, 36, 3, 41, 18),
    (1, 44, 10, 45, 2),
    (62, 6, 43, 15, 61),
    (28, 55, 25, 21, 56),
    (27, 20, 39, 8, 14),
)

_MASK64 = (1 << 64) - 1


def _rotl64(value: int, shift: int) -> int:
    return ((value << shift) | (value >> (64 - shift))) & _MASK64


def _keccak_f1600(state: list[int]) -> list[int]:
    lanes = [[state[x + 5 * y] for y in range(5)] for x in range(5)]
    for rc in _ROUND_CONSTANTS:
        col_parity = [
            lanes[x][0] ^ lanes[x][1] ^ lanes[x][2] ^ lanes[x][3] ^ lanes[x][4]
            for x in range(5)
        ]
        theta = [
            col_parity[(x - 1) % 5] ^ _rotl64(col_parity[(x + 1) % 5], 1)
            for x in range(5)
        ]
        for x in range(5):
            for y in range(5):
                lanes[x][y] ^= theta[x]

        rotated = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                rotated[y][(2 * x + 3 * y) % 5] = _rotl64(lanes[x][y], _ROTATIONS[x][y])

        for x in range(5):
            for y in range(5):
                lanes[x][y] = rotated[x][y] ^ (
                    (~rotated[(x + 1) % 5][y]) & rotated[(x + 2) % 5][y]
                )

        lanes[0][0] ^= rc

    return [lanes[x][y] for y in range(5) for x in range(5)]


def keccak256(data: bytes) -> bytes:
    """Compute Ethereum Keccak-256 digest (original Keccak 0x01 domain separator)."""
    rate = 136  # 1088 bits
    buf = bytearray(data)
    buf.append(0x01)
    while len(buf) % rate != 0:
        buf.append(0x00)
    buf[-1] ^= 0x80

    state = [0] * 25
    for offset in range(0, len(buf), rate):
        for i in range(rate // 8):
            state[i] ^= int.from_bytes(buf[offset + 8 * i : offset + 8 * i + 8], "little")
        state = _keccak_f1600(state)

    return b"".join(state[i].to_bytes(8, "little") for i in range(4))


def function_selector(signature: str) -> str:
    """Return 4-byte hex selector (without 0x prefix) for a Solidity function signature."""
    return keccak256(signature.encode("ascii")).hex()[:8]


def encode_uint(value: int) -> str:
    if value < 0 or value >= (1 << 256):
        raise ValueError(f"uint256 out of range: {value}")
    return f"{value:064x}"


def encode_address(address: str) -> str:
    clean = address.lower().removeprefix("0x")
    if len(clean) != 40 or not all(c in "0123456789abcdef" for c in clean):
        raise ValueError(f"Invalid Ethereum address: {address}")
    return clean.rjust(64, "0")


def encode_bool(value: bool) -> str:
    return encode_uint(1 if value else 0)


def decode_uint(hex_data: str, word_index: int = 0) -> int:
    clean = hex_data.removeprefix("0x")
    start = word_index * 64
    end = start + 64
    if len(clean) < end:
        raise ValueError(f"ABI payload too short for word {word_index}: {len(clean)} hex chars")
    return int(clean[start:end], 16)


def decode_bool(hex_data: str, word_index: int = 0) -> bool:
    return decode_uint(hex_data, word_index) != 0


def decode_string(hex_data: str) -> str:
    clean = hex_data.removeprefix("0x")
    offset_bytes = decode_uint(clean, 0)
    length_word = offset_bytes // 32
    length = decode_uint(clean, length_word)
    str_start = (length_word + 1) * 64
    str_end = str_start + length * 2
    if len(clean) < str_end:
        raise ValueError("ABI string payload truncated")
    return bytes.fromhex(clean[str_start:str_end]).decode("utf-8")


def encode_cluster_call(
    signature: str,
    owner: str,
    operator_ids: list[int] | tuple[int, ...],
    cluster: dict[str, object],
) -> str:
    """Encode (address owner, uint64[] operatorIds, Cluster memory cluster) calldata."""
    # Head has 3 static/offset slots:
    # slot 0: owner (address)
    # slot 1: offset to uint64[] operatorIds = 7 * 32 = 224 (0xe0)
    # slot 2..6: static tuple Cluster (validatorCount, networkFeeIndex, index, active, balance)
    head = (
        encode_address(owner)
        + encode_uint(7 * 32)
        + encode_uint(int(cluster["validatorCount"]))
        + encode_uint(int(cluster["networkFeeIndex"]))
        + encode_uint(int(cluster["index"]))
        + encode_bool(bool(cluster["active"]))
        + encode_uint(int(cluster["balance"]))
    )
    tail = encode_uint(len(operator_ids)) + "".join(encode_uint(int(op)) for op in operator_ids)
    return "0x" + function_selector(signature) + head + tail


def encode_owner_ops_call(
    signature: str,
    owner: str,
    operator_ids: list[int] | tuple[int, ...],
) -> str:
    """Encode (address owner, uint64[] operatorIds) calldata."""
    head = encode_address(owner) + encode_uint(2 * 32)
    tail = encode_uint(len(operator_ids)) + "".join(encode_uint(int(op)) for op in operator_ids)
    return "0x" + function_selector(signature) + head + tail
