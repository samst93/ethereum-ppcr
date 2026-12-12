"""C6B7D9 pilot P1: apply the acceptance criteria, fixed before any run, to the pilot's records.

Positive runs (P1-R1, R2, R3, R4, C0) pass only if, in the run itself or, when the run's process exited by
itself, in its query-only follow-up (<run>q):
  - the wait ended because the head reached the target, and the head equals the target exactly;
  - the "main" check is PASS and its own head reading equals the target (so no checkpoint was skipped);
  - P1-R3 (or R3q): every receipt sample was checked, none skipped;
  - no non-loopback remote was seen in any record of the run.
Rejection controls (P1-N1, N2, N4, N5; N5 = Homestead moved to block 1) count as REJECTED_AS_EXPECTED only if:
  - the node's final head equals the expected head and no higher head was ever seen;
  - the "observe" check found the mainnet genesis hash (the node ran on the intended chain);
  - every expected line pattern matches a line of the run's own output (stdout.txt, stderr.txt) and no line
    of its control run's output (N1: a checksum failure; N2: an untrusted accumulator; N4: an invalid state
    root; N5: an invalid difficulty);
  head above the expected head is NOT_REJECTED (FAIL); head below it, or no head reading, is INCONCLUSIVE;
  the expected head without the log patterns is REJECTED_REASON_UNCONFIRMED.
P1-N3 (crafted proof of work) is observational: head 8,191 means the import accepted the block, head 8,190
that it rejected it; either is recorded as a finding.
The pilot is PASS_PILOT only if the release verification, the options check and CF10 passed, every positive
run passed, every rejection control was REJECTED_AS_EXPECTED, N3 has a determinate outcome, and no run saw a
non-loopback remote. A run whose process exited by itself is judged on its query-only follow-up; until that
exists it is NEEDS_FOLLOWUP. Missing records make the pilot INCOMPLETE; any FAIL makes it FAIL; anything else
is PARTIAL.

Plan revision 3 (after stop record 1):
  - P1-N1-a2, the corrective attempt of N1, is judged by N1's criteria;
  - a finding of the second network watcher (--netwatch, its events file) counts as a non-loopback connection of
    the run it is attributed to: by process ID within the run's time, or, for an entry with no owner, by time
    (from the run's start to TIME_WAIT_MAX seconds after its end); a finding attributed to no run is listed;
  - "Status" and "PilotVerdict" (primary) cover every attempt, so attempt 1's FAIL_NETWORK stays in them;
    P1-N1-a2 enters them only if it was run;
  - "VerdictWithCorrectiveAttempt" (secondary) applies the same rules with N1 judged by P1-N1-a2.

Usage: python -I ppcr_c6b7d9_pilot_evaluate.py --runs DIR --release R.json --options O.json --cf10 C.json --out OUT.json
           [--netwatch EVENTS.jsonl ...]
"""
import argparse
import calendar
import json
import os
import re
import sys
import time

POSITIVE = {"P1-R1": 8191, "P1-R2": 49151, "P1-R3": 131071, "P1-R4": 131071, "P1-C0": 8191}
REJECT = {  # expected head, line patterns (case-insensitive, read from the run's stdout and stderr), control run
    "P1-N1": (0, [r"checksum[^\n]*(fail|mismatch|invalid|not\s+match|differ|not\s+equal|expected|wrong|bad)"
                  r"|(fail|mismatch|invalid|wrong|bad)[^\n]*checksum"], "P1-C0"),
    "P1-N2": (0, [r"accumulator[^\n]*(not\s+trusted|untrusted|not\s+in|mismatch|invalid|fail|unknown|wrong|bad)"
                  r"|(not\s+trusted|untrusted|invalid|unknown|wrong|bad)[^\n]*accumulator"], "P1-R1"),
    "P1-N4": (8190, [r"invalid[^\n]*state\s*root|state\s*root[^\n]*(invalid|mismatch|differ|wrong|bad)"], "P1-C0"),
    "P1-N5": (0, [r"invalid[^\n]*difficulty|difficulty[^\n]*(invalid|mismatch|differ|wrong|bad)"], "P1-R1"),
}
OBSERVE = {"P1-N3": {8191: "ACCEPTED: the import did not reject block 8,191 with an invalid proof of work",
                     8190: "REJECTED: the import rejected block 8,191 with an invalid proof of work"}}
REJECT["P1-N1-a2"] = REJECT["P1-N1"]  # plan revision 3: N1's corrective attempt, judged by N1's criteria
CORRECTED = {"P1-N1": "P1-N1-a2"}     # VerdictWithCorrectiveAttempt judges N1 by its attempt 2
OPTIONAL = {"P1-N1-a2"}               # left out of the primary verdict if it was not run
TIME_WAIT_MAX = 300                   # seconds: the longest Windows keeps a closed connection in TIME_WAIT


def load(runs, name):
    p = os.path.join(runs, name, "launch_record.json")
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def check_file(runs, name, check):
    p = os.path.join(runs, name, "check-%s.json" % check)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None


def final_record(runs, name):
    """The record that holds the node's final state: the run's own, or its follow-up if the run exited."""
    rec = load(runs, name)
    if rec is None:
        return None, None, []
    notes = []
    if rec["WaitEnded"]["reason"] == "process exited by itself":
        fu = load(runs, name + "q")
        notes.append("the run's process exited by itself (exit code %s)" % rec.get("ExitCode"))
        if fu is not None:
            notes.append("final state read from the query-only follow-up %sq" % name)
            return rec, (name + "q", fu), notes
        notes.append("no follow-up record yet")
        return rec, None, notes
    return rec, (name, rec), notes


def network_clean(*recs):
    return all(not r["Network"]["nonLoopbackRemotes"] for r in recs if r is not None)


def epoch(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))


def watcher_findings(paths, runs):
    """The second network watcher's findings (plan revision 3), attributed to runs by process ID and time."""
    windows = []
    for name in sorted(os.listdir(runs)) if os.path.isdir(runs) else []:
        rec = load(runs, name)
        if rec and rec.get("StartedUTC") and rec.get("FinishedUTC"):
            windows.append((name, rec.get("Pid"), epoch(rec["StartedUTC"]), epoch(rec["FinishedUTC"])))
    found, by_run, unattributed = [], {}, []
    for p in paths or []:
        with open(p, encoding="utf-8") as fh:
            found += [e for e in (json.loads(x) for x in fh if x.strip()) if e.get("kind") == "finding"]
    for f in found:
        t, pid = f.get("epoch"), f.get("pid")
        if pid:
            hit, how = [n for n, wp, s, e in windows if wp == pid and s - 5 <= t <= e + 5], "by process ID"
        else:
            hit, how = [n for n, wp, s, e in windows if s <= t <= e + TIME_WAIT_MAX], "by time (entry with no owner)"
        for n in hit:
            by_run.setdefault(n, []).append(dict(f, attributed=how))
        if not hit:
            unattributed.append(f)
    return found, by_run, unattributed


def overall(states, pre_ok):
    if "FAIL" in states:
        return "FAIL"
    if "NOT_RUN" in states:
        return "INCOMPLETE"
    if pre_ok and all(s == "PASS" for s in states):
        return "PASS_PILOT"
    return "PARTIAL"


def log_count(runs, name, regex):
    """Lines of the run's own output (stdout.txt and stderr.txt) that match the pattern."""
    rx, n = re.compile(regex, re.I), 0
    for f in ("stdout.txt", "stderr.txt"):
        p = os.path.join(runs, name, f)
        if os.path.exists(p):
            with open(p, encoding="utf-8", errors="replace") as fh:
                n += sum(1 for line in fh if rx.search(line))
    return n


def evaluate(a):
    out, failures = {"Prerequisites": {}, "Runs": {}}, []
    for key, path, want in (("release", a.release, "PASS_RELEASE_VERIFIED"), ("options", a.options, "PASS_OPTIONS"),
                            ("cf10", a.cf10, "PASS_CF10")):
        st = json.load(open(path, encoding="utf-8")).get("Status") if path and os.path.exists(path) else None
        out["Prerequisites"][key] = {"status": st, "pass": st == want}
    nw_paths = getattr(a, "netwatch", None) or []
    nw_all, nw_runs, nw_un = watcher_findings(nw_paths, a.runs)

    def watched(*names):
        return any(nw_runs.get(n) for n in names)
    states = {}
    for name, target in POSITIVE.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states[name] = ("NOT_RUN")
            continue
        fname, frec = fin
        why = []
        if frec["WaitEnded"]["reason"] != "target reached" or frec["WaitEnded"]["head"] != target:
            why.append("wait ended with %r at head %s, target %d" % (frec["WaitEnded"]["reason"],
                                                                  frec["WaitEnded"]["head"], target))
        main = check_file(a.runs, fname, "main")
        if main is None:
            why.append("no main check")
        else:
            if main.get("status") != "PASS":
                why.append("main check %s: %s" % (main.get("status"), main.get("failures", [])[:5]))
            if main.get("head") != target:
                why.append("main check read head %s" % main.get("head"))
            skipped = [c["block"] for c in main.get("checkpoints", []) if "skipped" in c]
            if skipped:
                why.append("checkpoints skipped: %s" % skipped)
            if name == "P1-R3":
                samples = main.get("receiptSamples", [])
                if not samples or any("skipped" in s or not s.get("transactions") for s in samples):
                    why.append("receipt samples not all checked")
        if not network_clean(rec, frec):
            why.append("non-loopback remote seen")
        if watched(name, fname):
            why.append("network watcher finding")
        info = {c["name"]: c["status"] for c in frec.get("Checks", []) if c.get("informational")}
        v = "PASS" if not why else "FAIL"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "why": why, "notes": notes, "informational": info,
                             "stop": frec.get("Stop"), "exitCode": frec.get("ExitCode")}
        states[name] = (v)
    for name, (want_head, patterns, control) in REJECT.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states[name] = ("NOT_RUN")
            continue
        fname, frec = fin
        ctl = load(a.runs, control)
        heads = [h for r in (rec, frec) for _, h in r.get("HeadTimeline", [])]
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = check_file(a.runs, fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        found = {p: [log_count(a.runs, name, p), log_count(a.runs, control, p)] for p in patterns}
        reason_ok = ctl is not None and all(n > 0 and c == 0 for n, c in found.values())
        if head is None:
            v = "INCONCLUSIVE"
        elif head > want_head or (heads and max(heads) > want_head):
            v = "NOT_REJECTED"
        elif head < want_head or not genesis_ok:
            v = "INCONCLUSIVE"
        else:
            v = "REJECTED_AS_EXPECTED" if reason_ok else "REJECTED_REASON_UNCONFIRMED"
        if not network_clean(rec, frec) or watched(name, fname):
            v = "FAIL_NETWORK"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "finalHead": head, "highestHead": max(heads) if heads else None,
                             "expectedHead": want_head, "genesisHashMatched": genesis_ok,
                             "logPatterns": {p: {"run": n, "control %s" % control: c} for p, (n, c) in found.items()},
                             "notes": notes}
        states[name] = ({"REJECTED_AS_EXPECTED": "PASS", "NOT_REJECTED": "FAIL", "FAIL_NETWORK": "FAIL"}.get(v, "PARTIAL"))
    for name, outcomes in OBSERVE.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states[name] = ("NOT_RUN")
            continue
        fname, frec = fin
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = check_file(a.runs, fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        v = outcomes.get(head, "INCONCLUSIVE") if genesis_ok else "INCONCLUSIVE"
        if not network_clean(rec, frec) or watched(name, fname):
            v = "FAIL_NETWORK"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "finalHead": head, "genesisHashMatched": genesis_ok,
                             "sealLines": log_count(a.runs, name, r"seal|mix\s*digest|nonce|ethash|proof\s*of\s*work"),
                             "notes": notes}
        states[name] = ("FAIL" if v == "FAIL_NETWORK" else "PARTIAL" if v == "INCONCLUSIVE" else "PASS")
    pre_ok = all(p["pass"] for p in out["Prerequisites"].values())
    primary = [st for n, st in states.items() if not (n in OPTIONAL and out["Runs"][n]["verdict"] == "NOT_RUN")]
    status = overall(primary, pre_ok)
    out.update({"Stage": "C6B7D9 pilot P1 (Nethermind), evaluation against the pre-set acceptance criteria",
                "Tool": os.path.basename(__file__), "Status": status, "PilotVerdict": status,
                "VerdictWithCorrectiveAttempt": overall([st for n, st in states.items() if n not in CORRECTED], pre_ok),
                "CorrectiveAttempt": {"judgedBy": CORRECTED,
                                      "note": "Secondary verdict of plan revision 3; it never replaces the primary one."},
                "NetworkWatcher": {"files": [os.path.basename(p) for p in nw_paths], "findings": len(nw_all),
                                   "attributed": nw_runs, "unattributed": nw_un}})
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    return out


def main():
    ap = argparse.ArgumentParser()
    for x in ("--runs", "--release", "--options", "--cf10", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--netwatch", nargs="*", default=[])
    out = evaluate(ap.parse_args())
    print(out["Status"])
    print("  VerdictWithCorrectiveAttempt:", out["VerdictWithCorrectiveAttempt"],
          "| network watcher findings:", out["NetworkWatcher"]["findings"],
          "| unattributed:", len(out["NetworkWatcher"]["unattributed"]))
    for k, v in out["Runs"].items():
        print("  %-9s %s" % (k, v["verdict"]))
    return 0 if out["Status"] == "PASS_PILOT" else 1


if __name__ == "__main__":
    sys.exit(main())
