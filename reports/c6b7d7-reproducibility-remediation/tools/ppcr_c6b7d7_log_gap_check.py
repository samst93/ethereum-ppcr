"""C6B7D7: positive evidence for the ten blocks that the C5I import logs do not cover.

The interrupted era-299 import left blocks 2,449,613-2,449,622 out of every logged import segment.
For those blocks, plus one neighbour on each side, this script runs geth's read-only state dump against
the replay's archive database, with the flags the pipeline used. It then compares the block hash and
state root that geth reports with the headers served by two public RPC providers. In an archive
database, a block's post-state exists only if geth processed that block, and geth stores a processed
block only after its state root matches the header.

The database's file list (names, sizes, modification times) is recorded before and after, to show the
dumps changed nothing.

Usage: python -I ppcr_c6b7d7_log_gap_check.py GETH_EXE DATADIR OUT_DIR
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

FIRST, LAST = 2449612, 2449623
GAP = [2449613, 2449622]
PROVIDERS = {"tenderly": "https://gateway.tenderly.co/public/mainnet", "drpc": "https://eth.drpc.org"}


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def db_listing(root):
    rows = []
    for dirpath, _, files in os.walk(root):
        for name in files:
            p = os.path.join(dirpath, name)
            st = os.stat(p)
            rows.append([os.path.relpath(p, root).replace("\\", "/"), st.st_size, st.st_mtime_ns])
    return sorted(rows)


def header(url, block):
    payload = json.dumps({"jsonrpc": "2.0", "id": block, "method": "eth_getBlockByNumber",
                          "params": [hex(block), False]}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json",
                                                                     "User-Agent": "ppcr-review/1.0"})
            with urllib.request.urlopen(req, timeout=60) as r:
                res = json.loads(r.read()).get("result")
            if res:
                return res["hash"], res["stateRoot"]
        except Exception:
            pass
        time.sleep(1.5 * (attempt + 1))
    return None, None


def main():
    geth, datadir, out_dir = sys.argv[1:4]
    os.makedirs(out_dir, exist_ok=True)
    chaindata = os.path.join(datadir, "geth", "chaindata")
    before = db_listing(chaindata)
    flags = [geth, "--datadir", datadir, "--state.scheme", "hash", "--gcmode", "archive", "--maxpeers", "0",
             "--nodiscover", "--ipcdisable", "--http=false", "--ws=false", "--cache.preimages"]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GETH_")}
    rows = []
    for n in range(FIRST, LAST + 1):
        p = subprocess.run(flags + ["dump", "--limit", "1", str(n)], capture_output=True, env=env, timeout=900)
        stdout, stderr = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
        with open(os.path.join(out_dir, f"geth_dump_{n}.jsonl"), "w", encoding="utf-8", newline="\n") as f:
            f.write(stdout)
        with open(os.path.join(out_dir, f"geth_dump_{n}.log"), "w", encoding="utf-8", newline="\n") as f:
            f.write(stderr)
        lines = stdout.splitlines()
        root = json.loads(lines[0]).get("root") if p.returncode == 0 and lines else None
        m = re.search(r"State dump configured\s+block=([\d,]+)\s+hash=(0x[0-9a-fA-F]{64})", stderr)
        rows.append({"block": n, "inGap": GAP[0] <= n <= GAP[1], "gethExitCode": p.returncode,
                     "gethBlock": int(m.group(1).replace(",", "")) if m else None,
                     "gethHash": m.group(2).lower() if m else None,
                     "gethStateRoot": root.lower() if root else None})
    after = db_listing(chaindata)
    b, a = {r[0]: r[1:] for r in before}, {r[0]: r[1:] for r in after}
    changed = sorted(p for p in set(b) | set(a) if b.get(p) != a.get(p))
    lock_only = all(p.rsplit("/", 1)[-1] == "LOCK" and (b.get(p) or [0])[0] == 0 and (a.get(p) or [0])[0] == 0
                    for p in changed)
    for row in rows:
        for name, url in PROVIDERS.items():
            h, r = header(url, row["block"])
            row[name + "Hash"], row[name + "StateRoot"] = (h or "").lower() or None, (r or "").lower() or None
        row["matches"] = bool(row["gethExitCode"] == 0 and row["gethBlock"] == row["block"] and row["gethHash"]
                              and row["gethStateRoot"]
                              and all(row[p + "Hash"] == row["gethHash"] and row[p + "StateRoot"] == row["gethStateRoot"]
                                      for p in PROVIDERS))
    gap_rows = [r for r in rows if r["inGap"]]
    report = {
        "stage": "C6B7D7",
        "check": "Ten-block import-log gap: block states present in the replay archive database",
        "gapBlocks": GAP,
        "blocksChecked": [FIRST, LAST],
        "gethSha256": file_sha256(geth),
        "gethCommand": "geth --datadir <isolated-db> --state.scheme hash --gcmode archive --maxpeers 0 --nodiscover "
                       "--ipcdisable --http=false --ws=false --cache.preimages dump --limit 1 <block>",
        "providers": PROVIDERS,
        "rows": rows,
        "gapBlocksMatching": sum(r["matches"] for r in gap_rows),
        "allBlocksMatching": sum(r["matches"] for r in rows),
        "databaseFiles": len(before),
        "databaseFilesChanged": changed,
        "databaseDataUnchanged": lock_only,
        "databaseNote": ("Only the empty LOCK file's timestamp changed: Pebble takes this lock whenever it opens the "
                         "database, even read-only. No data file changed." if changed and lock_only else
                         "No file changed." if not changed else "Data files changed: see databaseFilesChanged."),
        "checkerSha256": file_sha256(__file__),
    }
    report["status"] = ("PASS_GAP_BLOCK_STATES_PRESENT"
                        if report["allBlocksMatching"] == len(rows) and lock_only else "FAIL")
    with open(os.path.join(out_dir, "ppcr_c6b7d7_log_gap_result.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "rows"}, indent=2))
    for r in rows:
        print(r["block"], "gap" if r["inGap"] else "   ", "exit", r["gethExitCode"], "match" if r["matches"] else "MISMATCH",
              (r["gethStateRoot"] or "")[:18])
    return 0 if report["status"].startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
