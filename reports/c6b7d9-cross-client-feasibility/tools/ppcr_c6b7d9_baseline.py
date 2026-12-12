"""PPCR C6B7D9 part 1: baseline and environment record for the cross-client feasibility assessment.

Read-only. It runs no Ethereum client against any database and makes no network request.

It records:
  1. C5I's measured geth import cost, from the C5I final report (pinned by the C6B7D8 manifest);
  2. the link between the baseline replay evidence for epochs 0-15 and the pinned archives verified
     in C6B7D8: C5G and C5G2 (epochs 0-5, the owner's files, first pinned by C6B7D9) and C5H, C5H3
     and C5H4 (epochs 0-15, inside the C6B7D7 bundle);
  3. the mainnet fork blocks in go-ethereum v1.10.26's params/config.go, the reference that a
     second client's configuration is compared with;
  4. the local environment, including which clients and runtimes are installed, with each
     command's exit code.

Usage: python -I ppcr_c6b7d9_baseline.py --review-dir DIR --d8-dir DIR --c5g-dir DIR --geth-src DIR --geth-exe FILE --out FILE
"""
import argparse
import csv
import ctypes
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import winreg
import zipfile


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def norm(h):
    return h.lower().removeprefix("0x") if isinstance(h, str) else h


def run(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=120)
    except FileNotFoundError:
        return {"command": cmd, "exitCode": None, "output": "not found"}
    out = p.stdout + p.stderr
    if b"\x00" in out:  # wsl.exe writes UTF-16LE
        out = out.replace(b"\x00", b"")
    text = out.decode("utf-8", "replace").replace("\r\n", "\n").strip()
    # Publication rule: no personal paths. Replace the user's profile folder (for example in the
    # GOPATH line that `geth version` prints) and count the replacements.
    home = os.path.expanduser("~")
    pattern = re.compile("|".join(re.escape(v) for v in {home, home.replace("\\", "/")}), re.IGNORECASE)
    text, redactions = pattern.subn("%USERPROFILE%", text)
    shown = [os.path.basename(c) if i == 0 else c for i, c in enumerate(cmd)]
    return {"command": shown, "exitCode": p.returncode, "output": text, "profilePathRedactions": redactions}


def memory_bytes():
    class MEMORYSTATUSEX(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullTotalPhys


def cpu_name():
    k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
    return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--review-dir", required=True)
    ap.add_argument("--d8-dir", required=True)
    ap.add_argument("--c5g-dir", required=True)
    ap.add_argument("--geth-src", required=True)
    ap.add_argument("--geth-exe", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    started = now()
    failures = []

    def check(ok, message):
        if not ok:
            failures.append(message)
        return ok

    # Pins from the C6B7D8 package manifest.
    d8_manifest_path = os.path.join(a.review_dir, "ppcr_c6b7d8_manifest.json")
    d8_manifest = json.load(open(d8_manifest_path, encoding="utf-8-sig"))
    pinned = {row["File"]: row["SHA256"].lower() for row in d8_manifest}
    inputs = {}

    def pinned_input(name, path):
        digest = sha256_file(path)
        ok = check(pinned.get(name) == digest, f"{name} differs from the C6B7D8 manifest")
        inputs[name] = {"bytes": os.path.getsize(path), "sha256": digest,
                        "pinnedBy": "ppcr_c6b7d8_manifest.json", "matchesPin": ok}

    inputs["ppcr_c6b7d8_manifest.json"] = {"bytes": os.path.getsize(d8_manifest_path),
                                           "sha256": sha256_file(d8_manifest_path)}
    c5i_path = os.path.join(a.review_dir, "ppcr_v24_0c5i_batch8_final_report.json")
    bundle_path = os.path.join(a.review_dir, "ppcr_c6b7d7_reproducibility_bundle.zip")
    pinned_input("ppcr_v24_0c5i_batch8_final_report.json", c5i_path)
    pinned_input("ppcr_c6b7d7_reproducibility_bundle.zip", bundle_path)

    # C6B7D8 outputs: pins, epoch roots, per-epoch CSV.
    pins_path = os.path.join(a.d8_dir, "inputs", "nimbus-frozen.json")
    roots_path = os.path.join(a.d8_dir, "run", "history", "ppcr_c6b7d8_epoch_roots.txt")
    csv_path = os.path.join(a.d8_dir, "run", "history", "ppcr_c6b7d8_epochs.csv")
    for p in (pins_path, roots_path, csv_path):
        inputs[os.path.basename(p)] = {"bytes": os.path.getsize(p), "sha256": sha256_file(p)}
    check(inputs["nimbus-frozen.json"]["sha256"] == "7c05bb08279130ba2aa49f79f1a3bdf3c03f15b9ba2d21639d98d71a1621d34b",
          "nimbus-frozen.json differs from its C6B7D7 pin")
    check(inputs["ppcr_c6b7d8_epoch_roots.txt"]["sha256"] == "42debaf4942bffda7faea55bc0fa67c42ee4fa2aa6d78cab1ec2f8cdb8f107e2",
          "epoch roots differ from the C6B7D8 result")
    pins = json.load(open(pins_path, encoding="utf-8-sig"))["pins"]
    roots = {}
    for line in open(roots_path, encoding="utf-8"):
        e, r = line.split()
        roots[int(e)] = norm(r)
    epochs_csv = {int(r["epoch"]): r for r in csv.DictReader(open(csv_path, encoding="utf-8"))}

    # 1. C5I's measured cost.
    c5i = json.load(open(c5i_path, encoding="utf-8-sig"))
    rows = c5i["epochs"]
    metered = [(r["epoch"], r["importMetrics"]) for r in rows if r.get("importMetrics")]
    ranges = []
    for lo, hi in ((16, 99), (100, 199), (200, 299), (300, 399), (400, 499), (500, 549)):
        part = [m["seconds"] for e, m in metered if lo <= e <= hi]
        ranges.append({"epochs": f"{lo}-{hi}", "firstBlock": lo * 8192,
                       "lastBlock": min(hi * 8192 + 8191, c5i["lastBlock"]),
                       "epochsWithMetrics": len(part), "importSeconds": round(sum(part), 1),
                       "importHours": round(sum(part) / 3600, 2)})
    c5i_baseline = {
        "source": "ppcr_v24_0c5i_batch8_final_report.json (contemporaneous C5I measurement; REPORTED)",
        "client": "geth 1.17.10 (C6B7D7, C6B7D7A); hash-scheme archive mode with preimages",
        "status": c5i.get("status"),
        "epochsListed": [rows[0]["epoch"], rows[-1]["epoch"]],
        "firstBlock": rows[0]["epoch"] * 8192, "lastBlock": c5i["lastBlock"],
        "blocks": c5i["additionalBlocks"], "transactions": c5i["transactions"],
        "epochsWithImportMetrics": len(metered),
        "epochsWithoutImportMetrics": [r["epoch"] for r in rows if not r.get("importMetrics")],
        "retriedEpochs": [r["epoch"] for r in rows if r.get("retry")],
        "gethImportSeconds": round(c5i["gethImportSeconds"], 1),
        "gethImportHours": round(c5i["gethImportSeconds"] / 3600, 2),
        "medianEpochImportSeconds": round(statistics.median(m["seconds"] for _, m in metered), 1),
        "importByRange": ranges,
        "databaseBytesBeforeFirstListedEpoch": rows[0]["databaseBytesBefore"],
        "databaseBytesAfterLastEpoch": rows[-1]["databaseBytesAfter"],
        "peakWorkingSetBytesMax": max(m["peakWorkingSetBytes"] for _, m in metered),
        "forkCheckpoints": c5i["forkCheckpoints"],
    }
    check(c5i_baseline["blocks"] == c5i["lastBlock"] - 131072 + 1, "C5I block count")

    # 2. Baseline replay evidence (epochs 0-15) against the pinned, verified archives.
    z = zipfile.ZipFile(bundle_path)
    link = {"note": "Compares the archive hashes, epoch roots, last block hashes and total difficulties that "
                    "the baseline reports record with the pins and the C6B7D8 results. It shows which archives "
                    "those stages read; it does not re-check their execution.", "reports": []}
    sources = []
    for name in ("ppcr_v24_0c5g_report.json", "ppcr_v24_0c5g_replay_report.json", "ppcr_v24_0c5g2_report.json"):
        path = os.path.join(a.c5g_dir, name)
        raw = open(path, "rb").read()
        inputs[name] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                        "pinnedBy": "first pinned by the C6B7D9 package manifest (owner's file, outside the package until now)"}
        sources.append((name, "owner's file", raw))
    for member in ("inputs/c5h-baseline/ppcr_v24_0c5h_report.json",
                   "inputs/c5h-baseline/ppcr_v24_0c5h3_report.json",
                   "inputs/c5h-baseline/ppcr_v24_0c5h4_report.json"):
        sources.append((member, "ppcr_c6b7d7_reproducibility_bundle.zip", z.read(member)))
    by_hash = {norm(r["lastBlockHash"]): e for e, r in epochs_csv.items()}
    for name, container, raw in sources:
        rep = json.loads(raw.decode("utf-8-sig"))
        rows = rep.get("epochs")
        if rows is None:  # a single-epoch report: find its epoch by its last block hash
            e = by_hash.get(norm(rep.get("lastHash")))
            check(e is not None, f"{name}: last hash is not the last hash of any verified epoch")
            rows = [dict(rep, epoch=e)] if e is not None else []
        compared = {"archiveSha256": 0, "accumulator": 0, "lastHash": 0, "totalDifficulty": 0}
        mismatches = []
        listed = []
        for row in rows:
            e = row["epoch"]
            listed.append(e)
            res = row.get("result") or {}
            pick = lambda k: row.get(k, res.get(k))
            ref_csv = epochs_csv[e]
            checks = (("archiveSha256", norm(pick("archiveSha256")), pins[e][2]),
                      ("accumulator", norm(pick("accumulator")), roots[e]),
                      ("lastHash", norm(pick("lastHash")), norm(ref_csv["lastBlockHash"])),
                      ("totalDifficulty", pick("totalDifficulty"), int(ref_csv["lastTotalDifficulty"])))
            for key, got, want in checks:
                if got is None:
                    continue
                if key == "totalDifficulty":
                    got = int(got)
                compared[key] += 1
                if got != want:
                    mismatches.append({"epoch": e, "field": key, "recorded": got, "expected": want})
        check(not mismatches, f"{name}: {len(mismatches)} mismatches")
        link["reports"].append({
            "report": os.path.basename(name), "heldIn": container, "sha256": hashlib.sha256(raw).hexdigest(),
            "stage": rep.get("stage"), "status": rep.get("status"), "lastBlock": rep.get("lastBlock"),
            "lastStateRoot": rep.get("lastStateRoot"), "epochsListed": listed,
            "compared": compared, "mismatches": mismatches})
    reports = {r["report"]: r for r in link["reports"]}
    c5g2, c5h = reports["ppcr_v24_0c5g2_report.json"], reports["ppcr_v24_0c5h_report.json"]
    check(c5g2["epochsListed"] == list(range(0, 6)) and c5g2["lastBlock"] == 49151, "C5G2 range")
    check(c5h["epochsListed"] == list(range(6, 16)) and c5h["lastBlock"] == 131071 and
          c5h["status"] == "PASS_BOUNDED_REPLAY_BENCHMARK", "C5H range or status")
    link["replayChain"] = ("geth replay: C5G2 epochs 0-5 (blocks 0-49,151), then C5H epochs 6-15 "
                           "(blocks 49,152-131,071), then C5I epochs 16-549 (blocks 131,072-4,501,968)")
    c5g = reports["ppcr_v24_0c5g_replay_report.json"]
    link["pilotReferences"] = [
        {"block": 8191, "hash": "0x" + norm(epochs_csv[0]["lastBlockHash"]),
         "totalDifficulty": int(epochs_csv[0]["lastTotalDifficulty"]),
         "stateRootRecorded": "0x" + norm(c5g["lastStateRoot"]), "recordedBy": "C5G (geth import)"},
        {"block": 49151, "hash": "0x" + norm(epochs_csv[5]["lastBlockHash"]),
         "totalDifficulty": int(epochs_csv[5]["lastTotalDifficulty"]),
         "stateRootRecorded": "0x" + norm(next(r for r in json.loads(sources[2][2].decode("utf-8-sig"))["epochs"]
                                              if r["epoch"] == 5)["lastStateRoot"]),
         "recordedBy": "C5G2 (geth import)"},
        {"block": 131071, "hash": "0x" + norm(epochs_csv[15]["lastBlockHash"]),
         "totalDifficulty": int(epochs_csv[15]["lastTotalDifficulty"]),
         "stateRootRecorded": "0x" + norm(c5h["lastStateRoot"]), "recordedBy": "C5H (geth import)"}]
    link["pilotReferenceClassification"] = ("hashes and total difficulties VERIFIED in C6B7D8; "
                                            "state roots REPORTED by the geth replay stages")

    # 3. Mainnet fork blocks in go-ethereum v1.10.26.
    config_path = os.path.join(a.geth_src, "params", "config.go")
    text = open(config_path, encoding="utf-8").read()
    block = text[text.index("MainnetChainConfig = &ChainConfig{"):]
    block = block[:block.index("\n\t}")]
    forks = {}
    for name, value in re.findall(r"(\w+Block):\s+big\.NewInt\(([\d_]+)\)", block):
        forks[name] = int(value.replace("_", ""))
    dao_support = re.search(r"DAOForkSupport:\s+(true|false)", block).group(1) == "true"
    head = run(["git", "-C", a.geth_src, "rev-parse", "HEAD"])
    expected = {"HomesteadBlock": 1150000, "DAOForkBlock": 1920000, "EIP150Block": 2463000,
                "EIP155Block": 2675000, "EIP158Block": 2675000, "ByzantiumBlock": 4370000,
                "ConstantinopleBlock": 7280000}
    check(all(forks.get(k) == v for k, v in expected.items()) and dao_support, "fork configuration")
    fork_config = {
        "source": "go-ethereum v1.10.26 params/config.go, MainnetChainConfig",
        "sourceSha256": sha256_file(config_path), "checkoutCommit": head["output"],
        "forkBlocksInRange": {k: v for k, v in forks.items() if v <= 4505599},
        "firstForkAfterRange": min(((v, k) for k, v in forks.items() if v > 4505599))[::-1],
        "daoForkSupport": dao_support,
        "c5iForkCheckpointsAgree": [c["block"] for c in c5i["forkCheckpoints"]] ==
                                   [1150000, 1920000, 2463000, 2675000, 4370000]}
    check(fork_config["c5iForkCheckpointsAgree"], "C5I fork checkpoints differ from the configuration")

    # 4. Environment.
    disks = {}
    for drive in ("C:\\", "D:\\", "H:\\"):
        if os.path.exists(drive):
            u = shutil.disk_usage(drive)
            disks[drive] = {"totalBytes": u.total, "freeBytes": u.free}
    environment = {
        "os": platform.platform(), "windowsBuild": sys.getwindowsversion().build,
        "cpu": cpu_name(), "logicalProcessors": os.cpu_count(), "memoryBytes": memory_bytes(),
        "disks": disks, "python": sys.version.split()[0],
        "commands": [run(["java", "-version"]), run(["dotnet", "--list-runtimes"]),
                     run(["wsl.exe", "-l", "-v"]), run([a.geth_exe, "version"])],
        "onPath": {t: shutil.which(t) for t in ("geth", "nethermind", "besu", "reth", "erigon", "nimbus",
                                                "java", "dotnet", "cargo", "docker", "wsl")},
    }

    result = {
        "Stage": "C6B7D9 part 1",
        "Check": "baseline and environment for the cross-client feasibility assessment",
        "Status": "PASS_BASELINE_RECORDED" if not failures else "FAIL_BASELINE",
        "StartedUTC": started, "FinishedUTC": now(),
        "Tool": {"name": os.path.basename(__file__), "sha256": sha256_file(__file__)},
        "Inputs": inputs, "C5IBaseline": c5i_baseline, "BaselineReplayLink": link,
        "ForkConfiguration": fork_config, "Environment": environment,
        "Failures": failures,
        "Note": "Read-only. No client was run against any database; no network request was made.",
    }
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(result["Status"], "failures:", len(failures))
    for message in failures:
        print("FAIL:", message)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
