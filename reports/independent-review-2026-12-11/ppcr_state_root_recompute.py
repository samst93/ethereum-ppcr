"""Independent recomputation of an Ethereum state root from a geth JSONL state dump.

Written for the PPCR external review from the Yellow Paper (Appendix B: RLP, Appendix C: hex-prefix
encoding, Appendix D: modified Merkle Patricia trie). It does not use or read any PPCR builder code.

Usage:
  python -I ppcr_state_root_recompute.py DUMP_JSONL OUT_JSON EXPECTED_STATE_ROOT TARGET_CODE_HASH LIBRARY_ADDRESS [GENESIS_ALLOC_GO]
  python -I ppcr_state_root_recompute.py --selftest [GENESIS_ALLOC_GO]

GENESIS_ALLOC_GO is go-ethereum v1.10.26 core/genesis_alloc.go. When given, the trie code is also
checked against the mainnet genesis state root.
"""
import hashlib
import json
import platform
import random
import re
import sys
import time

import Crypto
from Crypto.Hash import keccak

EMPTY = b"\x80"  # RLP of the empty string; an empty branch slot
EMPTY_CODE_HASH = bytes.fromhex("c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
EMPTY_TRIE_ROOT = bytes.fromhex("56e81f171bcc55a6ff8345e692c0f86e5b48e01b996cadc001622fb5e363b421")
MAINNET_GENESIS_STATE_ROOT = "d7f8974fb5ac78d9ac099b9ad5018bedc2ce0a72dad1827a1709da30580f0544"


def keccak256(data):
    return keccak.new(digest_bits=256, data=data).digest()


def h2b(s):
    return bytes.fromhex(s[2:] if s.startswith(("0x", "0X")) else s)


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------- RLP (Yellow Paper, Appendix B)
def rlp_bytes(b):
    n = len(b)
    if n == 1 and b[0] < 0x80:
        return b
    if n < 56:
        return bytes([0x80 + n]) + b
    ln = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0xB7 + len(ln)]) + ln + b


def rlp_list(payload):
    n = len(payload)
    if n < 56:
        return bytes([0xC0 + n]) + payload
    ln = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0xF7 + len(ln)]) + ln + payload


def rlp_decode(data, i=0):
    b = data[i]
    if b < 0x80:
        return data[i:i + 1], i + 1
    if b < 0xB8:
        n = b - 0x80
        return data[i + 1:i + 1 + n], i + 1 + n
    if b < 0xC0:
        ll = b - 0xB7
        n = int.from_bytes(data[i + 1:i + 1 + ll], "big")
        s = i + 1 + ll
        return data[s:s + n], s + n
    if b < 0xF8:
        n, s = b - 0xC0, i + 1
    else:
        ll = b - 0xF7
        n = int.from_bytes(data[i + 1:i + 1 + ll], "big")
        s = i + 1 + ll
    items, j = [], s
    while j < s + n:
        it, j = rlp_decode(data, j)
        items.append(it)
    return items, s + n


def int_bytes(v):
    return v.to_bytes((v.bit_length() + 7) // 8, "big") if v else b""


def account_rlp(nonce, balance, storage_root, code_hash):
    return rlp_list(rlp_bytes(int_bytes(nonce)) + rlp_bytes(int_bytes(balance))
                    + rlp_bytes(storage_root) + rlp_bytes(code_hash))


# ---------------------------------------------------------------- trie (Appendices C and D)
def nibble(key, i):
    v = key[i >> 1]
    return v & 15 if i & 1 else v >> 4


def hex_prefix(key, a, b, leaf):
    """Hex-prefix encoding of nibbles a..b-1 of key."""
    flag = 2 if leaf else 0
    if (b - a) & 1:
        first, start = ((flag + 1) << 4) | nibble(key, a), a + 1
    else:
        first, start = flag << 4, a
    if start & 1:
        body = bytes((nibble(key, i) << 4) | nibble(key, i + 1) for i in range(start, b, 2))
    else:
        body = key[start >> 1:b >> 1]
    return bytes([first]) + body


def item(node):
    """A child as it appears in its parent: embedded when its RLP is under 32 bytes, else its hash."""
    return node if len(node) < 32 else b"\xa0" + keccak256(node)


def leaf_node(key, depth, value):
    return rlp_list(rlp_bytes(hex_prefix(key, depth, 64, True)) + rlp_bytes(value))


def extension_node(key, a, b, child):
    return rlp_list(rlp_bytes(hex_prefix(key, a, b, False)) + item(child))


def branch_node(children):
    return rlp_list(b"".join(children) + EMPTY)


class StackTrie:
    """Root of a trie over strictly increasing 32-byte keys, built in one streaming pass.

    A key's leaf hangs from the branch at depth max(lcp with previous key, lcp with next key);
    a branch is complete once the next key shares fewer nibbles than its depth."""

    def __init__(self):
        self.stack = []        # open branches: (depth, 16 child items), depths strictly increasing
        self.pending = None    # (key, value, lcp with the key before it)
        self.root_node = None

    def add(self, key, value):
        if self.pending is None:
            self.pending = (key, value, -1)
            return
        pkey, pvalue, plcp = self.pending
        if key <= pkey:
            raise ValueError("keys are not strictly increasing at " + key.hex())
        lcp = (256 - (int.from_bytes(pkey, "big") ^ int.from_bytes(key, "big")).bit_length()) // 4
        self._place(pkey, pvalue, plcp, lcp)
        self.pending = (key, value, lcp)

    def _place(self, key, value, lcp_prev, lcp_next):
        stack = self.stack
        p = lcp_prev if lcp_prev > lcp_next else lcp_next
        leaf = leaf_node(key, p + 1, value)
        if p < 0:
            self.root_node = leaf
            return
        if not stack or stack[-1][0] < p:
            stack.append((p, [EMPTY] * 16))
        stack[-1][1][nibble(key, p)] = item(leaf)
        while stack and stack[-1][0] > lcp_next:
            depth, children = stack.pop()
            node = branch_node(children)
            if stack and stack[-1][0] >= lcp_next:
                parent = stack[-1]
            elif lcp_next >= 0:
                parent = (lcp_next, [EMPTY] * 16)
                stack.append(parent)
            else:
                self.root_node = extension_node(key, 0, depth, node) if depth > 0 else node
                return
            pd = parent[0]
            if depth > pd + 1:
                node = extension_node(key, pd + 1, depth, node)
            parent[1][nibble(key, pd)] = item(node)

    def root(self):
        if self.pending is not None:
            key, value, plcp = self.pending
            self._place(key, value, plcp, -1)
            self.pending = None
        return keccak256(self.root_node if self.root_node is not None else EMPTY)


def stack_root(pairs):
    t = StackTrie()
    for k in sorted(pairs):
        t.add(k, pairs[k])
    return t.root()


def recursive_root(pairs):
    """Plain recursive construction, used only to cross-check StackTrie."""
    def build(ks, depth):
        if len(ks) == 1:
            return leaf_node(ks[0], depth, pairs[ks[0]])
        cp = depth
        while len({nibble(k, cp) for k in ks}) == 1:
            cp += 1
        if cp > depth:
            return extension_node(ks[0], depth, cp, build(ks, cp))
        groups = {}
        for k in ks:
            groups.setdefault(nibble(k, depth), []).append(k)
        children = [EMPTY] * 16
        for nb, g in groups.items():
            children[nb] = item(build(g, depth + 1))
        return branch_node(children)
    keys = sorted(pairs)
    return keccak256(build(keys, 0)) if keys else keccak256(EMPTY)


# ---------------------------------------------------------------- self-test
def go_string_constant(src, name):
    """Bytes of a Go interpreted string constant (handles escapes and "a" + "b" concatenation)."""
    m = re.search(re.escape(name) + rb"\s*=\s*\"", src)
    if not m:
        raise ValueError("constant not found")
    i, out = m.end(), bytearray()
    simple = {ord("a"): 7, ord("b"): 8, ord("f"): 12, ord("n"): 10, ord("r"): 13, ord("t"): 9,
              ord("v"): 11, ord("\\"): 92, ord("'"): 39, ord('"'): 34}
    while True:
        c = src[i]
        if c == 0x22:  # closing quote; continue if followed by + "..."
            j = i + 1
            while src[j] in b" \t\r\n":
                j += 1
            if src[j] != ord("+"):
                return bytes(out)
            j += 1
            while src[j] in b" \t\r\n":
                j += 1
            if src[j] != 0x22:
                raise ValueError("unexpected token after +")
            i = j + 1
            continue
        if c != 0x5C:
            out.append(c)
            i += 1
            continue
        e = src[i + 1]
        if e == ord("x"):
            out.append(int(src[i + 2:i + 4], 16))
            i += 4
        elif e in b"01234567":
            out.append(int(src[i + 1:i + 4], 8))
            i += 4
        elif e == ord("u"):
            out += chr(int(src[i + 2:i + 6], 16)).encode("utf-8")
            i += 6
        elif e == ord("U"):
            out += chr(int(src[i + 2:i + 10], 16)).encode("utf-8")
            i += 10
        else:
            out.append(simple[e])
            i += 2


def self_test(genesis_go):
    res = {"keccakOfEmpty": keccak256(b"") == EMPTY_CODE_HASH,
           "emptyTrieRoot": StackTrie().root() == EMPTY_TRIE_ROOT}
    rng = random.Random(4501968)
    cases = agree = 0
    for size in (1, 2, 3, 5, 17, 256, 3000):
        pairs = {rng.randbytes(32): rng.randbytes(rng.choice((1, 2, 40, 90))) for _ in range(size)}
        cases += 1
        agree += stack_root(pairs) == recursive_root(pairs)
    for _ in range(60):  # keys sharing long prefixes: deep branches and odd/even extensions
        base, pairs = rng.randbytes(32).hex(), {}
        for _ in range(rng.randint(2, 30)):
            cut = rng.randint(0, 63)
            pairs[bytes.fromhex(base[:cut] + rng.randbytes(32).hex()[cut:])] = rng.randbytes(rng.choice((1, 2, 40)))
        cases += 1
        agree += stack_root(pairs) == recursive_root(pairs)
    res["stackVsRecursiveCases"] = cases
    res["stackVsRecursiveAgree"] = agree
    ok = res["keccakOfEmpty"] and res["emptyTrieRoot"] and agree == cases
    if genesis_go:
        try:
            src = open(genesis_go, "rb").read()
            alloc, _ = rlp_decode(go_string_constant(src, b"mainnetAllocData"))
            pairs = {}
            for entry in alloc:
                addr = int.from_bytes(entry[0], "big").to_bytes(20, "big")
                pairs[keccak256(addr)] = account_rlp(0, int.from_bytes(entry[1], "big"), EMPTY_TRIE_ROOT, EMPTY_CODE_HASH)
            g = stack_root(pairs).hex()
            res.update(genesisAllocSourceSha256=hashlib.sha256(src).hexdigest(), mainnetGenesisAccounts=len(pairs),
                       mainnetGenesisRoot="0x" + g, mainnetGenesisRootMatches=g == MAINNET_GENESIS_STATE_ROOT)
            ok = ok and res["mainnetGenesisRootMatches"]
        except Exception as ex:  # recorded, and the self-test then fails
            res["mainnetGenesisError"] = repr(ex)
            ok = False
    res["pass"] = ok
    return res


# ---------------------------------------------------------------- bytecode
def scan_code(code, library):
    """Offsets of PUSH20 <library> and DELEGATECALL opcodes, skipping PUSH data."""
    push20, delegatecalls, i = [], [], 0
    while i < len(code):
        op = code[i]
        if 0x60 <= op <= 0x7F:
            if op == 0x73 and code[i + 1:i + 21] == library:
                push20.append(i)
            i += op - 0x5E
        else:
            if op == 0xF4:
                delegatecalls.append(i)
            i += 1
    return push20, delegatecalls


# ---------------------------------------------------------------- main pass
def main():
    if sys.argv[1] == "--selftest":
        print(json.dumps(self_test(sys.argv[2] if len(sys.argv) > 2 else None), indent=2))
        return
    dump, out_path, exp_root_hex, target_hex, library_hex = sys.argv[1:6]
    genesis_go = sys.argv[6] if len(sys.argv) > 6 else None
    expected_root, target, library = h2b(exp_root_hex), h2b(target_hex), h2b(library_hex)
    t0 = time.time()
    report = {"check": "PPCR independent state-root recomputation from a geth JSONL dump",
              "input": dump, "expectedStateRoot": exp_root_hex, "targetCodeHash": target_hex,
              "libraryAddress": library_hex, "pythonVersion": platform.python_version(),
              "pycryptodomeVersion": Crypto.__version__, "checkerSha256": file_sha256(__file__),
              "selfTest": self_test(genesis_go)}
    print("self-test:", json.dumps(report["selfTest"]), flush=True)

    sha, stream_rlp, stream_key_rlp = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    trie = StackTrie()
    n = dict(accounts=0, contracts=0, emptyCodeAccounts=0, addressPreimagesChecked=0, missingAddress=0,
             preimageMismatches=0, contractCodeHashesChecked=0, codeHashMismatches=0, codeMissing=0,
             fundedAccounts=0, otherLines=0)
    problems, targets, variants, variant_code = [], [], {}, {}
    total, input_bytes, target_code, library_account = 0, 0, None, None
    with open(dump, "rb") as f:
        first = f.readline()
        sha.update(first)
        input_bytes += len(first)
        dump_root_line = json.loads(first).get("root")
        for line in f:
            sha.update(line)
            input_bytes += len(line)
            d = json.loads(line)
            if "balance" not in d:
                n["otherLines"] += 1
                continue
            key = h2b(d["key"])
            addr_hex = d.get("address")
            addr = None
            if addr_hex:
                addr = h2b(addr_hex)
                n["addressPreimagesChecked"] += 1
                if keccak256(addr) != key:
                    n["preimageMismatches"] += 1
                    if len(problems) < 50:
                        problems.append(["preimage", addr_hex, d["key"]])
            else:
                n["missingAddress"] += 1
            code_hash = h2b(d["codeHash"])
            code_hex = d.get("code")
            code = h2b(code_hex) if code_hex and len(code_hex) > 2 else None
            if code is not None:
                n["contracts"] += 1
                n["contractCodeHashesChecked"] += 1
                if keccak256(code) != code_hash:
                    n["codeHashMismatches"] += 1
                    if len(problems) < 50:
                        problems.append(["codeHash", addr_hex, d["codeHash"]])
            elif code_hash == EMPTY_CODE_HASH:
                n["emptyCodeAccounts"] += 1
            else:
                n["codeMissing"] += 1
                if len(problems) < 50:
                    problems.append(["codeMissing", addr_hex, d["codeHash"]])
            balance = int(d["balance"])
            value = account_rlp(int(d["nonce"]), balance, h2b(d["root"]), code_hash)
            stream_rlp.update(value)
            stream_key_rlp.update(key + value)
            trie.add(key, value)
            n["accounts"] += 1
            total += balance
            if balance:
                n["fundedAccounts"] += 1
            if code_hash == target:
                targets.append([addr_hex, balance])
                if target_code is None and code is not None:
                    target_code = code
            elif code is not None and library in code:
                v = variants.setdefault(d["codeHash"], {"accounts": 0, "fundedAccounts": 0, "balanceWei": 0,
                                                        "codeBytes": len(code), "sampleAddresses": []})
                v["accounts"] += 1
                v["fundedAccounts"] += balance > 0
                v["balanceWei"] += balance
                if len(v["sampleAddresses"]) < 5:
                    v["sampleAddresses"].append(addr_hex)
                variant_code.setdefault(d["codeHash"], code)
            if addr == library:
                library_account = {"address": addr_hex, "nonce": int(d["nonce"]), "balanceWei": str(balance),
                                   "codeHash": d["codeHash"], "codeBytes": len(code) if code else 0,
                                   "storageRoot": d["root"]}
            if n["accounts"] % 1_000_000 == 0:
                print(f"{n['accounts']:,} accounts, {time.time() - t0:.0f}s", flush=True)
    root = trie.root()

    family = None
    if target_code is not None:
        push20, dcalls = scan_code(target_code, library)
        family = {"accounts": len(targets), "fundedAccounts": sum(1 for _, b in targets if b),
                  "balanceWei": str(sum(b for _, b in targets)), "runtimeBytes": len(target_code),
                  "runtimeSha256": hashlib.sha256(target_code).hexdigest(),
                  "push20LibraryOffsets": push20, "delegatecallOffsets": dcalls}
    for h, v in variants.items():
        p, dc = scan_code(variant_code[h], library)
        v.update(balanceWei=str(v["balanceWei"]), push20LibraryOffsets=p, delegatecallOffsets=dc)
    candidates = sorted([a, str(b)] for a, b in targets)
    report.update(
        inputSha256=sha.hexdigest(), inputBytes=input_bytes, dumpRootLine=dump_root_line,
        counts=n, totalBalanceWei=str(total),
        accountRlpStreamSha256=stream_rlp.hexdigest(), keyAndAccountRlpStreamSha256=stream_key_rlp.hexdigest(),
        recomputedStateRoot="0x" + root.hex(), stateRootMatchesExpected=root == expected_root,
        dumpRootLineMatchesExpected=(dump_root_line or "").lower() == exp_root_hex.lower(),
        targetFamily=family, libraryAccountAtSnapshot=library_account,
        otherContractsContainingLibraryAddress={"codeFamilies": len(variants), "families": variants},
        candidateListSha256=hashlib.sha256(json.dumps(candidates, separators=(",", ":")).encode()).hexdigest(),
        candidates=candidates, problems=problems, elapsedSeconds=round(time.time() - t0, 2))
    clean = (n["preimageMismatches"] == 0 and n["codeHashMismatches"] == 0 and n["codeMissing"] == 0
             and n["otherLines"] == 0)
    report["status"] = ("PASS_INDEPENDENT_STATE_ROOT_RECOMPUTATION"
                        if report["selfTest"]["pass"] and root == expected_root and clean else "FAIL")
    with open(out_path, "w", encoding="utf-8") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("candidates", "otherContractsContainingLibraryAddress")}, indent=2))
    print("other code families containing the library address:", len(variants))


if __name__ == "__main__":
    main()
