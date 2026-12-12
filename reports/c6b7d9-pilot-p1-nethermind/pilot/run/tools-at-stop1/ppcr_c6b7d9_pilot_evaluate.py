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

Usage: python -I ppcr_c6b7d9_pilot_evaluate.py --runs DIR --release R.json --options O.json --cf10 C.json --out OUT.json
"""
import argparse
import json
import os
import re
import sys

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
    states = []
    for name, target in POSITIVE.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states.append("NOT_RUN")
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
        info = {c["name"]: c["status"] for c in frec.get("Checks", []) if c.get("informational")}
        v = "PASS" if not why else "FAIL"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "why": why, "notes": notes, "informational": info,
                             "stop": frec.get("Stop"), "exitCode": frec.get("ExitCode")}
        states.append(v)
    for name, (want_head, patterns, control) in REJECT.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states.append("NOT_RUN")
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
        if not network_clean(rec, frec):
            v = "FAIL_NETWORK"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "finalHead": head, "highestHead": max(heads) if heads else None,
                             "expectedHead": want_head, "genesisHashMatched": genesis_ok,
                             "logPatterns": {p: {"run": n, "control %s" % control: c} for p, (n, c) in found.items()},
                             "notes": notes}
        states.append({"REJECTED_AS_EXPECTED": "PASS", "NOT_REJECTED": "FAIL", "FAIL_NETWORK": "FAIL"}.get(v, "PARTIAL"))
    for name, outcomes in OBSERVE.items():
        rec, fin, notes = final_record(a.runs, name)
        if rec is None or fin is None:
            out["Runs"][name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            states.append("NOT_RUN")
            continue
        fname, frec = fin
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = check_file(a.runs, fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        v = outcomes.get(head, "INCONCLUSIVE") if genesis_ok else "INCONCLUSIVE"
        if not network_clean(rec, frec):
            v = "FAIL_NETWORK"
        out["Runs"][name] = {"verdict": v, "recordUsed": fname, "finalHead": head, "genesisHashMatched": genesis_ok,
                             "sealLines": log_count(a.runs, name, r"seal|mix\s*digest|nonce|ethash|proof\s*of\s*work"),
                             "notes": notes}
        states.append("FAIL" if v == "FAIL_NETWORK" else "PARTIAL" if v == "INCONCLUSIVE" else "PASS")
    pre_ok = all(p["pass"] for p in out["Prerequisites"].values())
    if "FAIL" in states:
        status = "FAIL"
    elif "NOT_RUN" in states:
        status = "INCOMPLETE"
    elif pre_ok and all(s == "PASS" for s in states):
        status = "PASS_PILOT"
    else:
        status = "PARTIAL"
    out.update({"Stage": "C6B7D9 pilot P1 (Nethermind), evaluation against the pre-set acceptance criteria",
                "Tool": os.path.basename(__file__), "Status": status})
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    return out


def main():
    ap = argparse.ArgumentParser()
    for x in ("--runs", "--release", "--options", "--cf10", "--out"):
        ap.add_argument(x, required=True)
    out = evaluate(ap.parse_args())
    print(out["Status"])
    for k, v in out["Runs"].items():
        print("  %-7s %s" % (k, v["verdict"]))
    return 0 if out["Status"] == "PASS_PILOT" else 1


if __name__ == "__main__":
    sys.exit(main())
