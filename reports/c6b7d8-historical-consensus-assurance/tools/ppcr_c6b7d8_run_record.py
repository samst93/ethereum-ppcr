"""C6B7D8: write the run record: machine, toolchain, build, commands, exit codes, timing and resources.

Facts are read from the machine and from the run's own outputs rather than typed in. Paths are
recorded relative to the C6B7D8 folder; no personal path is written.

Usage: python -I ppcr_c6b7d8_run_record.py --d8 DIR --geth-src DIR --rebuild-sha256 HEX
Writes DIR/run/ppcr_c6b7d8_run_record.json and refuses to overwrite it.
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
import statistics
import subprocess
import sys
import time

OUT = "ppcr_c6b7d8_run_record.json"
SOURCES = ["tool/main.go", "tool/go.mod", "tool/go.sum", "tool/ppcr_c6b7d8_accumulator_check.py",
           "tool/ppcr_c6b7d8_c5i_crosscheck.py", "tool/ppcr_c6b7d8_record.py", "tool/ppcr_c6b7d8_run_record.py"]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def run(cmd, cwd=None):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def total_ram_bytes():
    class MemoryStatus(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
    m = MemoryStatus()
    m.dwLength = ctypes.sizeof(MemoryStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullTotalPhys


def cpu_name():
    import winreg
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
        return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()


def utc(text):
    """Parse 2026-12-12T04:25:01.500000000Z (any number of fractional digits)."""
    m = re.fullmatch(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)(?:\.(\d+))?Z", text)
    base = datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=datetime.timezone.utc)
    return base + datetime.timedelta(microseconds=int((m.group(2) or "0")[:6].ljust(6, "0")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d8", required=True)
    ap.add_argument("--geth-src", required=True)
    ap.add_argument("--rebuild-sha256", required=True)
    a = ap.parse_args()
    J = os.path.join
    out_path = J(a.d8, "run", OUT)
    if os.path.exists(out_path):
        sys.exit("refusing to overwrite " + OUT)

    history = load(J(a.d8, "run", "history", "ppcr_c6b7d8_history_result.json"))
    with open(J(a.d8, "run", "history", "ppcr_c6b7d8_epochs.csv"), newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seconds = sorted((float(r["seconds"]), int(r["epoch"])) for r in rows)
    pins = load(J(a.d8, "inputs", "nimbus-frozen.json"))

    # Sleeps: each Kernel-General 1 clock change after resume gives the frozen and the true time.
    sleeps = []
    with open(J(a.d8, "run", "ppcr_c6b7d8_power_events.txt"), encoding="utf-8") as f:
        events = [line.rstrip("\n") for line in f if not line.startswith("#") and line.strip()]
    for line in events:
        m = re.search(r"changed to (\S+?Z) from (\S+?Z)", line)
        if m:
            resumed, frozen = utc(m.group(1)), utc(m.group(2))
            sleeps.append({"clockStoppedAtUTC": frozen.isoformat().replace("+00:00", "Z"),
                           "resumedUTC": resumed.isoformat().replace("+00:00", "Z"),
                           "seconds": round((resumed - frozen).total_seconds(), 1)})
    asleep = sum(s["seconds"] for s in sleeps)

    exits = {}
    for name in ("history_exit.txt", "accumulator_rerun_exit.txt", "c5i_crosscheck_exit.txt"):
        with open(J(a.d8, "run", name), encoding="utf-8") as f:
            exits[name] = f.read().strip()
    first = J(a.d8, "run", "accumulator", "ppcr_c6b7d8_accumulator_result.json")
    rerun = J(a.d8, "run", "accumulator-rerun", "ppcr_c6b7d8_accumulator_result.json")

    dev = {}
    for name in sorted(os.listdir(J(a.d8, "dev"))):
        p = J(a.d8, "dev", name, "ppcr_c6b7d8_history_result.json")
        if os.path.isfile(p):
            r = load(p)
            dev[name] = {k: r.get(k) for k in ("Status", "Range", "FailureCount", "NegativeControl", "Failures")}

    geth_untracked = [line[3:] for line in run(["git", "status", "--porcelain"], cwd=a.geth_src).splitlines()]
    record = {
        "Stage": "C6B7D8",
        "CreatedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Purpose": "Verify the consensus rules, proof of work included, of every header and uncle in the 550 era1 "
                   "archives used by C5I (blocks 0 to 4,505,599), and compare their epoch roots with the Portal "
                   "pre-merge accumulator.",
        "Machine": {"os": platform.platform(), "cpu": cpu_name(), "logicalProcessors": os.cpu_count(),
                    "ramBytes": total_ram_bytes()},
        "Toolchain": {
            "go": run(["go", "version"]),
            "python": sys.version.split()[0],
            "goEthereumSource": {"tag": "v1.10.26", "commit": run(["git", "rev-parse", "HEAD"], cwd=a.geth_src),
                                 "untrackedFiles": geth_untracked,
                                 "note": "The untracked files are C6B7D6 test files (_test.go); go build does not "
                                         "compile test files, so they are not part of the verifier."},
        },
        "Build": {
            "directory": "tool",
            "command": "GOPROXY=off GOSUMDB=off go build -trimpath -o ppcr_c6b7d8_history_check.exe .",
            "executableSha256": history["Tool"]["executableSha256"],
            "rebuildSha256": a.rebuild_sha256,
            "rebuildIdentical": a.rebuild_sha256 == history["Tool"]["executableSha256"],
            "rebuildNote": "Rebuilt from the same sources on the same machine on 2026-12-12; not an independent "
                           "environment.",
        },
        "SourceSha256": {p: sha256_file(J(a.d8, p)) for p in SOURCES},
        "Inputs": {"era1Archives": len(pins["pins"]), "era1Bytes": sum(p[1] for p in pins["pins"]),
                   "era1Source": pins["source"], "pinsFile": "inputs/nimbus-frozen.json",
                   "pinsSha256": sha256_file(J(a.d8, "inputs", "nimbus-frozen.json"))},
        "Commands": [
            {"name": "full run",
             "command": "tool/ppcr_c6b7d8_history_check.exe -era1 <era1 directory> -pins inputs/nimbus-frozen.json "
                        "-out run/history -from 0 -to 549 -workers 20",
             "stdout": "run/history_stdout.txt", "stderr": "run/history_stderr.txt",
             "exitCode": exits["history_exit.txt"], "exitCodeFile": "run/history_exit.txt"},
            {"name": "accumulator check",
             "command": "python -I tool/ppcr_c6b7d8_accumulator_check.py <merge_macc.bin> <constants.rs> "
                        "<header_validator.rs> <historical_hashes_accumulator.ssz> run/history/ppcr_c6b7d8_epochs.csv "
                        "run/accumulator/ppcr_c6b7d8_accumulator_result.json",
             "stdout": "run/accumulator_stdout.txt", "stderr": "run/accumulator_stderr.txt",
             "exitCode": "exit=0 (seen in the working session; not written to a file)", "exitCodeFile": None},
            {"name": "accumulator check, rerun to record the exit code",
             "command": "the same, writing run/accumulator-rerun/ppcr_c6b7d8_accumulator_result.json",
             "stdout": "run/accumulator_rerun_stdout.txt", "stderr": "run/accumulator_rerun_stderr.txt",
             "exitCode": exits["accumulator_rerun_exit.txt"], "exitCodeFile": "run/accumulator_rerun_exit.txt",
             "resultIdenticalToFirstRun": sha256_file(first) == sha256_file(rerun)},
            {"name": "C5I cross-check",
             "command": "python -I tool/ppcr_c6b7d8_c5i_crosscheck.py <ppcr_v24_0c5i_batch8_final_report.json> "
                        "inputs/nimbus-frozen.json run/history/ppcr_c6b7d8_epoch_roots.txt "
                        "run/history/ppcr_c6b7d8_history_result.json run/c5i-crosscheck/ppcr_c6b7d8_c5i_crosscheck.json",
             "stdout": "run/c5i_crosscheck_stdout.txt", "stderr": "run/c5i_crosscheck_stderr.txt",
             "exitCode": exits["c5i_crosscheck_exit.txt"], "exitCodeFile": "run/c5i_crosscheck_exit.txt"},
        ],
        "DevelopmentRuns": dev,
        "Timing": {
            "startedUTC": history["StartedUTC"], "finishedUTC": history["FinishedUTC"],
            "durationSeconds": history["DurationSeconds"], "workers": history["Workers"],
            "systemSleeps": sleeps, "secondsAsleep": round(asleep, 1),
            "secondsComputing": round(history["DurationSeconds"] - asleep, 1),
            "slowestEpochs": [{"epoch": e, "seconds": s} for s, e in seconds[-2:]],
            "medianEpochSeconds": statistics.median(s for s, _ in seconds),
            "powerEvents": "run/ppcr_c6b7d8_power_events.txt",
        },
        "Resources": {
            "estimateAtLaunch": "15 to 25 minutes with 20 workers, from the development runs (1 to 3 seconds per "
                                "archive); stated in the working session before the run",
            "effectOnExistingData": "None. The archives and the pin list are read-only inputs; outputs go to new "
                                    "folders, and both tools refuse to overwrite their outputs.",
            "memory": "Not measured. The engine keeps up to 3 Ethash verification caches in memory "
                      "(CachesInMem 3) and verifies seals with the cache; no full dataset is generated.",
            "directiveNote": "The full run started before the owner's directive of 2026-12-12 asked for resource "
                             "estimates to be documented beforehand; this record documents it afterwards.",
        },
    }
    with open(out_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    print(json.dumps({k: record[k] for k in ("Machine", "Build", "Timing")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
