"""Shared code of C6B7D9 RF4, tool-v4: the parts of pilot P1's ppcr_c6b7d9_pilot_lib.py that RF4 uses, unchanged except
that Keccak-256 comes from ppcr_c6b7d9_rf4_keccak.py (TR11). Standard library only.

Written for P1, independently of Nethermind and of go-ethereum:
- RLP encoding and strict decoding;
- snappy framed decoding (with CRC-32C checks) and a literal-only snappy framed encoder;
- e2store and era1 reading and writing, with the block index and the epoch accumulator;
- the SSZ epoch-accumulator root (merkleize and list_root are copied from ppcr_c6b7d8_accumulator_check.py);

(P1's trie, proof and signature code is not used by RF4 and is left out.)
"""
import hashlib
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ppcr_c6b7d9_rf4_keccak import keccak256 as keccak  # noqa: E402


def sha256(data):
    return hashlib.sha256(data).digest()


def hx(b):
    return "0x" + bytes(b).hex()


def unhex(s):
    s = s[2:] if s.startswith(("0x", "0X")) else s
    return bytes.fromhex(s)


def qty(s):
    """A JSON-RPC quantity ("0x1f") as an int."""
    if not isinstance(s, str) or not s.startswith("0x") or len(s) < 3:
        raise ValueError("not a quantity: %r" % (s,))
    return int(s, 16)


def int_to_bytes(n):
    if n < 0:
        raise ValueError("negative integer")
    return b"" if n == 0 else n.to_bytes((n.bit_length() + 7) // 8, "big")


def bytes_to_int(b):
    return int.from_bytes(b, "big")


# ---------------------------------------------------------------------------------------------- RLP

def rlp_encode(x):
    if isinstance(x, int) and not isinstance(x, bool):
        x = int_to_bytes(x)
    if isinstance(x, (bytes, bytearray)):
        b = bytes(x)
        if len(b) == 1 and b[0] < 0x80:
            return b
        return _prefix(len(b), 0x80) + b
    if isinstance(x, list):
        body = b"".join(rlp_encode(i) for i in x)
        return _prefix(len(body), 0xC0) + body
    raise TypeError("cannot RLP-encode %r" % type(x))


def _prefix(n, offset):
    if n < 56:
        return bytes([offset + n])
    nb = int_to_bytes(n)
    return bytes([offset + 55 + len(nb)]) + nb


def _read_len(b, i, ll):
    if i + ll > len(b):
        raise ValueError("RLP length runs past the end")
    if b[i] == 0:
        raise ValueError("RLP length has a leading zero")
    return int.from_bytes(b[i:i + ll], "big")


def _item_bounds(b, i):
    """Return (kind, payload_start, payload_end) of the item at i, enforcing canonical form."""
    if i >= len(b):
        raise ValueError("RLP truncated")
    p = b[i]
    if p < 0x80:
        return "b", i, i + 1
    if p < 0xB8:
        n = p - 0x80
        s, e = i + 1, i + 1 + n
        if e > len(b):
            raise ValueError("RLP string runs past the end")
        if n == 1 and b[s] < 0x80:
            raise ValueError("non-canonical RLP: single byte below 0x80 wrapped")
        return "s", s, e
    if p < 0xC0:
        ll = p - 0xB7
        n = _read_len(b, i + 1, ll)
        if n < 56:
            raise ValueError("non-canonical RLP: long form for a short string")
        s, e = i + 1 + ll, i + 1 + ll + n
        if e > len(b):
            raise ValueError("RLP string runs past the end")
        return "s", s, e
    if p < 0xF8:
        n = p - 0xC0
        s, e = i + 1, i + 1 + n
    else:
        ll = p - 0xF7
        n = _read_len(b, i + 1, ll)
        if n < 56:
            raise ValueError("non-canonical RLP: long form for a short list")
        s, e = i + 1 + ll, i + 1 + ll + n
    if e > len(b):
        raise ValueError("RLP list runs past the end")
    return "l", s, e


def _decode_at(b, i):
    kind, s, e = _item_bounds(b, i)
    if kind == "b":
        return b[i:i + 1], e
    if kind == "s":
        return b[s:e], e
    out, j = [], s
    while j < e:
        item, j = _decode_at(b, j)
        out.append(item)
    if j != e:
        raise ValueError("RLP list items overrun the list")
    return out, e


def rlp_decode(b):
    b = bytes(b)
    item, end = _decode_at(b, 0)
    if end != len(b):
        raise ValueError("trailing bytes after RLP item")
    return item


def rlp_list_raw(b):
    """The raw encodings of the elements of the RLP list b (b must be exactly one list)."""
    b = bytes(b)
    kind, s, e = _item_bounds(b, 0)
    if kind != "l" or e != len(b):
        raise ValueError("not a single RLP list")
    out, j = [], s
    while j < e:
        _, _, end = _item_bounds(b, j)
        out.append(b[j:end])
        j = end
    if j != e:
        raise ValueError("RLP list items overrun the list")
    return out


# ------------------------------------------------------------------------------------------ snappy

_CRC32C = []
for _i in range(256):
    _c = _i
    for _ in range(8):
        _c = (_c >> 1) ^ 0x82F63B78 if _c & 1 else _c >> 1
    _CRC32C.append(_c)


def crc32c(data):
    c = 0xFFFFFFFF
    t = _CRC32C
    for x in data:
        c = t[(c ^ x) & 0xFF] ^ (c >> 8)
    return c ^ 0xFFFFFFFF


def masked_crc(data):
    c = crc32c(data)
    return (((c >> 15) | (c << 17)) + 0xA282EAD8) & 0xFFFFFFFF


def _varint(n):
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def snappy_block_decode(b):
    n, i, shift = 0, 0, 0
    while True:
        if i >= len(b) or shift > 28:
            raise ValueError("bad snappy length preamble")
        c = b[i]
        i += 1
        n |= (c & 0x7F) << shift
        if c < 0x80:
            break
        shift += 7
    out = bytearray()
    while i < len(b):
        tag = b[i]
        i += 1
        t = tag & 3
        if t == 0:
            ln = tag >> 2
            if ln >= 60:
                nb = ln - 59
                if i + nb > len(b):
                    raise ValueError("snappy literal length truncated")
                ln = int.from_bytes(b[i:i + nb], "little")
                i += nb
            ln += 1
            if i + ln > len(b):
                raise ValueError("snappy literal runs past the end")
            out += b[i:i + ln]
            i += ln
            continue
        if t == 1:
            if i >= len(b):
                raise ValueError("snappy copy truncated")
            ln = ((tag >> 2) & 7) + 4
            off = ((tag >> 5) << 8) | b[i]
            i += 1
        elif t == 2:
            if i + 2 > len(b):
                raise ValueError("snappy copy truncated")
            ln = (tag >> 2) + 1
            off = int.from_bytes(b[i:i + 2], "little")
            i += 2
        else:
            if i + 4 > len(b):
                raise ValueError("snappy copy truncated")
            ln = (tag >> 2) + 1
            off = int.from_bytes(b[i:i + 4], "little")
            i += 4
        if off == 0 or off > len(out):
            raise ValueError("snappy copy offset out of range")
        start = len(out) - off
        if off >= ln:
            out += out[start:start + ln]
        else:
            for k in range(ln):
                out.append(out[start + k])
    if len(out) != n:
        raise ValueError("snappy decoded length differs from the preamble")
    return bytes(out)


STREAM_ID = b"\xff\x06\x00\x00sNaPpY"


def snappy_frame_decode(b):
    i, out, seen = 0, bytearray(), False
    while i < len(b):
        if i + 4 > len(b):
            raise ValueError("snappy frame header truncated")
        ct = b[i]
        ln = int.from_bytes(b[i + 1:i + 4], "little")
        i += 4
        if i + ln > len(b):
            raise ValueError("snappy frame chunk runs past the end")
        chunk = b[i:i + ln]
        i += ln
        if ct == 0xFF:
            if chunk != b"sNaPpY":
                raise ValueError("bad snappy stream identifier")
            seen = True
            continue
        if not seen:
            raise ValueError("snappy stream identifier missing")
        if ct in (0x00, 0x01):
            if ln < 4:
                raise ValueError("snappy chunk too short")
            crc = int.from_bytes(chunk[:4], "little")
            data = snappy_block_decode(chunk[4:]) if ct == 0x00 else bytes(chunk[4:])
            if len(data) > 65536:
                raise ValueError("snappy chunk larger than 65536 bytes")
            if masked_crc(data) != crc:
                raise ValueError("snappy CRC-32C mismatch")
            out += data
        elif ct == 0xFE or 0x80 <= ct <= 0xFD:
            continue
        else:
            raise ValueError("reserved unskippable snappy chunk 0x%02x" % ct)
    return bytes(out)


def snappy_frame_encode_literal(data):
    """A valid snappy framed stream whose compressed chunks hold the data as plain literals."""
    out = bytearray(STREAM_ID)
    for k in range(0, len(data), 65536):
        part = data[k:k + 65536]
        blk = bytearray(_varint(len(part)))
        n = len(part) - 1
        if n < 60:
            blk.append(n << 2)
        elif n < 256:
            blk += bytes([60 << 2, n])
        else:
            blk += bytes([61 << 2]) + n.to_bytes(2, "little")
        blk += part
        payload = masked_crc(part).to_bytes(4, "little") + bytes(blk)
        out += bytes([0x00]) + len(payload).to_bytes(3, "little") + payload
    return bytes(out)


# ----------------------------------------------------------------------------------- e2store, era1

T_VERSION, T_HEADER, T_BODY, T_RECEIPTS, T_TD, T_ACCUMULATOR, T_INDEX = 0x3265, 0x03, 0x04, 0x05, 0x06, 0x07, 0x3266
EPOCH_SIZE = 8192


def e2s_entries(buf):
    i, out = 0, []
    while i < len(buf):
        if i + 8 > len(buf):
            raise ValueError("e2store header truncated at %d" % i)
        typ = int.from_bytes(buf[i:i + 2], "little")
        ln = int.from_bytes(buf[i + 2:i + 6], "little")
        if buf[i + 6:i + 8] != b"\x00\x00":
            raise ValueError("e2store reserved bytes not zero at %d" % i)
        if i + 8 + ln > len(buf):
            raise ValueError("e2store entry runs past the end at %d" % i)
        out.append((typ, i, buf[i + 8:i + 8 + ln]))
        i += 8 + ln
    return out


def e2s_entry(typ, data):
    return typ.to_bytes(2, "little") + len(data).to_bytes(4, "little") + b"\x00\x00" + data


def read_era1(buf):
    """Parse one era1 file strictly. Returns start, accumulator and the per-block compressed entries."""
    ents = e2s_entries(buf)
    if not ents or ents[0][0] != T_VERSION or ents[0][2] != b"":
        raise ValueError("era1 must start with an empty version entry")
    if len(ents) < 3 or ents[-1][0] != T_INDEX or ents[-2][0] != T_ACCUMULATOR:
        raise ValueError("era1 must end with an accumulator and a block index")
    body = ents[1:-2]
    if len(body) % 4:
        raise ValueError("era1 block entries are not in groups of four")
    blocks = []
    for k in range(0, len(body), 4):
        group = body[k:k + 4]
        if [g[0] for g in group] != [T_HEADER, T_BODY, T_RECEIPTS, T_TD]:
            raise ValueError("era1 block %d entries out of order" % (k // 4))
        if len(group[3][2]) != 32:
            raise ValueError("total difficulty entry is not 32 bytes")
        blocks.append({"pos": group[0][1], "header_c": group[0][2], "body_c": group[1][2],
                       "receipts_c": group[2][2], "td": int.from_bytes(group[3][2], "little")})
    acc = ents[-2][2]
    if len(acc) != 32:
        raise ValueError("accumulator entry is not 32 bytes")
    idx_pos, idx = ents[-1][1], ents[-1][2]
    if len(idx) < 16 or len(idx) % 8:
        raise ValueError("bad block index length")
    start = int.from_bytes(idx[:8], "little")
    count = int.from_bytes(idx[-8:], "little")
    if count != len(blocks) or len(idx) != 16 + 8 * count:
        raise ValueError("block index count does not match the blocks")
    for k, blk in enumerate(blocks):
        rel = int.from_bytes(idx[8 + 8 * k:16 + 8 * k], "little", signed=True)
        if idx_pos + rel != blk["pos"]:
            raise ValueError("block index offset %d does not point at its header" % k)
    if count > EPOCH_SIZE:
        raise ValueError("more blocks than one epoch")
    return {"start": start, "count": count, "accumulator": acc, "blocks": blocks}


def build_era1(start, blocks, accumulator):
    """Assemble an era1 file from compressed entries (inverse of read_era1)."""
    out = bytearray(e2s_entry(T_VERSION, b""))
    positions = []
    for blk in blocks:
        positions.append(len(out))
        out += e2s_entry(T_HEADER, blk["header_c"])
        out += e2s_entry(T_BODY, blk["body_c"])
        out += e2s_entry(T_RECEIPTS, blk["receipts_c"])
        out += e2s_entry(T_TD, blk["td"].to_bytes(32, "little"))
    out += e2s_entry(T_ACCUMULATOR, accumulator)
    base = len(out)
    idx = bytearray(start.to_bytes(8, "little"))
    for p in positions:
        idx += (p - base).to_bytes(8, "little", signed=True)
    idx += len(blocks).to_bytes(8, "little")
    out += e2s_entry(T_INDEX, bytes(idx))
    return bytes(out)


# ------------------------------------------------------------------- SSZ epoch accumulator (C6B7D8)

def merkleize(chunks, limit):
    """SSZ merkleize: pad to the limit (a power of two) with zero chunks and hash pairwise."""
    depth = (limit - 1).bit_length()
    zero = [bytes(32)]
    for _ in range(depth):
        zero.append(sha256(zero[-1] + zero[-1]))
    layer = list(chunks)
    for d in range(depth):
        if len(layer) % 2:
            layer.append(zero[d])
        layer = [sha256(layer[i] + layer[i + 1]) for i in range(0, len(layer), 2)]
    return layer[0] if layer else zero[depth]


def list_root(chunks, limit):
    """hash_tree_root of an SSZ list: merkleize, then mix in the length."""
    return sha256(merkleize(chunks, limit) + len(chunks).to_bytes(32, "little"))


def epoch_accumulator(records):
    """records: (block_hash, total_difficulty) pairs. HeaderRecord root = sha256(hash || td as uint256 LE)."""
    return list_root([sha256(h + td.to_bytes(32, "little")) for h, td in records], EPOCH_SIZE)


# ------------------------------------------------------------------------------------ headers

HEADER_FIELDS = ("parentHash", "sha3Uncles", "miner", "stateRoot", "transactionsRoot", "receiptsRoot",
                 "logsBloom", "difficulty", "number", "gasLimit", "gasUsed", "timestamp", "extraData",
                 "mixHash", "nonce")
INT_FIELDS = {"difficulty", "number", "gasLimit", "gasUsed", "timestamp"}


def header_dict(fields):
    if len(fields) != 15:
        raise ValueError("expected a 15-field pre-London header, got %d fields" % len(fields))
    return {name: (bytes_to_int(v) if name in INT_FIELDS else v) for name, v in zip(HEADER_FIELDS, fields)}


def header_fields_from_rpc(blk):
    """The RLP field list of a pre-London header given as a JSON-RPC block object."""
    out = []
    for name in HEADER_FIELDS:
        v = blk[name]
        out.append(qty(v) if name in INT_FIELDS else unhex(v))
    if len(out[14]) != 8 or len(out[13]) != 32:
        raise ValueError("bad nonce or mixHash length")
    return out


def header_hash(fields):
    """The Keccak-256 hash of a header's RLP."""
    return keccak(rlp_encode(fields))
