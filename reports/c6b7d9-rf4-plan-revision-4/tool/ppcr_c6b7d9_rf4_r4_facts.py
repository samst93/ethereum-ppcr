"""Record the facts RF4 plan revision R4 cites: which disks held the earlier databases, how P1B's files were
allocated, and whether Windows' disk and process counters work here without administrator rights.

Read-only: it reads folder times, run records, logs, Windows' disk and device information, and a few counters.
Disk serial numbers are not recorded, and the owner's home folder is replaced by <home>.

Usage: python -I ppcr_c6b7d9_rf4_r4_facts.py --c5i DIR --p1 DIR --p1b DIR --out NEW_FILE.json
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from ctypes import wintypes as w

HOME = re.compile(r"[A-Za-z]:\\+Users\\+[^\\\"'\s]+", re.I)
GIB = 1 << 30


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def redact(s):
    return HOME.sub("<home>", s)


def powershell(cmd):
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", cmd],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    return r.returncode, r.stdout.strip()


def disks():
    code, out = powershell(
        "$ErrorActionPreference='Stop'; $r=@(); foreach($l in 'C','D'){ $n=(Get-Partition -DriveLetter $l).DiskNumber;"
        " $d=Get-PhysicalDisk | Where-Object DeviceId -eq $n; $i=Get-PnpDevice -Class DiskDrive -PresentOnly |"
        " Where-Object FriendlyName -eq $d.FriendlyName | Select-Object -First 1;"
        " $f=(Get-PnpDeviceProperty -InstanceId $i.InstanceId -KeyName DEVPKEY_Device_FirstInstallDate).Data;"
        " $r+=[pscustomobject]@{Volume=$l+':';Model=$d.FriendlyName;MediaType=[string]$d.MediaType;"
        "BusType=[string]$d.BusType;SizeBytes=$d.Size;SpindleSpeed=$d.SpindleSpeed;"
        "FirstInstalledUTC=$f.ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')} }; $r | ConvertTo-Json -Compress")
    rows = json.loads(out) if code == 0 and out else []
    rows = rows if isinstance(rows, list) else [rows]
    for r in rows:
        if r.get("SpindleSpeed") in (0, 4294967295, None):
            r["SpindleSpeed"] = "not reported by Windows"
    return {"method": "Get-Partition, Get-PhysicalDisk and the device's first-install date, read now", "exitCode": code,
            "volumes": rows}


def db_folders(root):
    out = []
    base = os.path.join(root, "db")
    for n in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        p = os.path.join(base, n)
        if os.path.isdir(p):
            out.append({"folder": "db/" + n, "createdUTC": iso(os.stat(p).st_birthtime)})
    return {"root": root.replace("/", "\\"), "folders": out}


def spec_paths(root):
    seen = set()
    runs = os.path.join(root, "runs")
    for n in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        for f in ("spec.json", "launch_record.json"):
            p = os.path.join(runs, n, f)
            if os.path.isfile(p):
                for m in re.finditer(r'"([A-Z]:\\\\[^"]*?db\\\\[^"\\]+)', open(p, encoding="utf-8", errors="replace").read()):
                    seen.add(redact(m.group(1).replace("\\\\", "\\")))
    return sorted(seen)


def p1b_allocation(root):
    runs = os.path.join(root, "runs")
    res = {"runs": 0, "bytesEqualBytesOnDisk": True, "sparseFiles": 0, "largeFiles": 0}
    for n in sorted(os.listdir(runs)):
        p = os.path.join(runs, n, "launch_record.json")
        if not os.path.isfile(p):
            continue
        d = json.load(open(p, encoding="utf-8")).get("DataDirAfter")
        if not d:
            continue
        res["runs"] += 1
        res["bytesEqualBytesOnDisk"] &= d["bytes"] == d["bytesOnDisk"]
        for x in d.get("large", []):
            res["largeFiles"] += 1
            res["sparseFiles"] += bool(x.get("sparse"))
    return res


def c5i_paths(root):
    pat = re.compile(r"database=(\S+)")
    counts, files, drives = {}, [], set()
    for d, dirs, names in os.walk(root):
        dirs[:] = [x for x in dirs if x not in ("isolated-db", "chaindata", "ancient")]
        for n in names:
            if not n.lower().endswith((".log", ".txt")):
                continue
            p = os.path.join(d, n)
            data = open(p, "rb").read()
            hits = pat.findall(data.decode("utf-8", "replace"))
            if hits:
                files.append(hashlib.sha256(data).hexdigest() + "  " + redact(os.path.relpath(p, root)))
                for h in hits:
                    drives.add(h[:2].upper() if h[1:2] == ":" else "?")
                    k = redact(h)
                    counts[k] = counts.get(k, 0) + 1
    files.sort()
    return {"logFiles": len(files), "logFilesDigest": hashlib.sha256("\n".join(files).encode()).hexdigest(),
            "digestOver": "SHA-256 over the sorted lines '<file sha256>  <path under the C5I folder>'",
            "driveLetters": sorted(drives),
            "databaseLines": dict(sorted(counts.items(), key=lambda x: -x[1]))}


def allocated(path):
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.GetCompressedFileSizeW.argtypes = [w.LPCWSTR, ctypes.POINTER(w.DWORD)]
    k.GetCompressedFileSizeW.restype = w.DWORD
    hi = w.DWORD(0)
    ctypes.set_last_error(0)
    lo = k.GetCompressedFileSizeW(path, ctypes.byref(hi))
    if lo == 0xFFFFFFFF and ctypes.get_last_error():
        raise OSError(ctypes.get_last_error(), path)
    return (hi.value << 32) | lo


def arena_now(dbdir):
    n = log = alloc = sparse = 0
    for d, _, names in os.walk(dbdir):
        for f in names:
            p = os.path.join(d, f)
            st = os.stat(p)
            if f.startswith(("arena_", "small_arena_")) and st.st_size == GIB:
                n += 1
                log += st.st_size
                alloc += allocated(p)
                sparse += bool(st.st_file_attributes & 0x200)
    return {"database": "db/c0 after its three restarts (RF1a to RF1c)", "arenaFiles1GiB": n, "logicalBytes": log,
            "allocatedBytes": alloc, "sparse": sparse}


def counters():
    pdh = ctypes.WinDLL("pdh")
    q = w.HANDLE()
    names = [r"\PhysicalDisk(_Total)\Avg. Disk sec/Read", r"\PhysicalDisk(_Total)\Avg. Disk sec/Write",
             r"\PhysicalDisk(_Total)\Current Disk Queue Length", r"\PhysicalDisk(_Total)\Disk Read Bytes/sec",
             r"\PhysicalDisk(_Total)\Disk Write Bytes/sec", r"\Processor(_Total)\% Processor Time"]
    pdh.PdhAddEnglishCounterW.argtypes = [w.HANDLE, w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(w.HANDLE)]
    added = []
    if pdh.PdhOpenQueryW(None, 0, ctypes.byref(q)) == 0:
        for n in names:
            h = w.HANDLE()
            if pdh.PdhAddEnglishCounterW(q, n, 0, ctypes.byref(h)) == 0:
                added.append(n)
        pdh.PdhCollectQueryData(q)
        pdh.PdhCloseQuery(q)

    class IO(ctypes.Structure):
        _fields_ = [(x, ctypes.c_ulonglong) for x in ("ReadOps", "WriteOps", "OtherOps", "ReadBytes", "WriteBytes",
                                                      "OtherBytes")]
    k = ctypes.WinDLL("kernel32")
    k.GetCurrentProcess.restype = w.HANDLE
    k.GetProcessIoCounters.argtypes = [w.HANDLE, ctypes.POINTER(IO)]
    io_ok = bool(k.GetProcessIoCounters(k.GetCurrentProcess(), ctypes.byref(IO())))
    return {"performanceCountersAdded": added, "processIoCounters": io_ok,
            "administrator": bool(ctypes.windll.shell32.IsUserAnAdmin())}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--c5i", "--p1", "--p1b", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    rec = {
        "Stage": "C6B7D9 RF4 plan revision R4: facts record",
        "RecordedUTC": iso(time.time()),
        "Tool": {"file": os.path.basename(__file__), "sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()},
        "Python": sys.version.split()[0],
        "Units": {"GB": 10 ** 9, "GiB": GIB},
        "DisksNow": disks(),
        "NethermindRuns": {
            "P1": {**db_folders(a.p1), "databasePathsInRunRecords": spec_paths(a.p1)},
            "P1B": {**db_folders(a.p1b), "databasePathsInRunRecords": spec_paths(a.p1b),
                    "allocationInLaunchRecords": p1b_allocation(a.p1b)}},
        "GethC5I": c5i_paths(a.c5i),
        "ArenaFilesNow": arena_now(os.path.join(a.p1b, "db", "c0")),
        "FirstRestartReserve": {"arenaFiles": 25, "bytesEach": GIB, "bytes": 25 * GIB,
                                "source": "P1B (DEF-28): the first restart added 25 arena files of 1 GiB"},
        "CountersWithoutInstallation": counters(),
    }
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(json.dumps(rec, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
