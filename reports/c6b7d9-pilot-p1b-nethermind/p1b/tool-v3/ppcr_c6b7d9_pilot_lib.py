"""Shared, dependency-light code for the C6B7D9 Nethermind pilot (P1).

Written for this stage, independently of Nethermind and of go-ethereum:
- RLP encoding and strict decoding;
- snappy framed decoding (with CRC-32C checks) and a literal-only snappy framed encoder;
- e2store and era1 reading and writing, with the block index and the epoch accumulator;
- the SSZ epoch-accumulator root (merkleize and list_root are copied from ppcr_c6b7d8_accumulator_check.py);
- Merkle Patricia trie roots, proofs and strict proof verification.

Only keccak-256 comes from a library (pycryptodome's Crypto.Hash.keccak, as in earlier stages).
"""
import hashlib

from Crypto.Hash import keccak as _keccak


def keccak(data):
    h = _keccak.new(digest_bits=256)
    h.update(data)
    return h.digest()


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


# ------------------------------------------------------------------------- Merkle Patricia trie

EMPTY_TRIE_ROOT = keccak(rlp_encode(b""))
EMPTY_CODE_HASH = keccak(b"")


def nibbles(b):
    out = []
    for x in b:
        out += (x >> 4, x & 15)
    return out


def hp_encode(nibs, leaf):
    flag = 2 if leaf else 0
    if len(nibs) % 2:
        nibs = [flag + 1] + list(nibs)
    else:
        nibs = [flag, 0] + list(nibs)
    return bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, len(nibs), 2))


def hp_decode(b):
    if not b:
        raise ValueError("empty hex-prefix path")
    flag = b[0] >> 4
    if flag > 3:
        raise ValueError("bad hex-prefix flag")
    nibs = nibbles(b)
    if flag & 1:
        path = nibs[1:]
    else:
        if nibs[1] != 0:
            raise ValueError("bad hex-prefix padding")
        path = nibs[2:]
    return path, bool(flag & 2)


def _build(pairs, depth, db):
    if len(pairs) == 1:
        k, v = pairs[0]
        return [hp_encode(k[depth:], True), v]
    first, last = pairs[0][0], pairs[-1][0]
    cp = 0
    while depth + cp < len(first) and depth + cp < len(last) and first[depth + cp] == last[depth + cp]:
        cp += 1
    if cp:
        return [hp_encode(first[depth:depth + cp], False), _ref(_build(pairs, depth + cp, db), db)]
    branch = [b""] * 17
    groups = {}
    for k, v in pairs:
        if len(k) == depth:
            branch[16] = v
        else:
            groups.setdefault(k[depth], []).append((k, v))
    for nib, grp in groups.items():
        branch[nib] = _ref(_build(grp, depth + 1, db), db)
    return branch


def _ref(node, db):
    enc = rlp_encode(node)
    if len(enc) < 32:
        return node
    h = keccak(enc)
    db[h] = enc
    return h


def trie_build(items):
    """items: dict of key bytes -> non-empty value bytes. Returns (root, db of hash -> node encoding)."""
    db = {}
    if not items:
        return EMPTY_TRIE_ROOT, db
    pairs = sorted((nibbles(k), v) for k, v in items.items())
    for i in range(1, len(pairs)):
        if pairs[i - 1][0] == pairs[i][0]:
            raise ValueError("duplicate trie key")
    enc = rlp_encode(_build(pairs, 0, db))
    root = keccak(enc)
    db[root] = enc
    return root, db


def ordered_trie_root(values):
    """Root of a transactions or receipts trie: key rlp(index), value the item's encoding."""
    return trie_build({rlp_encode(i): v for i, v in enumerate(values)})[0]


def trie_prove(root, key, db):
    """The proof (list of node encodings, root first) for key, as eth_getProof returns it."""
    path, pos, proof = nibbles(key), 0, []

    def load(ref):
        if isinstance(ref, list):
            return ref
        proof.append(db[ref])
        return rlp_decode(db[ref])

    node = load(root)
    while True:
        if len(node) == 17:
            if pos == len(path):
                return proof
            child = node[path[pos]]
            pos += 1
            if child == b"":
                return proof
            node = load(child)
        else:
            seg, leaf = hp_decode(node[0])
            if path[pos:pos + len(seg)] != seg or leaf:
                return proof
            pos += len(seg)
            node = load(node[1])


def verify_proof(root, key, proof):
    """Strictly verify a Merkle Patricia proof for key against root.

    Returns the value bytes when the key is present, None when the proof shows it is absent.
    Raises ValueError when the proof is malformed, does not hash to the root, is too short or has extra nodes.
    """
    path, pos, used = nibbles(key), 0, 0
    proof = [bytes(p) for p in proof]

    def load(ref):
        nonlocal used
        if isinstance(ref, list):
            return ref
        if len(ref) != 32:
            raise ValueError("child reference is neither a hash nor an inline node")
        if used >= len(proof):
            raise ValueError("proof ends before the path does")
        enc = proof[used]
        used += 1
        if keccak(enc) != ref:
            raise ValueError("proof node %d does not hash to its reference" % (used - 1))
        node = rlp_decode(enc)
        if not isinstance(node, list) or len(node) not in (2, 17):
            raise ValueError("proof node %d is not a trie node" % (used - 1))
        return node

    node = load(root)
    result = None
    while True:
        if len(node) == 17:
            if pos == len(path):
                result = node[16] or None
                break
            child = node[path[pos]]
            pos += 1
            if child == b"":
                result = None
                break
            node = load(child)
        elif len(node) == 2:
            seg, leaf = hp_decode(node[0])
            if path[pos:pos + len(seg)] != seg:
                result = None
                break
            pos += len(seg)
            if leaf:
                result = node[1] if pos == len(path) else None
                break
            node = load(node[1])
        else:
            raise ValueError("inline node is not a trie node")
    if used != len(proof):
        raise ValueError("proof has %d nodes but the path used %d" % (len(proof), used))
    return result


# ------------------------------------------------------------- secp256k1 sender recovery (Frontier)

_P = 2 ** 256 - 2 ** 32 - 977
_N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
_G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
      0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def _ec_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    (x1, y1), (x2, y2) = p1, p2
    if x1 == x2:
        if (y1 + y2) % _P == 0:
            return None
        lam = 3 * x1 * x1 * pow(2 * y1, -1, _P) % _P
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, _P) % _P
    x3 = (lam * lam - x1 - x2) % _P
    return x3, (lam * (x1 - x3) - y1) % _P


def _ec_mul(k, pt):
    out = None
    while k:
        if k & 1:
            out = _ec_add(out, pt)
        pt = _ec_add(pt, pt)
        k >>= 1
    return out


def ecrecover_address(msg_hash, parity, r, s):
    """The address that signed msg_hash with (r, s) and the given y parity (0 or 1)."""
    if not (0 < r < _N and 0 < s < _N) or parity not in (0, 1):
        raise ValueError("signature values out of range")
    y2 = (pow(r, 3, _P) + 7) % _P
    y = pow(y2, (_P + 1) // 4, _P)
    if y * y % _P != y2:
        raise ValueError("r is not the x coordinate of a curve point")
    if y % 2 != parity:
        y = _P - y
    e = int.from_bytes(msg_hash, "big") % _N
    rinv = pow(r, -1, _N)
    q = _ec_add(_ec_mul(s * rinv % _N, (r, y)), _ec_mul((-e * rinv) % _N, _G))
    if q is None:
        raise ValueError("recovered the point at infinity")
    return keccak(q[0].to_bytes(32, "big") + q[1].to_bytes(32, "big"))[12:]


def legacy_tx_sender(raw_tx):
    """Sender of a pre-EIP-155 legacy transaction (v = 27 or 28), as in blocks before 2,675,000."""
    f = rlp_decode(raw_tx)
    if not isinstance(f, list) or len(f) != 9:
        raise ValueError("not a legacy transaction")
    v = bytes_to_int(f[6])
    if v not in (27, 28):
        raise ValueError("not a pre-EIP-155 signature (v=%d)" % v)
    return ecrecover_address(keccak(rlp_encode(f[:6])), v - 27, bytes_to_int(f[7]), bytes_to_int(f[8]))


def decode_account(value):
    f = rlp_decode(value)
    if not isinstance(f, list) or len(f) != 4 or len(f[2]) != 32 or len(f[3]) != 32:
        raise ValueError("not an account")
    if (f[0] and f[0][0] == 0) or (f[1] and f[1][0] == 0):
        raise ValueError("account integer has a leading zero")
    return {"nonce": bytes_to_int(f[0]), "balance": bytes_to_int(f[1]), "storageRoot": f[2], "codeHash": f[3]}
