"""Offline test of ppcr_c6b7d9_pilot_sequence.py with the stand-in node (no Nethermind).

Case 1: A exits by itself, so its follow-up Aq must run, then B. Expected: SEQUENCE_DONE, runs A, Aq, B.
Case 2: C's spec points at a missing executable, so the launcher fails. Expected: the sequence stops after C and
        D does not run.
Plan revision 3 (the second network watcher's files):
Case 3: E's stand-in writes the stop file when it is stopped. Expected: the sequence stops after E; F does not run.
Case 4: the heartbeat file does not exist. Expected: nothing runs.
Case 5: a heartbeat kept fresh by this test. Expected: H and I run, SEQUENCE_DONE.
Case 6: the heartbeat is 60 seconds old. Expected: nothing runs.

Usage: python -I ppcr_c6b7d9_pilot_sequence_test.py --expected EXPECTED.json --out NEW_DIR
"""
import argparse
import json
import os
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def spec(root, name, target, node_args, expected, exe=None, marker=None):
    p = free_port()
    return {"name": name, "note": "sequencer test", "exe": exe or sys.executable,
            "args": ["-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_dummy_node.py"), "--port", str(p),
                     "--marker", marker or os.path.join(root, "marker-%s.txt" % name)] + node_args,
            "runDir": os.path.join(root, "runs", name), "rpcUrl": "http://127.0.0.1:%d" % p, "expected": expected,
            "target": target, "stableSeconds": 6, "startupSeconds": 30, "timeoutSeconds": 60, "stopTimeoutSeconds": 10,
            "checks": []}


def run_case(root, names, specs, extra=()):
    for d in ("specs", "runs", "logs"):
        os.makedirs(os.path.join(root, d), exist_ok=True)
    for s in specs:
        with open(os.path.join(root, "specs", s["name"] + ".json"), "x", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_sequence.py"), "--specs",
                        os.path.join(root, "specs"), "--runs", os.path.join(root, "runs"), "--logs",
                        os.path.join(root, "logs"), "--names", ",".join(names), "--out", os.path.join(root, "sequence.json")] + list(extra),
                       capture_output=True, text=True)
    seq = json.load(open(os.path.join(root, "sequence.json"), encoding="utf-8"))
    return p.returncode, seq


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--expected", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=False)
    results = {}
    r1 = os.path.join(out, "case1")
    code, seq = run_case(r1, ["A", "B"], [spec(r1, "A", 1000, ["--exit-at", "10"], a.expected),
                                          spec(r1, "Aq", 5, [], a.expected), spec(r1, "B", 8, [], a.expected)])
    ran = [e["name"] for e in seq["Runs"]]
    results["case1-followup"] = {"ok": code == 0 and ran == ["A", "Aq", "B"] and seq["StoppedEarly"] is None
                                 and seq["Runs"][0]["wait"]["reason"] == "process exited by itself",
                                 "exit": code, "ran": ran, "stopped": seq["StoppedEarly"]}
    r2 = os.path.join(out, "case2")
    code, seq = run_case(r2, ["C", "D"], [spec(r2, "C", 5, [], a.expected, exe=os.path.join(r2, "missing.exe")),
                                          spec(r2, "D", 5, [], a.expected)])
    ran = [e["name"] for e in seq["Runs"]]
    results["case2-launcher-failure-stops"] = {"ok": code == 2 and ran == ["C"] and "launcher exit code" in (seq["StoppedEarly"] or ""),
                                               "exit": code, "ran": ran, "stopped": seq["StoppedEarly"]}
    r3 = os.path.join(out, "case3")
    stop = os.path.join(r3, "stop.json")
    code, seq = run_case(r3, ["E", "F"], [spec(r3, "E", 5, [], a.expected, marker=stop), spec(r3, "F", 5, [], a.expected)],
                         ["--stop-file", stop])
    ran = [e["name"] for e in seq["Runs"]]
    results["case3-stop-file-after-run"] = {"ok": code == 2 and ran == ["E"] and "stop file present" in (seq["StoppedEarly"] or "")
                                            and "(after E)" in seq["StoppedEarly"], "exit": code, "ran": ran,
                                            "stopped": seq["StoppedEarly"]}
    r4 = os.path.join(out, "case4")
    code, seq = run_case(r4, ["G"], [spec(r4, "G", 5, [], a.expected)], ["--heartbeat", os.path.join(r4, "heartbeat.txt")])
    ran = [e["name"] for e in seq["Runs"]]
    results["case4-heartbeat-missing"] = {"ok": code == 2 and ran == [] and "heartbeat missing" in (seq["StoppedEarly"] or ""),
                                          "exit": code, "ran": ran, "stopped": seq["StoppedEarly"]}
    r5 = os.path.join(out, "case5")
    os.makedirs(r5)
    hb, done = os.path.join(r5, "heartbeat.txt"), threading.Event()

    def beat():
        while not done.is_set():
            with open(hb, "w") as f:
                f.write("test\n")
            time.sleep(1.0)
    th = threading.Thread(target=beat, daemon=True)
    th.start()
    time.sleep(0.5)
    code, seq = run_case(r5, ["H", "I"], [spec(r5, "H", 5, [], a.expected), spec(r5, "I", 5, [], a.expected)],
                         ["--heartbeat", hb, "--stop-file", os.path.join(r5, "stop.json")])
    done.set()
    th.join()
    ran = [e["name"] for e in seq["Runs"]]
    results["case5-heartbeat-fresh"] = {"ok": code == 0 and ran == ["H", "I"] and seq["StoppedEarly"] is None,
                                        "exit": code, "ran": ran, "stopped": seq["StoppedEarly"]}
    r6 = os.path.join(out, "case6")
    os.makedirs(r6)
    old = os.path.join(r6, "heartbeat.txt")
    open(old, "w").close()
    os.utime(old, (time.time() - 60, time.time() - 60))
    code, seq = run_case(r6, ["J"], [spec(r6, "J", 5, [], a.expected)], ["--heartbeat", old])
    ran = [e["name"] for e in seq["Runs"]]
    results["case6-heartbeat-stale"] = {"ok": code == 2 and ran == [] and "s old" in (seq["StoppedEarly"] or ""),
                                        "exit": code, "ran": ran, "stopped": seq["StoppedEarly"]}
    status = "PASS_SEQUENCE_TEST" if all(r["ok"] for r in results.values()) else "FAIL"
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), offline test of the run sequencer", "Cases": results, "Status": status}
    with open(os.path.join(out, "ppcr_c6b7d9_pilot_sequence_test.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    for k, v in results.items():
        print(k, "OK" if v["ok"] else "FAILED", v)
    print(status)
    return 0 if status.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
