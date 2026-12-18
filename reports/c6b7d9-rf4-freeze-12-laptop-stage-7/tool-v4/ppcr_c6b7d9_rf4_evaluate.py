"""C6B7D9 RF4, tool-v4: the acceptance criteria, the verdicts and the planning estimates (TR6), fixed before session 1.

For each session, from its collected records: AC1 to AC6 (plan R4 section 7, with CL-1, CL-8 and CL-10) and its verdict.
For RF4: its verdict (CL-13), every budget breach (CL-8), the margin reassessment (section 10, CL-4), each target
recomputed by the targeting rule (CL-9), how each session continued from the one before (section 4.6), every restart's
growth, a table of the archives, the overheads, and the estimates of section 14 with CL-12's definitions.

Every number carries its kind (section 2). Measurements are VERIFIED within their sampling. Estimates are exploratory
planning estimates (ASSUMPTION), never upper bounds: each gives its formula, inputs, flags, environment and limits. A
check that could not be made is reported as "not made", never as passed. AC5 is checked again here, from the hashes and
state roots the runner recorded.

It runs on the PC where Claude works, never on the laptop: it needs geth's full C5I record, which stays there. The runner
uses one part of it on the laptop, Session.ac1(), so that both judge containment by the same rule.

Which measurements may be used is decided once for each session ("eligible"), and for each archive: never those of a session
that ended without its record, that the runner's own fault ended, that is INVALID, or an archive that spans a gap.

Usage: python -I ppcr_c6b7d9_rf4_evaluate.py --sessions DIR --ledger LEDGER.jsonl --geth-index geth_index.json
           --c5i-record checkpoint.json --expected expected.json --out NEW.json [--p1b-later-growth 776089]
"""
import argparse
import calendar
import json
import math
import os
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_rf4_bundle as B  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_target as T  # noqa: E402

GAP = 300.0                     # AC6: no gap longer than 5 minutes
GATE_GAP = 10.0                 # CL-1: a pause longer than 5 gate intervals is a missing gate reading
CAP_STOPS = {"SC2", "SC3a", "SC3b", "SC3c", "SC4", "SC5", "SC10", "SC11", "SC12"}
SLEEP_EVENTS = {42: "sleep", 107: "resume", 506: "standby", 507: "end of standby", 1: "resume"}     # Windows' System log
SESSION_ORDER = ["INVALID", "IMPORT_REJECTED", "VALIDITY_FAILED", "INCOMPLETE", "MEASURED_TO_CAP", "MEASURED"]
GOOD = ("MEASURED", "MEASURED_TO_CAP")
FINDINGS = ("IMPORT_REJECTED", "VALIDITY_FAILED")
P2_WINDOW_SECONDS = 23.25 * 3600      # used only to show a number of sessions: a 24-hour session's import window
P2_ARCHIVES = 550               # archives 0 to 549
C5I_SHA256 = "4066e483ea842e668cb032dc595170596b3f584dc2b3dc5bfd638dae3a1fddb6"       # the record plan R4 names (section 3)
GETH_PEAK = 5_440_000_000       # geth's peak working set, 5.44 GB (section 14, memory)
KINDS = {"Measurement": "VERIFIED within the sampling. A peak is the highest sample at the stated interval; the true peak may be higher",
         "Extrapolation": "ASSUMPTION: an exploratory planning estimate, neither a validated nor a statistical upper bound",
         "Operational limit": "a control the owner approved or a threshold below it, neither a prediction nor a guarantee"}


# F10-01 in general: an accepted session rests on nothing that is not on record. Every field below must be there, "!" also with a value.
# A field that says "nothing went wrong" (Breach, problems, errors) counts as well: without it, that is not known.
NEEDED = """Status! Mode! TestMode Folder! LimitSeconds! Limits! Identity.plan! Identity.clarifications! Identity.tools! Identity.configuration! Identity.client! Approval.approval!
    Approval.sha256! Approval.session! Phases.A.startEpoch! Phases.B.startEpoch! Phases.C.startEpoch! Phases.D.startEpoch! Phases.E.startEpoch! PhaseA.networkEvents.status! PhaseA.power.mains!
    Containment.established! Containment.base! Containment.readingsNotMade! Breach GateFailureUnexplained WatcherFinding Paused Conditions! BudgetBreaches! OwnerStops! Time.sessionSeconds!
    PhaseE.gate.passed! PhaseE.gate.failures! PhaseE.gate.hardwareCounters! PhaseE.countersChanged! PhaseE.powerEvents.events! PhaseE.seconds!
    Import.stop.ids! Import.stop.also! Import.stop.requested! Import.firstBlock! Import.target! Import.lastBlock! Import.importDone Import.importError Import.exitCode! Import.stop Import.forced Import.problems! Import.headAfterImport
    Query.head! Query.archiveEnds! Query.status! Query.complete! Query.failures! Query.exitCode! Query.stop Query.stop.ids! Query.stop.requested! Query.forced""".split()
NEEDED_REAL = ["PhaseA.tools.sha256!", "Watcher.started!", "Watcher.status!", "Watcher.readings!", "Watcher.errors!", "Watcher.maxGap!"] \
    + ["PhaseA.%s.%s!" % (k, x) for k in ("inputs", "client", "expected", "python") for x in ("files", "problems", "sha256")] \
    + ["PhaseE.%s.%s!" % (k, x) for k in ("inputs", "client", "expected") for x in ("files", "problems", "unchanged")] \
    + ["Phase%s.programFiles.%s!" % (p, x) for p in "AE" for x in ("status", "executable", "manifestSha256", "listing.file", "listing.sha256")]
NEEDED_RUN = {"import": """firstBlock! target! startEpoch! exitEpoch! exitCode! firstProgress! lastProgress! lastBlock! importDone importError archiveEnds! stop forced problems! bundleExtractDir!""".split(),
              "query": "startEpoch! exitEpoch! exitCode! stop forced problems! bundleExtractDir! rpcUpSeconds!".split()}
NEEDED_QUERY = "head! status! complete! failures! archiveEnds!".split()


def lacking(o, needed):
    """Which of the needed fields are not in a record."""
    out = []
    for p in needed:
        x, keys = o, p.rstrip("!").split(".")
        for k in keys:
            x = x[k] if isinstance(x, dict) and k in x else lacking
            if x is lacking:
                break
        if x is lacking or p.endswith("!") and x is None:
            out.append(p.rstrip("!"))
    return out


def jsonl(path):
    return C.read_jsonl(path) if os.path.isfile(path) else []


def gaps(times, start, end):
    """The pauses between readings, with those before the first and after the last, as (seconds, from)."""
    t = [start] + sorted(x for x in times if start <= x <= end) + [end]
    return [(b - a, a) for a, b in zip(t, t[1:])]


# ----------------------------------------------------------------------------------------------- one session

class Session:
    def __init__(self, folder, allow_test=False, expected=None, rec=None, strict=False):
        """rec: the session's record while the runner is still writing it. A test's session is excused from what only a real one
        has (file checks, the watcher), unless strict."""
        self.dir, self.expected, self.gaps, given = folder, expected, [], rec
        self.notes, self.load_errors, self.broken = [], [], False

        def read(path, lines=False):
            try:
                value = C.read_jsonl(path) if lines else C.read_json(path)
                if lines and all(isinstance(v, dict) for v in value) or not lines and isinstance(value, dict):
                    return value
                raise ValueError("unexpected record type")
            except (OSError, ValueError, TypeError, RecursionError) as exc:
                self.load_errors.append("%s (%s)" % (os.path.relpath(path, folder), type(exc).__name__))
                return [] if lines else {}
        rec = os.path.join(folder, "session_record.json")
        self.rec = given if given is not None else read(rec) if os.path.isfile(rec) else {"Status": "ENDED_ABRUPTLY"}
        self.gate, self.mem, self.disk, self.events = (read(os.path.join(folder, n + ".jsonl"), True) for n in ("gate", "memory", "disk", "events"))
        self.waited = read(os.path.join(folder, "gate-wait.jsonl"), True)
        self.runs = {k: read(os.path.join(folder, k, "run_record.json")) for k in ("import", "query")
                     if os.path.isfile(os.path.join(folder, k, "run_record.json"))}
        q = os.path.join(folder, "query", "query_results.json")
        self.query = read(q) if os.path.isfile(q) else None
        self.allow_test, self.lenient = allow_test, bool(allow_test and self.rec.get("TestMode") and not strict)
        self.notes = []

    def window(self):
        r = self.rec
        t = r.get("Time") or {}
        start = next((e["epoch"] for e in self.events if e["event"] == "containmentEstablished"), None)
        end = next((e["epoch"] for e in reversed(self.events) if e["event"] == "finalChecksDone"), None)
        return start, end, t

    def wait(self):
        """F9-01: phase B's own gate readings, judged again from the first one on: (violations, unexplained, not made)."""
        out, base = ([], [], []), None
        for g in self.waited:
            ok, fails, odd = C.judge_gate(g, base, G.transmitted)
            base = g.get("hardwareCounters") if base is None else base
            if ok is not True:
                out[0 if ok is False else 1 if odd else 2].append("%s at %s" % ("; ".join(fails)[:200], g.get("utc") or C.utc(g.get("epoch") or 0)))
        return out

    def ac1(self):
        """CONTAINED, FAILED or NOT_ESTABLISHED for phases B to E (IC5, CL-1). A failure that was seen counts, whatever
        else is missing."""
        r, why = self.rec, []
        cont, phase_e = r.get("Containment") or {}, r.get("PhaseE") or {}
        base = {x["ifIndex"]: [x["outOctets"], x["outUcastPkts"], x["outNUcastPkts"]] for x in cont.get("base") or []}
        seen, unexplained, unmade = self.wait()
        failed = ["phase B's wait saw a violation: %s" % x for x in seen[:1]]
        if any(x.startswith(("session_record.json", "gate.jsonl", "gate-wait.jsonl", "events.jsonl")) for x in self.load_errors):
            why.append("unreadable containment records")
        if r.get("Breach"):
            failed.append("a gate check failed: %s" % "; ".join(r["Breach"]["failures"])[:200])
        for g in self.gate:
            if g.get("passed") is False and g.get("breach"):
                failed.append("gate reading at %s failed twice" % C.utc(g["epoch"]))
                break
            if cont.get("base") is not None and g.get("counters") is not None and {c[0]: c[1:] for c in g["counters"]} != base:
                failed.append("transmit counters changed by %s" % C.utc(g["epoch"]))
                break
        final = phase_e.get("gate") or {}
        says = C.gate_says(final.get("failures") or []) if final and not final.get("passed") else None
        if says == "violation":
            failed.append("the final gate check failed")
        if phase_e.get("countersChanged"):
            failed.append("transmit counters changed by the end")
        w = r.get("Watcher") or {}
        found = [x for x in jsonl(os.path.join(self.dir, "netwatch", "watch", "netwatch_events.jsonl")) if x.get("kind") == "finding"]
        real = [x for x in found if "ESTABLISHED" in x.get("entry", "") or "closed connection on a node port" in x.get("rules", [])]
        if found or w.get("status") == "FINDINGS" or r.get("WatcherFinding"):
            (failed if real else self.notes).append("the network watcher found %s" % ("a connection" if real else "a connection attempt, which did not succeed"))
        if failed:
            return "FAILED", failed
        if unexplained:
            why.append("phase B's wait met a gate failure that is not explained: %s" % unexplained[0])
        if unmade:
            why.append("%d gate readings of phase B's wait could not be made" % len(unmade))
        if not self.waited:
            why.append("phase B's gate readings are missing")
        elif not self.lenient and (self.waited[0].get("reading") != 1 or not self.waited[-1].get("full")
                                   or not self.waited[-1].get("passed") or cont.get("readingsNotMade") != 0):
            why.append("phase B has no complete wait")
        if not self.lenient and cont.get("base") is not None:
            for hw in (self.waited[0].get("hardwareCounters") if self.waited else None, final.get("hardwareCounters")):
                if hw is not None and G.transmitted(cont["base"], hw):
                    return "FAILED", ["transmit counters changed between recorded checks"]
        if not cont.get("established"):
            return "NOT_ESTABLISHED", ["containment was never established"] + why
        lacks = lacking(r, ["Breach", "GateFailureUnexplained", "WatcherFinding", "Containment.base!", "PhaseE.gate.hardwareCounters!"])
        if lacks:
            why.append("not on record: %s" % ", ".join(lacks))
        if any(g.get("passed") is True and g.get("counters") is None for g in self.gate):
            why.append("gate readings without the transmit counters")
        start, end, _ = self.window()
        if start is None or end is None:
            return "NOT_ESTABLISHED", ["no record of the checks at the end"]
        ready = [g["epoch"] for g in self.waited if g.get("passed") and g.get("epoch")]      # phase B's wait counts as well (F9-01)
        good = sorted(ready + [g["epoch"] for g in self.gate if g.get("passed") is True])
        long = [g for g in gaps(good, min([start] + ready), end) if g[0] > GATE_GAP]
        if long:
            why.append("%d pauses of more than %d s between gate readings, the longest %.0f s" % (len(long), GATE_GAP, max(x[0] for x in long)))
        if any(g.get("passed") is None and not g.get("note") for g in self.gate):
            why.append("gate readings that could not be made")
        odd = [g for g in self.gate if g.get("unexplained")]
        if odd or says == "unknown":
            why.append("a gate failure that is not explained: %s" % ("; ".join(odd[0]["failures"] if odd else final.get("failures") or ["no reason was given"]))[:200])
        why += self.unchecked_starts()
        once = sum(1 for g in self.gate if g.get("note"))
        if once:
            self.notes.append("%d gate readings were made outside the 2-second rhythm: the last check before a start, or again after one that could not be made" % once)
        if not final.get("passed") or phase_e.get("countersChanged") is None:
            why.append("no final gate check, or one that could not be made")
        if w or not self.lenient:
            kinds = {x.get("kind") for x in jsonl(os.path.join(self.dir, "netwatch", "watch", "netwatch_events.jsonl"))}
            if w.get("status") not in ("NO_FINDINGS", "FINDINGS") or w.get("errors") != 0 or not w.get("readings") or (w.get("maxGap") or 99) > GATE_GAP or not {"start", "end"} <= kinds:
                why.append("the watcher's record is missing or has gaps")
        return ("NOT_ESTABLISHED", why) if why else ("CONTAINED", [])

    def launches(self):
        """Every program that ran, the gate reading made for its own start, and the seconds from that reading to the start."""
        out, before = [], 0.0
        for e in self.events:
            if e["event"] == "processStart":
                at = e.get("at") or e["epoch"]
                last = [g for g in self.gate if str(g.get("note")).startswith(C.LAST_CHECK) and before < g["epoch"] <= at + 0.01]
                out.append({"run": e.get("run"), "gatePassed": bool(last) and last[-1].get("passed") is True,
                            "gateToStartSeconds": round(at - last[-1]["epoch"], 3) if last else None})
                before = at                              # one start's check does not stand for the next
        return out

    def unchecked_starts(self):
        """F8-01: every program that ran needs a gate reading of its own, made for its last check just before, that passed."""
        return ["%s started without a last gate check that passed" % x["run"] for x in self.launches() if not x["gatePassed"] or x["gateToStartSeconds"] > GATE_GAP]

    def ends_absent(self):
        """The archives whose end the node should have been asked about, by its own head, and for which no answer is on record."""
        lim, got = self.rec.get("Limits") or C.LIMITS, {x["archive"] for x in self.query.get("archiveEnds", [])}
        return [k for k in range(lim["firstArchive"], lim["lastArchive"] + 1) if C.archive_end(k, lim) <= (self.query.get("head") or -1) and k not in got]

    def ends_wrong(self):
        """AC5 again, from what the node returned: the archive ends whose hash or state root is not the archive's, or geth's."""
        bad, head = [], self.query.get("head")
        got = {x["archive"]: x for x in self.query.get("archiveEnds", [])}
        for e in self.expected["ArchiveEnds"]:
            if head is None or e["block"] > head:
                break
            if e["archive"] not in got:                              # missing, not wrong: see ends_absent
                continue
            want = [(e["hash"], e["header"]["stateRoot"])] + ([(e["geth"]["hash"], e["geth"]["stateRoot"])] if e.get("geth") else [])
            x = got[e["archive"]]
            if any((x.get("hash"), x.get("stateRoot")) != w for w in want):
                bad.append(e["archive"])
        return bad

    def program_files(self):
        """AC3, F10-01: whether the client ran from the files P1's bundle manifest lists. Judged again from what the runner found in
        phase A and in phase E, not from its word. Returns (True, []); (False, why) if a file was changed or is missing; (None, why)
        if that was not shown: no look, a folder or file that could not be read, something nobody expected, or records that
        contradict each other."""
        r, why, answers = self.rec, [], []
        if self.lenient and (r.get("PhaseA") or {}).get("programFiles") is None:
            return True, []                                          # a test without made-up files
        for phase in "AE":
            said = (r.get("Phase" + phase) or {}).get("programFiles")
            if not said or not said.get("listing"):
                answers.append(None)
                why.append("phase %s: %s" % (phase, "; ".join((said or {}).get("why") or ["the client's unpacked files were not looked at"])))
                continue
            try:
                test = said.get("testManifest") if self.allow_test and r.get("TestMode") else None
                if test:
                    if test != "synthetic_bundle_%s.json" % phase:
                        raise ValueError("wrong synthetic reference name")
                    test = os.path.join(self.dir, test)
                m = B.load(test, said["manifestSha256"]) if test else B.load()
                f = os.path.join(self.dir, os.path.basename(said["listing"]["file"]))
                if said["manifestSha256"] != (C.sha256_file(test) if test else B.MANIFEST_SHA256) or C.sha256_file(f) != said["listing"]["sha256"]:
                    raise ValueError("what was found, or the list it was compared with, is not what the record names")
                found = C.read_json(f)
                if said["listing"]["file"] != "program_files_%s.json" % phase:
                    raise ValueError("wrong phase listing")
                if not self.lenient and not isinstance(found.get("client"), dict):
                    raise ValueError("no zip inventory observation")
                here = B.compare(found["extractDir"], m, said["executable"], found.get("client"))
            except (OSError, ValueError, LookupError, TypeError, AttributeError) as e:
                answers.append(None)
                why.append("phase %s: the records could not be judged again: %s" % (phase, e))
                continue
            fresh = phase == "A" and r.get("Mode") in ("start-check", "dry-run") and here["status"] == "ABSENT"      # nothing unpacked before the first start
            if here["status"] == "DIFFERENT":
                answers.append(False)
                why.append("phase %s: %s" % (phase, "; ".join(here["why"])))
            elif any(k not in said or said[k] != v for k, v in here.items()):
                answers.append(None)
                why.append("phase %s: the runner said %s, and what it found shows %s" % (phase, said["status"], here["status"]))
            else:
                answers.append(True if here["status"] == "MATCH" or fresh else None)
                if answers[-1] is None:
                    why.append("phase %s: %s" % (phase, "; ".join(here["why"]) or here["status"]))
        return False if False in answers else None if None in answers else True, why

    def never_collected(self, lacks):
        """Plan R4, section 7: evidence that was never collected makes a session INCOMPLETE, and its measurements are still used. Which
        of the lacks are that, by the session's own record? Phase D, if the record gives the reason it did not run and nothing of a
        query run exists; the answers of a phase D that ran and did not finish, if every record says so; the stop of a node that exited
        by itself; the counters of a final gate check that could not be made. A lack that another record contradicts is never excused."""
        r, out = self.rec, []
        if self.load_errors:
            return out
        ev = {k: {e.get("event") for e in self.events if str(e.get("run")).endswith("-" + k)} for k in ("import", "query")}
        blank = lambda o, k: k in o and o[k] is None  # noqa: E731     (on record as null, not missing)
        if r.get("EndReason") and not r.get("Query") and self.query is None and "query" not in self.runs and not os.path.isdir(os.path.join(self.dir, "query")) \
                and not ev["query"] & {"processStart", "rpcUp", "stopRequested", "exit"}:
            told = [x.get("phase") for x in self.events if x.get("event") == "phase"]
            out += [x for x in lacks if x.startswith(("Query.", "query/", "missing query event", "query answers", "query count")) or x == "incomplete run evidence: Query"
                    or x == "Phases.D.startEpoch" and "D" not in told
                    or x == "missing or disordered phase events" and told == list("BCE") and "D" not in (r.get("Phases") or {})]
        said, q, run = r.get("Query") or {}, self.query or {}, self.runs.get("query") or {}
        if said.get("complete") is False and q.get("complete") is False and run and said.get("status") == q.get("status") != "PASS":
            out += [x for x in lacks if x == "query answers incomplete"
                    or x in ("Query.head", "query/query_results.json: head") and blank(said, "head") and q.get("head") is None
                    or x == "query/query_results.json: archiveEnds" and "archiveEnds" not in q and said.get("archiveEnds") == 0
                    or x in ("query/run_record.json: rpcUpSeconds", "missing query event: rpcUp") and blank(run, "rpcUpSeconds") and blank(said, "rpcUpSeconds") and "rpcUp" not in ev["query"]]
        for part, kind in (("Import", "import"), ("Query", "query")):
            if blank(r.get(part) or {}, "stop") and blank(self.runs.get(kind) or {}, "stop") and "stopRequested" not in ev[kind]:
                out += [x for x in lacks if x.startswith(part + ".stop.") or x == "missing %s event: stopRequested" % kind]
        gate = (r.get("PhaseE") or {}).get("gate") or {}
        if gate.get("failures") and gate.get("passed") is not True and gate.get("hardwareCounters") is None:
            out += [x for x in lacks if x in ("PhaseE.gate.hardwareCounters", "PhaseE.countersChanged")]
        return out

    def not_on_record(self):
        """F10-01 in general: what an accepted session needs and this one's records lack, or where they contradict each other."""
        r, out = self.rec, list(self.load_errors)
        out += lacking(r, NEEDED + ([] if self.lenient else NEEDED_REAL))
        for k, needed in NEEDED_RUN.items():
            run = self.runs.get(k)
            out += ["%s/run_record.json" % k] if run is None else ["%s/run_record.json: %s" % (k, x) for x in lacking(run, needed)]
        out += ["query/query_results.json"] if self.query is None else ["query/query_results.json: %s" % x for x in lacking(self.query, NEEDED_QUERY)]
        imp, lim = self.runs.get("import") or {}, r.get("Limits") or C.LIMITS
        for part, of, keys in (("Import", imp, list(r.get("Import") or {})), ("Query", self.query or {}, ("head", "status", "complete")), ("Query", self.runs.get("query") or {}, ("exitCode", "stop", "forced"))):
            differ = [k for k in keys if k in (r.get(part) or {}) and k in of and r[part][k] != of[k]]
            if differ:
                out.append("the session's record and the %s run's differ in %s" % (part.lower(), ", ".join(differ)))
        if r.get("Folder") not in (None, os.path.basename(os.path.normpath(self.dir))):
            out.append("the record is another session's")
        prog, ends = jsonl(os.path.join(self.dir, "import", "progress.jsonl")), {}
        if imp.get("firstProgress") and not prog:
            out.append("import/progress.jsonl")
        elif prog and not lacking(imp, NEEDED_RUN["import"]):
            k = C.archive_of(imp["firstBlock"], lim)
            for p in prog:                                           # the archive ends again, from the progress lines themselves
                while k <= lim["lastArchive"] and p["block"] >= C.archive_end(k, lim):
                    ends[str(k)], k = (p["t"], p["block"]), k + 1
            if ends != {k: (v.get("t"), v.get("block")) for k, v in imp["archiveEnds"].items()}:
                out.append("the archive ends do not follow from the progress lines")
            if imp["lastBlock"] != max(p["block"] for p in prog):
                out.append("highest progress block differs from lastBlock")
            if any(prog[i]["t"] != imp[x].get("t") or prog[i]["block"] != imp[x].get("block") for i, x in ((0, "firstProgress"), (-1, "lastProgress"))):
                out.append("the first or last progress line is not the record's")
        q, summary = self.query or {}, r.get("Query") or {}
        if summary.get("archiveEnds") != len(q.get("archiveEnds", [])) or summary.get("failures") != q.get("failures", [])[:20]:
            out.append("query count or failures disagree")
        if q.get("complete") is not True:
            out.append("query answers incomplete")
        elif self.ends_absent():
            out.append("archive answers missing")
        if q.get("complete"):
            answers = q.get("archiveEnds", [])
            if len({x["archive"] for x in answers}) != len(answers) or any(
                    x.get("block") != C.archive_end(x["archive"], lim) or x["block"] > q["head"] or
                    x["archive"] < lim["firstArchive"] or x["archive"] > lim["lastArchive"] or
                    lacking(x, ["hash!", "stateRoot!", "pass!"]) for x in answers):
                out.append("inconsistent archive answers")
        for kind, required in (("import", ("processStart", "firstProgress", "stopRequested", "exit")),
                               ("query", ("processStart", "rpcUp", "stopRequested", "exit"))):
            seen = {event.get("event") for event in self.events if str(event.get("run")).endswith("-" + kind)}
            out += ["missing %s event: %s" % (kind, name) for name in required if name not in seen]
        if [x.get("phase") for x in self.events if x.get("event") == "phase"] != list("BCDE"):
            out.append("missing or disordered phase events")
        if None in self.window()[:2]:
            out.append("missing containment or final event")
        if not self.lenient:
            kinds = {x.get("kind") for x in jsonl(os.path.join(self.dir, "netwatch", "watch", "netwatch_events.jsonl"))}
            if not {"start", "end"} <= kinds:
                out.append("the watcher's start or end line")
            if r.get("Mode") != "session" or type(r.get("TestMode")) is not bool:
                out.append("wrong session mode")
            ident = r.get("Identity") or {}
            if ident.get("plan") != C.PLAN_SHA256 or ident.get("clarifications") != C.CLARIFICATIONS_SHA256:
                out.append("plan or clarifications do not match")
            if any(not isinstance(h, str) or len(h) != 64 or set(h.lower()) - set("0123456789abcdef")
                   for h in [ident.get(k) for k in ("tools", "configuration", "client")] + [(r.get("Approval") or {}).get("sha256")]):
                out.append("invalid identity or approval digest")
            if (r.get("Identity") or {}).get("client") != ((r.get("PhaseA") or {}).get("programFiles") or {}).get("executable"):
                out.append("executable identity differs")
            if not r.get("TestMode") and lim != C.LIMITS:
                out.append("limits differ from R4")
            pa = r.get("PhaseA") or {}
            if (pa.get("power") or {}).get("mains") is not True or (pa.get("networkEvents") or {}).get("status") != "NO_CONNECTION_FOUND":
                out.append("admission not established")
            if (r.get("Watcher") or {}).get("started") is not True:
                out.append("watcher start not established")
            if not any(x.get("memory") for x in self.mem) or not any(x.get("power") for x in self.disk) or not any(
                    x.get("folder") and x.get("free") is not None for x in self.disk):
                out.append("resource measurements absent")
            if not all((self.disk, self.mem, self.waited, self.gate, self.events)):
                out.append("required reading series absent")
            for part in ("Import", "Query"):
                entry = self.runs.get(part.lower()) or {}
                if not entry.get("bundleExtractDir") or not isinstance(entry.get("problems"), list):
                    out.append("incomplete run evidence: " + part)
            if (self.runs.get("query") or {}).get("query", q) != q:
                out.append("query run disagrees with answers")
            out += self.records_manifest()
        return out

    def records_manifest(self):
        """IC6: the list the runner wrote of its own records at the very end. Every file must be there and the same, and no other."""
        p = os.path.join(self.dir, "RECORDS_MANIFEST.json")
        if not os.path.isfile(p):
            return ["RECORDS_MANIFEST.json"]
        manifest, found = C.read_json(p), B.listing(self.dir)
        if manifest.get("Folder") != os.path.basename(os.path.normpath(self.dir)) or found["others"]:
            return ["wrong records folder or special files"]
        want = manifest["files"]
        have = {k: v for k, v in found["files"].items() if k != "RECORDS_MANIFEST.json"}
        bad = sorted(k for k in set(want) | set(have) if want.get(k) != have.get(k))
        return (["records that are not as the runner listed them: %s" % ", ".join(bad[:8])] if bad else []) + found["errors"]

    def evaluate(self):
        """The verdict, and whether this session's measurements may be used. Records that cannot be judged are never accepted."""
        self.broken = False
        self.gaps, never = [], []
        try:
            lacks = self.not_on_record() if "Import" in self.rec else ["no import record"]
            if self.load_errors:
                self.broken = True
            e = self.judge(lacks)
            never = self.never_collected(lacks)
            lacks = [x for x in lacks if x not in never]
            if not isinstance(e["session"], (int, type(None))):
                raise ValueError("wrong session number type")
        except (LookupError, TypeError, ValueError, AttributeError, ArithmeticError, RecursionError, OSError) as x:
            self.broken = True
            try:
                ac1, w1 = self.ac1()
            except Exception as y:
                ac1, w1 = "NOT_ESTABLISHED", ["the records could not be judged: %r" % y]
            folder = os.path.basename(self.dir)
            number = folder.split("-")[1:2]
            e = {"session": int(number[0]) if number and number[0].isascii() and number[0].isdigit() and len(number[0]) < 10 else None, "folder": os.path.basename(self.dir), "status": self.rec.get("Status"),
                 "verdict": "INVALID" if ac1 == "FAILED" else "INCOMPLETE", "why": ["the records cannot be judged: %r" % x] + w1, "AC": {"AC1": ac1}, "overheads": {}, "peaks": None, "notes": self.notes}
            lacks = ["something the evaluation needs: %r" % x]
        why = "it ended without its record" if self.rec.get("Status") == "ENDED_ABRUPTLY" else "the runner's own fault ended it" if self.rec.get("Status") == "ERROR" else \
            "it is %s" % e["verdict"] if e["verdict"] in ("INVALID", "NOT_RUN") else \
            "it is %s, a finding: its figures need a methodological evaluation first" % e["verdict"] if e["verdict"] in FINDINGS else \
            "%s is not established, so it is not shown what ran, or on what" % " and ".join(k for k in ("AC2", "AC3") if k in e["AC"] and e["AC"][k] is None) \
            if any(k in e["AC"] and e["AC"][k] is None for k in ("AC2", "AC3")) else "its records are not whole: %s" % "; ".join(lacks)[:300] if lacks else None
        if never:
            never = ["phase D or the end of a run: %s" % x for x in never]
        return dict(e, notOnRecord=lacks, notCollected=never, eligible=why is None, notEligible=why, findings=e.get("findings", []))

    def judge(self, lacks=()):
        r = self.rec
        out = {"session": (r.get("Approval") or {}).get("session"), "folder": os.path.basename(self.dir), "status": r.get("Status")}
        if r.get("TestMode") and not self.allow_test:
            return dict(out, verdict="INVALID", why=["made in test mode"], AC={})
        ac, why = {}, []
        ac["AC1"], w1 = self.ac1()
        if "Import" not in r:                        # no import run, or one that ended with the session's record or the runner
            out["session"] = out["session"] or int(out["folder"].split("-")[1])
            ran = os.path.isdir(os.path.join(self.dir, "import")) and (r.get("StartRefused") or {}).get("run") != "import"
            why = ["the session ended without its record: a closed window, a power cut or a crash"] if r.get("Status") == "ENDED_ABRUPTLY" \
                else [r.get("Refused") or r.get("EndReason") or "no import run started"]
            return dict(out, verdict="INVALID" if ac["AC1"] == "FAILED" else "INCOMPLETE" if ran else "NOT_RUN", overheads={}, notes=self.notes,
                        why=why + (w1 if ac["AC1"] == "FAILED" else []) + (["nothing it measured is used"] if ran else []), AC={"AC1": ac["AC1"]})
        pa, pe = r.get("PhaseA") or {}, r.get("PhaseE") or {}

        def held(k, phases="AE"):
            """Whether a set of files was checked and right in each phase: True, False, or None if a check is not on record."""
            looks = [(r.get("Phase" + p) or {}).get(k) for p in phases]
            if any(x and (x.get("problems") or x.get("unchanged") is False) for x in looks):
                return False
            return True if all(x and x.get("files") and (p == "A" or x.get("unchanged") is True) for p, x in zip(phases, looks)) else None

        def both(*parts):
            return False if False in parts else None if None in parts else True
        ac["AC2"] = both(held("inputs"), held("expected"))
        folders = {x.get("bundleExtractDir") for x in self.runs.values()}
        intact, about = self.program_files()
        pins, named = pa.get("tools") or {}, (r.get("Identity") or {}).get("tools")
        tools = False if pins.get("problems") else None if not pins.get("sha256") or not named else pins["sha256"] == named
        ac["AC3"] = both(held("client"), held("python", "A"), tools, len(folders) == 1 or None)
        if self.lenient:                                             # a test's session checks no real files
            ac["AC2"], ac["AC3"] = ac["AC2"] is not False, ac["AC3"] is not False
        ac["AC3"] = both(ac["AC3"], intact)
        ap, number = r.get("Approval") or {}, int(out["folder"].split("-")[1])
        ac["AC4"] = False if ap.get("approval") not in (None, "AP5") or ap.get("session") not in (None, number) else None if lacking(ap, ["approval!", "session!", "sha256!"]) else True
        q = self.query
        peers = [f for f in (q or {}).get("failures", []) if "peers" in f]
        self.notes += peers                                              # a report of peers is kept; AC5 is about the chain
        none_due = bool(q) and q.get("complete") and (q.get("head") or 0) < C.archive_end(0, r.get("Limits") or C.LIMITS)
        if none_due:
            self.notes.append("the head is below the first archive end: AC5 had no archive end to check")
        ac["AC5"] = None if q is None or not (q.get("archiveEnds") or none_due) else \
            all(x["pass"] for x in q["archiveEnds"]) and not [f for f in q.get("failures", []) if f not in peers]
        if ac["AC5"] and q.get("complete") and self.ends_absent():
            ac["AC5"] = None
            why.append("AC5 is not established: no answer on record for archives %s" % self.ends_absent()[:20])
        if ac["AC5"] is not None and self.expected is not None and q.get("complete"):
            wrong = self.ends_wrong()
            if wrong:
                ac["AC5"] = False
                q.setdefault("failures", []).append("checked again here: archives %s differ from the expected values" % wrong[:20])
        start, end, _ = self.window()
        why6 = ["not on record, or contradictory: %s" % "; ".join(lacks)[:600]] if lacks else []
        if r.get("Status") != "FINISHED":
            why6.append("by its record, the session did not finish")
        imp = self.runs.get("import") or {}
        if start is not None and end is not None:
            series = [("gate", [g["epoch"] for g in self.gate], start, end), ("memory", [m["epoch"] for m in self.mem if m.get("memory")], start, end),
                      ("disk", [d["epoch"] for d in self.disk if d.get("folder") and d.get("free") is not None], start, end),
                      ("power", [d["epoch"] for d in self.disk if d.get("power")], start, end)]
            series += [("node's memory (%s run)" % k, [m["epoch"] for m in self.mem if m.get("node")], x["startEpoch"], x["exitEpoch"])
                       for k, x in self.runs.items() if x.get("exitEpoch")]
            for n, ts, a, b in series:
                long = [g for g in gaps(ts, a, b) if g[0] > GAP]
                self.gaps += [{"series": n, "from": g[1], "to": g[1] + g[0]} for g in long]
                if long:
                    why6.append("a gap of %.0f s in the %s readings" % (max(long)[0], n))
        else:
            why6.append("the session's start or end checks are not recorded")
        prog = jsonl(os.path.join(self.dir, "import", "progress.jsonl"))
        if prog and imp.get("firstProgress") and imp.get("lastProgress"):
            long = [g for g in gaps([p["t"] for p in prog], imp["firstProgress"]["t"], imp["lastProgress"]["t"]) if g[0] > GAP]
            self.gaps += [{"series": "progress lines", "from": g[1], "to": g[1] + g[0]} for g in long]
            if long:
                why6.append("a gap of %.0f s in the progress lines" % max(long)[0])
        if not imp.get("firstProgress"):
            why6.append("the import wrote no progress line")
        need = {"import": ["processStart", "firstProgress", "stopRequested", "exit"], "query": ["processStart", "rpcUp", "stopRequested", "exit"]}
        for k in self.runs:
            lost = [x for x in need[k] if not any(e["event"] == x and str(e.get("run")).endswith("-" + k) for e in self.events)]
            if lost:
                why6.append("the %s run's events lack %s" % (k, ", ".join(lost)))
        lim, t_b = r.get("Limits") or C.LIMITS, ((r.get("Phases") or {}).get("B") or {}).get("startEpoch")
        if "query" in self.runs and t_b and self.runs["query"]["startEpoch"] > t_b + r["LimitSeconds"] - lim["phaseDBeforeLimitSeconds"]:
            why6.append("phase D started later than CL-10 allows")
        target, past = r["Import"].get("target") or 0, []
        for what, b in (("the import's progress", r["Import"].get("lastBlock")), ("JSON-RPC after the import", r["Import"].get("headAfterImport")),
                        ("the query-only run", (r.get("Query") or {}).get("head"))):
            if (b or 0) > target:
                past.append("%s: block %d" % (what, b))
        findings = ["SC8: the head passed the import's target, block %d (%s)" % (target, "; ".join(past))] if past else []
        why6 += findings                             # never MEASURED or MEASURED_TO_CAP, whatever else stopped the import
        if "events" not in (pe.get("powerEvents") or {}):
            why6.append("Windows' sleep and resume events were not read")
        logged = sorted({SLEEP_EVENTS[e["id"]] for e in (pe.get("powerEvents") or {}).get("events", []) if e["id"] in SLEEP_EVENTS})
        if logged:                              # a screen that goes dark can log "standby" while every program runs on
            self.notes.append("Windows logged during the session: %s. The gate's readings show whether the runner paused" % ", ".join(logged))
        if not (r.get("Query") or {}).get("complete"):
            why6.append("phase D's queries were not completed%s" % (": %s" % r["EndReason"] if r.get("EndReason") else ""))
        if not pe.get("gate") or (not self.lenient and not pe.get("inputs")):
            why6.append("phase E's checks are missing")
        if r.get("Paused"):
            p = r["Paused"]
            backed = [SLEEP_EVENTS[e["id"]] for e in (pe.get("powerEvents") or {}).get("events", []) if e["id"] in SLEEP_EVENTS
                      and p["fromEpoch"] - 60 <= calendar.timegm(time.strptime(e["utc"], "%Y-%m-%dT%H:%M:%SZ")) <= p["toEpoch"] + 60]
            why6.append("the readings paused for %d s, %s" % (p["toEpoch"] - p["fromEpoch"], "and Windows logged a sleep or a resume then: the computer slept" if backed else
                                                             "with no sleep in Windows' log: the cause is not established"))
        stop = r["Import"].get("stop") or {}
        ids = set(stop.get("ids") or []) | {x["id"] for x in stop.get("also") or []}      # every condition that held counts (CL-8)
        if not r["Import"].get("stop") and not r["Import"].get("forced"):
            why6.append("the node exited by itself")
        if ids & {"SC1", "CL-1", "SC6", "SC8", "SC9"}:
            why6.append("the import was stopped by %s" % ", ".join(sorted(ids & {"SC1", "CL-1", "SC6", "SC8", "SC9"})))
        ac["AC6"] = not why6
        reached = bool(r["Import"].get("importDone")) and r["Import"].get("lastBlock") == r["Import"].get("target") \
            and (r.get("Query") or {}).get("head") == r["Import"].get("target")
        verdicts = []
        if ac["AC1"] == "FAILED" or False in (ac["AC2"], ac["AC3"], ac["AC4"]):
            verdicts.append("INVALID")
            why += (w1 if ac["AC1"] == "FAILED" else []) + [k for k in ("AC2", "AC3", "AC4") if ac[k] is False] + (about if intact is False else [])
        if r["Import"].get("importError"):
            verdicts.append("IMPORT_REJECTED")
            why.append("the node rejected a genuine archive: %s" % r["Import"]["importError"]["message"][:200])
        if ac["AC5"] is False:
            verdicts.append("VALIDITY_FAILED")
            why += (q.get("failures") or [])[:10]
        if why6 or ac["AC1"] == "NOT_ESTABLISHED" or None in (ac["AC2"], ac["AC3"], ac["AC4"], ac["AC5"]):
            verdicts.append("INCOMPLETE")
            why += why6 + (w1 if ac["AC1"] == "NOT_ESTABLISHED" else []) + ["%s is not established: the evidence is missing" % k for k in ("AC2", "AC3", "AC4") if ac[k] is None] + (about if intact is None else [])
        if reached:
            verdicts.append("MEASURED")
        elif ids and ids <= CAP_STOPS:
            verdicts.append("MEASURED_TO_CAP")
            why.append("stopped by %s" % ", ".join(sorted(ids)))
        else:
            verdicts.append("INCOMPLETE")
            why.append("the target was not reached, and no limit or owner's stop explains it")
        out.update(verdict=min(verdicts, key=SESSION_ORDER.index), why=why, AC=ac, notes=self.notes,
                   findings=findings, stopIds=sorted(ids), conditions=sorted(r.get("Conditions") or {}), budgetBreaches=r.get("BudgetBreaches") or [],
                   firstBlock=r["Import"].get("firstBlock"), lastBlock=r["Import"].get("lastBlock"), target=r["Import"].get("target"),
                   head=(r.get("Query") or {}).get("head"), time=r.get("Time"), overheads=self.overheads(),
                   peaks=self.peaks(), gaps=self.gaps, launches=self.launches())
        return out

    def span(self, t0, t1):
        """What a stretch of the session added: the data folder between the samples around it, and the node's peak in it."""
        f = [d for d in self.disk if d.get("folder")]
        before, after = [d for d in f if d["epoch"] <= t0], [d for d in f if d["epoch"] >= t1]
        ws = [m["node"]["workingSet"] for m in self.mem if m.get("node") and t0 <= m["epoch"] <= t1]
        out = {"folderGrowth": None, "arenaFiles": None, "arenaBytes": None, "peakWorkingSet": max(ws, default=None)}
        if before and after:
            x, y = before[-1]["folder"], after[0]["folder"]
            out.update(folderGrowth=y["allocated"] - x["allocated"], arenaFiles=y["arenaFiles"] - x["arenaFiles"],
                       arenaBytes=y["arenaAllocated"] - x["arenaAllocated"])
        return out

    def overheads(self):
        """Every second once: import time from the first progress line to the last; everything else is overhead. With the
        disk and memory each stretch added (section 6)."""
        r, imp, qry = self.rec, self.runs.get("import") or {}, self.runs.get("query") or {}
        total = (r.get("Time") or {}).get("sessionSeconds")
        fp, lp = imp.get("firstProgress"), imp.get("lastProgress")
        it = None if not fp or not lp else lp["t"] - fp["t"]
        start, _, _ = self.window()
        phases = r.get("Phases") or {}
        d = {"sessionSeconds": total, "importSeconds": it, "overheadSeconds": None if it is None or total is None else round(total - it, 1), "added": {}}
        if start and phases.get("B"):
            d["containmentWait"] = round(start - phases["B"]["startEpoch"], 1)
        if imp and fp:
            d["importStartUp"] = round(fp["t"] - imp["startEpoch"], 1)
            d["added"]["importStartUp"] = self.span(imp["startEpoch"], fp["seen"])
        if imp and lp:
            d["importShutdown"] = round(imp["exitEpoch"] - lp["t"], 1)
            d["added"]["importShutdown"] = self.span(lp["seen"], imp["exitEpoch"])
        if qry and qry.get("exitEpoch"):
            d["queryRun"] = round(qry["exitEpoch"] - qry["startEpoch"], 1)
            d["queryStartUp"] = qry.get("rpcUpSeconds")
            d["added"]["queryRun"] = self.span(qry["startEpoch"], qry["exitEpoch"])
        d["finalChecks"] = (r.get("PhaseE") or {}).get("seconds")
        return d

    # ------------------------------------------------------------------------- measurements for section 14

    def restart_growth(self, kind):
        """What a restart of an existing database added: over the import run's start-up, or over the whole query-only run,
        which writes nothing else."""
        start, end = self.run_times(kind)
        g = None if start is None or end is None else self.span(start, end)
        return g if g and g["folderGrowth"] is not None else None

    def run_times(self, kind):
        """When a run's program started, and the end of the stretch that shows what its start added: from its record or, if the
        session died before that was written, from the events."""
        r = self.runs.get(kind)
        if r and r.get("startEpoch"):
            return r["startEpoch"], (r.get("firstProgress") or {}).get("seen") if kind == "import" else r.get("exitEpoch")
        at = {e["event"]: e.get("at") or e["epoch"] for e in self.events if str(e.get("run")).endswith("-" + kind)}
        return at.get("processStart"), at.get("firstProgress" if kind == "import" else "exit")

    def in_gap(self, run, k):
        """Whether archive k of an import run spans a gap in the records (section 7: INCOMPLETE)."""
        a, b = run["archiveEnds"].get(str(k - 1)), run["archiveEnds"].get(str(k))
        return bool(a and b) and any(g["from"] < b["t"] and g["to"] > a["t"] for g in self.gaps)

    def peaks(self):
        m = [x["memory"] for x in self.mem if x.get("memory")]
        n = [x["node"] for x in self.mem if x.get("node")]
        d = [x for x in self.disk if x.get("folder")]
        return {"sampleSeconds": {"memory": 2, "disk": 15}, "workingSet": max((x["workingSet"] for x in n), default=None),
                "privateBytes": max((x["private"] for x in n), default=None), "commit": max((x["commit"] for x in n), default=None),
                "availableLowest": min((x["available"] for x in m), default=None), "commitShareHighest": max((x["commitShare"] for x in m), default=None),
                "computerCommitHighest": max((x["commit"] for x in m), default=None),
                "folderHighest": max((x["folder"]["allocated"] for x in d), default=None), "freeLowest": min((x["free"] for x in d if x.get("free")), default=None)}

    def start_ups(self):
        out = []
        for k in ("import", "query"):
            r = self.runs.get(k)
            if r and r.get("startEpoch"):
                end = r["firstProgress"]["seen"] if k == "import" and r.get("firstProgress") else r["startEpoch"] + (r.get("rpcUpSeconds") or 0)
                out.append((r["startEpoch"], end))
        return out

    def rises(self):
        """The largest increases between two samples in a row, outside start-ups and, reported separately, in them (CL-4)."""
        su = self.start_ups()
        inside = lambda t: any(a <= t <= b for a, b in su)  # noqa: E731
        fold = [(d["epoch"], d["folder"]["allocated"]) for d in self.disk if d.get("folder")]
        ws = [(m["epoch"], m["node"]["workingSet"]) for m in self.mem if m.get("node")]
        pairs = {"folder": list(zip(fold, fold[1:])), "workingSet": [(a, b) for a, b in zip(ws, ws[1:]) if b[0] - a[0] < 10]}
        out = {k: max([0] + [b[1] - a[1] for a, b in v if not inside(b[0])]) for k, v in pairs.items()}
        out["inStartUps"] = {k: max([0] + [b[1] - a[1] for a, b in v if inside(b[0])]) for k, v in pairs.items()}
        h = []
        for r in self.runs.values():
            if r.get("stop") and r.get("exitEpoch"):
                before = [x for x in fold if x[0] <= r["stop"]["requested"]]
                after = [x for x in fold if x[0] >= r["exitEpoch"]]
                if before and after:
                    h.append(after[0][1] - before[-1][1])
        out["duringShutdown"] = max(h, default=None)
        return out

    def overshoots(self):
        """At each stop a threshold caused: the highest sample from then on, minus the threshold (section 10)."""
        lim, out = self.rec.get("Limits") or C.LIMITS, []
        for k, r in self.runs.items():
            stop = r.get("stop") or {}
            ids = set(stop.get("ids") or []) | {x["id"] for x in stop.get("also") or []}
            end = (r.get("exitEpoch") or 0) + 60
            if "SC2" in ids:
                first = (self.rec.get("ImportAdmission") or {}).get("reserve") == 0
                keep = 0 if k == "query" else lim["shutdownAllowance"] + lim["firstRestartReserve" if first else "laterRestartReserve"]
                top = max([d["folder"]["allocated"] for d in self.disk if d.get("folder") and stop["requested"] - 30 <= d["epoch"] <= end], default=0)
                if top > lim["folderStop"] - keep:             # otherwise the free space caused it
                    out.append({"run": k, "series": "folder", "threshold": lim["folderStop"] - keep, "highest": top, "overshoot": top - lim["folderStop"] + keep})
            if "SC3a" in ids:
                top = max([m["node"]["workingSet"] for m in self.mem if m.get("node") and stop["requested"] - 10 <= m["epoch"] <= end], default=0)
                out.append({"run": k, "series": "workingSet", "threshold": lim["workingSetStop"], "highest": top, "overshoot": top - lim["workingSetStop"]})
        return out


# ------------------------------------------------------------------------------------------- statistics (CL-12)

def ols(x, y):
    """Least squares y = a + b x: coefficients, standard errors, R^2 and residuals, or None if it cannot be made."""
    n = len(x)
    if n < 3 or len(set(x)) < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((v - mx) ** 2 for v in x)
    b = sum((v - mx) * (w - my) for v, w in zip(x, y)) / sxx
    a = my - b * mx
    res = [w - a - b * v for v, w in zip(x, y)]
    ss = sum(r * r for r in res)
    tss = sum((w - my) ** 2 for w in y)
    s2 = ss / (n - 2)
    return {"n": n, "a": a, "b": b, "seB": math.sqrt(s2 / sxx), "seA": math.sqrt(s2 * (1 / n + mx * mx / sxx)),
            "r2": None if tss == 0 else 1 - ss / tss, "residuals": res}


def quadratic_term(x, y):
    """(coefficient of x^2, its standard error) of y = a + b x + c x^2, or None if it cannot be made."""
    n = len(x)
    if n < 4 or len(set(x)) < 3:
        return None
    m, s = sum(x) / n, max(x) - min(x)
    u = [(v - m) / s for v in x]                     # scaled for accuracy; the ratio c / se(c) does not change
    rows = [[1.0, v, v * v] for v in u]
    a = [[sum(r[i] * r[j] for r in rows) for j in range(3)] for i in range(3)]
    inv = invert(a)
    if inv is None:
        return None
    xty = [sum(r[i] * w for r, w in zip(rows, y)) for i in range(3)]
    beta = [sum(inv[i][j] * xty[j] for j in range(3)) for i in range(3)]
    rss = sum((w - sum(b * r for b, r in zip(beta, row))) ** 2 for row, w in zip(rows, y))
    se = math.sqrt(max(0.0, rss / (n - 3) * inv[2][2]))
    if abs(beta[2]) <= ROUNDING * max(abs(v) for v in y):      # over the whole range of x, only rounding error
        return 0.0, se / (s * s)
    return beta[2] / (s * s), se / (s * s)


ROUNDING = 1e-9      # differences this small against the data are rounding error, not evidence


def invert(m):
    n = len(m)
    a = [list(map(float, r)) + [1.0 if i == j else 0.0 for j in range(n)] for i, r in enumerate(m)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(a[r][c]))
        if abs(a[p][c]) < 1e-12 * max(1.0, max(abs(v) for r in m for v in r)):
            return None
        a[c], a[p] = a[p], a[c]
        a[c] = [v / a[c][c] for v in a[c]]
        for r in range(n):
            if r != c:
                a[r] = [v - a[r][c] * w for v, w in zip(a[r], a[c])]
    return [r[n:] for r in a]


def big(value, se):
    """"More than twice its standard error" in size, or None when the standard error is unknown."""
    return None if se is None or value is None else abs(value) > 2 * se


def full_geth(seconds, database):
    """Geth's C5I figures for archives 0 to 549, as section 14 uses them. seconds, database: {archive: value or None}."""
    t = dict(seconds)
    for e in range(16):
        t[e] = t[16]                                           # archives 0 to 15 take epoch 16's value
    if t.get(299) is None:
        t[299] = (t[298] + t[300]) / 2                         # epoch 299 has no import figures
    return {"seconds": [t[e] for e in range(P2_ARCHIVES)], "database": [database.get(e) for e in range(P2_ARCHIVES)]}


def geth_record(path, sha256=C5I_SHA256):
    """Geth's seconds and its database size after each archive, from C5I's own record."""
    if C.sha256_file(path) != sha256:
        raise SystemExit("this is not the C5I record plan R4 names")
    rows = {r["epoch"]: r for r in C.read_json(path)["rows"]}
    return full_geth({e: (r["importMetrics"] or {}).get("seconds") for e, r in rows.items()}, {e: r["databaseBytesAfter"] for e, r in rows.items()})


def time_model(times, geth, last, measured=None, estimated=()):
    """Section 14's time fit on usable archives {archive: seconds}, its checks with CL-12's definitions, and the simpler
    ratio model beside it. geth: its seconds for archives 0 to 549; last: K; measured: the import seconds up to K that count
    as measured; estimated: the archives up to K that those leave out. They take the ratio, like the archives beyond K."""
    es = sorted(e for e in times if e >= 16)
    tg, tn = [geth[e] for e in es], [times[e] for e in es]
    m = {"usable": len(es), "archives": [es[0], es[-1]] if es else None, "flags": [], "notMade": []}
    rest = geth[last + 1:]
    if not es or sum(tg) <= 0:
        m["flags"].append("no usable archives")
        return m
    ratio = sum(tn) / sum(tg)
    done = ratio * sum(geth[:last + 1]) if measured is None else measured
    below = ratio * sum(geth[e] for e in estimated)
    m["ratioModel"] = {"ratio": ratio, "numeratorSeconds": sum(tn), "denominatorSeconds": sum(tg), "archives": len(es), "measuredSeconds": done,
                       "estimatedSecondsUpToK": below, "estimatedSecondsBeyondK": ratio * sum(rest), "import": done + below + ratio * sum(rest)}
    fit = ols(tg, tn)
    if fit is None:
        m["flags"].append("no fit to compare with (too few archives or all the same)")
        return m
    a, b = fit["a"], fit["b"]
    m["fit"] = dict({k: fit[k] for k in ("n", "a", "b", "seA", "seB", "r2")}, residuals={str(e): round(x, 4) for e, x in zip(es, fit["residuals"])})
    m["central"] = len(geth) * a + b * sum(geth)
    f = m["flags"]
    if a < 0 or b < 0:
        f.append("a or b is negative")
    if any(a + b * g <= 0 for g in geth):
        f.append("a predicted time is zero or negative")
    if fit["r2"] is None:
        m["notMade"].append("R^2 (every measured time is the same)")
    elif fit["r2"] < 0.5:
        f.append("R^2 below 0.5")

    def judge(result, flag, name):
        """A check's outcome: True raises the flag, None means it could not be made."""
        if result is None:
            m["notMade"].append(name)
        elif result:
            f.append(flag)
    flat = max(abs(x) for x in fit["residuals"]) <= ROUNDING * max(abs(x) for x in tn)
    h = ols([float(e) for e in es], fit["residuals"])
    judge(False if flat else big(h["b"], h["seB"]) if h else None, "residuals by height: their slope is more than twice its standard error", "residuals by height")
    if len(es) >= 32:
        q = quadratic_term(tg, tn)
        judge(big(*q) if q else None, "curve: the squared term is more than twice its standard error", "the curve check")
        hold = max(8, math.ceil(len(es) / 4))
        fh = ols(tg[:-hold], tn[:-hold])
        if fh is None:
            m["notMade"].append("the held-out check")
        else:
            pred, act = [fh["a"] + fh["b"] * g for g in tg[-hold:]], tn[-hold:]
            terr = abs(sum(pred) - sum(act)) / sum(act)
            merr = sum(abs(p - t) / t for p, t in zip(pred, act)) / hold
            m["heldOut"] = {"archives": hold, "totalError": terr, "meanError": merr}
            if terr > 0.20:
                f.append("held-out total differs by %.0f%%" % (100 * terr))
            if merr > 0.25:
                f.append("held-out mean error %.0f%%" % (100 * merr))
    else:
        m["notMade"] += ["the curve check (fewer than 32 archives)", "the held-out check (fewer than 32 archives)"]
    if rest:
        far = max(rest) / max(tg)
        m["farExtrapolation"] = round(far, 1)
        if far > 10:
            f.append("far extrapolation: geth's slowest archive beyond the measured range is %.1f times its slowest within" % far)
    lo, hi = sorted((m["central"], m["ratioModel"]["import"]))
    if lo <= 0 or hi / lo > 1.5:
        f.append("the fit and the ratio model differ by more than a factor of 1.5")
    if m["notMade"]:
        f.append("untested for: " + "; ".join(m["notMade"]))
    return m


def in_spans(ks):
    """[[first, last], ...] of a set of numbers."""
    out = []
    for k in sorted(ks):
        if out and k == out[-1][1] + 1:
            out[-1][1] = k
        else:
            out.append([k, k])
    return out


def used(e):
    """Whether a session's measurements may be used in the ordinary estimates."""
    return e.get("eligible", e["verdict"] in GOOD or e["verdict"] == "INCOMPLETE")


def import_time(sessions, evals, last, times):
    """F8-05: where every second of import time goes. Returns (the account, the archives up to K whose time is not measured whole).

    Each run's import time, from its first progress line to its last, is cut at the archive ends. The measured part of the
    ratio model holds the pieces up to K (last) that count as measured. The first archive of each run stays in it (R4, section
    14). A piece that spans a gap (R4, section 7), a session that is not used, and the time after the last whole archive do
    not count. When several archives end on one progress line, the first one's piece holds the time of all of them."""
    lim, rows, ranges, short = C.LIMITS, [], [], set()
    runs = [(i, s, e, s.runs["import"]) for i, (s, e) in enumerate(zip(sessions, evals)) if s.runs.get("import") and not lacking(s.runs["import"], ["firstBlock!", "archiveEnds!"])]
    first_block = {i: run.get("firstBlock") for i, _, _, run in runs}
    for i, s, e, run in runs:
        fp, lp, fb = run.get("firstProgress"), run.get("lastProgress"), run["firstBlock"]
        end = e.get("head")                                       # the last block this run imported
        if end is None:
            end = first_block[i + 1] - 1 if first_block.get(i + 1) else run.get("lastBlock") or e.get("lastBlock") or fb - 1
        if used(e):
            ranges.append((fb, end))
        if not fp or not lp:
            continue
        cuts, at, k0 = [(int(k), v["t"]) for k, v in run["archiveEnds"].items()], fp["t"], C.archive_of(fb, lim)
        for k, t in sorted(cuts) + [(None, lp["t"])]:
            rows.append({"session": e["session"], "archives": [k0, k0 if k is None else k], "seconds": t - at, "first": not rows or rows[-1]["session"] != e["session"],
                         "unfinished": k is None, "why": None if used(e) else "nothing of this session is used: %s" % (e.get("notEligible") or e["verdict"])})
            if used(e) and any(g["from"] < t and g["to"] > at for g in s.gaps):
                rows[-1]["why"] = "it spans a gap in the records"
                short |= set(range(k0, rows[-1]["archives"][1] + 1))
            at, k0 = t, k0 if k is None else k + 1
    for k in range(last + 1):                                     # whether the sessions that are used imported every block of it
        a, b = max(1, k * lim["blocksPerArchive"]), C.archive_end(k, lim)
        if sum(max(0, min(b, y) - max(a, x) + 1) for x, y in ranges) < b - a + 1:
            short.add(k)
    short = {k for k in short if k <= last}
    for r in rows:
        if r["why"] is None and r["archives"][1] > last:
            r["why"] = "its archive was not finished"
        elif r["why"] is None and short & set(range(r["archives"][0], r["archives"][1] + 1)):
            r["why"] = "another part of its archive does not count as measured"

    def total(rs):
        return sum(r["seconds"] for r in rs)

    def listed(rs, why):
        return [{"session": r["session"], "archives": r["archives"], "seconds": r["seconds"], "why": why(r)} for r in rs if r["seconds"]]
    part = [r for r in rows if r["why"] is None]
    fitted = [r for r in part if r["archives"][0] == r["archives"][1] >= 16 and r["archives"][0] in times and not r["first"] and not r["unfinished"]]
    other = [r for r in part if not any(r is x for x in fitted)]
    return {"definition": "each import run from its first progress line to its last (R4, section 14)", "observedSeconds": total(rows),
            "observedInSessionsThatAreUsed": total([r for r in rows if not str(r["why"]).startswith("nothing of")]), "measuredPartSeconds": total(part),
            "leftOutOfTheMeasuredPart": listed([r for r in rows if r["why"]], lambda r: r["why"]),
            "notInTheRatio": listed(other, lambda r: "archives 0 to 15 are not in the fit" if r["archives"][1] < 16 else "the first of its import run, which may include warm-up"
                                    if r["first"] else "not one whole archive's own time"),
            "estimatedUpToK": {"archives": in_spans(short), "how": "the ratio times geth's seconds, because their time was not measured whole"}}, sorted(short)


def set_aside(sessions, evals):
    """F8-04: what the sessions with a finding measured, as it was observed. It enters no estimate."""
    out = []
    for s, e in zip(sessions, evals):
        if e["verdict"] in FINDINGS:
            run = s.runs["import"]
            samples = [(d["epoch"], d["folder"]["allocated"]) for d in s.disk if d.get("folder")]
            out.append({"session": e["session"], "verdict": e["verdict"], "kind": "Measurement, kept apart and used in no estimate",
                        "archiveSeconds": {str(k): v for k, v in T.archive_times(run, C.LIMITS).items()},
                        "folderBytes": {str(k): v for k, v in T.archive_sizes(run, samples, C.LIMITS).items()}, "peaks": e["peaks"], "overheads": e["overheads"]})
    return out


def walk(sessions, evals):
    """The measurements section 14 starts from, session by session: usable times, sizes net of the arena files restarts
    added, every restart's growth, and what was left out. Two things are kept apart: which sessions' measurements may be used
    (eligible), and what is physically on the disk. The arena files that a session's restarts added are counted whatever its
    verdict, because they are part of every later size."""
    out = {"times": {}, "sizes": {}, "raw": {}, "restarts": [], "leftOut": [], "added": 0, "last": None, "folder": None}
    starts, lim = 0, C.LIMITS
    for s, e in zip(sessions, evals):
        run = s.runs.get("import")
        usable = used(e)
        if not usable and (run or s.run_times("import")[0]):
            out["leftOut"].append({"session": e["session"], "archive": None, "why": "nothing of this session is used: %s" % (e.get("notEligible") or e["verdict"])})

        def restart(kind):
            g = s.restart_growth(kind)
            out["restarts"].append(dict({"restart": starts, "session": e["session"], "run": kind, "usable": usable}, **(g or {"folderGrowth": None})))
            out["added"] += max(0, (g or {}).get("arenaBytes") or 0)
        if s.run_times("import")[0] is not None:
            if starts:
                restart("import")
            starts += 1
            if usable and run:
                t = T.archive_times(run, lim)
                spans = [k for k in t if s.in_gap(run, k)]
                out["leftOut"] += [{"archive": k, "session": e["session"], "why": "it spans a gap in the records"} for k in spans]
                ends = sorted(int(k) for k in run["archiveEnds"])
                out["leftOut"] += [{"archive": k, "session": e["session"], "why": "its two ends do not give a time above zero"} for k in ends[1:] if k - 1 in ends and k not in t]
                if ends:
                    out["leftOut"].append({"archive": ends[0], "session": e["session"], "why": "the first of its import run, which may include warm-up"})
                    out["last"] = max(ends[-1], out["last"] if out["last"] is not None else -1)
                out["times"].update({k: v for k, v in t.items() if k not in spans})
                samples = [(d["epoch"], d["folder"]["allocated"]) for d in s.disk if d.get("folder")]
                for k, b in T.archive_sizes(run, samples, lim).items():
                    out["raw"][k], out["sizes"][k] = b, b - out["added"]
        if s.run_times("query")[0] is not None:
            restart("query")
            starts += 1
        f = [d["folder"]["allocated"] for d in s.disk if d.get("folder")]
        out["folder"] = f[-1] if f else out["folder"]
    return out


def allowance(sessions, g, fresh):
    """Section 14's restart allowance O: arena files of 1 GiB, and g for every later restart. Without g, that term is left out."""
    return (26 if fresh else 1) * C.GIB + ((2 * sessions - 2) if fresh else 2 * sessions) * (g or 0)


def readable(sessions, evals):
    """Every session goes into the estimates, also one whose figures are not used: what its restarts added is part of every later size
    (I-22). Only one whose records cannot be worked with at all is left out, and then it is named: ([(session, its evaluation)], the others).
    Each is tried after the ones before it, because only then does its own start count as a restart."""
    good, lost = [], []
    for s, e in zip(sessions, evals):
        try:
            ss, es = map(list, zip(*good, (s, e)))
            walk(ss, es)
            set_aside(ss, es)
            import_time(ss, es, -1, {})
            good.append((s, e))
        except (LookupError, TypeError, ValueError, AttributeError, ArithmeticError) as x:
            lost.append({"session": e["session"], "why": "its records could not be read for the estimates: %r" % x})
    return good, lost


def all_estimates(sessions, evals, geth, later_growth_p1b):
    good, lost = readable(sessions, evals)
    res = dict(estimates([s for s, _ in good], [e for _, e in good], geth, later_growth_p1b), notRead=lost)
    if lost and res.get("disk"):
        res["disk"]["flags"] = res["disk"]["flags"] + ["sessions %s could not be read: the arena files they added are not taken off later sizes" % [x["session"] for x in lost]]
    return res


def all_margins(sessions):
    """Every session whose records can be read: a budget reached or a rise counts, whatever the verdict (CL-4)."""
    good, lost = [], []
    for s in sessions:
        try:
            margins(good + [s])
            good.append(s)
        except (LookupError, TypeError, ValueError, AttributeError, ArithmeticError):
            lost.append(os.path.basename(s.dir))
    return dict(margins(good), notRead=lost)


def estimates(sessions, evals, geth, later_growth_p1b):
    """Section 14: time, disk and memory for P2 (archives 0 to 549). geth: full_geth()'s two lists."""
    w = walk(sessions, evals)
    good = [e for e in evals if e.get("eligible", True) and (e["verdict"] in GOOD or (e["verdict"] == "INCOMPLETE" and e.get("peaks")))]
    res = {"kind": "Extrapolation", "class": KINDS["Extrapolation"], "made": bool(w["times"]), "measuredArchives": len(w["times"]), "lastArchive": w["last"],
           "environment": "Measured on E1, the owner's laptop, with its database on the internal NVMe SSD. Anywhere else, the estimates also assume that they transfer "
                          "(R4 section 9). Geth's figures come from another computer, and serve as an index of each archive's work",
           "leftOut": w["leftOut"], "setAside": set_aside(sessions, evals), "incompleteSessionsUsed": [e["session"] for e in good if e["verdict"] == "INCOMPLETE"]}
    later = [r for r in w["restarts"] if r["restart"] > 1 and r["usable"] and r["folderGrowth"] is not None]
    g = max((r["folderGrowth"] for r in later), default=None)
    res["restarts"] = {"kind": "Measurement", "all": w["restarts"], "g": g, "gUnavailable": g is None, "p1bLargestLaterGrowthForContext": later_growth_p1b,
                       "note": None if g is not None else "growth at a later restart was not measured: its term is left out of the estimates, not set to zero"}
    unseen = sorted({r["session"] for r in w["restarts"] if r["folderGrowth"] is None})
    if not w["times"]:
        res["why"] = "no usable archive times"
        return res
    sec, db, total = geth["seconds"], geth["database"], sum(geth["seconds"])
    spent, short = import_time(sessions, evals, w["last"], w["times"])
    model = time_model(w["times"], sec, w["last"], spent["measuredPartSeconds"], short)
    ratio = model.get("ratioModel") or {}
    spent.update(ratioNumeratorSeconds=ratio.get("numeratorSeconds"), ratioDenominatorSeconds=ratio.get("denominatorSeconds"),
                 measuredPartClass=KINDS["Measurement"],
                 ratioModelFormula="the measured part + the ratio x geth's seconds for the archives estimated up to K + the ratio x geth's seconds beyond K")
    over = [e["overheads"]["overheadSeconds"] for e in good if e["overheads"].get("overheadSeconds")]
    s_c = s_h = None
    below, part = ratio.get("estimatedSecondsUpToK"), spent["measuredPartSeconds"]
    spent["estimatedUpToK"].update({"class": "ASSUMPTION", "seconds": below, "shareOfTheTimeUpToK": None if below is None or below + part <= 0 else round(below / (below + part), 4)})
    res["time"] = {"kind": "Extrapolation", "model": model, "flags": model["flags"], "gethShareBeyondK": sum(sec[w["last"] + 1:]) / total,
                   "ratioModelImport": ratio.get("import"), "importTime": spent,
                   "cannotCapture": "costs that do not follow geth's in archives RF4 did not reach, such as the 2016 attack blocks"}
    if model.get("fit"):
        a, b = model["fit"]["a"], model["fit"]["b"]
        b_h = max(b + 2 * model["fit"]["seB"], 1.0)
        for n, t, v, how in (("central", model["central"], sum(over) / len(over) if over else None, "550 a + b x the sum of t_G, plus S sessions of the mean overhead v"),
                             ("high", P2_ARCHIVES * a + b_h * total, max(over, default=None), "the same with b_h = max(b + 2 SE(b), 1), and the largest overhead")):
            k = max(1, math.ceil(t / P2_WINDOW_SECONDS))
            res["time"][n] = {"importSeconds": t, "sessions": k, "seconds": None if v is None else t + k * v, "formula": how}
        s_c, s_h = res["time"]["central"]["sessions"], res["time"]["high"]["sessions"]
        res["time"].update(interceptPart=P2_ARCHIVES * a, interceptNote="a product of the fit, not an established floor on computation", bHigh=b_h,
                           sessionWindowSeconds=P2_WINDOW_SECONDS)
    r = {k: v / db[k] for k, v in sorted(w["sizes"].items()) if k >= 63 and db[k]}
    if r:
        k, top = max(r), max(r.values())
        es = sorted(r)[-32:]
        slope = ols([float(e) for e in es], [r[e] for e in es])
        flag = None if slope is None else False if max(abs(x) for x in slope["residuals"]) <= ROUNDING and abs(slope["b"]) <= ROUNDING else big(slope["b"], slope["seB"])
        disk = {"kind": "Extrapolation", "r": {"archive": k, "value": r[k], "largest": top}, "gethDatabaseAfter549": db[549], "restartArenasSoFar": w["added"], "g": g,
                "flags": (["r(e) has a slope over the last archives measured"] if flag else []) + (["untested for: the slope of r(e)"] if flag is None else []) +
                         (["there is no time fit, so no number of sessions: the totals that need one are not given"] if s_c is None else
                          ["the number of sessions comes from the time estimate, with its flags"] if model["flags"] else []) + ([res["restarts"]["note"]] if g is None else []) +
                         (["not measured: what the restarts in sessions %s added. Any arena files are still in the later sizes, so r(e) may be too high" % unseen] if unseen else []),
                "cannotCapture": "a ratio to geth's database that changes beyond the measured archives"}
        for n, ratio, ss in (("central", r[k], s_c), ("high", 1.25 * top, s_h)):
            base = ratio * db[549]
            cont = None if ss is None else base + w["added"] + allowance(ss, g, False)
            disk[n] = {"sessions": ss, "newDatabase": None if ss is None else base + allowance(ss, g, True), "continuedTotal": cont,
                       "continuedExtra": None if w["folder"] is None or cont is None else cont - w["folder"],
                       "newDatabaseWithoutSessionTerm": base + 26 * C.GIB, "continuedTotalWithoutSessionTerm": base + w["added"] + C.GIB,
                       "sessionTerm": "(2S - 2) g for a new database, 2S g for a continued one, with g = %s bytes" % ("not measured" if g is None else g)}
        disk["formula"] = {"newDatabase": "r x d_G(549) + 26 arena files + (2S - 2) g", "continuedTotal": "r x d_G(549) + the arena files restarts have added + 1 arena file + 2S g (CL-12)",
                           "continuedExtra": "that total, less RF4's data folder as it stands", "r": "r(K) for the central figure, 1.25 times the largest r(e) for the high one"}
        res["disk"] = disk
    top = {n: max((e["peaks"][n] for e in good if e["peaks"][n] is not None), default=None) for n in ("workingSet", "privateBytes", "commit", "computerCommitHighest")}
    res["memory"] = {"kind": "Extrapolation", "formula": "central: the highest sample. High: the larger of twice that and 5.44 GB, geth's peak working set", "sampledEverySeconds": 2,
                     "cannotCapture": "a peak between two samples, or growth that does not follow the measured range",
                     "values": {n: None if v is None else {"central": v, "high": max(2 * v, GETH_PEAK)} for n, v in top.items()}}
    res["archives"] = {"kind": "Measurement", "table": {str(k): {
        "seconds": w["times"].get(k), "folderBytes": w["raw"].get(k), "netOfRestartArenas": w["sizes"].get(k), "gethSeconds": sec[k] if k >= 16 else None,
        "gethDatabaseBytes": db[k], "ratioToGeth": r.get(k)} for k in sorted(set(w["times"]) | set(w["sizes"]))}}
    return res


def continuity(sessions, evals):
    """Section 4.6: what was seen at every stop and resume, and how each statement is classified."""
    out, prev = [], None
    for s, e in zip(sessions, evals):
        run = s.runs.get("import")
        if not run:
            continue
        if prev is not None:
            p, pe = prev
            bpa = (s.rec.get("Limits") or C.LIMITS)["blocksPerArchive"]
            head, first = pe.get("head"), run.get("firstBlock")
            resumed = head is not None and first == head + 1 and bool(run.get("firstProgress")) and not any("counts to" in x for x in run.get("problems") or [])
            after = resumed and e["AC"].get("AC5") is True and ((e.get("head") or 0) + 1) // bpa > (head + 1) // bpa
            out.append({"from": pe["session"], "to": e["session"], "lastProgressBeforeTheStop": p.get("lastProgress"), "headRead": head, "nextFirstBlock": first,
                        "firstProgressAfter": run.get("firstProgress"), "resumedAtHeadPlusOne": "VERIFIED" if resumed else "NOT_ESTABLISHED",
                        "stateAfterResumingEqualsGeth": "VERIFIED" if after else "NOT_ESTABLISHED", "everyBlockExecutedOnceInOrder": "NOT_ESTABLISHED"})
        prev = (run, e)
    return out


def chain(sessions, evals, sound, ledger):
    """Section 4.6 for every session that may have touched the database, each with the one before it. One in which no program ran, by the
    ledger and by its own events, left the database as it was, and is passed over. Nothing is concluded from records that are not whole:
    that pair is listed as not established."""
    def untouched(s, e):
        t = [x["type"] for x in ledger if x.get("session") == e["session"]]
        return e["verdict"] == "NOT_RUN" and not s.broken and t.count("nodeStart") <= t.count("nodeStartRefused") and not any(x.get("event") == "processStart" for x in s.events)
    links, out = [(s, e) for s, e in zip(sessions, evals) if not untouched(s, e)], []
    for (p, pe), (s, e) in zip(links, links[1:]):
        bad = [x["session"] for o, x in ((p, pe), (s, e)) if o not in sound]
        out += continuity([p, s], [pe, e]) if not bad else [
            {"from": pe["session"], "to": e["session"], "resumedAtHeadPlusOne": "NOT_ESTABLISHED", "stateAfterResumingEqualsGeth": "NOT_ESTABLISHED",
             "everyBlockExecutedOnceInOrder": "NOT_ESTABLISHED", "why": "the records of sessions %s are not whole" % bad}]
    return out


# ------------------------------------------------------------------------------------------------- RF4 as a whole

def rf4_verdict(evals, start_check_failed_containment=False):
    """CL-13: the first that applies."""
    v = [e["verdict"] for e in evals]
    ran = [x for x in v if x != "NOT_RUN"]
    if start_check_failed_containment or any(e["verdict"] == "INVALID" and e["AC"].get("AC1") == "FAILED" for e in evals):
        return "FAILED_CONTAINMENT"
    if any(x in ("IMPORT_REJECTED", "VALIDITY_FAILED") for x in v):
        return "FINDING"
    top = max((e.get("lastBlock") or -1) for e in evals) if evals else -1
    if ran and len(ran) == len(v) and all(x in GOOD for x in v) and top >= C.ceiling_block(C.LIMITS):
        return "MEASURED"
    if any(x in GOOD for x in v):
        return "PARTIAL"
    if any(x == "INCOMPLETE" for x in v):
        return "INCOMPLETE"
    if ran:
        return "INVALID"
    return "NOT_RUN"


def margins(sessions):
    """Section 10 and CL-4: does any rise, overshoot or shutdown growth call for new thresholds?"""
    lim, out = C.LIMITS, {"triggers": []}
    rs = [s.rises() for s in sessions if s.runs]
    out["largestRise"] = {"folder": max((x["folder"] for x in rs), default=None), "workingSet": max((x["workingSet"] for x in rs), default=None),
                          "duringShutdown": max((x["duringShutdown"] for x in rs if x["duringShutdown"] is not None), default=None)}
    out["inStartUps"] = {k: max((x["inStartUps"][k] for x in rs), default=None) for k in ("folder", "workingSet")}
    out["overshoots"] = [dict(x, session=(s.rec.get("Approval") or {}).get("session")) for s in sessions for x in s.overshoots()]
    ps = [s.peaks() for s in sessions if s.runs]
    out["otherSeries"] = {n: f((p[n] for p in ps if p[n] is not None), default=None) for n, f in (
        ("freeLowest", min), ("availableLowest", min), ("privateBytes", max), ("commit", max), ("commitShareHighest", max))}
    f = out["largestRise"]["folder"]
    if f is not None and f > (lim["folderBudget"] - lim["folderStop"]) / 2:
        out["triggers"].append("the data folder rose by %d bytes between two samples" % f)
    w = out["largestRise"]["workingSet"]
    if w is not None and w > (lim["workingSetBudget"] - lim["workingSetStop"]) / 2:
        out["triggers"].append("the working set rose by %d bytes between two samples" % w)
    h = out["largestRise"]["duringShutdown"]
    if h is not None and h > lim["shutdownAllowance"] / 2:
        out["triggers"].append("the data folder grew by %d bytes during a shutdown, more than half of H" % h)
    for s in sessions:
        for b in s.rec.get("BudgetBreaches") or []:
            if b["budget"] in ("folderBudget", "workingSetBudget"):
                out["triggers"].append("session %s reached a budget: %s" % ((s.rec.get("Approval") or {}).get("session"), b["budget"]))
    out["status"] = "REVISE_THRESHOLDS" if out["triggers"] else "MARGINS_HOLD"
    out["note"] = "a trigger asks for a new revision with lower thresholds or shorter intervals; it never raises the budget"
    return out


def all_targets(sessions, evals, sound, geth):
    """Every target the rule gave, computed again from the session just before, as the runner did; or that this could not be done."""
    out = []
    for p, s, e in zip([None] + sessions, sessions, evals):
        d = s.rec.get("Target")
        if not isinstance(d, dict) or d.get("by") != "targeting rule":
            continue
        out += recompute_targets([p, s], geth) if p in sound and s in sound else [
            {"session": e["session"], "recorded": d.get("target"), "recomputed": None, "same": None,
             "why": "not made: the records of this session or the one before it are not whole"}]
    return out


def recompute_targets(sessions, geth):
    out, prev = [], None
    for s in sessions:
        d = s.rec.get("Target")
        if d and d.get("by") == "targeting rule" and prev is not None:
            run = prev.runs.get("import")
            samples = [(x["epoch"], x["folder"]["allocated"]) for x in prev.disk if x.get("folder")]
            again = T.choose_target(run, samples, geth, s.rec["Limits"], d["limitSeconds"], d["head"], d["folder"], d["free"],
                                    d["restartReserveD"], True)
            out.append({"session": (s.rec.get("Approval") or {}).get("session"), "recorded": d["target"], "recomputed": again.get("target"), "same": again == d})
        prev = s
    return out


def session_folders(ledger):
    """The folder of every session whose phase B began, in order, with those that ended without an end entry."""
    out = {}
    for e in ledger:
        if e["type"] == "sessionEnd" or (e["type"] == "phaseB" and e.get("mode") == "session"):
            out[e["session"]] = e["folder"]
    return [out[k] for k in sorted(out)]


def ledger_agrees(ledger, evals):
    """Whether the runner's ledger on the laptop and this evaluation judge containment alike (one rule, used twice)."""
    said = {e["session"]: e for e in ledger if e["type"] == "sessionEnd"}
    out = [{"session": e["session"], "ledger": said[e["session"]].get("containmentFailed"), "ledgerEvidenceComplete": said[e["session"]].get("containmentEvidenceComplete"),
            "here": e["AC"].get("AC1")} for e in evals if e["session"] in said and "AC1" in e["AC"]]
    return {"agrees": all(x["ledger"] == (x["here"] == "FAILED") and x["ledgerEvidenceComplete"] == (x["here"] == "CONTAINED") for x in out), "sessions": out}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--sessions", "--ledger", "--geth-index", "--c5i-record", "--expected", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--p1b-later-growth", type=int, default=776089)
    ap.add_argument("--test-c5i-sha256", help="for the tests: the SHA-256 of a made-up C5I record")
    a = ap.parse_args()
    ledger, expected = C.read_jsonl(a.ledger), C.read_json(a.expected)
    full = geth_record(a.c5i_record, a.test_c5i_sha256 or C5I_SHA256)
    sessions = [Session(os.path.join(a.sessions, f), expected=expected) for f in session_folders(ledger)]
    evals = [s.evaluate() for s in sessions]
    sound = [s for s, e in zip(sessions, evals) if not s.broken and not e.get("notOnRecord")]
    geth = C.read_json(a.geth_index)["archives"]
    checks = [os.path.join(a.sessions, f) for f in sorted(os.listdir(a.sessions)) if f.startswith("start-check")]
    start_checks = []
    for f in checks:
        s = Session(f)
        try:
            ac1, why = s.ac1()
            intact, launches = s.program_files()[0], s.launches()
        except (OSError, LookupError, ValueError, TypeError, AttributeError, ArithmeticError, RecursionError) as exc:
            start_checks.append({"folder": os.path.basename(f), "status": "UNREADABLE", "AC1": "FAILED" if s.rec.get("Breach") else "NOT_ESTABLISHED",
                                 "why": [type(exc).__name__], "programFilesIntact": None, "launches": []})
            continue
        start_checks.append({"folder": os.path.basename(f), "status": (s.rec.get("StartCheck") if isinstance(s.rec.get("StartCheck"), dict) else {}).get("status") or s.rec.get("Status"),
                             "AC1": ac1, "why": why, "programFilesIntact": intact, "launches": launches, "notes": s.notes, "testMode": s.rec.get("TestMode")})
    res = {"Stage": C.STAGE + ", evaluation", "RecordedUTC": C.utc(), "Tool": {"file": os.path.basename(__file__), "sha256": C.sha256_file(os.path.abspath(__file__))},
           "Inputs": {"c5iRecord": C.sha256_file(a.c5i_record), "expected": C.sha256_file(a.expected), "gethIndex": C.sha256_file(a.geth_index), "ledger": C.sha256_file(a.ledger)},
           "Kinds": KINDS, "KindOfEachPart": {"Sessions": "Measurement", "Continuity": "Measurement, each statement with its own class", "Limits": "Operational limit",
                                              "Margins": "Measurement, against Operational limits", "Estimates": "Extrapolation, with the Measurements it starts from"},
           "Limits": C.LIMITS, "Findings": [dict(session=e["session"], finding=x) for e in evals for x in e.get("findings", [])],
           "LedgerAgrees": ledger_agrees(ledger, evals), "Sessions": evals, "StartChecks": start_checks, "Continuity": chain(sessions, evals, sound, ledger),
           "RF4Verdict": rf4_verdict(evals, any(x["AC1"] == "FAILED" for x in start_checks)),
           "Targets": all_targets(sessions, evals, sound, geth), "Margins": all_margins(sessions),
           "Estimates": all_estimates(sessions, evals, full, a.p1b_later_growth),
           "ConsensusReadiness": "NOT_ESTABLISHED", "IndependentThirdPartyReproduction": "NOT_ESTABLISHED"}
    C.write_json(a.out, res)
    print("RF4: %s" % res["RF4Verdict"])
    for e in evals:
        print("  session %s: %s%s" % (e["session"], e["verdict"], (" - " + "; ".join(e["why"])[:200]) if e["why"] else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
