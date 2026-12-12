"""C6B7D9 pilot P1: self-test of the pilot's verification code, offline, before any client is run.

A. RLP: round trips, and rejection of non-canonical or truncated encodings.
B. Hex-prefix paths and the literal-only snappy framed encoder (round trips at chunk boundaries).
C. The mainnet genesis state trie, rebuilt here from go-ethereum v1.10.26's core/genesis_alloc.go: its root
   must equal the genesis state root in the archive header (bound to the epoch accumulator C6B7D8 verified).
D. Merkle Patricia proofs from that trie: present and absent accounts verify; tampered, truncated,
   extended, misdirected and wrong-root proofs are rejected; a small trie with inline nodes verifies.
E. Sender recovery: a signature made here with a throwaway scalar recovers the matching address.
F. The JSON-RPC checker against a mock node on 127.0.0.1: an honest mock passes, and each kind of false
   answer (header, proof node, balance, absent account, receipt root, sender, peer count) is reported.

Usage: python -I ppcr_c6b7d9_pilot_selftest.py --expected EXPECTED.json --genesis-alloc genesis_alloc.go --out DIR
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402
import ppcr_c6b7d9_pilot_rpc as R  # noqa: E402

CHECKS, FAILURES = {}, []


def check(name, ok, detail=None):
    CHECKS[name] = bool(ok)
    if not ok:
        FAILURES.append(name if detail is None else "%s: %s" % (name, detail))
    return ok


def raises(fn, *args):
    try:
        fn(*args)
    except (ValueError, KeyError, IndexError):
        return True
    return False


def go_string_bytes(lit):
    """Bytes of a Go interpreted string literal's contents (\\x, \\u, \\U, octal and single-character escapes)."""
    out, i = bytearray(), 0
    single = {"a": 7, "b": 8, "f": 12, "n": 10, "r": 13, "t": 9, "v": 11, "\\": 92, '"': 34, "'": 39}
    while i < len(lit):
        ch = lit[i]
        if ch != "\\":
            out += ch.encode("utf-8")
            i += 1
            continue
        n = lit[i + 1]
        if n == "x":
            out.append(int(lit[i + 2:i + 4], 16))
            i += 4
        elif n == "u":
            out += chr(int(lit[i + 2:i + 6], 16)).encode("utf-8")
            i += 6
        elif n == "U":
            out += chr(int(lit[i + 2:i + 10], 16)).encode("utf-8")
            i += 10
        elif n in "01234567":
            out.append(int(lit[i + 1:i + 4], 8))
            i += 4
        else:
            out.append(single[n])
            i += 2
    return bytes(out)


def genesis_alloc(path):
    text = open(path, encoding="utf-8").read()
    m = re.search(r'^const mainnetAllocData = "((?:[^"\\]|\\.)*)"', text, re.M)
    entries = L.rlp_decode(go_string_bytes(m.group(1)))
    return [(a.rjust(20, b"\x00"), L.bytes_to_int(b)) for a, b in entries]


def account_value(balance):
    return L.rlp_encode([0, balance, L.EMPTY_TRIE_ROOT, L.EMPTY_CODE_HASH])


def test_rlp_hp_snappy():
    for x in (b"", b"\x00", b"\x7f", b"\x80", b"a" * 55, b"a" * 56, b"a" * 1024, [], [b"", [b"\x01"]], [b"x" * 60] * 3):
        check("rlpRoundTrip:%s" % hashlib.sha256(repr(x).encode()).hexdigest()[:8], L.rlp_decode(L.rlp_encode(x)) == x)
    bad = {"wrappedSingleByte": b"\x81\x05", "longFormShortString": b"\xb8\x05hello",
           "truncatedString": b"\x83ab", "trailingBytes": b"\x80\x80", "lengthLeadingZero": b"\xb9\x00\x38" + b"a" * 56,
           "truncatedList": b"\xc3\x80\x80", "longFormShortList": b"\xf8\x01\x80"}
    for name, b in bad.items():
        check("rlpRejects:" + name, raises(L.rlp_decode, b))
    for nibs in ([], [1], [1, 2], [0, 15, 3], list(range(16))):
        for leaf in (False, True):
            check("hexPrefix:%s:%s" % (len(nibs), leaf), L.hp_decode(L.hp_encode(nibs, leaf)) == (nibs, leaf))
    for n in (1, 59, 60, 61, 255, 256, 257, 65535, 65536, 65537, 200000):
        data = hashlib.sha256(str(n).encode()).digest() * (n // 32 + 1)
        data = data[:n]
        enc = L.snappy_frame_encode_literal(data)
        check("snappyRoundTrip:%d" % n, L.snappy_frame_decode(enc) == data)
    enc = bytearray(L.snappy_frame_encode_literal(b"abcdef" * 20))
    enc[-1] ^= 1
    check("snappyRejectsBadCrc", raises(L.snappy_frame_decode, bytes(enc)))


def test_trie_and_proofs(expected, alloc_path):
    alloc = genesis_alloc(alloc_path)
    items = {L.keccak(a): account_value(b) for a, b in alloc}
    t = time.time()
    root, db = L.trie_build(items)
    genesis_root = expected["Checkpoints"][0]["header"]["stateRoot"]
    check("genesisAccounts8893", len(alloc) == 8893 and len(items) == 8893, len(alloc))
    check("genesisStateRootRebuilt", L.hx(root) == genesis_root, L.hx(root))
    info = {"accounts": len(alloc), "root": L.hx(root), "seconds": round(time.time() - t, 1)}
    by_balance = sorted(alloc, key=lambda x: (-x[1], x[0]))
    present = [alloc[0][0], alloc[-1][0], by_balance[0][0], by_balance[-1][0]]
    absent = [L.keccak(b"absent %d" % i)[12:] for i in range(3)]
    bal = dict(alloc)
    for a in present:
        proof = L.trie_prove(root, L.keccak(a), db)
        v = L.verify_proof(root, L.keccak(a), proof)
        check("proofPresent:%s" % a.hex()[:8], v is not None and L.decode_account(v)["balance"] == bal[a])
    for a in absent:
        proof = L.trie_prove(root, L.keccak(a), db)
        check("proofAbsent:%s" % a.hex()[:8], L.verify_proof(root, L.keccak(a), proof) is None)
    a = present[0]
    proof = L.trie_prove(root, L.keccak(a), db)
    mid = len(proof) // 2
    tampered = [bytearray(p) for p in proof]
    tampered[mid][len(tampered[mid]) // 2] ^= 1
    check("proofRejectsTamperedNode", raises(L.verify_proof, root, L.keccak(a), [bytes(p) for p in tampered]))
    check("proofRejectsTruncated", raises(L.verify_proof, root, L.keccak(a), proof[:-1]))
    check("proofRejectsExtraNode", raises(L.verify_proof, root, L.keccak(a), proof + [proof[-1]]))
    check("proofRejectsWrongRoot", raises(L.verify_proof, L.keccak(b"other root"), L.keccak(a), proof))
    other = present[1]
    try:
        v = L.verify_proof(root, L.keccak(other), proof)
        check("proofNotReusableForAnotherKey", v is None or v != items[L.keccak(a)])
    except ValueError:
        check("proofNotReusableForAnotherKey", True)
    small = {b"\x01\x23": b"a", b"\x01\x24": b"b", b"\x02": b"c" * 40, b"\x01\x23\x45": b"d"}
    sroot, sdb = L.trie_build(small)
    inline_ok = all(L.verify_proof(sroot, k, L.trie_prove(sroot, k, sdb)) == v for k, v in small.items())
    check("inlineNodeProofs", inline_ok)
    check("inlineNodeAbsent", L.verify_proof(sroot, b"\x01\x25", L.trie_prove(sroot, b"\x01\x25", sdb)) is None)
    return alloc, root, db, info


def test_ecrecover():
    d = L.bytes_to_int(L.keccak(b"PPCR C6B7D9 self-test scalar")) % L._N
    pub = L._ec_mul(d, L._G)
    addr = L.keccak(pub[0].to_bytes(32, "big") + pub[1].to_bytes(32, "big"))[12:]
    ok = True
    for i in range(3):
        msg = L.keccak(b"message %d" % i)
        k = L.bytes_to_int(L.keccak(b"nonce %d" % i)) % L._N
        rp = L._ec_mul(k, L._G)
        r = rp[0] % L._N
        s = pow(k, -1, L._N) * (L.bytes_to_int(msg) + r * d) % L._N
        ok &= L.ecrecover_address(msg, rp[1] & 1, r, s) == addr
        ok &= L.ecrecover_address(msg, (rp[1] & 1) ^ 1, r, s) != addr
    check("ecrecoverRoundTrip", ok)


class Mock:
    """A minimal JSON-RPC node built from the expected values and the genesis trie."""

    def __init__(self, expected, root, db, lie=None):
        self.e, self.root, self.db, self.lie = expected, root, db, lie or set()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler())
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = "http://127.0.0.1:%d" % self.server.server_address[1]

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def block(self, n):
        for c in self.e["Checkpoints"]:
            if c["block"] == n:
                h = dict(c["header"])
                out = {k: (hex(v) if isinstance(v, int) else v) for k, v in h.items()}
                if "header" in self.lie and n == 0:
                    out["stateRoot"] = L.hx(L.keccak(b"lie"))
                out["hash"] = c["hash"]
                if "noTD" not in self.lie:
                    out["totalDifficulty"] = hex(c["totalDifficulty"])
                return out
        for s in self.e["ReceiptSamples"]:
            if s["block"] == n:
                return {"hash": s["hash"], "number": hex(n)}
        return None

    def tx(self, h, receipt):
        for s in self.e["ReceiptSamples"]:
            for i, t in enumerate(s["transactions"]):
                if t["hash"] != h:
                    continue
                if receipt:
                    root = t["receipt"]["postState"]
                    if "receiptRoot" in self.lie and i == 0:
                        root = L.hx(L.keccak(b"lie"))
                    return {"transactionHash": h, "blockHash": s["hash"], "blockNumber": hex(s["block"]),
                            "root": root, "cumulativeGasUsed": hex(t["receipt"]["cumulativeGasUsed"]),
                            "logs": [{}] * t["receipt"]["logs"]}
                frm = t["from"]
                if "sender" in self.lie and i == 0:
                    frm = L.hx(L.keccak(b"lie")[12:])
                return {"hash": h, "blockHash": s["hash"], "blockNumber": hex(s["block"]), "from": frm}
        return None

    def proof(self, addr, first_probe):
        a = L.unhex(addr)
        nodes = L.trie_prove(self.root, L.keccak(a), self.db)
        v = L.verify_proof(self.root, L.keccak(a), nodes)
        acc = L.decode_account(v) if v else {"nonce": 0, "balance": 0, "storageRoot": L.EMPTY_TRIE_ROOT,
                                              "codeHash": L.EMPTY_CODE_HASH}
        if "proofNode" in self.lie and first_probe:
            nodes = [bytearray(x) for x in nodes]
            nodes[1][10] ^= 1
        bal = acc["balance"] + (1 if "balance" in self.lie and first_probe else 0)
        if "absent" in self.lie and v is None:
            bal = 1
        return {"address": addr, "accountProof": [L.hx(x) for x in nodes], "balance": hex(bal),
                "nonce": hex(acc["nonce"]), "storageHash": L.hx(acc["storageRoot"]),
                "codeHash": L.hx(acc["codeHash"]), "storageProof": []}

    def handler(self):
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                m, p = req["method"], req["params"]
                res = {"web3_clientVersion": "mock", "eth_chainId": "0x1", "net_version": "1",
                       "net_peerCount": "0x1" if "peers" in mock.lie else "0x0", "eth_syncing": False,
                       "eth_blockNumber": hex(131071)}.get(m)
                if m == "eth_getBlockByNumber":
                    res = mock.block(int(p[0], 16))
                elif m == "eth_getProof":
                    probes = mock.e["Checkpoints"][0]["probes"]
                    res = mock.proof(p[0], p[0] == probes[0]["address"])
                elif m == "eth_getTransactionByHash":
                    res = mock.tx(p[0], False)
                elif m == "eth_getTransactionReceipt":
                    res = mock.tx(p[0], True)
                body = json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": res}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        return H


def test_rpc_checker(expected, alloc, root, db):
    exp = copy.deepcopy(expected)
    by_balance = sorted(alloc, key=lambda x: (-x[1], x[0]))
    exp["Checkpoints"][0]["probes"] = [{"address": L.hx(a), "why": "genesis account"} for a in
                                       (alloc[0][0], by_balance[0][0], alloc[-1][0])] + \
        [{"address": exp["AbsentProbe"]["address"], "why": "absent-account probe"}]
    results = {}
    cases = {"honest": (set(), None), "header": ({"header"}, "cp0:headerFieldsEqualArchive"),
             "proofNode": ({"proofNode"}, "cp0:proofVerifies:"), "balance": ({"balance"}, "cp0:returnedFieldsEqualProof:"),
             "absent": ({"absent"}, "cp0:absentAccountConsistent:"), "receiptRoot": ({"receiptRoot"}, "intermediateStateRoot"),
             "sender": ({"sender"}, ":sender:"), "peers": ({"peers"}, "noPeers"), "noTD": ({"noTD"}, None)}
    for name, (lie, must) in cases.items():
        mock = Mock(exp, root, db, lie)
        try:
            res = R.check_node(R.Rpc(mock.url), exp, [0], [0])
        finally:
            mock.close()
        results[name] = {"failures": res["failures"], "notes": res["notes"], "checks": len(res["checks"])}
        if must is None:
            check("mock:%s:passes" % name, not res["failures"], res["failures"][:3])
        else:
            check("mock:%s:detected" % name, any(must in f for f in res["failures"]), res["failures"][:3])
    check("mock:noTD:noted", any("total difficulty" in n for n in results["noTD"]["notes"]))
    check("rpcRefusesNonLoopback", raises(R.Rpc, "http://192.0.2.1:8545"))
    check("rpcRefusesHttps", raises(R.Rpc, "https://127.0.0.1:8545"))
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected", required=True)
    ap.add_argument("--genesis-alloc", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    expected = json.load(open(a.expected, encoding="utf-8"))
    t = time.time()
    test_rlp_hp_snappy()
    alloc, root, db, trie_info = test_trie_and_proofs(expected, a.genesis_alloc)
    test_ecrecover()
    mock_results = test_rpc_checker(expected, alloc, root, db)
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()  # noqa: E731
    here = os.path.dirname(os.path.abspath(__file__))
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), verification self-test",
           "FinishedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "Tool": {f: sha(os.path.join(here, f)) for f in ("ppcr_c6b7d9_pilot_selftest.py",
                                                             "ppcr_c6b7d9_pilot_lib.py", "ppcr_c6b7d9_pilot_rpc.py")},
           "Inputs": {"expected": {"file": os.path.basename(a.expected), "sha256": sha(a.expected)},
                      "genesisAlloc": {"file": "core/genesis_alloc.go (go-ethereum v1.10.26, commit e5eb32ac)",
                                       "sha256": sha(a.genesis_alloc)}},
           "GenesisTrie": trie_info, "MockNode": mock_results, "Checks": CHECKS, "Failures": FAILURES,
           "Seconds": round(time.time() - t, 1), "Status": "PASS_SELFTEST" if not FAILURES else "FAIL"}
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "ppcr_c6b7d9_pilot_selftest.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "checks:", len(CHECKS), "failures:", len(FAILURES), "seconds:", rec["Seconds"])
    for x in FAILURES:
        print("  ", x)
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
