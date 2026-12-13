"""C6B7D9 pilot P1B: apply the acceptance criteria, fixed before the first run (plan T3), to P1B's records.

Containment (plan IC5), "ContainmentVerdict":
  CONTAINED only if all of these hold:
  - the runner was not in test mode, its preflight passed, and it established containment before the first run;
  - every gate reading the sequencer made before and after a run or follow-up passed (LOGS/gate-*.json);
  - every launcher's gate reading before the start, during the run and after the stop passed (no breach);
  - the runner's final gate reading passed;
  - no hardware network interface transmitted while containment held (P1B plan revision 2): the transmit counters
    of every hardware interface (bytes, unicast and non-unicast packets) recorded in the full check that
    established containment equal those in every later reading (the sequencer's before and after each run, the
    launcher's before the start and after the stop, the runner's final reading), and every one of those readings
    recorded them;
  - no TCP connection of the node to a non-loopback address reached ESTABLISHED, in the launchers' netstat
    samples or in the network watcher's records, and the watcher recorded no TIME_WAIT entry to a non-loopback
    address on a port the node had used (a connection that was established and closed; the watcher attributes
    such entries by port and time only, so the attribution is circumstantial, T6).
  FAILED if any of these fails once containment was established; NOT_ESTABLISHED if it never was.
  A non-loopback entry in any other state (an attempt) is a client finding, listed with the node's own log
  lines about the network; under IC5 it does not fail containment.
Controls (as in P1, with the P1B names):
  P1B-C0 (positive): PASS if the wait ended at the target with head 8,191, and the "main" check is PASS, read
    head 8,191 and skipped no checkpoint; otherwise FAIL.
  P1B-N1, N2, N4, N5 (rejection): REJECTED_AS_EXPECTED if the final head equals the expected head (0, 0, 8,190,
    0) and no higher head was ever seen, the observe check found the mainnet genesis hash, and the expected log
    pattern matches lines of the run's own output (stdout.txt, stderr.txt) and no line of any of its controls'
    output (N1, N4: P1B-C0; N2, N5: P1B-C0 and P1's P1-R1, which imported with the trusted accumulators). A head
    above the expected one is NOT_REJECTED; a lower head, no head or no genesis match is INCONCLUSIVE; the
    expected head without the pattern is REJECTED_REASON_UNCONFIRMED. For these controls and for N3 and N6 the
    record judged must have ended naturally (target reached, or head unchanged); a run stopped for any other
    reason (a cap, the free-space floor, a time-out, an interrupt, a containment stop) is INCONCLUSIVE.
  P1B-N3 (observational): head 8,191 means the import did not check the seal (ACCEPTED), 8,190 that it did
    (REJECTED); anything else is INCONCLUSIVE.
  P1B-N6 (observational, three outcomes):
    REJECTED_BY_IMPORT        final head from 40,959 to 46,146, never higher, genesis matched;
    ACCEPTED_NODE_RECEIPT     head 46,147 or higher, and for block 46,147's transaction the node returned
                              cumulative gas 21,000, the genuine value (the archive held 21,001);
    ACCEPTED_ARCHIVE_RECEIPT  head 46,147 or higher, and the node returned 21,001;
    anything else INCONCLUSIVE.
  A run whose node exited by itself is judged on its follow-up (<run>q); until that exists it is NEEDS_FOLLOWUP.
Resources (plan section 6): the data folder after P1B-C0, RF1a, RF1b, RF1c, RF2 and RF2r (bytes, bytes on disk,
  arena files). MEASURED if each of those runs reached head 8,191 with its main check PASS; CAPPED if a data
  folder cap (its own or the RF3 total's share) or the free-space floor stopped one, or a cap skipped one;
  INCOMPLETE otherwise. RF3: the data folders' total at their last reading.
Tool rules: T1 holds if the runner's preflight passed the tool pins; T2 if every launch record set
  DOTNET_BUNDLE_EXTRACT_BASE_DIR to its spec's folder and the %TEMP%\\.net folders did not change during P1B.
"P1BVerdict": NOT_STARTED if containment was never established; FAIL if containment FAILED, P1B-C0 FAILED or a
  rejection control is NOT_REJECTED; INCOMPLETE if a control is NOT_RUN or NEEDS_FOLLOWUP; PASS_P1B if
  containment is CONTAINED, P1B-C0 PASS, N1, N2, N4 and N5 REJECTED_AS_EXPECTED, N3 and N6 determinate,
  resources MEASURED, and T1 and T2 hold; otherwise PARTIAL.

Usage: python -I ppcr_c6b7d9_p1b_evaluate.py --runner DIR --runs DIR --logs DIR --p1-runs DIR --out NEW_FILE.json
"""
import argparse
import calendar
import json
import os
import re
import sys
import time

REJECT = {  # expected head, line patterns (case-insensitive), control runs ("P1:" = from P1's records)
    "P1B-N1": (0, [r"checksum[^\n]*(fail|mismatch|invalid|not\s+match|differ|not\s+equal|expected|wrong|bad)"
                   r"|(fail|mismatch|invalid|wrong|bad)[^\n]*checksum"], ["P1B-C0"]),
    "P1B-N2": (0, [r"accumulator[^\n]*(not\s+trusted|untrusted|not\s+in|mismatch|invalid|fail|unknown|wrong|bad)"
                   r"|(not\s+trusted|untrusted|invalid|unknown|wrong|bad)[^\n]*accumulator"], ["P1B-C0", "P1:P1-R1"]),
    "P1B-N4": (8190, [r"invalid[^\n]*state\s*root|state\s*root[^\n]*(invalid|mismatch|differ|wrong|bad)"], ["P1B-C0"]),
    "P1B-N5": (0, [r"invalid[^\n]*difficulty|difficulty[^\n]*(invalid|mismatch|differ|wrong|bad)"], ["P1B-C0", "P1:P1-R1"]),
}
N3 = {8191: "ACCEPTED", 8190: "REJECTED"}
N6_BLOCK, N6_TX = 46147, "0x5c504ed432cb51138bcf09aa5e8a410dd4a1e204ef84bfed1be16dfba1b22060"
N6_GENUINE, N6_CRAFTED, N6_FIRST, N6_LAST_BEFORE = 21000, 21001, 40959, 46146
RESOURCE_RUNS = ["P1B-C0", "P1B-RF1a", "P1B-RF1b", "P1B-RF1c", "P1B-RF2", "P1B-RF2r"]
RECEIPT_PATTERN = r"receipt[^\n]*(root|mismatch|invalid|differ|wrong|bad|fail)"
CLIENT_NETWORK = r"ipify|external ip|socketexception|unreachable|no such host|name resolution|httprequestexception|upnp|nat\b|bootnode|discovery"
TIME_WAIT_MAX = 300


def load_json(path):
    return json.load(open(path, encoding="utf-8")) if os.path.isfile(path) else None


def epoch(s):
    return calendar.timegm(time.strptime(s, "%Y-%m-%dT%H:%M:%SZ"))


class Records:
    def __init__(self, a):
        self.a = a

    def rec(self, name):
        if name.startswith("P1:"):
            return load_json(os.path.join(self.a.p1_runs, name[3:], "launch_record.json"))
        return load_json(os.path.join(self.a.runs, name, "launch_record.json"))

    def check(self, name, which):
        return load_json(os.path.join(self.a.runs, name, "check-%s.json" % which))

    def log_count(self, name, regex):
        base = os.path.join(self.a.p1_runs, name[3:]) if name.startswith("P1:") else os.path.join(self.a.runs, name)
        rx, n = re.compile(regex, re.I), 0
        for f in ("stdout.txt", "stderr.txt"):
            p = os.path.join(base, f)
            if os.path.exists(p):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    n += sum(1 for line in fh if rx.search(line))
        return n

    def log_lines(self, name, regex, limit=10):
        rx, out = re.compile(regex, re.I), []
        for f in ("stdout.txt", "stderr.txt"):
            p = os.path.join(self.a.runs, name, f)
            if os.path.exists(p):
                with open(p, encoding="utf-8", errors="replace") as fh:
                    for line in fh:
                        if rx.search(line) and len(out) < limit:
                            out.append(line.rstrip("\n")[:300])
        return out

    def final(self, name):
        """(run record, (name, record) holding the final state, notes)."""
        rec = self.rec(name)
        if rec is None:
            return None, None, []
        if rec.get("Refused"):
            return rec, None, ["the launcher refused the run: %s" % rec["Refused"]]
        if (rec.get("WaitEnded") or {}).get("reason") == "process exited by itself":
            fu = self.rec(name + "q")
            notes = ["the run's process exited by itself (exit code %s)" % rec.get("ExitCode")]
            if fu is not None and not fu.get("Refused"):
                return rec, (name + "q", fu), notes + ["final state read from the follow-up %sq" % name]
            return rec, None, notes + ["no follow-up record"]
        return rec, (name, rec), []


TX_FIELDS = ("outOctets", "outUcastPkts", "outNUcastPkts")


def transmitted(before, after):
    """As ppcr_c6b7d9_p1b_gate.transmitted: interfaces whose transmit counters differ (missing counts as zero)."""
    b = {x["ifIndex"]: x for x in before}
    a = {x["ifIndex"]: x for x in after}
    out = []
    for i in sorted(set(a) | set(b)):
        x, y = b.get(i, {}), a.get(i, {})
        d = {k: y.get(k, 0) - x.get(k, 0) for k in TX_FIELDS if y.get(k, 0) != x.get(k, 0)}
        if d:
            out.append({"ifIndex": i, "name": (y or x).get("name"), "change": d})
    return out


def transmit_counters(a, R, runner):
    """Every reading after the one that established containment, compared with it (plan revision 2)."""
    start = ((runner.get("Waiting") or {}).get("fullCheck") or {}).get("hardwareCounters")
    seq = load_json(os.path.join(a.runner, "sequence.json")) or {}
    readings = []
    for e in seq.get("Runs", []):
        n = e.get("name")
        if not n or "skipped" in e:
            continue
        c = (R.rec(n) or {}).get("Containment") or {}
        for label, g in (("the sequencer's reading before %s" % n, load_json(os.path.join(a.logs, "gate-before-%s.json" % n))),
                         ("the launcher's reading before %s started" % n, c.get("beforeStart")),
                         ("the launcher's reading after %s stopped" % n, c.get("afterStop")),
                         ("the sequencer's reading after %s" % n, load_json(os.path.join(a.logs, "gate-after-%s.json" % n)))):
            if g is not None:
                readings.append((label, g.get("hardwareCounters")))
    readings.append(("the runner's final reading", (runner.get("FinalGate") or {}).get("hardwareCounters")))
    out = {"start": start, "readingsCompared": 0, "changes": [], "problems": []}
    if start is None:
        out["problems"].append("the reading that established containment recorded no transmit counters")
        return out
    for label, hw in readings:
        if hw is None:
            out["problems"].append("%s recorded no transmit counters" % label)
            continue
        out["readingsCompared"] += 1
        d = transmitted(start, hw)
        if d:
            out["changes"].append({"reading": label, "changes": d})
            out["problems"].append("a hardware network interface transmitted between the start of containment and %s: %s"
                                   % (label, d))
    return out


def entry_state(entry):
    return entry.rsplit(" ", 1)[-1] if entry else None


def containment(a, R):
    out = {"problems": [], "clientFindings": [], "watcher": None}
    runner = load_json(os.path.join(a.runner, "runner_record.json"))
    if runner is None:
        out.update(verdict="NOT_ESTABLISHED", problems=["no runner record"])
        return out, runner
    if runner.get("TestMode"):
        out["problems"].append("the runner was in test mode")
    pre = runner.get("Preflight") or {}
    if pre.get("problems") or not pre:
        out["problems"].append("preflight problems: %s" % pre.get("problems"))
    est = (runner.get("Waiting") or {}).get("established")
    out["establishedAtUTC"] = (runner.get("Waiting") or {}).get("atUTC")
    if not est:
        out.update(verdict="NOT_ESTABLISHED")
        return out, runner
    gates = {}
    if os.path.isdir(a.logs):
        for f in sorted(os.listdir(a.logs)):
            if f.startswith("gate-") and f.endswith(".json"):
                g = load_json(os.path.join(a.logs, f))
                gates[f] = bool(g and g.get("passed")) and not (g or {}).get("simulated")
    out["sequencerGateReadings"] = {"count": len(gates), "failed": sorted(k for k, v in gates.items() if not v)}
    if out["sequencerGateReadings"]["failed"]:
        out["problems"].append("sequencer gate readings failed: %s" % out["sequencerGateReadings"]["failed"])
    launches, transient = {}, {}
    for name in sorted(os.listdir(a.runs)) if os.path.isdir(a.runs) else []:
        rec = R.rec(name)
        if rec is None:
            continue
        c = rec.get("Containment") or {}
        bad = []
        if "simulated" in (c.get("mode") or "") or "off" in (c.get("mode") or ""):
            bad.append("gate mode %s" % c.get("mode"))
        if not (c.get("beforeStart") or {}).get("passed"):
            bad.append("before start")
        if c.get("breach"):
            bad.append("during the run (at %s s)" % c["breach"].get("atSeconds"))
        if not rec.get("Refused") and not (c.get("afterStop") or {}).get("passed"):
            bad.append("after the stop")
        launches[name] = bad
        if c.get("firstReadingsFailed"):
            transient[name] = c["firstReadingsFailed"]
        for x in (rec.get("Network") or {}).get("nonLoopbackRemotes") or []:
            if entry_state(x) == "ESTABLISHED":
                out["problems"].append("%s: netstat shows an established connection: %s" % (name, x))
            else:
                out["clientFindings"].append({"run": name, "source": "launcher netstat", "entry": x})
    failed = {k: v for k, v in launches.items() if v}
    if failed:
        out["problems"].append("launcher gate readings failed: %s" % failed)
    out["launcherGateReadings"] = {"runs": len(launches), "failed": failed, "transientFirstFailures": transient}
    if not (runner.get("FinalGate") or {}).get("passed") or (runner.get("FinalGate") or {}).get("simulated"):
        out["problems"].append("the runner's final gate reading did not pass")
    tc = transmit_counters(a, R, runner)
    out["transmitCounters"] = tc
    out["problems"] += tc["problems"]
    ev_path = os.path.join(a.runner, "netwatch", "watch", "netwatch_events.jsonl")
    summ = load_json(os.path.join(a.runner, "netwatch", "watch", "netwatch_summary.json"))
    if summ is None or not os.path.isfile(ev_path):
        out["problems"].append("no network watcher records")
    else:
        found = [json.loads(x) for x in open(ev_path, encoding="utf-8") if x.strip()]
        start = next((e for e in found if e.get("kind") == "start"), None)
        end = next((e for e in found if e.get("kind") == "end"), None)
        out["watcher"] = {"status": summ.get("Status"), "readings": summ.get("Readings"), "errors": summ.get("Errors"),
                          "gapSeconds": summ.get("GapSeconds"), "startedUTC": start and start.get("utc"),
                          "endedUTC": end and end.get("utc"), "endReason": end and end.get("reason")}
        windows = []
        for name in os.listdir(a.runs) if os.path.isdir(a.runs) else []:
            rec = R.rec(name)
            if rec and rec.get("StartedUTC") and rec.get("FinishedUTC"):
                windows.append((name, rec.get("Pid"), epoch(rec["StartedUTC"]), epoch(rec["FinishedUTC"])))
        if windows and start and end:
            first, last = min(w[2] for w in windows), max(w[3] for w in windows)
            if not (start["epoch"] <= first and end["epoch"] >= last):
                out["problems"].append("the watcher did not run for the whole of the runs")
        for f in (e for e in found if e.get("kind") == "finding"):
            st, rules = entry_state(f.get("entry")), f.get("rules", [])
            if f.get("pid"):
                hit = [n for n, wp, s, e in windows if wp == f["pid"] and s - 5 <= f["epoch"] <= e + 5]
                how = "by process ID"
                if not hit:
                    hit = [n for n, wp, s, e in windows if s - 5 <= f["epoch"] <= e + 5]
                    how = "by time: the process ID matched no run's node"
            else:
                hit = [n for n, wp, s, e in windows if s <= f["epoch"] <= e + TIME_WAIT_MAX]
                how = "by port and time only: circumstantial (T6)"
            item = {"entry": f.get("entry"), "rules": rules, "utc": f.get("utc"), "runs": hit, "attributed": how}
            if st == "ESTABLISHED" or (st == "TIME_WAIT" and "closed connection on a node port" in rules):
                out["problems"].append("watcher: %s" % item)
            else:
                out["clientFindings"].append(dict(item, source="network watcher"))
    out["verdict"] = "FAILED" if out["problems"] else "CONTAINED"
    return out, runner


def natural(frec):
    r = (frec.get("WaitEnded") or {}).get("reason") or ""
    return r == "target reached" or r.startswith("head unchanged for")


def judge_controls(a, R):
    runs, states = {}, {}
    rec, fin, notes = R.final("P1B-C0")
    if rec is None or fin is None:
        runs["P1B-C0"] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
    else:
        fname, frec = fin
        why = []
        w = frec["WaitEnded"]
        if w["reason"] != "target reached" or w["head"] != 8191:
            why.append("wait ended with %r at head %s" % (w["reason"], w["head"]))
        main = R.check(fname, "main")
        if main is None:
            why.append("no main check")
        else:
            if main.get("status") != "PASS":
                why.append("main check %s: %s" % (main.get("status"), main.get("failures", [])[:5]))
            if main.get("head") != 8191:
                why.append("main check read head %s" % main.get("head"))
            if any("skipped" in c for c in main.get("checkpoints", [])):
                why.append("a checkpoint was skipped")
        runs["P1B-C0"] = {"verdict": "PASS" if not why else "FAIL", "recordUsed": fname, "why": why, "notes": notes,
                          "exitCode": frec.get("ExitCode"), "stop": frec.get("Stop")}
    for name, (want, patterns, controls) in REJECT.items():
        rec, fin, notes = R.final(name)
        if rec is None or fin is None:
            runs[name] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
            continue
        fname, frec = fin
        heads = [h for r in (rec, frec) for _, h in r.get("HeadTimeline", [])]
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = R.check(fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        found = {p: {"run": R.log_count(name, p), **{c: R.log_count(c, p) for c in controls}} for p in patterns}
        ctl_ok = all(R.rec(c) is not None for c in controls)
        reason_ok = ctl_ok and all(v["run"] > 0 and all(v[c] == 0 for c in controls) for v in found.values())
        if heads and max(heads) > want:
            v = "NOT_REJECTED"
        elif head is None or not natural(frec):
            v = "INCONCLUSIVE"
        elif head > want:
            v = "NOT_REJECTED"
        elif head < want or not genesis_ok:
            v = "INCONCLUSIVE"
        else:
            v = "REJECTED_AS_EXPECTED" if reason_ok else "REJECTED_REASON_UNCONFIRMED"
        runs[name] = {"verdict": v, "recordUsed": fname, "waitReason": frec["WaitEnded"]["reason"], "finalHead": head,
                      "highestHead": max(heads) if heads else None, "expectedHead": want, "genesisHashMatched": genesis_ok, "logPatterns": found,
                      "controlsPresent": ctl_ok, "notes": notes, "exitCode": frec.get("ExitCode")}
    rec, fin, notes = R.final("P1B-N3")
    if rec is None or fin is None:
        runs["P1B-N3"] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
    else:
        fname, frec = fin
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = R.check(fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        runs["P1B-N3"] = {"verdict": N3.get(head, "INCONCLUSIVE") if genesis_ok and natural(frec) else "INCONCLUSIVE",
                          "recordUsed": fname, "waitReason": frec["WaitEnded"]["reason"],
                          "finalHead": head, "genesisHashMatched": genesis_ok, "notes": notes,
                          "sealLines": R.log_count("P1B-N3", r"seal|mix\s*digest|nonce|ethash|proof\s*of\s*work")}
    rec, fin, notes = R.final("P1B-N6")
    if rec is None or fin is None:
        runs["P1B-N6"] = {"verdict": "NOT_RUN" if rec is None else "NEEDS_FOLLOWUP", "notes": notes}
    else:
        fname, frec = fin
        heads = [h for r in (rec, frec) for _, h in r.get("HeadTimeline", [])]
        head = frec["WaitEnded"]["head"] if frec["WaitEnded"]["reason"] != "process exited by itself" else None
        obs = R.check(fname, "observe")
        genesis_ok = bool(obs and obs.get("checks", {}).get("genesisHash"))
        gas = None
        for s in (obs or {}).get("receiptSamples", []):
            if s.get("block") == N6_BLOCK:
                for t in s.get("transactions", []):
                    if t.get("hash") == N6_TX and isinstance((t.get("returned") or {}).get("cumulativeGasUsed"), str):
                        gas = int(t["returned"]["cumulativeGasUsed"], 16)
        if head is None or not genesis_ok or not natural(frec):
            v = "INCONCLUSIVE"
        elif N6_FIRST <= head <= N6_LAST_BEFORE and (not heads or max(heads) <= N6_LAST_BEFORE):
            v = "REJECTED_BY_IMPORT"
        elif head >= N6_BLOCK and gas == N6_GENUINE:
            v = "ACCEPTED_NODE_RECEIPT"
        elif head >= N6_BLOCK and gas == N6_CRAFTED:
            v = "ACCEPTED_ARCHIVE_RECEIPT"
        else:
            v = "INCONCLUSIVE"
        runs["P1B-N6"] = {"verdict": v, "recordUsed": fname, "waitReason": frec["WaitEnded"]["reason"], "finalHead": head, "highestHead": max(heads) if heads else None,
                          "returnedCumulativeGas": gas, "genesisHashMatched": genesis_ok, "notes": notes,
                          "receiptLines": {"run": R.log_count("P1B-N6", RECEIPT_PATTERN),
                                           "P1B-C0": R.log_count("P1B-C0", RECEIPT_PATTERN)},
                          "firstReceiptLines": R.log_lines("P1B-N6", RECEIPT_PATTERN)}
    for name, r in runs.items():
        v = r["verdict"]
        if name == "P1B-C0":
            states[name] = {"PASS": "PASS", "FAIL": "FAIL"}.get(v, v)
        elif name in REJECT:
            states[name] = {"REJECTED_AS_EXPECTED": "PASS", "NOT_REJECTED": "FAIL"}.get(v, v if v in ("NOT_RUN", "NEEDS_FOLLOWUP") else "PARTIAL")
        else:
            states[name] = "PARTIAL" if v == "INCONCLUSIVE" else v if v in ("NOT_RUN", "NEEDS_FOLLOWUP") else "PASS"
    return runs, states


def resources(a, R, seq):
    rows, capped, incomplete = [], [], []
    skipped = {e["name"]: e["skipped"] for e in (seq or {}).get("Runs", []) if "skipped" in e}
    last = {}
    for name in RESOURCE_RUNS:
        rec = R.rec(name)
        if name in skipped:
            capped.append(name)
            rows.append({"run": name, "skipped": skipped[name]})
            continue
        if rec is None:
            incomplete.append(name)
            rows.append({"run": name, "notRun": True})
            continue
        w = rec.get("WaitEnded") or {}
        main = R.check(name, "main")
        after = rec.get("DataDirAfter") or {}
        if (w.get("reason") or "").startswith(("data folder cap", "free disk space below")):
            capped.append(name)
        elif not (w.get("reason") == "target reached" and w.get("head") == 8191 and main and main.get("status") == "PASS"):
            incomplete.append(name)
        rows.append({"run": name, "wait": w.get("reason"), "head": w.get("head"), "main": main and main.get("status"),
                     "seconds": rec.get("Seconds"), "bytes": after.get("bytes"), "bytesOnDisk": after.get("bytesOnDisk"),
                     "arenaFiles": after.get("arenaFiles"),
                     "arenaBytes": sum(x["bytes"] for x in after.get("large", []) if "arena" in x["file"].lower()),
                     "arenaBytesOnDisk": sum(x.get("bytesOnDisk") or 0 for x in after.get("large", []) if "arena" in x["file"].lower()),
                     "sparseArenaFiles": sum(1 for x in after.get("large", []) if "arena" in x["file"].lower() and x.get("sparse")),
                     "peakWorkingSetBytes": rec.get("PeakWorkingSetBytes")})
    for name in sorted(os.listdir(a.runs)) if os.path.isdir(a.runs) else []:
        rec = R.rec(name)
        if rec and rec.get("DataDirAfter") and rec.get("FinishedUTC"):
            d = (rec.get("Spec") or {}).get("dataDir")
            if d and (d not in last or last[d][0] < rec["FinishedUTC"]):
                last[d] = (rec["FinishedUTC"], rec["DataDirAfter"]["bytes"], rec["DataDirAfter"]["bytesOnDisk"])
    verdict = "CAPPED" if capped else "INCOMPLETE" if incomplete else "MEASURED"
    return {"verdict": verdict, "rows": rows, "capped": capped, "incomplete": incomplete,
            "RF3": {"dataFolders": len(last), "bytes": sum(v[1] for v in last.values()),
                    "bytesOnDisk": sum(v[2] for v in last.values())}}


def tool_rules(a, R, runner):
    t2_bad = []
    for name in sorted(os.listdir(a.runs)) if os.path.isdir(a.runs) else []:
        rec = R.rec(name)
        if rec is None:
            continue
        b = rec.get("BundleExtract") or {}
        want = (rec.get("Spec") or {}).get("bundleExtractDir")
        if not want or b.get("DOTNET_BUNDLE_EXTRACT_BASE_DIR") != want or \
                "DOTNET_BUNDLE_EXTRACT_BASE_DIR" not in (rec.get("DotnetEnvironmentPresent") or []):
            t2_bad.append(name)
    temp_same = bool(runner) and runner.get("TempNetBefore") == runner.get("TempNetAfter")
    pre = (runner or {}).get("Preflight") or {}
    t1 = bool(pre.get("tools")) and not pre["tools"].get("problems") and pre["tools"].get("runnerListed") and \
        pre.get("toolSums", {}).get("sha256") == pre.get("toolSums", {}).get("expected")
    return {"T1": {"holds": bool(t1), "toolSums": pre.get("toolSums"), "tools": pre.get("tools")},
            "T2": {"holds": not t2_bad and temp_same, "runsWithout": t2_bad, "tempNetUnchanged": temp_same}}


def client_log_findings(a, R):
    out = {}
    for name in sorted(os.listdir(a.runs)) if os.path.isdir(a.runs) else []:
        n = R.log_count(name, CLIENT_NETWORK)
        if n:
            out[name] = {"lines": n, "first": R.log_lines(name, CLIENT_NETWORK, 5)}
    return out


def evaluate(a):
    R = Records(a)
    cont, runner = containment(a, R)
    seq = load_json(os.path.join(a.runner, "sequence.json"))
    runs, states = judge_controls(a, R)
    res = resources(a, R, seq)
    tools = tool_rules(a, R, runner)
    cont["clientLogLines"] = client_log_findings(a, R)
    sv = list(states.values())
    if cont["verdict"] == "NOT_ESTABLISHED":
        verdict = "NOT_STARTED"
    elif cont["verdict"] == "FAILED" or "FAIL" in sv:
        verdict = "FAIL"
    elif "NOT_RUN" in sv or "NEEDS_FOLLOWUP" in sv:
        verdict = "INCOMPLETE"
    elif all(s == "PASS" for s in sv) and res["verdict"] == "MEASURED" and tools["T1"]["holds"] and tools["T2"]["holds"]:
        verdict = "PASS_P1B"
    else:
        verdict = "PARTIAL"
    out = {"Stage": "C6B7D9 pilot P1B (Nethermind), evaluation against the acceptance criteria fixed before the runs",
           "Tool": os.path.basename(__file__), "P1BVerdict": verdict, "ContainmentVerdict": cont["verdict"],
           "Containment": cont, "Controls": runs, "ControlStates": states, "Resources": res, "ToolRules": tools,
           "Sequence": seq and {"stoppedEarly": seq.get("StoppedEarly"), "runsStarted": seq.get("RunsStarted"),
                                "followupsStarted": seq.get("FollowupsStarted")},
           "Runner": runner and {"status": runner.get("Status"), "testMode": runner.get("TestMode"),
                                 "activeCheck": runner.get("ActiveCheck"), "waiting": {
                                     k: (runner.get("Waiting") or {}).get(k) for k in ("established", "atUTC", "waitedSeconds", "readings")}}}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    return out


def main():
    ap = argparse.ArgumentParser()
    for x in ("--runner", "--runs", "--logs", "--p1-runs", "--out"):
        ap.add_argument(x, required=True)
    out = evaluate(ap.parse_args())
    print(out["P1BVerdict"], "| containment:", out["ContainmentVerdict"], "| resources:", out["Resources"]["verdict"],
          "| T1:", out["ToolRules"]["T1"]["holds"], "| T2:", out["ToolRules"]["T2"]["holds"])
    for k, v in out["Controls"].items():
        print("  %-9s %s" % (k, v["verdict"]))
    for p in out["Containment"]["problems"][:10]:
        print("  containment problem:", p)
    return 0 if out["P1BVerdict"] == "PASS_P1B" else 1


if __name__ == "__main__":
    sys.exit(main())
