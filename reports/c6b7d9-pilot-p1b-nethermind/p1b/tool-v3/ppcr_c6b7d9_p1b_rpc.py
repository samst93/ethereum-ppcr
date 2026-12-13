"""C6B7D9 pilot P1B (from pilot P1's ppcr_c6b7d9_pilot_rpc.py): compare a running node, through JSON-RPC on this computer only, with the expected values.

For each requested checkpoint at or below the node's head:
- every header field equals the archive header (ppcr_c6b7d9_pilot_expected.json);
- the block hash recomputed here from the returned fields equals the returned and the expected hash;
- the total difficulty, when the node reports one, equals the value C6B7D8 verified;
- at the checkpoints named for proofs: each probe address's eth_getProof is verified with this stage's own
  Merkle Patricia code against the archive header's state root (not against anything the node says), and the
  returned account fields must equal the proven leaf (an absent address must have an exclusion proof).
For each receipt sample at or below the head: the block hash, each transaction's sender (recovered here from
the signature) and each receipt's intermediate state root, cumulative gas and log count.
P1B change: the receipt fields the node returned (cumulative gas, gas used, root, status, log count) are written
into the result, so that control N6 can tell the genuine receipt from the altered one.

The URL must be http on the loopback interface; proxies are never used. Usage:
  python -I ppcr_c6b7d9_p1b_rpc.py --url http://127.0.0.1:18545 --expected EXPECTED.json
                                     --checkpoints 0,8191 --proofs-at 8191 --out RESULT.json
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402

LOOPBACK = ("127.0.0.1", "::1", "localhost")


class RpcError(Exception):
    pass


class Rpc:
    def __init__(self, url, timeout=60):
        u = urllib.parse.urlparse(url)
        if u.scheme != "http" or u.hostname not in LOOPBACK:
            raise ValueError("JSON-RPC must be plain http on the loopback interface, got %r" % url)
        self.url, self.timeout, self.n, self.log = url, timeout, 0, []
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(self, method, *params):
        self.n += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": list(params)}).encode()
        req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
        t = time.time()
        entry = {"method": method, "params": list(params)}
        try:
            with self.opener.open(req, timeout=self.timeout) as r:
                resp = json.loads(r.read())
        except Exception as e:
            entry.update(ms=round((time.time() - t) * 1000), transportError=repr(e))
            self.log.append(entry)
            raise
        entry["ms"] = round((time.time() - t) * 1000)
        if resp.get("error"):
            entry["error"] = resp["error"]
            self.log.append(entry)
            raise RpcError(resp["error"])
        self.log.append(entry)
        return resp.get("result")


def check_node(rpc, expected, checkpoints, proofs_at):
    checks, failures, notes = {}, [], []

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))
        return ok

    out = {"identity": {}, "checkpoints": [], "receiptSamples": []}
    ident = out["identity"]
    for m in ("web3_clientVersion", "eth_chainId", "net_version", "net_peerCount", "eth_syncing",
              "eth_blockNumber"):
        try:
            ident[m] = rpc.call(m)
        except Exception as e:
            ident[m] = {"error": repr(e)}
    head = L.qty(ident["eth_blockNumber"]) if isinstance(ident["eth_blockNumber"], str) else None
    out["head"] = head
    check("chainId1", ident["eth_chainId"] == "0x1", ident["eth_chainId"])
    check("noPeers", ident["net_peerCount"] in ("0x0", 0), ident["net_peerCount"])
    if head is None:
        check("headReadable", False, ident["eth_blockNumber"])
        return dict(out, checks=checks, failures=failures, notes=notes)
    g = rpc.call("eth_getBlockByNumber", "0x0", False)
    check("genesisHash", g and g["hash"] == expected["GenesisHash"], g and g["hash"])

    by_block = {c["block"]: c for c in expected["Checkpoints"]}
    for cp in checkpoints:
        exp = by_block[cp]
        res = {"block": cp}
        out["checkpoints"].append(res)
        if cp > head:
            res["skipped"] = "above the head (%d)" % head
            continue
        blk = rpc.call("eth_getBlockByNumber", hex(cp), False)
        if not check("cp%d:blockReturned" % cp, blk is not None):
            continue
        res["hash"] = blk["hash"]
        diffs = [f for f in L.HEADER_FIELDS if
                 (L.qty(blk[f]) if f in L.INT_FIELDS else blk[f].lower()) != exp["header"][f]]
        check("cp%d:headerFieldsEqualArchive" % cp, not diffs, diffs)
        rehash = L.hx(L.keccak(L.rlp_encode(L.header_fields_from_rpc(blk))))
        check("cp%d:recomputedHashEqualsReturned" % cp, rehash == blk["hash"], rehash)
        check("cp%d:hashEqualsExpected" % cp, blk["hash"] == exp["hash"], blk["hash"])
        if "totalDifficulty" in blk and blk["totalDifficulty"] is not None:
            res["totalDifficulty"] = L.qty(blk["totalDifficulty"])
            check("cp%d:totalDifficulty" % cp, res["totalDifficulty"] == exp["totalDifficulty"],
                  res["totalDifficulty"])
        else:
            res["totalDifficulty"] = "not reported"
            notes.append("block %d: the node does not report a total difficulty" % cp)
        if "reportedStateRoot" in exp:
            check("cp%d:stateRootEqualsGethReported" % cp, blk["stateRoot"] == exp["reportedStateRoot"]["value"])
        if cp in proofs_at:
            root = L.unhex(exp["header"]["stateRoot"])
            res["proofs"] = []
            for p in exp["probes"]:
                pr = {"address": p["address"], "why": p["why"]}
                res["proofs"].append(pr)
                try:
                    r = rpc.call("eth_getProof", p["address"], [], hex(cp))
                except Exception as e:
                    pr["error"] = repr(e)
                    check("cp%d:proofServed:%s" % (cp, p["address"]), False, repr(e)[:200])
                    continue
                pr["nodes"] = len(r["accountProof"])
                try:
                    value = L.verify_proof(root, L.keccak(L.unhex(p["address"])),
                                           [L.unhex(x) for x in r["accountProof"]])
                except ValueError as e:
                    pr["verified"] = False
                    check("cp%d:proofVerifies:%s" % (cp, p["address"]), False, str(e))
                    continue
                pr["verified"] = True
                got = {"nonce": L.qty(r["nonce"]), "balance": L.qty(r["balance"]),
                       "storageHash": r["storageHash"].lower(), "codeHash": r["codeHash"].lower()}
                pr["returned"] = dict(got, balance=str(got["balance"]))
                if value is None:
                    pr["present"] = False
                    ok = got["nonce"] == 0 and got["balance"] == 0
                    check("cp%d:absentAccountConsistent:%s" % (cp, p["address"]), ok, got)
                    if p["why"] != "absent-account probe":
                        notes.append("block %d: %s has an exclusion proof" % (cp, p["address"]))
                else:
                    acc = L.decode_account(value)
                    pr["present"] = True
                    proven = {"nonce": acc["nonce"], "balance": acc["balance"],
                              "storageHash": L.hx(acc["storageRoot"]), "codeHash": L.hx(acc["codeHash"])}
                    check("cp%d:returnedFieldsEqualProof:%s" % (cp, p["address"]), proven == got,
                          {"proven": proven, "returned": got})
                if p["why"] == "absent-account probe":
                    check("cp%d:absentProbeIsAbsent" % cp, value is None)
    for s in expected.get("ReceiptSamples", []):
        res = {"block": s["block"], "why": s["why"], "transactions": []}
        out["receiptSamples"].append(res)
        if s["block"] > head:
            res["skipped"] = "above the head (%d)" % head
            continue
        blk = rpc.call("eth_getBlockByNumber", hex(s["block"]), False)
        check("sample%d:blockHash" % s["block"], blk and blk["hash"] == s["hash"], blk and blk["hash"])
        for t in s["transactions"]:
            tx = rpc.call("eth_getTransactionByHash", t["hash"])
            rc = rpc.call("eth_getTransactionReceipt", t["hash"])
            row = {"hash": t["hash"]}
            res["transactions"].append(row)
            if not check("sample%d:txReturned:%s" % (s["block"], t["hash"][:12]), tx is not None and rc is not None):
                continue
            row["from"] = tx.get("from")
            row["receiptFields"] = sorted(rc.keys())
            row["returned"] = {"cumulativeGasUsed": rc.get("cumulativeGasUsed"), "gasUsed": rc.get("gasUsed"),
                               "root": rc.get("root"), "status": rc.get("status"), "logs": len(rc.get("logs") or [])}
            check("sample%d:sender:%s" % (s["block"], t["hash"][:12]), (tx.get("from") or "").lower() == t["from"],
                  tx.get("from"))
            check("sample%d:txBlock:%s" % (s["block"], t["hash"][:12]),
                  tx.get("blockHash") == s["hash"] and rc.get("blockHash") == s["hash"])
            root = rc.get("root")
            row["root"] = root
            check("sample%d:intermediateStateRoot:%s" % (s["block"], t["hash"][:12]),
                  isinstance(root, str) and root.lower() == t["receipt"]["postState"], root)
            check("sample%d:cumulativeGas:%s" % (s["block"], t["hash"][:12]),
                  L.qty(rc["cumulativeGasUsed"]) == t["receipt"]["cumulativeGasUsed"], rc.get("cumulativeGasUsed"))
            check("sample%d:logCount:%s" % (s["block"], t["hash"][:12]), len(rc.get("logs") or []) == t["receipt"]["logs"])
    return dict(out, checks=checks, failures=failures, notes=notes)


def run(url, expected_path, checkpoints, proofs_at, out_path):
    expected = json.load(open(expected_path, encoding="utf-8"))
    rpc = Rpc(url)
    t = time.time()
    try:
        res = check_node(rpc, expected, checkpoints, proofs_at)
    except Exception as e:
        res = {"checks": {"completed": False}, "failures": ["exception: %r" % e], "notes": []}
    res.update({"url": url, "checkpointsRequested": checkpoints, "proofsAt": proofs_at,
                "seconds": round(time.time() - t, 1), "rpcCalls": rpc.log,
                "status": "PASS" if not res["failures"] else "FAIL"})
    with open(out_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", required=True)
    ap.add_argument("--expected", required=True)
    ap.add_argument("--checkpoints", required=True)
    ap.add_argument("--proofs-at", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ints = lambda s: [int(x) for x in s.split(",") if x.strip()]  # noqa: E731
    res = run(a.url, a.expected, ints(a.checkpoints), ints(a.proofs_at), a.out)
    print(res["status"], "failures:", len(res["failures"]))
    for f in res["failures"][:30]:
        print("  ", f)
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
