"""Test of ppcr_c6b7d9_p1b_launch.py with the stand-in node (ppcr_c6b7d9_p1b_dummy_node.py); the client is not run.

Cases:
  normal     gate off: the target is reached, the node is stopped with a console Ctrl+C; T2's variable reaches the
             node with the spec's folder; the node is in the job object; the data folder listing names a large
             file with its size on disk and leaves out the keystore folder.
  t2missing  no bundleExtractDir: refused with exit code 4, the node not started.
  t2relative a relative bundleExtractDir: refused with exit code 4, the node not started.
  gatereal   the real gate on this computer, which is online: refused with exit code 5, the node not started.
  breach     a gate stand-in that fails 4 s after the start: the node is terminated at once, no graceful stop.
  datacap    the node writes 30 MB into a data folder capped at 10 MB: the wait ends at the cap, graceful stop.
  jobkill    the launcher itself is terminated while the node runs: the job object terminates the node.
  interrupt  a console Ctrl+C reaches the launcher (in its own console): the node is terminated, the record says so.
  capbytes   --cap-bytes smaller than the spec's cap (the sequencer's RF3 share): the node stops at the smaller cap.
  freefloor  a free-space floor above the drive's free space: the node is stopped gracefully at the first reading.

Usage: python -I ppcr_c6b7d9_p1b_launch_test.py --root NEW_DIR --out NEW_FILE.json
"""
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
K32 = ctypes.WinDLL("kernel32", use_last_error=True)
K32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
K32.OpenProcess.restype = wintypes.HANDLE
K32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
K32.WaitForSingleObject.restype = wintypes.DWORD
K32.CloseHandle.argtypes = [wintypes.HANDLE]


def alive(pid, wait_ms=0):
    """True if the process still runs after waiting up to wait_ms for it to end."""
    h = K32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
    if not h:
        return False
    try:
        return K32.WaitForSingleObject(h, wait_ms) != 0
    finally:
        K32.CloseHandle(h)


def spec_for(root, case, port, extra_node=(), **kw):
    d = os.path.join(root, case)
    os.makedirs(d)
    node = [os.path.join(HERE, "ppcr_c6b7d9_p1b_dummy_node.py"), "--port", str(port), "--marker",
            os.path.join(d, "marker.txt"), "--env-out", os.path.join(d, "env.json"), "--pid-out",
            os.path.join(d, "pid.txt")] + list(extra_node)
    s = {"name": case, "exe": sys.executable, "args": ["-I"] + node, "runDir": os.path.join(d, "run"),
         "dataDir": os.path.join(d, "data"), "rpcUrl": "http://127.0.0.1:%d" % port, "expected": "unused",
         "target": 100, "stableSeconds": 30, "startupSeconds": 30, "timeoutSeconds": 120, "stopTimeoutSeconds": 20,
         "checks": [], "bundleExtractDir": os.path.join(d, "bundle"), "gate": "off"}
    s.update(kw)
    for k in [k for k, v in s.items() if v is None]:
        del s[k]
    os.makedirs(s["dataDir"], exist_ok=True)
    p = os.path.join(d, "spec.json")
    with open(p, "x", encoding="utf-8") as f:
        json.dump(s, f, indent=1)
    return d, p


def launch(spec_path, *extra):
    return subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_launch.py"), "--spec", spec_path]
                          + list(extra), capture_output=True)


def record(d):
    p = os.path.join(d, "run", "launch_record.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    a.root = os.path.abspath(a.root)
    os.makedirs(a.root, exist_ok=False)
    results = {}

    def t(name, ok, detail=None):
        results[name] = {"pass": bool(ok), "detail": detail}

    # normal
    d, sp = spec_for(a.root, "normal", 18601, ["--rate", "50"])
    data = os.path.join(d, "data")
    os.makedirs(os.path.join(data, "keystore"))
    with open(os.path.join(data, "keystore", "node.key.plain"), "w") as f:
        f.write("not a real key\n")
    os.makedirs(os.path.join(data, "nethermind_db", "x", "persistedSnapshot", "arena"))
    with open(os.path.join(data, "nethermind_db", "x", "persistedSnapshot", "arena", "arena_0000.bin"), "wb") as f:
        f.truncate(40 << 20)
    p = launch(sp)
    r = record(d)
    env = json.load(open(os.path.join(d, "env.json"))) if os.path.exists(os.path.join(d, "env.json")) else {}
    t("normal:exit0", p.returncode == 0, p.stderr.decode()[-300:])
    t("normal:targetReached", r and r.get("WaitEnded", {}).get("reason") == "target reached", r and r["WaitEnded"])
    t("normal:gracefulStop", r and r["Stop"]["method"] == "console Ctrl+C" and
      open(os.path.join(d, "marker.txt")).read().strip() == "graceful")
    t("normal:t2VariableReachedNode", env.get("DOTNET_BUNDLE_EXTRACT_BASE_DIR") == os.path.join(d, "bundle"), env)
    t("normal:t2Recorded", r and r["BundleExtract"]["setBy"] == "the launcher (T2)" and
      "DOTNET_BUNDLE_EXTRACT_BASE_DIR" in r["DotnetEnvironmentPresent"])
    t("normal:job", r and r["Job"]["assigned"] is True, r and r["Job"])
    listing = (r or {}).get("DataDirAfter") or {}
    names = [x["file"] for x in listing.get("large", [])]
    t("normal:arenaListed", names == ["nethermind_db/x/persistedSnapshot/arena/arena_0000.bin"] and
      listing.get("arenaFiles") == 1 and listing["large"][0]["bytes"] == 40 << 20 and
      listing["large"][0]["bytesOnDisk"] is not None, listing.get("large"))
    t("normal:keystoreNotListed", "keystore" not in json.dumps(listing.get("byFolder", {})) and
      listing.get("keystore") == "not read, not listed", listing.get("byFolder"))

    # t2missing / t2relative
    for case, port, bdir in (("t2missing", 18602, None), ("t2relative", 18603, "relative\\bundle")):
        d, sp = spec_for(a.root, case, port, ["--rate", "50"], bundleExtractDir=bdir)
        p = launch(sp)
        r = record(d)
        t("%s:exit4" % case, p.returncode == 4, p.returncode)
        t("%s:notStarted" % case, not os.path.exists(os.path.join(d, "pid.txt")) and r and r["StartedUTC"] is None
          and r["Refused"].startswith("T2"), r and r.get("Refused"))

    # gatereal
    d, sp = spec_for(a.root, "gatereal", 18604, ["--rate", "50"], gate="required")
    p = launch(sp)
    r = record(d)
    t("gatereal:exit5", p.returncode == 5, p.returncode)
    t("gatereal:notStarted", not os.path.exists(os.path.join(d, "pid.txt")) and r and
      r["Containment"]["beforeStart"]["passed"] is False, r and r["Containment"].get("beforeStart", {}).get("failures"))

    # breach
    d, sp = spec_for(a.root, "breach", 18605, ["--rate", "1"], gate="required", target=100000,
                     gateSimulation={"failAfterSeconds": 4})
    p = launch(sp)
    r = record(d)
    pid = int(open(os.path.join(d, "pid.txt")).read()) if os.path.exists(os.path.join(d, "pid.txt")) else None
    t("breach:exit0", p.returncode == 0, p.stderr.decode()[-300:])
    t("breach:waitReason", r and r.get("WaitEnded", {}).get("reason") == "containment check failed during the run", r and r["WaitEnded"])
    t("breach:terminatedAtOnce", r and r["Stop"]["method"].startswith("terminated at once") and
      not os.path.exists(os.path.join(d, "marker.txt")), r and r["Stop"])
    t("breach:recorded", r and r["Containment"]["breach"] and r["Containment"]["breach"]["confirmation"]["passed"] is False)
    t("breach:nodeGone", pid is not None and not alive(pid, 2000))

    # datacap
    d, sp = spec_for(a.root, "datacap", 18606, ["--rate", "1", "--grow-bytes", "30000000"], target=100000,
                     dataDirCapBytes=10000000)
    spec = json.load(open(sp))
    spec["args"] += ["--grow-dir", spec["dataDir"]]
    os.remove(sp)
    with open(sp, "x") as f:
        json.dump(spec, f)
    p = launch(sp)
    r = record(d)
    t("datacap:waitReason", r and r.get("WaitEnded", {}).get("reason").startswith("data folder cap"), r and r["WaitEnded"])
    t("datacap:gracefulStop", r and r["Stop"]["method"] == "console Ctrl+C" and os.path.exists(os.path.join(d, "marker.txt")))

    # jobkill
    d, sp = spec_for(a.root, "jobkill", 18607, ["--rate", "1"], target=100000)
    lp = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_launch.py"), "--spec", sp],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    t0 = time.time()
    while not os.path.exists(os.path.join(d, "pid.txt")) and time.time() - t0 < 20:
        time.sleep(0.2)
    time.sleep(1.0)
    pid = int(open(os.path.join(d, "pid.txt")).read()) if os.path.exists(os.path.join(d, "pid.txt")) else None
    was_alive = pid is not None and alive(pid)
    lp.kill()
    lp.wait(timeout=10)
    t("jobkill:nodeEndsWithLauncher", was_alive and not alive(pid, 5000), {"pid": pid, "wasAlive": was_alive})

    # interrupt
    d, sp = spec_for(a.root, "interrupt", 18608, ["--rate", "1"], target=100000)
    lp = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_launch.py"), "--spec", sp],
                          creationflags=subprocess.CREATE_NEW_CONSOLE)
    t0 = time.time()
    while not os.path.exists(os.path.join(d, "pid.txt")) and time.time() - t0 < 20:
        time.sleep(0.2)
    time.sleep(3.0)
    pid = int(open(os.path.join(d, "pid.txt")).read()) if os.path.exists(os.path.join(d, "pid.txt")) else None
    h = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py"), str(lp.pid)],
                       capture_output=True, creationflags=subprocess.DETACHED_PROCESS)
    try:
        lp.wait(timeout=60)
    except subprocess.TimeoutExpired:
        lp.kill()
    r = record(d)
    t("interrupt:recorded", r and r.get("WaitEnded", {}).get("reason") == "operator interrupt" and
      r["Stop"]["method"].startswith("terminated at once: operator interrupt"), r and (r["WaitEnded"], r["Stop"]))
    t("interrupt:nodeGone", pid is not None and not alive(pid, 3000) and not os.path.exists(os.path.join(d, "marker.txt")),
      {"helperExit": h.returncode})

    # capbytes
    d, sp = spec_for(a.root, "capbytes", 18609, ["--rate", "1", "--grow-bytes", "30000000"], target=100000,
                     dataDirCapBytes=10 ** 9)
    spec = json.load(open(sp))
    spec["args"] += ["--grow-dir", spec["dataDir"]]
    os.remove(sp)
    with open(sp, "x") as f:
        json.dump(spec, f)
    p = launch(sp, "--cap-bytes", "10000000")
    r = record(d)
    t("capbytes:stoppedAtSmallerCap", r and r.get("WaitEnded", {}).get("reason", "").startswith(
      "data folder cap (10000000 bytes, from the RF3 total cap) passed") and r["DataDirCap"]["fromTotalCap"] is True,
      r and (r.get("WaitEnded"), r.get("DataDirCap")))
    t("capbytes:gracefulStop", r and r["Stop"]["method"] == "console Ctrl+C" and os.path.exists(os.path.join(d, "marker.txt")))

    # freefloor
    d, sp = spec_for(a.root, "freefloor", 18610, ["--rate", "1"], target=100000, freeFloorBytes=10 ** 15)
    p = launch(sp)
    r = record(d)
    t("freefloor:stopped", r and r.get("WaitEnded", {}).get("reason", "").startswith(
      "free disk space below the floor (1000000000000000 bytes)") and r["WaitEnded"]["seconds"] < 30,
      r and r.get("WaitEnded"))
    t("freefloor:gracefulStop", r and r["Stop"]["method"] == "console Ctrl+C" and os.path.exists(os.path.join(d, "marker.txt")))

    ok = all(x["pass"] for x in results.values())
    out = {"Test": "ppcr_c6b7d9_p1b_launch_test.py", "Results": results, "Status": "PASS" if ok else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(out["Status"], "%d/%d" % (sum(x["pass"] for x in results.values()), len(results)))
    for k, x in results.items():
        if not x["pass"]:
            print("  FAIL", k, x["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
