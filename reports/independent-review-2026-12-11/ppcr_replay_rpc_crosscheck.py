"""Compare every epoch-boundary block and fork checkpoint in the C5I replay report
with two public RPC providers (hash, state root, and total difficulty at the tip)."""
import json
import sys
import time
import urllib.request

REPORT, OUT = sys.argv[1], sys.argv[2]
rep = json.load(open(REPORT, encoding="utf-8-sig"))
targets = {}
for e in rep["epochs"]:
    x = e["result"]
    targets[x["stopBlock"]] = (x["stopHash"], x["stopStateRoot"], "epoch %d" % e["epoch"])
for c in rep["forkCheckpoints"]:
    targets[c["block"]] = (c["hash"], c["root"], c["name"])

PROVIDERS = {
    "drpc": "https://eth.drpc.org",
    "tenderly": "https://gateway.tenderly.co/public/mainnet",
}


def post(url, payload):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json", "User-Agent": "ppcr-review/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def call(block):
    return {"jsonrpc": "2.0", "id": block, "method": "eth_getBlockByNumber", "params": [hex(block), False]}


def fetch_batch(url, blocks):
    try:
        d = post(url, [call(b) for b in blocks])
        if isinstance(d, list):
            return {item["id"]: item["result"] for item in d if item.get("result")}
    except Exception:
        pass
    return {}


def fetch_one(url, block):
    for attempt in range(4):
        try:
            res = post(url, call(block)).get("result")
            if res:
                return res
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return None


results = {}
for name, url in PROVIDERS.items():
    blocks = sorted(targets)
    got = {}
    for i in range(0, len(blocks), 10):
        got.update(fetch_batch(url, blocks[i:i + 10]))
        time.sleep(0.3)
    for b in [b for b in blocks if b not in got]:
        res = fetch_one(url, b)
        if res:
            got[b] = res
        time.sleep(0.25)
    results[name] = got
    print(name, "fetched", len(got), "of", len(blocks), flush=True)

summary = {"targets": len(targets), "reportStopTD": str(rep["epochs"][-1]["result"]["stopTD"])}
for name, got in results.items():
    mism, hash_ok, root_ok = [], 0, 0
    for b, (h, r, label) in targets.items():
        if b not in got:
            continue
        hm = got[b]["hash"][2:].lower() == h.lower()
        rm = got[b]["stateRoot"][2:].lower() == r.lower()
        hash_ok += hm
        root_ok += rm
        if not (hm and rm):
            mism.append([b, label, hm, rm])
    td = got.get(rep["lastBlock"], {}).get("totalDifficulty")
    summary[name] = {
        "fetched": len(got),
        "hashMatch": hash_ok,
        "stateRootMatch": root_ok,
        "mismatches": mism[:20],
        "missing": [b for b in sorted(targets) if b not in got][:20],
        "totalDifficultyAtLastBlock": str(int(td, 16)) if td else None,
    }
json.dump(summary, open(OUT, "w"), indent=2)
print(json.dumps(summary, indent=2))
