"""C6B7D9 P1B review addendum: the facts record behind the corrections and the RF4 plan.

It reads, without changing anything:

- P1B's published run copies, p1b/run/collect-a2b/runs/<run>/ (spec.json, launch_record.json, stdout.txt and the
  check files);
- C5I's per-epoch record of the geth replay, PPCR_V24_0C5I/validation-recovery-299/checkpoint.json (local, not
  published; its SHA-256 is recorded);
- the era1 pin list, PPCR_V24_0C5I/nimbus-frozen.json (local; C6B7D8 pins the same list);
- this computer's memory, processor count and the free space on D:, at the time it runs.

It writes one JSON file and refuses to overwrite it. Paths in the output are relative to the folders given.

Usage: python -I ppcr_c6b7d9_p1b_review_facts.py --base <PPCR_C6B7D9> --c5i <PPCR_V24_0C5I> --out <file.json>
"""
import argparse
import ctypes
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import time

RUNS = ["P1B-C0", "P1B-N1", "P1B-N2", "P1B-N4", "P1B-N5", "P1B-N3", "P1B-N6",
        "P1B-RF1a", "P1B-RF1b", "P1B-RF1c", "P1B-RF2", "P1B-RF2r"]
PROGRESS = re.compile(r"(\d+ \w{3} \d\d:\d\d:\d\d) \| Era import\s+([\d,]+) /\s+([\d,]+)")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
BLOCKS_PER_ARCHIVE = 8192


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def arg_value(args, name):
    return args[args.index(name) + 1] if name in args else None


def progress_points(path, year):
    pts = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = PROGRESS.search(ANSI.sub("", line))
            if m:
                t = datetime.datetime.strptime("%d %s" % (year, m.group(1)), "%Y %d %b %H:%M:%S")
                pts.append((t, int(m.group(2).replace(",", "")), int(m.group(3).replace(",", ""))))
    return pts


def per_archive(pts):
    """Seconds from the first progress line to the first line at or past each archive's last block."""
    if not pts:
        return []
    t0 = pts[0][0]
    out, prev_block, prev_s = [], 0, 0.0
    for last in range(BLOCKS_PER_ARCHIVE - 1, pts[-1][1] + 1, BLOCKS_PER_ARCHIVE):
        hit = next((t for t, b, _ in pts if b >= last), None)
        if hit is None:
            break
        s = (hit - t0).total_seconds()
        out.append({"archive": last // BLOCKS_PER_ARCHIVE, "lastBlock": last, "atSeconds": s,
                    "archiveSeconds": s - prev_s,
                    "blocksPerSecond": round((last - prev_block) / (s - prev_s), 1) if s > prev_s else None})
        prev_block, prev_s = last, s
    return out


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def machine():
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ok = ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    d = shutil.disk_usage("D:\\")
    return {"physicalMemoryBytes": m.ullTotalPhys if ok else None,
            "availablePhysicalMemoryBytesNow": m.ullAvailPhys if ok else None,
            "logicalProcessors": os.cpu_count(),
            "driveD": {"totalBytes": d.total, "freeBytesNow": d.free},
            "note": "read while the computer was in normal use, online, with no node running"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--c5i", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    inputs = {}

    def use(root, rel, label):
        p = os.path.join(root, rel)
        inputs[label + rel.replace("\\", "/")] = sha256(p)
        return p

    runs_rel = os.path.join("p1b", "run", "collect-a2b", "runs")
    runs = {}
    for name in RUNS:
        rec = json.load(open(use(a.base, os.path.join(runs_rel, name, "launch_record.json"), "PPCR_C6B7D9/"), encoding="utf-8"))
        spec = json.load(open(use(a.base, os.path.join(runs_rel, name, "spec.json"), "PPCR_C6B7D9/"), encoding="utf-8"))
        args = spec["args"]
        year = int(rec["StartedUTC"][:4])
        pts = progress_points(use(a.base, os.path.join(runs_rel, name, "stdout.txt"), "PPCR_C6B7D9/"), year)
        wait = rec.get("WaitEnded") or {}
        runs[name] = {
            "trustedAccumulatorFile": arg_value(args, "--Era.TrustedAccumulatorFile") is not None,
            "eraFrom": arg_value(args, "--Era.From"), "eraTo": arg_value(args, "--Era.To"),
            "arenaFileSizeBytes": arg_value(args, "--FlatDb.ArenaFileSizeBytes") or "default",
            "config": arg_value(args, "--config"),
            "seconds": rec.get("Seconds"), "finalHead": wait.get("head"),
            "rpcUpAfterSeconds": wait.get("rpcUpAfterSeconds"),
            "peakWorkingSetBytes": rec.get("PeakWorkingSetBytes"), "peakCommitBytes": rec.get("PeakCommitBytes"),
            "dataDirBytesAfter": rec.get("DataDirBytes"),
            "progressLines": len(pts),
            "progressFirst": [pts[0][0].isoformat(), pts[0][1]] if pts else None,
            "progressLast": [pts[-1][0].isoformat(), pts[-1][1]] if pts else None,
            "perArchive": per_archive(pts),
        }

    n3_check = json.load(open(use(a.base, os.path.join(runs_rel, "P1B-N3", "check-observe.json"), "PPCR_C6B7D9/"), encoding="utf-8"))
    n3_spec = json.load(open(os.path.join(a.base, runs_rel, "P1B-N3", "spec.json"), encoding="utf-8"))
    n3_rec = json.load(open(os.path.join(a.base, runs_rel, "P1B-N3", "launch_record.json"), encoding="utf-8"))
    n3 = {"clientVersion": n3_check["identity"]["web3_clientVersion"],
          "executableSha256": n3_rec["Executable"]["sha256"],
          "args": n3_spec["args"],
          "trustedAccumulatorFile": "--Era.TrustedAccumulatorFile" in n3_spec["args"],
          "head": n3_check["head"],
          "block8191Hash": next(c["hash"] for c in n3_check["checkpoints"] if c["block"] == 8191),
          "failures": n3_check["failures"],
          "stateRootEqualsGethReported": n3_check["checks"].get("cp8191:stateRootEqualsGethReported")}

    cp = json.load(open(use(a.c5i, os.path.join("validation-recovery-299", "checkpoint.json"), "PPCR_V24_0C5I/"), encoding="utf-8"))
    rows = sorted(cp["rows"], key=lambda r: r["epoch"])
    assert [r["epoch"] for r in rows] == list(range(16, 550))
    sec = {r["epoch"]: (r["importMetrics"] or {}).get("seconds") for r in rows}
    missing = [e for e, s in sec.items() if s is None]
    total = sum(s for s in sec.values() if s is not None)
    marks = [31, 63, 127, 234, 278, 335, 450, 549]
    cum, by_mark = 0.0, {}
    gas_total = sum(r["result"]["gasUsed"] for r in rows)
    tx_total = sum(r["result"]["transactions"] for r in rows)
    gas = tx = 0
    for r in rows:
        cum += sec[r["epoch"]] or 0.0
        gas += r["result"]["gasUsed"]
        tx += r["result"]["transactions"]
        if r["epoch"] in marks:
            by_mark[str(r["epoch"])] = {
                "lastBlock": (r["epoch"] + 1) * BLOCKS_PER_ARCHIVE - 1,
                "cumulativeImportHours": round(cum / 3600, 2), "shareOfImportTime": round(cum / total, 4),
                "databaseBytesAfter": r["databaseBytesAfter"],
                "shareOfGasUsed": round(gas / gas_total, 4), "shareOfTransactions": round(tx / tx_total, 4),
                "peakImportWorkingSetBytesSoFar": max((x["importMetrics"] or {}).get("peakWorkingSetBytes", 0)
                                                      for x in rows if x["epoch"] <= r["epoch"])}

    def stats(lo, hi):
        v = [sec[e] for e in range(lo, hi + 1) if sec[e] is not None]
        return {"epochs": [lo, hi], "minSeconds": round(min(v), 1), "maxSeconds": round(max(v), 1),
                "meanSeconds": round(sum(v) / len(v), 1)}

    peak = max(((r["importMetrics"] or {}).get("peakWorkingSetBytes", 0), r["epoch"]) for r in rows)
    slow = sorted((e for e in sec if sec[e] is not None), key=lambda e: -sec[e])[:6]
    geth = {"epochs": [16, 549], "epochsWithoutImportMetrics": missing,
            "importHoursRecorded": round(total / 3600, 2),
            "databaseBytesBeforeEpoch16": rows[0]["databaseBytesBefore"],
            "databaseBytesAfterEpoch549": rows[-1]["databaseBytesAfter"],
            "peakImportWorkingSetBytes": peak[0], "peakAtEpoch": peak[1],
            "byLastEpoch": by_mark,
            "epochSeconds": {"16-127": stats(16, 127), "128-234": stats(128, 234)},
            "slowestEpochs": [[e, round(sec[e])] for e in slow],
            "note": "geth's per-epoch import seconds include its start-up for each epoch; epochs 0 to 15 are not in this record"}

    pins = json.load(open(use(a.c5i, "nimbus-frozen.json", "PPCR_V24_0C5I/"), encoding="utf-8"))["pins"]
    sizes = [p[1] for p in pins]
    archives = {"count": len(pins), "bytes0to63": sum(sizes[:64]), "bytes0to127": sum(sizes[:128]),
                "bytes0to234": sum(sizes[:235]), "bytes0to549": sum(sizes)}

    out = {"Stage": "C6B7D9 P1B review addendum: facts record",
           "Tool": {os.path.basename(__file__): sha256(__file__)},
           "Python": sys.version.split()[0],
           "Inputs": inputs, "N3": n3, "P1BRuns": runs, "GethC5I": geth, "Archives": archives,
           "Machine": machine(),
           "RecordedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print("facts written: %d runs, %d inputs" % (len(runs), len(inputs)))


if __name__ == "__main__":
    main()
