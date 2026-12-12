"""Test ppcr_c6b7d9_pilot_evaluate.py on synthetic run records (no node involved): a complete good set must
give PASS_PILOT, and each planted fault must give the verdict the acceptance criteria call for.
The "rev3-" cases test plan revision 3: N1's corrective attempt P1-N1-a2, the two pilot verdicts, and findings of
the second network watcher, attributed to runs by process ID and time.

Usage: python -I ppcr_c6b7d9_pilot_evaluate_test.py --out DIR
"""
import argparse
import copy
import json
import os
import sys
import time
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_evaluate as EV  # noqa: E402

PATTERNS = ["checksum", "accumulator", "invalid", "stateRoot", "seal", "trusted"]
LINES = {"checksum": "Era import failed: Checksum verification failed for mainnet-00000-5ec1ffb8.era1",
         "accumulator": "Era import failed: accumulator 0x5f9131bc is not trusted",
         "stateRoot": "Processed block 8191 (0xf97d0759) is invalid: InvalidStateRoot",
         "difficulty": "Invalid block 1 (0x88e96d45): invalid difficulty"}
BENIGN = ["Nethermind starting", "Using trusted accumulator file accumulators.txt", "Imported block 4096",
          "Processed block 8191 (0xa6860fef)"]


def record(name, reason, head, timeline=None, logs=None, remotes=None, checks=("main",)):
    return {"Run": name, "WaitEnded": {"reason": reason, "head": head},
            "HeadTimeline": timeline if timeline is not None else ([[1.0, head]] if head is not None else []),
            "Checks": [{"name": c, "status": "PASS", "informational": c != "main"} for c in checks],
            "Network": {"nonLoopbackRemotes": remotes or []}, "ExitCode": 0, "Stop": {"method": "console Ctrl+C"},
            "Log": {"patterns": {p: {"count": (logs or {}).get(p, 0)} for p in PATTERNS}},
            "_stdout": "\n".join(BENIGN + [LINES[k] for k in (logs or {}) if k in LINES]) + "\n"}


def main_check(head, target, samples=False):
    cps = [{"block": b} if b <= head else {"block": b, "skipped": "above the head"} for b in (0, 8191, 49151, 131071) if b <= target]
    rs = [{"block": 46147, "transactions": [{}]}, {"block": 119416, "transactions": [{}]}, {"block": 131070, "transactions": [{}]}]
    return {"status": "PASS", "head": head, "checkpoints": cps, "receiptSamples": rs if samples else [], "checks": {}}


def observe(genesis=True):
    return {"status": "PASS", "checks": {"genesisHash": genesis}}


def good_set():
    s = {}
    for name, t in EV.POSITIVE.items():
        s[name] = (record(name, "target reached", t), {"main": main_check(t, t, samples=name in ("P1-R3", "P1-R4"))})
    s["P1-N1"] = (record("P1-N1", "head unchanged for 90 s", 0, logs={"checksum": 3}), {"observe": observe()})
    s["P1-N2"] = (record("P1-N2", "head unchanged for 90 s", 0, logs={"accumulator": 2, "trusted": 2}), {"observe": observe()})
    s["P1-N3"] = (record("P1-N3", "target reached", 8191), {"observe": observe()})
    s["P1-N4"] = (record("P1-N4", "head unchanged for 90 s", 8190, logs={"invalid": 1, "stateRoot": 1}), {"observe": observe()})
    s["P1-N5"] = (record("P1-N5", "head unchanged for 90 s", 0, logs={"invalid": 1, "difficulty": 1}), {"observe": observe()})
    return s


BASE = 1800000000  # synthetic run times: run i runs from BASE + 1000 i for 200 s


def iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def stamp(r):
    """Give every synthetic run a process ID and a time window; return {name: (pid, start, finish)}."""
    win = {}
    for i, name in enumerate(sorted(r)):
        rec = r[name][0]
        rec.update(Pid=1000 + i, StartedUTC=iso(BASE + 1000 * i), FinishedUTC=iso(BASE + 1000 * i + 200))
        win[name] = (1000 + i, BASE + 1000 * i, BASE + 1000 * i + 200)
    return win


def n1_network_a2_good(r):
    r["P1-N1"][0]["Network"]["nonLoopbackRemotes"] = ["tcp <own-ipv6>:54327 -> [2607:f2d8:1:3c::4]:443 SYN_SENT"]
    r["P1-N1-a2"] = (record("P1-N1-a2", "head unchanged for 90 s", 0, logs={"checksum": 3}), {"observe": observe()})


def finding(pid, t):
    return {"kind": "finding", "pid": pid, "epoch": t, "rules": ["open connection" if pid else "lookup service"],
            "entry": "tcp6 <own-address>:50000 -> [2607:f2d8:1:3c::4]:443 SYN_SENT"}


def materialise(root, runs):
    os.makedirs(root)
    for name, (rec, checks) in runs.items():
        d = os.path.join(root, name)
        os.makedirs(d)
        with open(os.path.join(d, "stdout.txt"), "w") as f:
            f.write(rec.pop("_stdout", ""))
        json.dump(rec, open(os.path.join(d, "launch_record.json"), "w"))
        for c, body in checks.items():
            json.dump(body, open(os.path.join(d, "check-%s.json" % c), "w"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=False)
    pre = {}
    for k, st in (("release", "PASS_RELEASE_VERIFIED"), ("options", "PASS_OPTIONS"), ("cf10", "PASS_CF10"), ("cf10bad", "FAIL")):
        pre[k] = os.path.join(out, k + ".json")
        json.dump({"Status": st}, open(pre[k], "w"))

    def case(cname, mutate, want_status, want=None, cf10="cf10"):
        runs = good_set()
        mutate(runs)
        root = os.path.join(out, cname)
        materialise(root, runs)
        res = EV.evaluate(types.SimpleNamespace(runs=root, release=pre["release"], options=pre["options"], cf10=pre[cf10],
                                                out=os.path.join(out, cname + "-evaluation.json")))
        got = {k: res["Runs"][k]["verdict"] for k in (want or {})}
        ok = res["Status"] == want_status and got == (want or {})
        print("%-22s %s status=%s %s" % (cname, "OK" if ok else "FAIL", res["Status"], json.dumps(got)))
        return ok

    def stalled(r):  # R1 stalls at 5,000 yet its check reports PASS because 8,191 was skipped
        r["P1-R1"] = (record("P1-R1", "head unchanged for 120 s", 5000), {"main": main_check(5000, 8191)})

    def exited_then_followup(r):
        rec = record("P1-R2", "process exited by itself", None)
        r["P1-R2"] = (rec, {})
        r["P1-R2q"] = (record("P1-R2q", "target reached", 49151), {"main": main_check(49151, 49151)})

    def exited_no_followup(r):
        r["P1-R2"] = (record("P1-R2", "process exited by itself", None), {})

    def n4_exited(r):
        r["P1-N4"] = (record("P1-N4", "process exited by itself", None, logs={"invalid": 1, "stateRoot": 1}), {})

    def n4_exited_followup(r):
        n4_exited(r)
        r["P1-N4q"] = (record("P1-N4q", "head unchanged for 60 s", 8190), {"observe": observe()})

    def n4_accepts(r):
        r["P1-N4"] = (record("P1-N4", "target reached", 8191), {"observe": observe()})

    def n4_too_early(r):
        r["P1-N4"] = (record("P1-N4", "head unchanged for 90 s", 0, logs={"invalid": 1, "stateRoot": 1}), {"observe": observe()})

    def n1_no_reason(r):
        r["P1-N1"] = (record("P1-N1", "head unchanged for 90 s", 0), {"observe": observe()})

    def n1_reason_in_control(r):
        rec, ch = r["P1-C0"]
        rec["_stdout"] += LINES["checksum"] + "\n"

    def n5_wrong_chain(r):
        r["P1-N5"] = (record("P1-N5", "head unchanged for 90 s", 0, logs={"invalid": 1, "difficulty": 1}), {"observe": observe(False)})

    def n5_other_reason(r):  # rejected at the expected head, but for a state root, not the difficulty
        r["P1-N5"] = (record("P1-N5", "head unchanged for 90 s", 0, logs={"invalid": 1, "stateRoot": 1}), {"observe": observe()})

    def n2_benign_only(r):  # head 0 with only the benign accumulator line, which the control has too
        r["P1-N2"] = (record("P1-N2", "head unchanged for 90 s", 0), {"observe": observe()})

    def n3_rejects(r):
        r["P1-N3"] = (record("P1-N3", "head unchanged for 90 s", 8190), {"observe": observe()})

    def network(r):
        r["P1-R2"][0]["Network"]["nonLoopbackRemotes"] = ["tcp 127.0.0.1:30399 -> 203.0.113.5:30303 ESTABLISHED"]

    def n2_network(r):
        r["P1-N2"][0]["Network"]["nonLoopbackRemotes"] = ["tcp x -> 203.0.113.5:30303"]

    def missing(r):
        del r["P1-N5"]

    def r3_samples_skipped(r):
        rec, ch = r["P1-R3"]
        ch["main"]["receiptSamples"][2]["skipped"] = "above the head"

    def main_fail(r):
        r["P1-R4"][1]["main"]["status"] = "FAIL"

    def head_overshoot(r):
        r["P1-R1"] = (record("P1-R1", "target reached", 8200), {"main": main_check(8200, 8191)})

    def case3(cname, mutate, want_status, want_corrected, want=None, findings=None, want_unattributed=0):
        runs = good_set()
        mutate(runs)
        win = stamp(runs)
        root = os.path.join(out, cname)
        materialise(root, runs)
        nw = []
        if findings:
            nw = [os.path.join(out, cname + "-netwatch_events.jsonl")]
            with open(nw[0], "x", encoding="utf-8", newline="\n") as f:
                for e in findings(win):
                    f.write(json.dumps(e) + "\n")
        res = EV.evaluate(types.SimpleNamespace(runs=root, release=pre["release"], options=pre["options"], cf10=pre["cf10"],
                                                netwatch=nw, out=os.path.join(out, cname + "-evaluation.json")))
        got = {k: res["Runs"][k]["verdict"] for k in (want or {})}
        un = len(res["NetworkWatcher"]["unattributed"])
        ok = (res["Status"] == want_status and res["PilotVerdict"] == want_status
              and res["VerdictWithCorrectiveAttempt"] == want_corrected and got == (want or {}) and un == want_unattributed)
        print("%-26s %s status=%s corrected=%s unattributed=%d %s" % (cname, "OK" if ok else "FAIL", res["Status"],
              res["VerdictWithCorrectiveAttempt"], un, json.dumps(got)))
        return ok

    results = [
        case("good", lambda r: None, "PASS_PILOT", {"P1-R1": "PASS", "P1-N1": "REJECTED_AS_EXPECTED",
                                                    "P1-N3": EV.OBSERVE["P1-N3"][8191]}),
        case("good-cf10-failed", lambda r: None, "PARTIAL", {}, cf10="cf10bad"),
        case("stalled-skip", stalled, "FAIL", {"P1-R1": "FAIL"}),
        case("exited-followup", exited_then_followup, "PASS_PILOT", {"P1-R2": "PASS"}),
        case("exited-no-followup", exited_no_followup, "INCOMPLETE", {"P1-R2": "NEEDS_FOLLOWUP"}),
        case("n4-exited-no-followup", n4_exited, "INCOMPLETE", {"P1-N4": "NEEDS_FOLLOWUP"}),
        case("n4-exited-followup", n4_exited_followup, "PASS_PILOT", {"P1-N4": "REJECTED_AS_EXPECTED"}),
        case("n4-accepts", n4_accepts, "FAIL", {"P1-N4": "NOT_REJECTED"}),
        case("n4-too-early", n4_too_early, "PARTIAL", {"P1-N4": "INCONCLUSIVE"}),
        case("n1-no-reason", n1_no_reason, "PARTIAL", {"P1-N1": "REJECTED_REASON_UNCONFIRMED"}),
        case("n1-reason-in-control", n1_reason_in_control, "PARTIAL", {"P1-N1": "REJECTED_REASON_UNCONFIRMED"}),
        case("n5-wrong-chain", n5_wrong_chain, "PARTIAL", {"P1-N5": "INCONCLUSIVE"}),
        case("n5-other-reason", n5_other_reason, "PARTIAL", {"P1-N5": "REJECTED_REASON_UNCONFIRMED"}),
        case("n2-benign-only", n2_benign_only, "PARTIAL", {"P1-N2": "REJECTED_REASON_UNCONFIRMED"}),
        case("n3-rejects", n3_rejects, "PASS_PILOT", {"P1-N3": EV.OBSERVE["P1-N3"][8190]}),
        case("network-positive", network, "FAIL", {"P1-R2": "FAIL"}),
        case("network-control", n2_network, "FAIL", {"P1-N2": "FAIL_NETWORK"}),
        case("missing-run", missing, "INCOMPLETE", {"P1-N5": "NOT_RUN"}),
        case("r3-samples-skipped", r3_samples_skipped, "FAIL", {"P1-R3": "FAIL"}),
        case("main-check-fail", main_fail, "FAIL", {"P1-R4": "FAIL"}),
        case("head-overshoot", head_overshoot, "FAIL", {"P1-R1": "FAIL"}),
        case3("rev3-a2-corrects", n1_network_a2_good, "FAIL", "PASS_PILOT",
              {"P1-N1": "FAIL_NETWORK", "P1-N1-a2": "REJECTED_AS_EXPECTED"}),
        case3("rev3-a2-not-run", lambda r: r["P1-N1"][0]["Network"]["nonLoopbackRemotes"].append("tcp x -> y"),
              "FAIL", "INCOMPLETE", {"P1-N1": "FAIL_NETWORK", "P1-N1-a2": "NOT_RUN"}),
        case3("rev3-good-a2-not-run", lambda r: None, "PASS_PILOT", "INCOMPLETE", {"P1-N1-a2": "NOT_RUN"}),
        case3("rev3-a2-watch-pid", n1_network_a2_good, "FAIL", "FAIL", {"P1-N1-a2": "FAIL_NETWORK"},
              findings=lambda w: [finding(w["P1-N1-a2"][0], w["P1-N1-a2"][1] + 50)]),
        case3("rev3-no-owner-in-window", n1_network_a2_good, "FAIL", "FAIL", {"P1-N4": "FAIL_NETWORK", "P1-N5": "REJECTED_AS_EXPECTED"},
              findings=lambda w: [finding(0, w["P1-N4"][2] + 100)]),
        case3("rev3-no-owner-outside", n1_network_a2_good, "FAIL", "PASS_PILOT", {"P1-N1-a2": "REJECTED_AS_EXPECTED"},
              findings=lambda w: [finding(0, BASE - 5000)], want_unattributed=1),
        case3("rev3-pid-outside-window", n1_network_a2_good, "FAIL", "PASS_PILOT", {"P1-N1-a2": "REJECTED_AS_EXPECTED"},
              findings=lambda w: [finding(w["P1-N1-a2"][0], w["P1-N1-a2"][2] + 400)], want_unattributed=1),
        case3("rev3-positive-watch-pid", n1_network_a2_good, "FAIL", "FAIL", {"P1-R2": "FAIL"},
              findings=lambda w: [finding(w["P1-R2"][0], w["P1-R2"][1] + 10)]),
    ]
    status = "PASS_EVALUATOR_TEST" if all(results) else "FAIL"
    json.dump({"Stage": "C6B7D9 pilot P1 (Nethermind), evaluator test on synthetic records", "Cases": len(results),
               "Failed": sum(1 for x in results if not x), "Status": status},
              open(os.path.join(out, "ppcr_c6b7d9_pilot_evaluate_test.json"), "x"), indent=2)
    print(status)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
