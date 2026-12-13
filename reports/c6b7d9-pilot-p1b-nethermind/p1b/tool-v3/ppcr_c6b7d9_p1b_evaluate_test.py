"""Test of ppcr_c6b7d9_p1b_evaluate.py on synthetic P1B records (no node is run).

A complete, contained set of records is built, then each scenario changes one thing and the evaluator's verdicts
are compared with the ones the acceptance criteria require.

Usage: python -I ppcr_c6b7d9_p1b_evaluate_test.py --root NEW_DIR --out NEW_FILE.json
"""
import argparse
import copy
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
T0 = 1797200000
GATE_MODE = "ppcr_c6b7d9_p1b_gate.py, checks that send nothing"
PATTERN_LINES = {"P1B-N1": "Era checksum mismatch for mainnet-00000-5ec1ffb8.era1",
                 "P1B-N2": "Accumulator not trusted for epoch 0",
                 "P1B-N4": "Invalid block 8191: state root mismatch",
                 "P1B-N5": "Invalid block 1: invalid difficulty"}
HEADS = {"P1B-C0": 8191, "P1B-N1": 0, "P1B-N2": 0, "P1B-N3": 8190, "P1B-N4": 8190, "P1B-N5": 0, "P1B-N6": 49151,
         "P1B-RF1a": 8191, "P1B-RF1b": 8191, "P1B-RF1c": 8191, "P1B-RF2": 8191, "P1B-RF2r": 8191}
HW = [{"ifIndex": 9, "name": "Wi-Fi", "status": "down", "outOctets": 7000, "outUcastPkts": 90, "outNUcastPkts": 4},
      {"ifIndex": 20, "name": "Ethernet", "status": "down", "outOctets": 0, "outUcastPkts": 0, "outNUcastPkts": 0}]
DATA = {"P1B-C0": "c0", "P1B-RF1a": "c0", "P1B-RF1b": "c0", "P1B-RF1c": "c0", "P1B-RF2": "rf2", "P1B-RF2r": "rf2"}


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def base():
    """{relative path: content} of a complete contained P1B."""
    files, t = {}, T0 + 100
    order = list(HEADS)
    for name in order:
        head = HEADS[name]
        target = 49151 if name == "P1B-N6" else 8191
        rec = {"Run": name, "Spec": {"dataDir": "D:/p1b/db/%s" % DATA.get(name, name[4:].lower()),
                                     "bundleExtractDir": "D:/p1b/dotnet-extract"},
               "StartedUTC": utc(t), "FinishedUTC": utc(t + 200),
               "WaitEnded": {"reason": "target reached" if head == target else "head unchanged for 90 s", "head": head},
               "HeadTimeline": [[10.0, 0], [100.0, head]], "ExitCode": 130, "Stop": {"method": "console Ctrl+C"},
               "Containment": {"mode": GATE_MODE, "beforeStart": {"passed": True, "hardwareCounters": HW}, "breach": None,
                               "afterStop": {"passed": True, "hardwareCounters": HW}, "firstReadingsFailed": 0},
               "Network": {"nonLoopbackRemotes": []},
               "BundleExtract": {"DOTNET_BUNDLE_EXTRACT_BASE_DIR": "D:/p1b/dotnet-extract"},
               "DotnetEnvironmentPresent": ["DOTNET_BUNDLE_EXTRACT_BASE_DIR"],
               "DataDirAfter": {"bytes": 2190000000, "bytesOnDisk": 2190000000, "arenaFiles": 2,
                                "large": [{"file": "x/arena/arena_0000.bin", "bytes": 1 << 30, "bytesOnDisk": 1 << 30, "sparse": False}]},
               "PeakWorkingSetBytes": 1300000000, "Seconds": 200}
        rec["Pid"] = 4200 + order.index(name)
        files["runs/%s/launch_record.json" % name] = rec
        files["runs/%s/stdout.txt" % name] = "started\n" + (PATTERN_LINES.get(name, "") + "\n") + "stopped\n"
        if name in ("P1B-C0",) or name.startswith("P1B-RF"):
            files["runs/%s/check-main.json" % name] = {"status": "PASS", "head": 8191,
                                                       "checkpoints": [{"block": 0}, {"block": 8191}]}
        else:
            obs = {"status": "PASS", "checks": {"genesisHash": True}, "head": head, "receiptSamples": []}
            if name == "P1B-N6":
                obs["receiptSamples"] = [{"block": 46147, "transactions": [
                    {"hash": "0x5c504ed432cb51138bcf09aa5e8a410dd4a1e204ef84bfed1be16dfba1b22060",
                     "returned": {"cumulativeGasUsed": "0x5208"}}]}]
            files["runs/%s/check-observe.json" % name] = obs
        files["logs/gate-before-%s.json" % name] = {"passed": True, "hardwareCounters": HW}
        files["logs/gate-after-%s.json" % name] = {"passed": True, "hardwareCounters": HW}
        t += 300
    files["p1runs/P1-R1/launch_record.json"] = {"Run": "P1-R1"}
    files["p1runs/P1-R1/stdout.txt"] = "imported 8191 blocks\n"
    files["runner/runner_record.json"] = {
        "TestMode": False, "Status": "SEQUENCE_DONE", "ActiveCheck": True,
        "Preflight": {"problems": [], "tools": {"files": 20, "problems": [], "runnerListed": True},
                      "toolSums": {"sha256": "ab", "expected": "ab"}},
        "Waiting": {"established": True, "atUTC": utc(T0 + 50), "fullCheck": {"passed": True, "hardwareCounters": HW}},
        "FinalGate": {"passed": True, "hardwareCounters": HW},
        "TempNetBefore": {"exists": True, "folders": {"nethermind/x": {"files": 597}}},
        "TempNetAfter": {"exists": True, "folders": {"nethermind/x": {"files": 597}}}}
    files["runner/sequence.json"] = {"Runs": [{"name": n} for n in order], "StoppedEarly": None, "RunsStarted": 12,
                                     "FollowupsStarted": 0}
    files["runner/netwatch/watch/netwatch_summary.json"] = {"Status": "NO_FINDINGS", "Readings": 15000, "Errors": 0}
    files["runner/netwatch/watch/netwatch_events.jsonl"] = [
        {"kind": "start", "utc": utc(T0 + 60), "epoch": T0 + 60}, {"kind": "end", "utc": utc(t + 60), "epoch": t + 60,
                                                                    "reason": "until-file present"}]
    return files


def finding(entry, pid, at, rules):
    return {"kind": "finding", "pid": pid, "entry": entry, "rules": rules, "utc": utc(at), "epoch": at}


def write(root, files):
    for rel, content in files.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "x", encoding="utf-8", newline="\n") as f:
            if rel.endswith(".jsonl"):
                f.write("".join(json.dumps(e) + "\n" for e in content))
            elif rel.endswith(".json"):
                json.dump(content, f)
            else:
                f.write(content)


def rec(files, name):
    return files["runs/%s/launch_record.json" % name]


def scenarios():
    s = {}

    def add(name, expect, fn=None):
        f = copy.deepcopy(base())
        if fn:
            fn(f)
        s[name] = (f, expect)

    add("good", {"P1BVerdict": "PASS_P1B", "ContainmentVerdict": "CONTAINED", "P1B-N3": "REJECTED",
                 "P1B-N6": "ACCEPTED_NODE_RECEIPT", "Resources": "MEASURED", "P1B-N1": "REJECTED_AS_EXPECTED"})
    add("breach", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: rec(f, "P1B-N4")["Containment"].update(breach={"atSeconds": 50}))
    n2 = T0 + 100 + 2 * 300 + 20
    add("established", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: f["runner/netwatch/watch/netwatch_events.jsonl"].insert(1, finding(
            "tcp6 <own-address>:50000 -> [2607:f2d8:1:3c::4]:443 ESTABLISHED", 4202, n2, ["open connection"])))
    add("attempt", {"P1BVerdict": "PASS_P1B", "ContainmentVerdict": "CONTAINED", "clientFindings": 1},
        lambda f: f["runner/netwatch/watch/netwatch_events.jsonl"].insert(1, finding(
            "tcp4 0.0.0.0:50001 -> 5.9.17.229:443 SYN_SENT", 4202, n2, ["open connection", "lookup service"])))
    add("timewait", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: f["runner/netwatch/watch/netwatch_events.jsonl"].insert(1, finding(
            "tcp6 <own-address>:50002 -> [2607:f2d8:1:3c::4]:443 TIME_WAIT", 0, n2, ["closed connection on a node port"])))
    add("netstatEstablished", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: rec(f, "P1B-N5")["Network"].update(nonLoopbackRemotes=["tcp 0.0.0.0:1 -> 5.9.17.229:443 ESTABLISHED"]))
    add("n6rejected", {"P1BVerdict": "PASS_P1B", "P1B-N6": "REJECTED_BY_IMPORT"},
        lambda f: (rec(f, "P1B-N6").update(WaitEnded={"reason": "head unchanged for 120 s", "head": 46146},
                                           HeadTimeline=[[10.0, 0], [900.0, 46146]]),
                   f["runs/P1B-N6/check-observe.json"].update(receiptSamples=[])))
    add("n6archive", {"P1BVerdict": "PASS_P1B", "P1B-N6": "ACCEPTED_ARCHIVE_RECEIPT"},
        lambda f: f["runs/P1B-N6/check-observe.json"]["receiptSamples"][0]["transactions"][0]["returned"].update(
            cumulativeGasUsed="0x5209"))
    add("n6inconclusive", {"P1BVerdict": "PARTIAL", "P1B-N6": "INCONCLUSIVE"},
        lambda f: rec(f, "P1B-N6").update(WaitEnded={"reason": "head unchanged for 120 s", "head": 30000},
                                          HeadTimeline=[[10.0, 30000]]))
    add("n3accepted", {"P1BVerdict": "PASS_P1B", "P1B-N3": "ACCEPTED"},
        lambda f: rec(f, "P1B-N3").update(WaitEnded={"reason": "target reached", "head": 8191}))
    add("notRejected", {"P1BVerdict": "FAIL", "P1B-N1": "NOT_REJECTED"},
        lambda f: rec(f, "P1B-N1").update(WaitEnded={"reason": "target reached", "head": 8191},
                                          HeadTimeline=[[10.0, 8191]]))
    add("noReason", {"P1BVerdict": "PARTIAL", "P1B-N4": "REJECTED_REASON_UNCONFIRMED"},
        lambda f: f.update({"runs/P1B-N4/stdout.txt": "started\nstopped\n"}))
    add("patternInControl", {"P1BVerdict": "PARTIAL", "P1B-N2": "REJECTED_REASON_UNCONFIRMED"},
        lambda f: f.update({"p1runs/P1-R1/stdout.txt": "Accumulator not trusted for epoch 3\n"}))
    add("notEstablished", {"P1BVerdict": "NOT_STARTED", "ContainmentVerdict": "NOT_ESTABLISHED"},
        lambda f: f["runner/runner_record.json"].update(Waiting={"established": False}))
    add("testMode", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: f["runner/runner_record.json"].update(TestMode=True))
    add("sequencerGate", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: f.update({"logs/gate-after-P1B-N3.json": {"passed": False}}))
    add("missing", {"P1BVerdict": "INCOMPLETE", "P1B-N2": "NOT_RUN"},
        lambda f: [f.pop(k) for k in [k for k in f if k.startswith("runs/P1B-N2/")]])

    def followup(f):
        rec(f, "P1B-N1")["WaitEnded"] = {"reason": "process exited by itself", "head": 0}
        q = copy.deepcopy(rec(f, "P1B-N1"))
        q.update(Run="P1B-N1q", WaitEnded={"reason": "head unchanged for 60 s", "head": 0})
        f["runs/P1B-N1q/launch_record.json"] = q
        f["runs/P1B-N1q/check-observe.json"] = {"checks": {"genesisHash": True}}
    add("followup", {"P1BVerdict": "PASS_P1B", "P1B-N1": "REJECTED_AS_EXPECTED"}, followup)
    add("needsFollowup", {"P1BVerdict": "INCOMPLETE", "P1B-N1": "NEEDS_FOLLOWUP"},
        lambda f: rec(f, "P1B-N1").update(WaitEnded={"reason": "process exited by itself", "head": 0}))
    add("capped", {"P1BVerdict": "PARTIAL", "Resources": "CAPPED"},
        lambda f: rec(f, "P1B-RF1c").update(WaitEnded={"reason": "data folder cap (60000000000 bytes) passed: 61 GB", "head": 8191}))
    add("t2", {"P1BVerdict": "PARTIAL"},
        lambda f: rec(f, "P1B-N3").update(DotnetEnvironmentPresent=[]))
    add("tempChanged", {"P1BVerdict": "PARTIAL"},
        lambda f: f["runner/runner_record.json"]["TempNetAfter"]["folders"].update({"nethermind/y": {"files": 597}}))
    add("unnaturalStop", {"P1BVerdict": "PARTIAL", "P1B-N4": "INCONCLUSIVE"},
        lambda f: rec(f, "P1B-N4").update(WaitEnded={"reason": "data folder cap (60000000000 bytes) passed: 6e10",
                                                     "head": 8190}))
    add("n3timeout", {"P1BVerdict": "PARTIAL", "P1B-N3": "INCONCLUSIVE"},
        lambda f: rec(f, "P1B-N3").update(WaitEnded={"reason": "timeout", "head": 8190}))
    add("n6floor", {"P1BVerdict": "PARTIAL", "P1B-N6": "INCONCLUSIVE"},
        lambda f: rec(f, "P1B-N6").update(WaitEnded={"reason": "free disk space below the floor (5000000000 bytes): 1",
                                                     "head": 49151}))
    add("passedThenStopped", {"P1BVerdict": "FAIL", "P1B-N5": "NOT_REJECTED"},
        lambda f: rec(f, "P1B-N5").update(WaitEnded={"reason": "timeout", "head": 0}, HeadTimeline=[[10.0, 0], [50.0, 3]]))
    add("floorCapped", {"P1BVerdict": "PARTIAL", "Resources": "CAPPED"},
        lambda f: rec(f, "P1B-RF1b").update(WaitEnded={"reason": "free disk space below the floor (5000000000 bytes): 1",
                                                       "head": 8191}))
    def tx(f):
        g = f["logs/gate-after-P1B-N3.json"]
        g["hardwareCounters"] = copy.deepcopy(HW)
        g["hardwareCounters"][0]["outUcastPkts"] += 3
    add("transmitted", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"}, tx)
    add("noCountersInALauncherReading", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: rec(f, "P1B-N4")["Containment"]["afterStop"].pop("hardwareCounters"))
    add("noCountersAtTheStart", {"P1BVerdict": "FAIL", "ContainmentVerdict": "FAILED"},
        lambda f: f["runner/runner_record.json"]["Waiting"]["fullCheck"].pop("hardwareCounters"))
    add("receiveOnlyChangeIgnored", {"P1BVerdict": "PASS_P1B", "ContainmentVerdict": "CONTAINED"},
        lambda f: f["runner/runner_record.json"]["FinalGate"].update(
            hardwareCounters=[dict(HW[0], inOctets=99), HW[1]]))
    add("c0fail", {"P1BVerdict": "FAIL", "P1B-C0": "FAIL"},
        lambda f: f["runs/P1B-C0/check-main.json"].update(status="FAIL"))
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=False)
    results = {}
    for name, (files, expect) in scenarios().items():
        d = os.path.join(root, name)
        write(d, files)
        outp = os.path.join(d, "evaluation.json")
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_evaluate.py"), "--runner",
                        os.path.join(d, "runner"), "--runs", os.path.join(d, "runs"), "--logs", os.path.join(d, "logs"),
                        "--p1-runs", os.path.join(d, "p1runs"), "--out", outp], capture_output=True)
        ev = json.load(open(outp, encoding="utf-8")) if os.path.exists(outp) else {}
        got = {}
        for k in expect:
            if k in ("P1BVerdict", "ContainmentVerdict"):
                got[k] = ev.get(k)
            elif k == "Resources":
                got[k] = (ev.get("Resources") or {}).get("verdict")
            elif k == "clientFindings":
                got[k] = len((ev.get("Containment") or {}).get("clientFindings", []))
            else:
                got[k] = ((ev.get("Controls") or {}).get(k) or {}).get("verdict")
        results[name] = {"pass": got == expect, "expected": expect, "got": got,
                         "problems": ((ev.get("Containment") or {}).get("problems") or [])[:3]}
    ok = all(r["pass"] for r in results.values())
    out = {"Test": "ppcr_c6b7d9_p1b_evaluate_test.py", "Scenarios": results, "Status": "PASS" if ok else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(out["Status"], "%d/%d" % (sum(r["pass"] for r in results.values()), len(results)))
    for k, r in results.items():
        if not r["pass"]:
            print("  FAIL", k, "expected", r["expected"], "got", r["got"], r["problems"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
