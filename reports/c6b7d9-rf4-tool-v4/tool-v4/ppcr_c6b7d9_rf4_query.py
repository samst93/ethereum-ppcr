"""C6B7D9 RF4, tool-v4: the query-only run's checks (phase D, AC5), through JSON-RPC on this computer only.

Reads the node's identity and head, then at every archive end up to the head:
- every header field, the block hash and the state root equal the archive's own header;
- the block hash computed here from the returned header (Keccak-256, TR11) equals the returned one;
- from archive 16 on, the block hash and the state root also equal geth's (C5I).
The genesis block must be mainnet's. JSON-RPC must be plain http on the loopback interface; proxies are never used.

The result is written as query_results.json. Used by the runner; its own use is for tests:
  python -I ppcr_c6b7d9_rf4_query.py --url http://127.0.0.1:18545 --expected EXPECTED.json --out NEW_FILE.json
"""
import argparse
import json
import os
import sys
import time
import urllib.parse
import urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_lib as L  # noqa: E402

LOOPBACK = ("127.0.0.1", "::1", "localhost")


class RpcError(Exception):
    pass


class Rpc:
    def __init__(self, url, timeout=30):
        u = urllib.parse.urlparse(url)
        if u.scheme != "http" or u.hostname not in LOOPBACK:
            raise ValueError("JSON-RPC must be plain http on the loopback interface, got %r" % url)
        self.url, self.timeout, self.n, self.calls = url, timeout, 0, 0
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def call(self, method, *params, timeout=None):
        self.n += 1
        self.calls += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": list(params)}).encode()
        req = urllib.request.Request(self.url, data=body, headers={"Content-Type": "application/json"})
        with self.opener.open(req, timeout=timeout or self.timeout) as r:
            resp = json.loads(r.read())
        if resp.get("error"):
            raise RpcError(resp["error"])
        return resp.get("result")

    def head(self, timeout=5):
        """The head if JSON-RPC answers, else None."""
        try:
            return L.qty(self.call("eth_blockNumber", timeout=timeout))
        except Exception:
            return None


def check_block(blk, exp, geth):
    """The failures of one archive end (an empty list means it passed)."""
    if blk is None:
        return ["not returned"]
    bad = []
    try:
        for f in L.HEADER_FIELDS:
            got = L.qty(blk[f]) if f in L.INT_FIELDS else blk[f].lower()
            if got != exp["header"][f]:
                bad.append("header field %s" % f)
        if L.hx(L.header_hash(L.header_fields_from_rpc(blk))) != blk["hash"]:
            bad.append("the hash computed from the header differs from the returned hash")
    except (KeyError, ValueError, TypeError, AttributeError) as e:
        bad.append("header unreadable: %r" % e)
    if blk.get("hash") != exp["hash"]:
        bad.append("block hash")
    if blk.get("stateRoot") != exp["header"]["stateRoot"]:
        bad.append("state root")
    if geth is not None:
        if blk.get("hash") != geth["hash"]:
            bad.append("geth's block hash")
        if blk.get("stateRoot") != geth["stateRoot"]:
            bad.append("geth's state root")
    return bad


def check_node(rpc, expected, stop=lambda: False):
    """AC5 for the node behind rpc. stop(): true when the runner has asked the node to stop."""
    res = {"startedEpoch": round(time.time(), 3), "identity": {}, "archiveEnds": [], "failures": []}
    for m in ("web3_clientVersion", "eth_chainId", "net_version", "net_peerCount", "eth_syncing", "eth_blockNumber"):
        try:
            res["identity"][m] = rpc.call(m)
        except Exception as e:
            res["identity"][m] = {"error": repr(e)}
            res["failures"].append("%s: %r" % (m, e))
    head = res["identity"].get("eth_blockNumber")
    res["head"] = L.qty(head) if isinstance(head, str) else None
    if res["identity"].get("eth_chainId") != "0x1":
        res["failures"].append("chain id is not 1")
    if res["identity"].get("net_peerCount") not in ("0x0", 0):
        res["failures"].append("the node reports peers")
    if res["head"] is None:
        res["failures"].append("no head")
    else:
        try:
            g = rpc.call("eth_getBlockByNumber", "0x0", False)
            if g is None or g.get("hash") != expected["Genesis"]["hash"]:
                res["failures"].append("genesis hash")
        except Exception as e:
            res["failures"].append("genesis: %r" % e)
        for e in expected["ArchiveEnds"]:
            if e["block"] > res["head"]:
                break
            if stop():
                res["cutShort"] = "stopped before archive %d was checked" % e["archive"]
                break
            blk = None
            try:
                blk = rpc.call("eth_getBlockByNumber", hex(e["block"]), False)
                bad = check_block(blk, e, e.get("geth"))
            except Exception as x:
                bad = ["not read: %r" % x]
            res["archiveEnds"].append({"archive": e["archive"], "block": e["block"], "hash": (blk or {}).get("hash"),
                                       "stateRoot": (blk or {}).get("stateRoot"), "pass": not bad, "problems": bad})
            if bad:
                res["failures"].append("archive %d: %s" % (e["archive"], ", ".join(bad)))
        done = (res["head"] + 1) // expected["BlocksPerArchive"] if "BlocksPerArchive" in expected else None
        if done is not None and len(res["archiveEnds"]) < done and "cutShort" not in res:
            res["failures"].append("only %d of %d archive ends were checked" % (len(res["archiveEnds"]), done))
    res.update(finishedEpoch=round(time.time(), 3), calls=rpc.calls,
               complete=res["head"] is not None and "cutShort" not in res)
    res["status"] = "PASS" if res["complete"] and not res["failures"] else "FAIL" if not res.get("cutShort") else "CUT_SHORT"
    return res


def main():
    ap = argparse.ArgumentParser()
    for x in ("--url", "--expected", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    res = check_node(Rpc(a.url), C.read_json(a.expected))
    C.write_json(a.out, res)
    print(res["status"], "head", res.get("head"), "archive ends", len(res["archiveEnds"]), "failures", len(res["failures"]))
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
