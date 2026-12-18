"""C6B7D9 RF4, tool-v4: the one command the owner starts on the offline laptop (plan R4 with CL-6 to CL-14).

  session      one measurement session, phases A to E (plan section 5); needs an AP5 record for this session, and an
               AP6 record once decision point D1 is passed;
  start-check  Nethermind's --version and --help, offline, under the gate and the watcher (CL-11); needs an AP4 record;
  dry-run      every check, the containment wait and the final checks, with no node started (TR8).

Phase A  the approval record against the SHA-256 the owner types (TR5, CL-6); the tool pins; the configuration, inputs,
         expected values, client and embedded Python against their hashes; no node running; the laptop not reconnected
         since the last session (section 8); mains power; the session count and the hours left. A session that ended
         without its record (a closed window, a power cut) counts, with its hours, and must be evaluated before the next.
         Until a node has run, a session needs a client start check that passed with the same plan, tools, client and
         configuration, and with whole containment evidence (CL-11).
Phase B  the gate must establish containment, as in P1B; the watcher starts; the session's clock starts.
Phase C  the admission checks, then the import toward the session's target.
Phase D  the power and admission checks again, then the query-only run and the AC5 checks.
Phase E  a full final gate check; the watcher stops; the inputs are checked again; the session record is written.

Ctrl+C once stops the import; phase D still runs. Ctrl+C twice ends the session. Closing the window ends everything,
and Windows then terminates the node (job object).

Usage: python -I ppcr_c6b7d9_rf4_runner.py (session | start-check) --config CONFIG.json --approval RECORD.json
           --sha256 "HASH" [--wait-minutes 30] [--no-message-box]
       python -I ppcr_c6b7d9_rf4_runner.py dry-run --config CONFIG.json --tool-sums "HASH"
--test-mode, for the tests only: a stand-in gate and readings, test limits, and no manifest, watcher or event-log
checks, except those a test configuration names in "realParts". The evaluator rejects any record made with it.
"""
import argparse
import ctypes
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_pilot_netwatch as W  # noqa: E402
import ppcr_c6b7d9_rf4_bundle as B  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_evaluate as V  # noqa: E402
import ppcr_c6b7d9_rf4_monitor as M  # noqa: E402
import ppcr_c6b7d9_rf4_netevents as E  # noqa: E402
import ppcr_c6b7d9_rf4_node as N  # noqa: E402
import ppcr_c6b7d9_rf4_query as Q  # noqa: E402
import ppcr_c6b7d9_rf4_sysread as S  # noqa: E402
import ppcr_c6b7d9_rf4_target as T  # noqa: E402

K32 = ctypes.WinDLL("kernel32", use_last_error=True)
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
APPROVAL_TYPE = "C6B7D9 RF4 approval record"
PASSES_NEEDED, WAIT_EVERY = 5, 2.0
REQUIRED_OPTIONS = {"--Init.DiscoveryEnabled": "false", "--Init.PeerManagerEnabled": "false",
                    "--Network.MaxActivePeers": "0", "--Network.EnableExternalIpResolution": "false",
                    "--EthStats.Enabled": "false", "--Sync.FastSync": "false", "--Sync.SnapSync": "false",
                    "--JsonRpc.Host": "127.0.0.1"}
EXIT = {"done": 0, "refused": 2, "no containment": 3, "no watcher": 4, "ended early": 5, "error": 8, "exists": 7}


class Refused(Exception):
    """Something that stops a session before any node starts."""


class Log:
    """The runner's log file, written at once, and its window, written by a thread of its own: Windows holds up a program
    that writes to its window while text is selected there, and that must never hold up the stop rules."""

    def __init__(self, path):
        self.f = open(path, "x", encoding="utf-8", newline="\n")
        self.lines, self.shown = queue.SimpleQueue(), threading.Event()
        threading.Thread(target=self._show, name="window", daemon=True).start()

    def _show(self):
        while True:
            line = self.lines.get()
            if line is None:
                self.shown.set()
                return
            try:
                os.write(1, (line + os.linesep).encode("ascii", "replace"))
            except OSError:
                pass                                       # there is no window any more; the file has the line

    def say(self, msg):
        self.lines.put("%s  %s" % (time.strftime("%H:%M:%S"), msg))

    def __call__(self, msg=""):
        line = "%s  %s" % (time.strftime("%H:%M:%S"), msg)
        self.lines.put(line)
        self.f.write(C.redact(line) + "\n")
        self.f.flush()

    def close(self):
        self.f.close()
        self.lines.put(None)
        self.shown.wait(5)


def clock(seconds):
    s = int(max(0, seconds))
    return "%d:%02d:%02d" % (s // 3600, s // 60 % 60, s % 60) if s >= 3600 else "%d:%02d" % (s // 60, s % 60)


def verify_manifest(path, base):
    m = C.read_json(path)
    bad = []
    for rel, want in m["files"].items():
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            bad.append("missing: %s" % rel)
        elif os.path.getsize(p) != want["bytes"] or C.sha256_file(p) != want["sha256"]:
            bad.append("differs: %s" % rel)
    return {"manifest": os.path.basename(path), "sha256": C.sha256_file(path), "files": len(m["files"]), "problems": bad}


def containment_state(folder, rec, test_mode, finding, used):
    """What a run's own records show, by the evaluator's rule for AC1, so that the ledger, the runner and the evaluator agree.
    Separate things (ChatGPT's reviews): a violation or a connection that was made is a containment failure; an attempt that
    did not succeed is a finding about the client; both end RF4 (SC1, IC5). Missing evidence is neither, but nothing goes on
    until Claude has evaluated it in writing and the owner has approved going on (F8-03). used: whether the run had used up
    its approval. Before that no program could start, and there is nothing to evaluate, unless the gate reported a failure that
    is not explained (F9-01). programFilesIntact is the evaluator's answer for the client's unpacked files (F10-01): True, False
    for a file that was changed, None if that was not shown. Either of the last two waits for an evaluation as well."""
    try:
        s = V.Session(folder, allow_test=test_mode, rec=rec)
        (ac1, why), odd = s.ac1(), bool(s.wait()[1]) or any(g.get("unexplained") for g in s.gate)
        intact, about = s.program_files()
    except Exception as e:
        ac1, why, odd, intact, about = "NOT_ESTABLISHED", ["the records could not be judged: %r" % e], True, None, []
    ended = ac1 == "FAILED" or bool(finding)
    review = ac1 != "CONTAINED" and (used or odd) or intact is not True and used
    return {"containmentFailed": ac1 == "FAILED", "containmentEvidenceComplete": ac1 == "CONTAINED", "watcherFinding": bool(finding),
            "executionSuspended": ended or review, "suspendedFor": "RF4 has ended" if ended else "review" if review else None, "containmentWhy": why[:5],
            "programFilesIntact": intact, "programFilesWhy": about[:5]}


def stand_in(schedule):
    """Test only: a reading that takes the value of the last [seconds, value] entry that has come due."""
    def read(t):
        val = None
        for at, v in schedule:
            if t >= at:
                val = v
        if val is None:
            raise S.ReadingError("no reading (test)")
        return val
    return read


class Session:
    def __init__(self, a):
        self.a, self.mode = a, a.mode
        self.cfg = C.read_json(a.config)
        self.lim = C.limits(self.cfg.get("testLimits") if a.test_mode else None)
        self.ledger = self.cfg["ledger"]
        self.mon = self.watcher = None
        self.watch_found = self.watch_seen = None
        self.owner_stops, self.end_reason = 0, None
        self.approval_used, self.gate_needed = False, 0.0
        self.t_established = None
        self.t_b = self.L = None
        self.conditions_seen = {}
        self.rec = {"Stage": C.STAGE, "Mode": a.mode, "TestMode": a.test_mode, "StartedUTC": C.utc(), "Python": C.python_info(),
                    "Config": {"file": os.path.basename(a.config), "sha256": C.sha256_file(a.config)},
                    "Limits": self.lim, "Phases": {}}

    # --------------------------------------------------------------------------------------------- helpers

    def real(self, part):
        """True in every real run; in a test only for the parts its configuration asks to run for real."""
        return not self.a.test_mode or part in self.cfg.get("realParts", [])

    def ledger_entries(self):
        return C.read_jsonl(self.ledger) if os.path.isfile(self.ledger) else []

    def note_ledger(self, **entry):
        with open(self.ledger, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(dict({"utc": C.utc(), "epoch": round(time.time(), 3)}, **entry)) + "\n")

    def node_starts(self):
        """The node runs that really started; a start Windows refused left nothing behind."""
        t = [e["type"] for e in self.ledger_entries()]
        return t.count("nodeStart") - t.count("nodeStartRefused")

    def phase(self, name):
        now = time.time()
        self.rec["Phases"][name] = {"startEpoch": round(now, 3), "startUTC": C.utc(now)}
        if self.mon:
            self.mon.event("phase", phase=name)

    def seen(self, c):
        if c["id"] not in self.conditions_seen:
            self.conditions_seen[c["id"]] = dict(c, firstEpoch=round(time.time(), 3), firstUTC=C.utc())
            self.log("Stop rule %s: %s" % (c["id"], c["why"]))

    # --------------------------------------------------------------------------------------------- phase A

    def approval(self):
        a = self.a
        if a.mode == "dry-run":
            self.approved = None
            return {"toolSums": C.clean_hash(a.tool_sums)}
        want = C.clean_hash(a.sha256)
        got = C.sha256_file(a.approval)
        r = C.read_json(a.approval)
        kind = "AP4" if a.mode == "start-check" else "AP5"
        bad = []
        if got != want:
            bad.append("the approval record's SHA-256 is not the one typed")
        if r.get("Type") != APPROVAL_TYPE or r.get("Approval") != kind:
            bad.append("this is not an %s record" % kind)
        for key, val in (("PlanSha256", C.PLAN_SHA256), ("ClarificationsSha256", C.CLARIFICATIONS_SHA256),
                         ("ConfigSha256", self.rec["Config"]["sha256"])):
            if r.get(key) != val:
                bad.append("the record names another %s" % key.replace("Sha256", "").lower())
        if not r.get("OwnerWords") or not r.get("GivenUTC"):
            bad.append("the record does not hold the owner's words and their time")
        used = [e.get("sha256") for e in self.ledger_entries() if e["type"] == "approvalUsed"]
        if got in used:
            bad.append("this approval record was used before")
        if bad:
            raise Refused("; ".join(bad))
        self.approved = r
        self.rec["Approval"] = {"file": os.path.basename(a.approval), "sha256": got, "approval": kind, "session": r.get("Session")}
        return {"toolSums": r["ToolSumsSha256"]}

    def check_args(self, args, what):
        bad = []
        if self.a.test_mode:
            return bad
        for opt, val in REQUIRED_OPTIONS.items():
            if opt not in args or args[args.index(opt) + 1] != val:
                bad.append("%s: %s must be %s" % (what, opt, val))
        if "--data-dir" not in args or os.path.normcase(args[args.index("--data-dir") + 1]) != os.path.normcase(self.cfg["dataDir"]):
            bad.append("%s: the data folder is not the configuration's" % what)
        return bad

    def nodes_ran(self, session):
        t = [e["type"] for e in self.ledger_entries() if e.get("session") == session]
        return t.count("nodeStart") > t.count("nodeStartRefused")

    def previous_sessions(self):
        """The sessions before this one, in order. One without an end entry is rebuilt from the files it left."""
        led = self.ledger_entries()
        out = {e["session"]: e for e in led if e["type"] == "sessionEnd"}
        for e in led:
            if e["type"] == "phaseB" and e.get("mode") == "session" and e["session"] not in out:
                out[e["session"]] = self.abrupt_end(e)
        return [out[k] for k in sorted(out)]

    def abrupt_end(self, began):
        """The end of a session that could not write its record: its last written file, and any containment failure."""
        d = os.path.join(self.cfg["sessionsDir"], began["folder"])
        last = began["epoch"]
        for r, _, fs in os.walk(d):
            for f in fs:
                last = max(last, os.path.getmtime(os.path.join(r, f)))
        state = containment_state(d, None, self.a.test_mode, os.path.exists(os.path.join(d, "netwatch", "stop.json")), True)
        return dict({"type": "sessionEnd", "session": began["session"], "folder": began["folder"], "seconds": round(last - began["epoch"], 1), "finishedUTC": C.utc(last),
                     "secondsAre": "an observed estimate, from phase B to the last file written; the session may have gone on for a little longer",
                     "status": "ENDED_ABRUPTLY"}, **state)

    def start_checks(self):
        """The client start checks before this run. One that began phase B and wrote no end ended abruptly: what its own records
        show still counts (F9-01), and if it had used up its approval, it needs an evaluation."""
        led, out = self.ledger_entries(), []
        ended = {e["folder"] for e in led if e["type"] == "startCheckEnd"}
        for e in led:
            if e["type"] == "startCheckEnd":
                out.append(e)
            elif e["type"] == "phaseB" and e["mode"] == "start-check" and e["folder"] not in ended:
                d, used = os.path.join(self.cfg["sessionsDir"], e["folder"]), any(x["type"] == "approvalUsed" and x["folder"] == e["folder"] for x in led)
                out.append(dict({"type": "startCheckEnd", "folder": e["folder"], "status": "ENDED_ABRUPTLY"},
                                **containment_state(d, None, self.a.test_mode, os.path.exists(os.path.join(d, "netwatch", "stop.json")), used)))
        return out

    def suspensions(self):
        """Why what came before this run does not let it start. A containment failure or a finding ends RF4. Missing evidence
        waits for Claude's written evaluation of that very run, which this approval, or one used since, must name (F8-03)."""
        bad = []
        for e in self.start_checks() + self.previous_sessions():
            if not e["executionSuspended"]:
                continue
            if e["containmentFailed"] or e["watcherFinding"]:
                bad.append("%s in %s: RF4 has ended (SC1, IC5)" % ("containment failed" if e["containmentFailed"] else "the network watcher had a finding", e["folder"]))
                continue
            if not self.evaluated(e):
                if not e["containmentEvidenceComplete"]:
                    bad.append("%s left containment evidence missing (%s). That is not a containment failure, but the approval must name Claude's "
                               "written evaluation of it (CL-1)" % (e["folder"], "; ".join(e["containmentWhy"])[:200]))
                if e["programFilesIntact"] is not True:
                    bad.append("%s did not show the client's unpacked files whole (%s). The approval must name Claude's written evaluation of it (AC3)"
                               % (e["folder"], "; ".join(e["programFilesWhy"])[:200]))
        return bad

    def evaluated(self, e):
        """Whether a written evaluation, named by this approval or by one used before, is of that very run: its folder and, if it
        left a record, the record's SHA-256 (F9-02)."""
        runs = list(self.approved.get("EvaluatedRuns") or []) if self.approved.get("SessionEvaluationSha256") else []
        for x in self.ledger_entries():
            if x["type"] == "approvalUsed" and x["evaluation"]:
                runs += x["evaluatedRuns"] or []
        return any(x.get("folder") == e["folder"] and x.get("recordSha256") == e.get("recordSha256") for x in runs)

    def use_approval(self, session):
        """Write down that the approval is used up, and any evaluation it names."""
        self.approval_used = True
        self.note_ledger(type="approvalUsed", session=session, folder=self.rec["Folder"], sha256=self.rec["Approval"]["sha256"],
                         evaluation=self.approved.get("SessionEvaluationSha256"), evaluatedRuns=self.approved.get("EvaluatedRuns"))

    def events_since(self, res, bad):
        """From when the network logs are read: the last session's end, or when the laptop went offline. After a suspension
        (plan section 8), the approval names Claude's written evaluation and the time up to which it covers the logs."""
        prev = self.previous_sessions()
        since = prev[-1]["finishedUTC"] if prev else self.cfg["offlineSince"]
        ev = (self.approved or {}).get("EventsEvaluated")
        if ev:
            res["eventsEvaluated"] = ev
            if not ev.get("recordSha256") or not ev.get("untilUTC") or ev["untilUTC"] > self.approved["GivenUTC"]:
                bad.append("the approval's evaluation of the network logs is incomplete, or covers a time after the approval")
            else:
                since = max(since, ev["untilUTC"])
        return since

    def program_files(self, phase):
        """AC3, F10-01: look at the client's unpacked files, in phase A and again in phase E. What was found is kept in a file of its
        own, so that the evaluator can judge it again. Only looking: nothing is repaired, deleted or unpacked here."""
        cfg, test = self.cfg, self.cfg.get("testBundle") if self.a.test_mode else None
        if self.a.test_mode and test is None:
            return None
        pin = test["sha256"] if test else B.MANIFEST_SHA256
        try:
            m = B.load(test["path"], pin) if test else B.load()
            zipped = cfg.get("manifests", {}).get("client")
            res, found = B.look(cfg["bundleExtractDir"], cfg["client"], m, list(C.read_json(zipped["path"])["files"]) if zipped else None)
        except (OSError, ValueError, KeyError) as e:
            return {"status": "NOT_ESTABLISHED", "why": ["the look at the files could not be made: %s" % e], "unexpected": [], "errors": [str(e)]}
        f = os.path.join(self.out, "program_files_%s.json" % phase)
        C.write_json(f, found)
        if test:
            # Test-only evidence travels with the record. No home path is needed for replay.
            name = "synthetic_bundle_%s.json" % phase
            shutil.copyfile(test["path"], os.path.join(self.out, name))
        return dict(res, manifestSha256=pin, listing={"file": os.path.basename(f), "sha256": C.sha256_file(f)}, **({"testManifest": name} if test else {}))

    def phase_a(self):
        self.phase("A")
        cfg, a, lim = self.cfg, self.a, self.lim
        res, bad = {}, []
        res["approval"] = self.approval()
        pins = C.check_tool_pins(HERE, res["approval"]["toolSums"]) if self.real("tools") else {"problems": []}
        res["tools"] = {k: v for k, v in pins.items() if k != "problems"}
        bad += pins["problems"]
        for key in ("inputs", "client", "expected", "python"):
            m = cfg.get("manifests", {}).get(key)
            if m is None:
                if self.real("manifests"):
                    bad.append("the configuration has no %s manifest" % key)
                continue
            r = verify_manifest(m["path"], m["base"])
            res[key] = r
            if r["sha256"] != m["sha256"]:
                bad.append("%s manifest: not the approved one" % key)
            bad += ["%s: %s" % (key, p) for p in r["problems"][:5]]
        res["programFiles"] = files = self.program_files("A")
        if files and files["status"] != "MATCH" and not (files["status"] == "ABSENT" and a.mode != "session"):
            bad.append("the client's unpacked files are not as they must be (AC3): %s" % ("there are none; the client start check unpacks them" if files["status"] == "ABSENT" else "; ".join(files["why"])[:300]))
        bad += self.check_args(cfg["queryArgs"], "query options") + self.check_args(cfg["importArgs"], "import options")
        since = self.events_since(res, bad)
        if not self.real("events"):
            seen = since <= cfg.get("testNetEventsAt", "9999")
            res["networkEvents"] = {"since": since, "status": cfg.get("testNetEvents", "NO_CONNECTION_FOUND") if seen else "NO_CONNECTION_FOUND"}
        else:
            running = [p for p, n in W.processes().items() if n.lower() == os.path.basename(cfg["client"]).lower()]
            if running:
                bad.append("%s is already running" % os.path.basename(cfg["client"]))
            res["networkEvents"] = E.connections(since)
        res["windowsState"] = S.windows_state()                    # recorded only: no rule of plan R4 uses it
        if res["windowsState"]["restartPending"]:
            self.log("Note: Windows is waiting to restart. It is better to restart the laptop, still offline, before a session.")
        if res["networkEvents"]["status"] != "NO_CONNECTION_FOUND":
            bad.append("the network logs show %s since the laptop went offline or the last session ended. RF4 is suspended "
                       "until Claude has evaluated this and you have agreed (plan section 8)"
                       % ("a connection" if res["networkEvents"]["status"] == "CONNECTED" else "an unreadable period"))
        try:
            pw = stand_in(cfg["testReadings"]["power"])(0) if not self.real("readings") and "power" in cfg.get("testReadings", {}) else S.power()
        except S.ReadingError as e:
            pw = {"mains": False, "error": str(e)}
        res["power"] = pw
        if not pw.get("mains"):
            bad.append("the laptop is not on mains power")
        try:
            res["freeBytes"] = S.free_bytes(cfg["dataDir"])
            res["dataFolder"] = S.folder(cfg["dataDir"])
            if res["freeBytes"] < lim["freeFloor"]:
                bad.append("only %d bytes free" % res["freeBytes"])
        except S.ReadingError as e:
            bad.append(str(e))
        try:
            res["memoryBaseline"] = S.memory()                     # before any node: what the laptop's own programs use
        except S.ReadingError as e:
            res["memoryBaseline"] = {"error": str(e)}
        self.rec["Identity"] = {"plan": C.PLAN_SHA256, "clarifications": C.CLARIFICATIONS_SHA256, "tools": res["approval"]["toolSums"],
                                "configuration": self.rec["Config"]["sha256"], "client": C.sha256_file(cfg["client"]) if os.path.isfile(cfg["client"]) else None}
        if a.mode != "dry-run":
            bad += self.suspensions()
        if a.mode == "session":
            bad += self.session_checks(res)
        else:
            self.n, self.L = None, lim["sessionSeconds"]
            exists = os.path.isdir(cfg["dataDir"]) and bool(os.listdir(cfg["dataDir"]))
            if a.mode == "start-check" and exists:
                bad.append("RF4's data folder already holds files; the client start check comes before session 1")
        self.rec["PhaseA"] = res
        if bad:
            res["problems"] = bad
            raise Refused("; ".join(bad))
        return res

    def start_check_problem(self):
        """CL-11: why the client start check does not allow a session yet, or None. The last one that ran its probes counts.
        Once a node has run, the check is never repeated against RF4's database, and the client must still be the same. If anything
        else changed since, the approval must name Claude's written assessment of whether the check still holds."""
        done = [e for e in self.ledger_entries() if e["type"] == "startCheckEnd" and e["status"] in ("PASS", "FAIL")]
        if not done:
            return "no client start check has been made"
        e = done[-1]
        f = os.path.join(self.cfg["sessionsDir"], e["folder"], "session_record.json")
        if e["status"] != "PASS":
            return "the last client start check did not pass"
        if not os.path.isfile(f) or C.sha256_file(f) != e.get("recordSha256"):
            return "the record of the client start check is missing or was changed"
        r = C.read_json(f)
        probes = (r.get("StartCheck") or {}).get("probes") or []
        if [p.get("option") for p in probes] != ["--version", "--help"] or not all(p.get("passed") for p in probes):
            return "the client start check did not pass both probes"
        if not (r.get("ContainmentState") or {}).get("containmentEvidenceComplete"):
            return "the client start check's containment evidence is not complete"
        if (not self.a.test_mode or "testBundle" in self.cfg) and ((r.get("PhaseE") or {}).get("programFiles") or {}).get("status") != "MATCH":
            return "the client start check did not show the client's unpacked files whole"
        other = [k for k, v in self.rec["Identity"].items() if v is None or (r.get("Identity") or {}).get(k) != v]
        if not other:
            return None
        if "client" in other or not self.node_starts():
            return "the client start check was made with another %s" % ", ".join(other)
        return None if self.approved.get("CompatibilityAssessmentSha256") else \
            "not the same since the client start check: %s. The approval must name a written assessment of their compatibility" % ", ".join(other)

    def session_checks(self, res):
        lim, cfg, bad = self.lim, self.cfg, []
        why = self.start_check_problem()
        if why:
            bad.append("%s (CL-11)" % why)
        prev = self.previous_sessions()
        counted = sum(1 for e in self.ledger_entries() if e["type"] == "phaseB" and e.get("mode") == "session")
        used = sum(e["seconds"] for e in prev)
        self.n = counted + 1
        left = lim["totalSeconds"] - used
        res["sessions"] = {"number": self.n, "before": len(prev), "secondsUsed": used, "secondsLeft": left}
        if self.approved.get("Session") != self.n:
            bad.append("the approval is for session %s, and this is session %d" % (self.approved.get("Session"), self.n))
        if self.n > lim["maxSessions"]:
            bad.append("RF4's %d sessions are used" % lim["maxSessions"])
        if left < lim["minSessionSeconds"]:
            bad.append("only %s of RF4's hours are left" % clock(left))
        self.L = min(lim["sessionSeconds"], left)
        starts = self.node_starts()
        data = os.path.isdir(cfg["dataDir"]) and bool(os.listdir(cfg["dataDir"]))
        if bool(starts) != data:
            bad.append("the data folder %s files, but the ledger records %d node starts" % ("holds" if data else "holds no", starts))
        records = {}
        for e in prev:
            p = os.path.join(cfg["sessionsDir"], e["folder"], "session_record.json")
            records[e["session"]] = C.read_json(p) if os.path.isfile(p) else None
        self.prev_record = records[prev[-1]["session"]] if prev else None
        ran = [e["session"] for e in prev if self.nodes_ran(e["session"])]       # a session without a node leaves the head as it was
        head = ((records[ran[-1]] or {}).get("Query") or {}).get("head") if ran else 0
        res["endedAbruptly"] = [e["session"] for e in prev if e["status"] == "ENDED_ABRUPTLY"]
        named = self.approved.get("FirstBlock")
        evaluated = self.approved.get("SessionEvaluationSha256") if ran and self.evaluated(next(e for e in prev if e["session"] == ran[-1])) else None
        self.head = head
        if head is not None and named is not None and named != head + 1:
            bad.append("the approval names the first block %s, and the head is known: the first block is %d" % (named, head + 1))
        elif head is None and named is not None and not evaluated:
            bad.append("the approval names a first block without Claude's written evaluation of the session that left no head")
        elif head is None and named is not None:
            self.head = named - 1
            res["headFromEvaluation"] = evaluated
        if self.head is None:
            how = {e["session"]: e["status"] for e in prev}[ran[-1]]
            bad.append("session %d %s, so the first block is not known. Claude must evaluate that session first; the approval "
                       "then names the block" % (ran[-1], "ended without its record (a closed window, a power cut or a crash)"
                                                 if how == "ENDED_ABRUPTLY" else "did not read the head"))
        self.ap6 = None
        if self.approved.get("Ap6Sha256"):
            f = os.path.join(cfg["approvalsDir"], "ap6.json")
            if os.path.isfile(f) and C.sha256_file(f) == self.approved["Ap6Sha256"] and C.read_json(f).get("Approval") == "AP6":
                self.ap6 = self.approved["Ap6Sha256"]
            else:
                bad.append("the AP6 record the approval names is not in the approvals folder")
        res["head"], res["ap6"] = self.head, self.ap6
        if self.head is not None and self.head >= lim["d1Block"] and self.ap6 is None:
            bad.append("the head is past decision point D1, and there is no AP6 approval")
        mode = "D1" if self.head is not None and self.head < lim["d1Block"] else "rule"
        if self.approved.get("Target") not in (None, mode):
            bad.append("the approval names the target %s, and this session's is %s" % (self.approved.get("Target"), mode))
        return bad

    # --------------------------------------------------------------------------------------------- phase B

    def gate(self, active=False):
        if not self.a.test_mode:
            return G.check(active=active)
        tg = self.cfg.get("testGate", {})
        since = time.time() - (self.t_established or time.time())
        if self.cfg.get("testClock") == "import":              # what the test makes happen is timed from the import's start
            since = 0.0 if self.mon is None or self.mon.test_t0 is None else time.time() - self.mon.test_t0
        fail = tg.get("failAfter") == 0 or (tg.get("failAfter") is not None and self.t_established and since >= tg["failAfter"])
        tx = 1000 if tg.get("transmitAfter") is not None and self.t_established and since >= tg["transmitAfter"] else 0
        return {"utc": C.utc(), "epoch": round(time.time(), 3), "passed": not fail, "simulated": True,
                "failures": [tg.get("failText", "P1 interface up: test adapter (simulated)")] if fail else [],
                "hardwareCounters": [{"ifIndex": 1, "name": "test adapter", "outOctets": tx, "outUcastPkts": 0, "outNUcastPkts": 0}]}

    def phase_b(self):
        self.phase("B")
        self.t_b = time.time()
        if self.a.mode == "session":
            self.use_approval(self.n)
            self.note_ledger(type="phaseB", mode="session", session=self.n, folder=self.rec["Folder"])
        elif self.a.mode == "start-check":
            self.note_ledger(type="phaseB", mode="start-check", session=None, folder=self.rec["Folder"])
        self.rec["LimitSeconds"] = self.L
        self.rec["SessionClockStartUTC"] = C.utc(self.t_b)
        self.log("Checking that the laptop is offline ...")
        streak, base, readings, unmade, off = 0, None, 0, 0, None
        wait_log = C.JsonLines(os.path.join(self.out, "gate-wait.jsonl"))
        limit = (self.a.wait_minutes if not self.a.test_mode else 0.5) * 60
        every = WAIT_EVERY if not self.a.test_mode else 0.2
        established = None
        last_say = 0
        # The laptop must be offline already: phase B checks that, it does not set it up (R4, section 5). So a violation seen here
        # is a containment failure like any other, from the first reading on, and no later reading clears it (IC5, F9-01). In P1B
        # the owner switched the adapters off during this wait, and a change only restarted the count; here it must not.
        while off is None and time.time() - self.t_b < limit and not self.owner_stops:
            readings += 1
            g = self.gate()
            wait_log.write(dict(g, reading=readings))
            ok, fails, odd = C.judge_gate(g, base, G.transmitted)
            base = g.get("hardwareCounters") if base is None else base
            streak = streak + 1 if ok else 0
            if streak >= PASSES_NEEDED:
                g = self.gate(active=True)
                wait_log.write(dict(g, reading=readings, full=True))
                ok, fails, odd = C.judge_gate(g, base, G.transmitted)
                if ok:
                    established = g
                    break
                streak = 0
            if ok is False or odd:
                off = {"epoch": g.get("epoch"), "utc": g.get("utc"), "failures": fails, "phase": "B"}
                self.rec["Breach" if ok is False else "GateFailureUnexplained"] = off
            elif ok is None:
                unmade += 1
                if time.time() - last_say >= 10:
                    last_say = time.time()
                    self.log("The laptop could not be checked yet: %s" % "; ".join(fails)[:250])
            time.sleep(every)
        wait_log.close()
        self.rec["Containment"] = {"established": established is not None, "readings": readings,
                                   "waitedSeconds": round(time.time() - self.t_b, 1), "full": established,
                                   "base": (established or {}).get("hardwareCounters")}
        self.rec["Containment"]["readingsNotMade"] = unmade
        if off is not None and "Breach" in self.rec:
            raise Refused("the laptop is not offline: %s. That is a containment failure, and RF4 has ended (SC1, IC5)" % "; ".join(off["failures"])[:250])
        if off is not None:
            raise Refused("the gate reported a failure that is not explained: %s. Nothing may start until Claude has evaluated it in writing" % "; ".join(off["failures"])[:250])
        if established is None:
            raise Refused("stopped by the owner" if self.owner_stops else "the laptop was not shown to be offline")
        if unmade and self.a.mode == "start-check":                  # its evidence could not be whole (CL-1), and then no session may follow (CL-11)
            raise Refused("%d checks of the wait could not be made, so this start check would not count. Its approval is not used up: start it again" % unmade)
        if unmade:
            self.log("Note: %d checks of the wait could not be made, so this session can only be INCOMPLETE (CL-1). Press Ctrl+C twice to end it now." % unmade)
        self.t_established = time.time()
        self.log("Offline: every check passed %d times, and the full check passed." % PASSES_NEEDED)
        if self.real("watcher"):
            self.start_watcher()
        tests = None if self.real("readings") else {k: stand_in(v) for k, v in self.cfg.get("testReadings", {}).items()}
        self.mon = M.Monitor(self.out, self.cfg["dataDir"], self.lim, self.gate, G.transmitted,
                             established.get("hardwareCounters") or [], tests)
        if self.a.test_mode and self.cfg.get("testClock") == "import":
            self.mon.test_t0 = None
        self.mon.event("phase", phase="B")
        self.mon.event("containmentEstablished")
        if self.watcher is not None:
            self.mon.event("watcherStart", pid=self.watcher.pid)
        self.mon.start()
        t = time.time()
        while time.time() - t < 30 and (self.mon.latest("disk")[0] is None or self.mon.latest("memory")[0] is None
                                        or self.mon.latest("power")[0] is None):
            time.sleep(0.2)

    def start_watcher(self):
        nw = os.path.join(self.out, "netwatch")
        os.makedirs(nw)
        self.stop_file, self.until, hb = (os.path.join(nw, x) for x in ("stop.json", "until", "heartbeat.txt"))
        self.heartbeat, self.watch_seen = hb, time.time()
        so, se = open(os.path.join(nw, "stdout.txt"), "xb"), open(os.path.join(nw, "stderr.txt"), "xb")
        self.watcher = subprocess.Popen(
            [sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_netwatch.py"), "--exe", self.cfg["client"],
             "--out", os.path.join(nw, "watch"), "--stop-file", self.stop_file, "--until-file", self.until, "--heartbeat", hb,
             "--known"] + self.cfg["netwatchKnown"] + ["--interval", "0.25", "--max-seconds", str(self.L + 7200)],
            stdout=so, stderr=se, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        t = time.time()
        while not os.path.exists(hb) and time.time() - t < 20 and self.watcher.poll() is None:
            time.sleep(0.25)
        self.rec["Watcher"] = {"pid": self.watcher.pid, "started": os.path.exists(hb)}
        if not os.path.exists(hb):
            raise Refused("the network watcher did not start")

    def watcher_found(self):
        """The watcher writes its stop file at its first finding. The node is then stopped, and RF4 ends (SC1)."""
        if self.watch_found is None and self.watcher is not None and os.path.exists(self.stop_file):
            self.watch_found = {"epoch": round(time.time(), 3), "utc": C.utc()}
            if self.mon is not None:
                self.mon.event("watcherFinding")
        return self.watch_found is not None

    def watcher_conditions(self, now):
        out = []
        if self.watcher is None:
            return out
        if self.watcher_found():
            out.append({"id": "SC1", "why": "the network watcher found a connection, or an attempt at one", "force": self.lim["containmentForceSeconds"]})
        try:
            self.watch_seen = os.path.getmtime(self.heartbeat)
        except OSError:
            pass                                           # it is being rewritten; its last known time still counts
        if self.watcher.poll() is not None or now - self.watch_seen > self.lim["missingSeconds"]:
            out.append({"id": "CL-1", "why": "the network watcher is silent: containment is not established for that time",
                        "force": self.lim["gracefulForceSeconds"]})
        return out

    def over(self):
        """Why no further node may start in this session, or None."""
        now = time.time()
        silent = [c["why"] for c in self.watcher_conditions(now) if c["id"] == "CL-1"]
        if self.mon.missing("gate", now) > self.lim["missingSeconds"]:
            silent.append("the gate is silent: containment is not established for that time")
        return ("containment failed" if self.mon.breach else
                "the gate reported a failure that is not explained" if self.mon.unexplained else
                "the network watcher found a connection, or an attempt at one" if self.watcher_found() else
                "the readings paused: the computer slept, or was held up" if self.mon.paused else silent[0] if silent else "ended by the owner" if self.owner_stops >= 2 else
                "the session's time limit" if self.a.mode == "session" and now >= self.t_b + self.L else None)

    # ----------------------------------------------------------------------------------------- node runs

    def admit(self, reserve, what, not_after=None, stops=1):
        """Wait for mains power (30 minutes at most) and for memory (5 minutes at most); the disk must fit at once.
        stops: how many Ctrl+C end the wait."""
        t0, first_mem = time.time(), None
        while True:
            now = time.time()
            why = self.over() or ("stopped by the owner" if self.owner_stops >= stops else None)
            if why:
                return None, {"problems": [why]}
            if not_after is not None and now > not_after:
                return None, {"problems": ["%s could not start in time" % what]}
            disk = self.mon.read_disk_now()
            ok, det = self.mon.admission(reserve, disk, time.time())
            if self.mon.last_on_battery is not None and not self.mon.mains_steady(now):      # after any battery use (CL-10)
                ok = False
                det["problems"].append("mains power has not been back for %d s" % self.lim["mainsBackSeconds"])
            if (self.mon.latest("gate")[0] or 0) <= self.gate_needed:
                ok = False
                det["problems"].append("no gate reading has passed since the one that could not be made")
            det["reserve"] = reserve
            self.mon.event("admission", run=what, admitted=ok, problems=det["problems"])
            if ok:
                return True, det
            if det["diskProblems"]:
                self.log("%s does not start: %s" % (what, "; ".join(det["diskProblems"])))
                return False, det
            power = [p for p in det["problems"] if "battery" in p or "mains" in p or "power source" in p]
            memory = [p for p in det["problems"] if p not in power]
            if power and now - t0 > self.lim["mainsWaitSeconds"]:
                self.log("%s does not start: mains power did not come back in time." % what)
                return False, det
            if memory:
                first_mem = first_mem or now
                if now - first_mem > self.lim["memoryWaitSeconds"]:
                    self.log("%s does not start: %s" % (what, "; ".join(memory)))
                    return False, det
            else:
                first_mem = None
            time.sleep(min(5.0, self.lim["diskEvery"]))

    def last_check(self, what, reserve, not_after, stops):
        """Every condition of a start once more, with the program created but not yet running (CL-8, CL-10). Returns None, or
        why it must not run. Everything a start depends on is read now, the gate last: no earlier reading stands in for one that
        cannot be made (F8-01, F8-02). The monitor's lock is held meanwhile."""
        mon, self.retry = self.mon, False
        disk, mem, power = mon.read_disk_now(C.LAST_CHECK), mon.memory_now(), mon.power_now()
        gate = mon.gate_now()
        now = time.time()
        why = self.over() or ("stopped by the owner" if self.owner_stops >= stops else None)
        if why is None and not_after is not None and now > not_after:
            why = "its time to start has passed"
        if why is None:
            ok, det = mon.admission(reserve, disk, now)
            problems = list(det["problems"])
            if gate is not True:
                problems.append("the last gate check could not be made")
                self.gate_needed = now                              # the next admission waits for a scheduled reading that passed
            if mem is None:
                problems.append("memory and commit could not be read")
                mon.forget("memory")
            if power is None:
                problems.append("the power source could not be read")
                mon.forget("power")
            elif mon.last_on_battery is not None and not mon.mains_steady(now):
                problems.append("mains power has not been back for %d s" % self.lim["mainsBackSeconds"])
            self.retry = bool(problems) and not det["diskProblems"]        # the rest may come back: wait, then check all of it again
            why = "; ".join(problems) or None
        mon.event("lastCheck", run=what, gatePassed=gate, power=power, memory=mem, dataFolder=(disk.get("folder") or {}).get("allocated"), free=disk.get("free"),
                  reserve=reserve, refused=why)
        return why

    def start_run(self, kind, args, first, target, reserve, reserve_next, not_after=None, stops=1):
        """Admission, then the run. A start called off because the gate, power or memory was not good, or could not be read, goes
        back to waiting, and then through every check again."""
        what = "The import" if kind == "import" else "The query-only run"
        for _ in range(5):
            ok, det = self.admit(reserve, what, not_after=not_after, stops=stops)
            if not ok:
                return None, det
            run = self.run_node(kind, args, first, target, reserve_next, reserve=reserve, not_after=not_after, stops=stops)
            if run is not None or not self.retry:
                break
        return run, det

    def wind_down(self, node, error):
        """The runner itself failed. The node still gets its graceful stop. A shorter limit for a forced stop, such as
        containment's, keeps its precedence, and the session's end still ends it."""
        t, force = time.time(), self.lim["gracefulForceSeconds"]
        end = self.t_b + self.L if self.a.mode == "session" else t + force
        while node.proc.poll() is None:
            now = time.time()
            try:
                node.request_stop(["runner"], "the runner had an error: %r" % error, force, t)
                for c in self.mon.conditions(now) + self.watcher_conditions(now):
                    self.seen(c)
                    node.request_stop([c["id"]], c["why"], c["force"], now)
            except Exception:
                pass
            if now > min(t + force, (node.stop or {}).get("forceAt", t + force), end) and node.forced is None:
                node.kill("the forced deadline, after the runner's error", now)
            time.sleep(0.5)
        try:
            node.tick(time.time())
            C.write_json(os.path.join(node.run_dir, "run_record.json"), node.record())
        except Exception:
            pass

    def run_node(self, kind, args, first, target, reserve_next, reserve=0, not_after=None, stops=1):
        lim = self.lim
        run_dir = os.path.join(self.out, kind)
        node = N.NodeRun("session%s-%s" % (self.n or "", kind), self.cfg["client"], args, run_dir, self.cfg["bundleExtractDir"],
                         lim, self.mon, first_block=first, target=target)
        self.mon.on_breach = lambda: node.request_stop(["SC1"], "containment failed", lim["containmentForceSeconds"], time.time()) \
            if node.proc is not None and node.proc.poll() is None else None
        arenas = self.mon.read_disk_now()
        self.note_ledger(type="nodeStart", session=self.n, run=kind,
                         arenaFiles=((arenas.get("folder") or {}).get("arenaFiles")))
        self.retry = False
        try:
            node.start(lambda: self.last_check(kind, reserve, not_after, stops))
        except N.StartRefused as e:
            self.mon.on_breach = None
            self.note_ledger(type="nodeStartRefused", session=self.n, run=kind, calledOff=e.called_off)
            self.rec["StartRefused"] = {"run": kind, "why": str(e), "calledOff": e.called_off}
            self.log("The node did not start: %s" % e)
            if not e.ended:
                raise RuntimeError("a program that should not run could not be ended; nothing more may start") from None
            k = 1
            while os.path.exists("%s-not-started-%d" % (run_dir, k)):
                k += 1
            os.rename(run_dir, "%s-not-started-%d" % (run_dir, k))
            return None
        if self.mon.test_t0 is None:
            self.mon.test_t0 = time.time()
        self.log("%s run started." % ("Import" if kind == "import" else "Query-only"))
        rpc = Q.Rpc(self.cfg["rpcUrl"])
        out = {"admission": None, "rpcUpSeconds": None, "headAfterImport": None, "query": None}
        worker, result, next_rpc, post_import = None, {}, 0.0, None
        say_at = time.time() + 600
        try:
            while True:
                now = time.time()
                node.poll(now)
                if self.a.test_mode and now - node.t_start > self.cfg.get("testFaultAfter", 1e9):
                    raise ValueError("a fault made for the test")
                conds = self.mon.conditions(now, reserve_next if kind == "import" and node.stop is None else None)
                conds += self.watcher_conditions(now)
                if self.owner_stops:
                    conds.append({"id": "SC10", "why": "stopped by the owner (Ctrl+C)", "force": lim["gracefulForceSeconds"]})
                age = now - node.t_start
                if kind == "import":
                    if now >= self.t_b + self.L - lim["reserveSeconds"]:
                        conds.append({"id": "SC4", "why": "the import's time is up (45 minutes before the session's limit)", "force": lim["gracefulForceSeconds"]})
                    if node.first_progress is None and age > lim["startupSeconds"]:
                        conds.append({"id": "SC5", "why": "no progress line %s after the start" % clock(age), "force": lim["gracefulForceSeconds"]})
                    elif node.first_progress and not node.import_done and now - node.progress_seen > lim["stallSeconds"]:
                        conds.append({"id": "SC5", "why": "no progress for %s" % clock(now - node.progress_seen), "force": lim["gracefulForceSeconds"]})
                    if node.import_error:
                        conds.append({"id": "SC6", "why": "the node reports: %s" % node.import_error["message"][:200], "force": lim["gracefulForceSeconds"]})
                    if node.last_block is not None and node.last_block > target:
                        conds.append({"id": "SC8", "why": "the import passed its target", "force": lim["gracefulForceSeconds"]})
                    if node.import_done and node.stop is None:
                        post_import = post_import or now
                        if now >= next_rpc:
                            next_rpc = now + 2
                            out["headAfterImport"] = rpc.head(timeout=2)
                        if out["headAfterImport"] is not None or now - post_import > min(300, lim["startupSeconds"]):
                            if out["headAfterImport"] is not None:
                                out["rpcUpSeconds"] = round(now - node.t_start, 1)
                                self.mon.event("rpcUp", run=node.name)
                            node.request_stop(["target"], "the import reached its target", lim["gracefulForceSeconds"], now)
                            self.log("The import reached block %s. Stopping the node." % format(node.last_block, ","))
                else:
                    if out["rpcUpSeconds"] is None and now >= next_rpc and node.stop is None:
                        next_rpc = now + 2
                        if rpc.head(timeout=2) is not None:
                            out["rpcUpSeconds"] = round(now - node.t_start, 1)
                            self.mon.event("rpcUp", run=node.name)

                            def queries():
                                try:
                                    result.update(Q.check_node(Q.Rpc(self.cfg["rpcUrl"]), self.expected, stop=lambda: node.stop is not None))
                                except Exception as e:
                                    result.update(status="FAIL", complete=False, failures=["error: %r" % e])
                            worker = threading.Thread(target=queries, daemon=True)
                            worker.start()
                    if out["rpcUpSeconds"] is None and age > lim["startupSeconds"]:
                        conds.append({"id": "SC5", "why": "JSON-RPC did not answer within %s" % clock(age), "force": lim["gracefulForceSeconds"]})
                    if age >= lim["queryForceSeconds"]:
                        conds.append({"id": "SC11", "why": "the query-only run passed its %d-minute limit" % (lim["queryForceSeconds"] // 60), "force": 0})
                    elif age >= lim["queryStopSeconds"]:
                        conds.append({"id": "SC11", "why": "the query-only run's time is up", "force": lim["gracefulForceSeconds"]})
                    if worker is not None and not worker.is_alive() and node.stop is None:
                        node.request_stop(["queries"], "the checks are finished", lim["gracefulForceSeconds"], now)
                for c in conds:
                    self.seen(c)
                if conds:
                    worst = min(conds, key=lambda c: c["force"])
                    node.request_stop(sorted({c["id"] for c in conds}), worst["why"], worst["force"], now)
                if node.tick(now, self.t_b + self.L):
                    break
                if now >= say_at:
                    say_at = now + 600
                    self.log("Still running: block %s of %s, %s into the session." % (
                        format(node.last_block or 0, ","), format(target or 0, ","), clock(now - self.t_b)))
                time.sleep(lim["tickEvery"])
        except Exception as e:
            self.wind_down(node, e)
            raise
        self.mon.on_breach = None
        if worker:
            worker.join(timeout=35)
        if kind == "import" and (out["headAfterImport"] or 0) > target:
            self.seen({"id": "SC8", "why": "the head passed the import's target", "force": 0})
        if kind == "query":
            out["query"] = result or {"status": "FAIL", "complete": False, "failures": ["no checks were made"]}
            C.write_json(os.path.join(run_dir, "query_results.json"), out["query"])
        rec = dict(node.record(), **out)
        C.write_json(os.path.join(run_dir, "run_record.json"), rec)
        if node.stop is None and node.forced is None:
            self.seen({"id": "SC6", "why": "the node exited by itself", "force": 0})
        self.log("%s run ended: block %s, exit code %s%s." % ("Import" if kind == "import" else "Query-only",
                 format(node.last_block, ",") if node.last_block is not None else "-", node.proc.returncode,
                 " (forced)" if node.forced else ""))
        return rec

    def phase_c_and_d(self):
        cfg, lim = self.cfg, self.lim
        self.expected = C.read_json(cfg["expected"])
        starts = self.node_starts()
        reserve = [0, lim["firstRestartReserve"]][starts] if starts < 2 else lim["laterRestartReserve"]
        reserve_next = lim["firstRestartReserve"] if starts == 0 else lim["laterRestartReserve"]
        self.phase("C")
        disk = self.mon.read_disk_now()
        folder, free = (disk.get("folder") or {}).get("allocated"), disk.get("free")
        geth = C.read_json(cfg["gethIndex"])["archives"]
        samples = []
        prev_run = None
        if self.prev_record:
            prev_dir = os.path.join(cfg["sessionsDir"], self.prev_record["Folder"])
            prev_run = C.read_json(os.path.join(prev_dir, "import", "run_record.json")) if self.prev_record.get("Import") else None
            samples = [(r["epoch"], r["folder"]["allocated"]) for r in C.read_jsonl(os.path.join(prev_dir, "disk.jsonl")) if r.get("folder")]
        if folder is None or free is None:
            self.end_reason = "the data folder or the free space could not be read"
            return
        dec = T.choose_target(prev_run, samples, geth, lim, self.L, self.head, folder, free, reserve_next, self.ap6 is not None)
        self.rec["Target"] = dec
        self.log("Target: %s" % (("block %s (%s)" % (format(dec["target"], ","), dec["by"])) if dec["status"] == "TARGET" else dec["status"]))
        if dec["status"] != "TARGET":
            self.end_reason = "no target: %s" % dec.get("why")
            return
        first = self.head + 1
        args = [x.replace("{first}", str(first)).replace("{last}", str(dec["target"])) for x in cfg["importArgs"]]
        run, det = self.start_run("import", args, first, dec["target"], reserve, reserve_next)
        self.rec["ImportAdmission"] = det
        if run is None:
            self.end_reason = "the import was not admitted: %s" % "; ".join(det["problems"]) if det["problems"] else \
                "the import's node did not start: %s" % self.rec["StartRefused"]["why"]
            return
        self.rec["Import"] = {k: run[k] for k in ("firstBlock", "target", "lastBlock", "importDone", "importError", "exitCode", "stop",
                                                   "forced", "problems", "headAfterImport", "rpcUpSeconds")}
        self.end_reason = self.over() or ("the node reported an import error (SC6)" if run["importError"] else
                                          "the node exited by itself (SC6)" if not run["stop"] and not run["forced"] else None)
        if self.end_reason:
            return
        self.phase("D")
        starts = self.node_starts()
        reserve_d = lim["firstRestartReserve"] if starts == 1 else lim["laterRestartReserve"]
        last_start = self.t_b + self.L - lim["phaseDBeforeLimitSeconds"]
        self.owner_stops = 0                               # one Ctrl+C stopped the import; from here on, the next one ends phase D
        run, det = self.start_run("query", cfg["queryArgs"], None, None, reserve_d, None, not_after=last_start)
        self.rec["PhaseDAdmission"] = det
        if run is None:
            self.end_reason = "phase D was not run: %s" % ("; ".join(det["problems"]) or "the node did not start: %s" % self.rec["StartRefused"]["why"])
            self.log("Phase D does not run. The session will be INCOMPLETE.")
            return
        q = run["query"]
        if (q.get("head") or 0) > dec["target"]:
            self.seen({"id": "SC8", "why": "the head the query-only run read is past the import's target", "force": 0})
        self.rec["Query"] = {"head": q.get("head"), "status": q.get("status"), "complete": q.get("complete"),
                             "archiveEnds": len(q.get("archiveEnds", [])), "failures": q.get("failures", [])[:20],
                             "exitCode": run["exitCode"], "stop": run["stop"], "forced": run["forced"], "rpcUpSeconds": run["rpcUpSeconds"]}

    def start_check(self):
        self.phase("C")
        res = {"probes": []}
        for opt in ("--version", "--help"):
            ok, det = self.admit(0, "The client start check")
            if not ok:
                res["probes"].append({"option": opt, "passed": False, "why": "not started: %s" % "; ".join(det["problems"])})
                break
            kind = "probe-" + opt.strip("-")
            run_dir = os.path.join(self.out, kind)
            work = os.path.join(self.out, kind + "-work")
            os.makedirs(work)
            node = N.NodeRun(kind, self.cfg["client"], self.cfg.get("probeArgs", []) + [opt], run_dir, self.cfg["bundleExtractDir"],
                             self.lim, self.mon, cwd=work)
            before = os.path.isdir(self.cfg["dataDir"])
            if opt == "--version":                         # from here on, repeating the check needs a new approval (CL-11)
                self.use_approval(None)
            try:
                node.start(lambda: self.last_check(kind, 0, None, 1))
            except N.StartRefused as e:
                res["probes"].append({"option": opt, "passed": False, "why": "it did not start: %s" % e})
                self.log("%s %s: it did not start. %s" % (os.path.basename(self.cfg["client"]), opt, e))
                break
            try:
                while not node.tick(time.time(), node.t_start + self.lim["probeSeconds"] + self.lim["probeForceSeconds"]):
                    now = time.time()
                    if node.stop is None and now - node.t_start >= self.lim["probeSeconds"]:
                        node.request_stop(["CL-11"], "the probe's time is up", self.lim["probeForceSeconds"], now)
                    conds = self.mon.conditions(now) + self.watcher_conditions(now)
                    for c in conds:
                        self.seen(c)
                    if conds:
                        worst = min(conds, key=lambda c: c["force"])
                        node.request_stop(sorted({c["id"] for c in conds}), worst["why"], worst["force"], now)
                    time.sleep(min(0.5, self.lim["tickEvery"]))
            except Exception as e:
                self.wind_down(node, e)
                raise
            r = node.record()
            created = sorted(os.path.relpath(os.path.join(d, f), work) for d, _, fs in os.walk(work) for f in fs)
            timed_out = bool(r["stop"])
            new_db = (os.path.isdir(self.cfg["dataDir"]) and not before) or any(
                "nethermind_db" in ds for _, ds, _ in os.walk(work))
            passed = r["exitCode"] == 0 and not timed_out and not r["forced"] and not new_db and not self.over()
            with open(os.path.join(run_dir, "stdout.txt"), encoding="utf-8", errors="replace") as f:
                first_lines = [N.ANSI.sub("", x).strip()[:200] for x in f.read().splitlines()[:8]]
            r.update(option=opt, seconds=round(r["exitEpoch"] - r["startEpoch"], 2), createdFiles=created[:50],
                     databaseCreated=new_db, timedOut=timed_out, passed=passed, firstLines=first_lines)
            C.write_json(os.path.join(run_dir, "run_record.json"), r)
            res["probes"].append({k: r[k] for k in ("option", "passed", "exitCode", "seconds", "timedOut", "databaseCreated", "createdFiles")})
            self.log("%s %s: %s after %.1f s" % (os.path.basename(self.cfg["client"]), opt, "passed" if passed else "FAILED", r["seconds"]))
            if not passed:
                break
        res["status"] = "PASS" if len(res["probes"]) == 2 and all(p["passed"] for p in res["probes"]) else "FAIL"
        self.rec["StartCheck"] = res

    # --------------------------------------------------------------------------------------------- phase E

    def phase_e(self):
        self.phase("E")
        self.log("Final checks ...")
        t = time.time()
        res = {"gate": self.gate(active=True)}
        if not res["gate"].get("passed") and C.gate_says(res["gate"].get("failures") or []) == "unmade":
            res["gateFirst"] = res["gate"]                         # it could not be made: once more, as in the monitor (I-3)
            time.sleep(0.25)
            res["gate"] = self.gate(active=True)
        hw = res["gate"].get("hardwareCounters")               # not read: missing evidence, not a change (CL-1)
        res["countersChanged"] = None if hw is None else G.transmitted(self.rec["Containment"]["base"] or [], hw)
        if self.watcher:
            with open(self.until, "w", encoding="utf-8") as f:
                f.write("stop\n")
            try:
                self.watcher.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.watcher.kill()
                self.watcher.wait(timeout=10)
            f = os.path.join(self.out, "netwatch", "watch", "netwatch_summary.json")
            s = C.read_json(f) if os.path.isfile(f) else {}
            self.watcher_found()
            self.rec["Watcher"].update(exitCode=self.watcher.returncode, status=s.get("Status"), readings=s.get("Readings"),
                                       errors=s.get("Errors"), maxGap=(s.get("GapSeconds") or {}).get("max"))
        for key in ("inputs", "client", "expected"):
            m = self.cfg.get("manifests", {}).get(key)
            if m:
                r = verify_manifest(m["path"], m["base"])
                res[key] = {"files": r["files"], "problems": r["problems"], "unchanged": not r["problems"]}
        res["programFiles"] = files = self.program_files("E")
        check = self.rec.get("StartCheck")
        if check and check["status"] == "PASS" and (not self.a.test_mode or "testBundle" in self.cfg) and (files or {}).get("status") != "MATCH":
            check.update(status="FAIL", why="the client's unpacked files: %s" % "; ".join((files or {}).get("why") or ["they were not looked at"])[:300])
            self.log("The start check FAILS: %s" % check["why"])
        res["finalDisk"] = self.mon.read_disk_now()
        self.mon.event("finalChecksDone")
        self.mon.stop()
        res["powerEvents"] = power_events(self.t_b, time.time()) if self.real("events") else {"events": []}
        res["budgetBreaches"] = len(self.mon.breaches)
        res["seconds"] = round(time.time() - t, 1)
        self.rec["PhaseE"] = res
        self.log("Final checks took %s." % clock(res["seconds"]))

    def run(self):
        a, cfg = self.a, self.cfg
        name = {"session": None, "start-check": "start-check", "dry-run": "dry-run"}[a.mode]
        status, code = "ERROR", EXIT["error"]
        K32.SetThreadExecutionState.argtypes = [ctypes.c_uint]
        K32.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, ctypes.c_int]
        try:
            os.makedirs(cfg["sessionsDir"], exist_ok=True)
            if name is None:
                counted = sum(1 for e in self.ledger_entries() if e["type"] == "phaseB" and e.get("mode") == "session")
                name = "session-%d" % (counted + 1)
            name = "%s-%s" % (name, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime()))     # every attempt has its own folder
            k = 1
            while os.path.exists(os.path.join(cfg["sessionsDir"], name if k == 1 else "%s-%d" % (name, k))):
                k += 1
            folder = name if k == 1 else "%s-%d" % (name, k)
            self.out = os.path.join(cfg["sessionsDir"], folder)
            os.makedirs(self.out)
            self.rec["Folder"] = folder
            self.log = Log(os.path.join(self.out, "runner_log.txt"))
            K32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
            K32.SetConsoleCtrlHandler(None, False)         # started by a program that ignores Ctrl+C, it would too
            signal.signal(signal.SIGINT, self._on_ctrl_c)
            self.log("%s, %s: checking everything before it starts ..." % (C.STAGE.split(" (")[0], a.mode))
            self.phase_a()
            self.log("The checks passed.")
            if self.owner_stops:
                raise Refused("stopped by the owner before it began")
            self.phase_b()
            status, code = "FINISHED", EXIT["done"]
            try:
                if a.mode == "session":
                    self.phase_c_and_d()
                elif a.mode == "start-check":
                    self.start_check()
                else:
                    time.sleep(self.cfg.get("dryRunSeconds", 60))
            except Exception as e:                         # a fault of the runner itself: the final checks are still made
                status, code = "ERROR", EXIT["error"]
                self.fault(e)
            self.phase_e()
        except Refused as e:
            status, code = "REFUSED", EXIT["refused"]
            self.rec["Refused"] = str(e)
            self.log("NOT STARTED: %s" % e)
        except Exception as e:
            status, code = "ERROR", EXIT["error"]
            if not hasattr(self, "log"):
                raise
            self.fault(e)
        finally:
            self.finish(status)
        return code

    def fault(self, error):
        self.end_reason = "the runner had an error: %r" % error
        self.rec["Error"] = "".join(traceback.format_exception(error))[-4000:]
        self.log("ERROR: %r. The records are kept; tell Claude." % error)

    def _on_ctrl_c(self, signum, frame):
        self.owner_stops += 1
        self.presses = getattr(self, "presses", 0) + 1
        self.log.say("Ctrl+C: stopping what runs now; the checks still follow. Press it again to end the session."
                     if self.presses == 1 else "Ctrl+C again: the session ends.")

    def finish(self, status):
        now = time.time()
        if self.watcher is not None and self.watcher.poll() is None:
            open(self.until, "w").close()
            try:
                self.watcher.wait(timeout=30)
            except subprocess.TimeoutExpired:
                self.watcher.kill()
        found = self.watcher_found()
        if self.mon is not None:
            if not self.mon.stopped.is_set():
                self.mon.stop()
            self.rec["BudgetBreaches"] = self.mon.breaches
            self.rec["Breach"] = self.mon.breach
            self.rec["GateFailureUnexplained"] = self.mon.unexplained
            self.mon.events.close()
        self.rec["WatcherFinding"] = self.watch_found
        self.rec["Conditions"] = self.conditions_seen
        self.rec["Paused"] = self.mon.paused if self.mon is not None else None
        self.rec["OwnerStops"], self.rec["EndReason"] = self.owner_stops, self.end_reason
        self.rec["Status"] = status
        self.rec["FinishedUTC"] = C.utc(now)
        if self.t_b is not None:
            secs = now - self.t_b
            before = (self.rec.get("PhaseA", {}).get("sessions") or {}).get("secondsUsed", 0)
            self.rec["Time"] = {"sessionSeconds": round(secs, 1), "limitSeconds": self.L, "overrunSeconds": round(max(0.0, secs - self.L), 1),
                                "rf4Seconds": round(before + secs, 1),
                                "rf4OverrunSeconds": round(max(0.0, before + secs - self.lim["totalSeconds"]), 1)}
        if hasattr(self, "out"):
            state = containment_state(self.out, self.rec, self.a.test_mode, found, self.approval_used)
            self.rec["ContainmentState"] = state
            f = os.path.join(self.out, "session_record.json")
            C.write_json(f, self.rec)
            if self.a.mode == "session" and self.t_b is not None:
                self.note_ledger(type="sessionEnd", session=self.n, folder=self.rec["Folder"], seconds=round(now - self.t_b, 1),
                                 finishedUTC=C.utc(now), status=status, recordSha256=C.sha256_file(f), **state)
            elif self.a.mode == "start-check" and self.t_b is not None:
                self.note_ledger(type="startCheckEnd", folder=self.rec["Folder"], recordSha256=C.sha256_file(f),
                                 status=(self.rec.get("StartCheck") or {}).get("status") or status, **state)
            if os.path.isfile(self.ledger) and self.a.mode != "dry-run":
                shutil.copyfile(self.ledger, os.path.join(self.out, "ledger.jsonl"))
            K32.SetThreadExecutionState(ES_CONTINUOUS)
            self.log("")
            self.log("%s. Keep the laptop offline, and copy the folder %s to the USB stick."
                     % ("FINISHED" if status == "FINISHED" else "FINISHED, status %s" % status, self.rec["Folder"]))
            self.log.close()
            files = {}                                             # IC6: the records' own manifest, checked when they arrive
            for d, _, fs in os.walk(self.out):
                for f in fs:
                    p = os.path.join(d, f)
                    files[os.path.relpath(p, self.out).replace("\\", "/")] = {"bytes": os.path.getsize(p), "sha256": C.sha256_file(p)}
            C.write_json(os.path.join(self.out, "RECORDS_MANIFEST.json"), {"Stage": C.STAGE, "Folder": self.rec["Folder"], "files": files})
            if not self.a.no_message_box and not self.a.test_mode:
                ctypes.windll.user32.MessageBoxW(None, "RF4 %s has finished%s.\n\nKeep the laptop offline." % (self.a.mode, "" if status == "FINISHED" else " (%s)" % status),
                                                 "PPCR RF4", 0x40 | 0x1000 | 0x10000)


def power_events(start, end):
    """Sleep and resume events (SC9, section 6) from Windows' System log."""
    q = ("*[System[Provider[@Name='Microsoft-Windows-Kernel-Power' or @Name='Microsoft-Windows-Power-Troubleshooter'] and "
         "TimeCreated[@SystemTime>='%s' and @SystemTime<='%s']]]" % (C.utc(start), C.utc(end)))
    p = subprocess.run(["wevtutil.exe", "qe", "System", "/q:" + q, "/f:xml", "/e:Events"], capture_output=True, timeout=120)
    if p.returncode != 0:
        return {"error": "wevtutil exit code %d" % p.returncode}
    import xml.etree.ElementTree as ET
    out = []
    try:
        for ev in ET.fromstring(p.stdout.decode("utf-8", "replace").strip() or "<Events/>").iter(E.NS + "Event"):
            s = ev.find(E.NS + "System")
            out.append({"utc": s.find(E.NS + "TimeCreated").get("SystemTime")[:19] + "Z", "id": int(s.find(E.NS + "EventID").text),
                        "source": s.find(E.NS + "Provider").get("Name")})
    except ET.ParseError as e:
        return {"error": repr(e)}
    return {"events": out[-2000:], "found": len(out)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("session", "start-check", "dry-run"))
    ap.add_argument("--config", required=True)
    ap.add_argument("--approval")
    ap.add_argument("--sha256")
    ap.add_argument("--tool-sums")
    ap.add_argument("--wait-minutes", type=float, default=30)
    ap.add_argument("--no-message-box", action="store_true")
    ap.add_argument("--test-mode", action="store_true")
    a = ap.parse_args()
    if a.mode == "dry-run" and not a.tool_sums:
        ap.error("dry-run needs --tool-sums")
    if a.mode != "dry-run" and not (a.approval and a.sha256):
        ap.error("%s needs --approval and --sha256" % a.mode)
    return Session(a).run()


if __name__ == "__main__":
    sys.exit(main())
