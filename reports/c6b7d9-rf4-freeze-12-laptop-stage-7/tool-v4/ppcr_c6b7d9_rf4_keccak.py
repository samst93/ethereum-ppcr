"""C6B7D9 RF4, tool-v4: Keccak-256 in plain Python (TR11, CL-14), because the embeddable Python has no third-party
modules. This is the original Keccak (padding byte 0x01) that Ethereum uses, not SHA3-256 (padding byte 0x06).

Written from the Keccak reference: 24 rounds of theta, rho, pi, chi and iota on a 5 x 5 state of 64-bit lanes; a rate
of 1088 bits (136 bytes) and a capacity of 512 bits for a 256-bit digest.
"""
MASK = (1 << 64) - 1
RATE = 136


def _round_constants():
    """The 24 iota constants, from the Keccak linear feedback shift register."""
    out, r = [], 1
    for _ in range(24):
        c = 0
        for j in range(7):
            r = ((r << 1) ^ ((r >> 7) * 0x171)) % 256
            if r & 2:
                c ^= 1 << ((1 << j) - 1)
        out.append(c)
    return out


def _rotations():
    """The rho offsets, lane by lane (x, y)."""
    off = [[0] * 5 for _ in range(5)]
    x, y = 1, 0
    for t in range(24):
        off[x][y] = ((t + 1) * (t + 2) // 2) % 64
        x, y = y, (2 * x + 3 * y) % 5
    return off


RC, ROT = _round_constants(), _rotations()


def _rol(v, n):
    return ((v << n) | (v >> (64 - n))) & MASK if n else v


def _permute(a):
    for rc in RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], ROT[x][y])
        a = [[b[x][y] ^ (~b[(x + 1) % 5][y] & MASK & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        a[0][0] ^= rc
    return a


def keccak256(data):
    data = bytes(data)
    pad = RATE - len(data) % RATE
    data += b"\x81" if pad == 1 else b"\x01" + bytes(pad - 2) + b"\x80"
    a = [[0] * 5 for _ in range(5)]
    for i in range(0, len(data), RATE):
        for j in range(RATE // 8):
            a[j % 5][j // 5] ^= int.from_bytes(data[i + 8 * j:i + 8 * j + 8], "little")
        a = _permute(a)
    return b"".join(a[j % 5][j // 5].to_bytes(8, "little") for j in range(4))
