"""Test the pilot launcher offline with the stand-in node, in four scenarios:
  graceful  the head reaches the target; a console Ctrl+C stops the node, which exits 0 and writes its marker;
  stall     the head stops below the target; the launcher stops waiting after stableSeconds, then stops it;
  forced    the node ignores Ctrl+C; the launcher terminates it after stopTimeoutSeconds and says so;
  selfexit  the node exits by itself before the target; the launcher records that and skips the checks.
Every scenario must also record a peak working set, sockets on loopback only, and a power-event query.

Usage: python -I ppcr_c6b7d9_pilot_launch_test.py --expected EXPECTED.json --out DIR
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    a.out = os.path.abspath(a.out)  # the node runs in its own folder, so every path it gets must be absolute
    a.expected = os.path.abspath(a.expected)
    os.makedirs(a.out, exist_ok=False)
    scenarios = {
        "graceful": ({"target": 20}, [], "target reached", False, True),
        "stall": ({"target": 100, "stableSeconds": 6}, ["--stall-at", "10"], "head unchanged", False, True),
        "forced": ({"target": 10, "stopTimeoutSeconds": 5}, ["--ignore-ctrl-c"], "target reached", True, False),
        "selfexit": ({"target": 1000}, ["--exit-at", "10"], "process exited by itself", False, False),
    }
    results, failures = {}, []
    # The specs hold full paths, so they go to a temporary folder; each run folder keeps a copy with <home>.
    tmp = tempfile.mkdtemp(prefix="ppcr-launch-spec-")
    for name, (extra, node_args, reason, forced, marker_expected) in scenarios.items():
        port = free_port()
        marker = os.path.join(a.out, name + "-marker.txt")
        spec = dict({"name": "launcher-test-" + name, "exe": sys.executable,
                     "args": ["-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_dummy_node.py"), "--port", str(port),
                              "--marker", marker] + node_args,
                     "runDir": os.path.join(a.out, name), "rpcUrl": "http://127.0.0.1:%d" % port,
                     "expected": a.expected, "stableSeconds": 30, "startupSeconds": 60, "timeoutSeconds": 120,
                     "stopTimeoutSeconds": 30, "checks": []}, **extra)
        spec_path = os.path.join(tmp, name + "-spec.json")
        with open(spec_path, "x", encoding="utf-8") as f:
            json.dump(spec, f, indent=2)
        t = time.time()
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_launch.py"), "--spec", spec_path],
                           capture_output=True)
        rec = json.load(open(os.path.join(spec["runDir"], "launch_record.json"), encoding="utf-8"))
        got = {"launcherExit": p.returncode, "reason": rec["WaitEnded"]["reason"], "stop": rec["Stop"],
               "exitCode": rec["ExitCode"], "marker": os.path.exists(marker), "peakWorkingSet": rec["PeakWorkingSetBytes"],
               "nonLoopback": rec["Network"]["nonLoopbackRemotes"], "netSamples": rec["Network"]["samples"],
               "tcp": rec["Network"]["tcp"][:4], "powerQueryExit": rec["PowerEvents"].get("exitCode"),
               "powerEvents": len(rec["PowerEvents"].get("events", [])), "seconds": round(time.time() - t, 1),
               "logLines": rec["Log"]["lines"]}
        results[name] = got
        ok = (p.returncode == 0 and got["reason"].startswith(reason) and bool(rec["Stop"].get("forced")) == forced
              and got["marker"] == marker_expected and got["peakWorkingSet"] > 0 and not got["nonLoopback"]
              and got["powerQueryExit"] == 0)
        if name in ("graceful", "stall"):
            ok = ok and got["exitCode"] == 0 and rec["Stop"]["method"] == "console Ctrl+C"
        if name == "selfexit":
            ok = ok and got["exitCode"] == 0 and rec["Stop"]["method"].startswith("none needed")
        if not ok:
            failures.append(name)
        print(name, "OK" if ok else "FAIL", json.dumps(got), flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), launcher test with the stand-in node", "Scenarios": results,
           "Failures": failures, "Status": "PASS_LAUNCHER_TEST" if not failures else "FAIL"}
    with open(os.path.join(a.out, "ppcr_c6b7d9_pilot_launch_test.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"])
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
