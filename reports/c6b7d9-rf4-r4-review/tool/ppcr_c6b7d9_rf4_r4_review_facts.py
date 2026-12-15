"""Facts behind the clarifications of RF4 plan revision R4 (CL-6 to CL-14). Read-only.

- Geth's C5I seconds and database growth per archive: are there zero, negative or missing values that the targeting
  rule (CL-9) would have to handle, and what is the far-extrapolation factor (CL-12)?
- The largest growth P1B saw at a later restart (CL-12).
- The targeting window of a full session (CL-9).
- Keccak-256 and SHA3-256 of the empty input, which tell the two apart (CL-14).

Usage: python -I ppcr_c6b7d9_rf4_r4_review_facts.py --c5i-record checkpoint.json --p1b-facts FACTS.json --out NEW.json
"""
import argparse
import hashlib
import json
import os
import sys
import time

from Crypto.Hash import keccak  # PyCryptodome, on this computer only


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    for x in ("--c5i-record", "--p1b-facts", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    rows = sorted(json.load(open(a.c5i_record, encoding="utf-8"))["rows"], key=lambda r: r["epoch"])
    assert [r["epoch"] for r in rows] == list(range(16, 550))
    sec = {r["epoch"]: (r["importMetrics"] or {}).get("seconds") for r in rows}
    grow = {r["epoch"]: r["databaseBytesAfter"] - r["databaseBytesBefore"] for r in rows}

    def span(lo, hi):
        s = [sec[e] for e in range(lo, hi + 1) if sec[e] is not None]
        g = [grow[e] for e in range(lo, hi + 1)]
        return {"archives": [lo, hi], "secondsMin": round(min(s), 2), "secondsMax": round(max(s), 2),
                "secondsMissing": [e for e in range(lo, hi + 1) if sec[e] is None],
                "growthBytesMin": min(g), "growthBytesMax": max(g), "growthBytesMean": round(sum(g) / len(g)),
                "growthNotPositive": [e for e in range(lo, hi + 1) if grow[e] <= 0]}

    def windows(lo, hi, size=8):
        s, g = [], []
        for e in range(lo, hi - size + 2):
            w = range(e, e + size)
            if all(sec[x] is not None for x in w):
                s.append(sum(sec[x] for x in w) / size)
            g.append(sum(grow[x] for x in w) / size)
        return {"size": size, "archives": [lo, hi], "smallestMeanSeconds": round(min(s), 2),
                "smallestMeanGrowthBytes": round(min(g)), "nonPositiveMeanGrowthWindows": sum(x <= 0 for x in g)}

    inside = max(sec[e] for e in range(16, 235) if sec[e] is not None)
    beyond = max(sec[e] for e in range(235, 550) if sec[e] is not None)
    p1b = json.load(open(a.p1b_facts, encoding="utf-8"))["P1BRuns"]
    after = [p1b[n]["dataDirBytesAfter"] for n in ("P1B-RF1a", "P1B-RF1b", "P1B-RF1c")]
    window = 0.85 * (24 * 3600 - 45 * 60)
    k = keccak.new(digest_bits=256)
    rec = {
        "Stage": "C6B7D9 RF4 plan revision R4: facts behind its clarifications",
        "RecordedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Tool": {"file": os.path.basename(__file__), "sha256": sha(__file__)},
        "Sources": {"c5iRecordSha256": sha(a.c5i_record), "p1bFactsSha256": sha(a.p1b_facts)},
        "GethPerArchive": {"afterD1": span(128, 234), "all": span(16, 549), "windowsAfterD1": windows(128, 234)},
        "FarExtrapolation": {"largestSecondsWithin16to234": round(inside, 1), "largestSecondsBeyond234": round(beyond, 1),
                             "factor": round(beyond / inside, 1)},
        "P1BLaterRestartGrowthBytes": {"RF1bMinusRF1a": after[1] - after[0], "RF1cMinusRF1b": after[2] - after[1],
                                       "largest": max(after[1] - after[0], after[2] - after[1])},
        "TargetWindow24h": {"seconds": window, "hms": time.strftime("%H:%M:%S", time.gmtime(window))},
        "EmptyInput": {"keccak256": k.hexdigest(), "sha3_256": hashlib.sha3_256(b"").hexdigest()},
    }
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
