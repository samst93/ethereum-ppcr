"""C6B7D9 RF4, tool-v4: whole sessions of the runner against the stand-in node (TR8). No Nethermind, no genuine data.

Each case is a small RF4 folder of its own, run in test mode with test limits of seconds instead of hours; several run
side by side. Usage: python ppcr_c6b7d9_rf4_runner_test.py [--only NAME ...] [--out NEW_FILE.json]
"""
import argparse
import ctypes
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes as w

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_pilot_netwatch as W  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_target as T  # noqa: E402
import ppcr_c6b7d9_rf4_testkit as K  # noqa: E402

PORT = [18820]
NEW_CONSOLE = subprocess.CREATE_NEW_CONSOLE
SI = subprocess.STARTUPINFO()
SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW
SI.wShowWindow = 0
NT = ctypes.WinDLL("ntdll")
NT.NtSuspendProcess.argtypes = NT.NtResumeProcess.argtypes = [w.HANDLE]


class Run:
    def __init__(self, root, name, **kw):
        PORT[0] += 1
        self.c = K.Case(os.path.join(root, name), PORT[0], **kw)

    def go(self, mode, session=1, extra=None, approval=None, digest=None, ctrl_c_after=None, hook=None, out=subprocess.PIPE, fault=None,
           prepare=True, **fields):
        """Run the runner to its end. hook(process) is called while it runs; out: where its window's text goes; fault: one
        of the patched runner's. A session first gets its client start check (CL-11), unless prepare is False."""
        if mode == "session" and prepare and not any(e["type"] == "startCheckEnd" for e in self.c.ledger()):
            self.start_check()
        if mode == "dry-run":
            args = self.c.args(mode)
        else:
            if approval is None:
                kind = "AP4" if mode == "start-check" else "AP5"
                approval, digest = self.c.approval(kind, session if kind == "AP5" else None, **fields)
            args = self.c.args(mode, approval, digest, fault)
        p = subprocess.Popen(args + (extra or []), env=self.c.env, stdin=subprocess.DEVNULL, stdout=out,
                             stderr=subprocess.STDOUT, creationflags=NEW_CONSOLE, startupinfo=SI)
        if hook:
            hook(p)
        if ctrl_c_after:
            time.sleep(ctrl_c_after)
            subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py"), str(p.pid)],
                           creationflags=subprocess.DETACHED_PROCESS, timeout=30)
        text = (p.communicate(timeout=240)[0] or b"").decode("utf-8", "replace")
        self.last, self.approval = text, (approval, digest)
        return p.returncode

    def start_check(self):
        """A client start check that passes, whatever the case makes happen later."""
        plain = dict(self.c.dummy_conf, **{k: None for k in ("newDbOnVersion", "probeExit", "probeSeconds", "bundleFault")})
        calm = K.write(os.path.join(self.c.root, "dummy-calm.json"), {k: v for k, v in plain.items() if v is not None})
        approval, digest = self.c.approval("AP4")
        p = subprocess.run(self.c.args("start-check", approval, digest, "calm"), env=dict(self.c.env, RF4_DUMMY=calm), stdin=subprocess.DEVNULL,
                           capture_output=True, creationflags=NEW_CONSOLE, startupinfo=SI, timeout=120)
        assert p.returncode == 0, p.stdout.decode("utf-8", "replace")[-1500:]

    def rec(self, name="session-1"):
        return self.c.session_record(name)

    def importing(self, block=3):
        """Wait until session 1's import has passed a block."""
        t = time.time()
        while time.time() - t < 60:
            try:
                if C.read_jsonl(self.c.folder("session-1", "import", "progress.jsonl"))[-1]["block"] >= block:
                    return
            except (OSError, IndexError, ValueError):
                pass
            time.sleep(0.2)
        raise AssertionError("the import did not get going")

    def ctrl_c(self, p):
        """The owner presses Ctrl+C in the runner's window, once the import is under way."""
        self.importing()
        subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py"), str(p.pid)],
                       creationflags=subprocess.DETACHED_PROCESS, timeout=30)

    def finding(self, name, part):
        """Write the watcher's stop file, as it does at its first finding, once that part of the session has begun."""
        t = time.time()
        while time.time() - t < 60:
            try:
                if os.path.isfile(self.c.folder(name, part, "stdout.txt")):
                    break
            except (OSError, IndexError):
                pass
            time.sleep(0.2)
        time.sleep(1)
        K.write(self.c.folder(name, "netwatch", "stop.json"), {"netwatch": "finding", "first": "made by the test"})

    def use(self, **changes):
        """Change the configuration; the approvals written after this name the changed one."""
        self.c.cfg.update(changes)
        K.write(self.c.config, self.c.cfg)

    def evaluation(self, name):
        """The approval fields for a written evaluation of the latest run of that name (F9-02)."""
        f = self.c.folder(name, "session_record.json")
        return {"SessionEvaluationSha256": "ab" * 32, "EvaluatedRuns": [{"folder": os.path.basename(self.c.folder(name)), "recordSha256": C.sha256_file(f) if os.path.isfile(f) else None,
                                                                         "reason": "made by the test"}]}

    def starts(self):
        return [e["run"] for e in self.c.ledger() if e["type"] == "nodeStart"]

    def ran(self, name="session-1"):
        """The programs that really ran in a session, by its events."""
        return [e for e in C.read_jsonl(self.c.folder(name, "events.jsonl")) if e["event"] == "processStart"]


def check(name, cond, why=""):
    if not cond:
        raise AssertionError("%s%s" % (name, ": %s" % (why,) if why != "" else ""))


def d1(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("head", s["Query"]["head"] == K.D1 and s["Query"]["status"] == "PASS", s["Query"])
    check("archives", s["Query"]["archiveEnds"] == 5)
    ends = C.read_json(r.c.folder("session-1", "query", "query_results.json"))["archiveEnds"]
    check("what was read is kept", [(e["hash"], e["stateRoot"]) for e in ends] ==
          [(x["hash"], x["header"]["stateRoot"]) for x in r.c.exp["ArchiveEnds"][:5]], ends[:1])
    check("reserves", s["ImportAdmission"]["reserve"] == 0 and s["PhaseDAdmission"]["reserve"] == 8 << 20)
    check("starts", r.starts() == ["import", "query"])
    check("phase A measures the space", s["PhaseA"]["freeBytes"] > 0 and s["PhaseA"]["dataFolder"]["allocated"] == 0, s["PhaseA"].get("dataFolder"))
    check("no stop rules", not s["Conditions"], s["Conditions"])
    check("phases", list(s["Phases"]) == ["A", "B", "C", "D", "E"])
    f = r.c.folder("session-1")
    m = C.read_json(os.path.join(f, "RECORDS_MANIFEST.json"))["files"]
    check("the records' manifest", "session_record.json" in m and "ledger.jsonl" in m and "runner_log.txt" in m
          and all(C.sha256_file(os.path.join(f, k)) == v["sha256"] for k, v in m.items()), len(m))
    check("reuse refused", r.go("session", session=2, approval=r.approval[0], digest=r.approval[1]) == 2, r.last)
    check("reuse reason", "used before" in r.last, r.last)


def rule(r):
    check("session 1", r.go("session", Target="D1") == 0, r.last)
    check("needs AP6", r.go("session", session=2, Target="rule") == 2 and "AP6" in r.last, r.last)
    p6, h6 = r.c.approval("AP6")
    check("session 2", r.go("session", session=2, Target="rule", Ap6Sha256=h6) == 0, r.last)
    s = r.rec("session-2")
    d = s["Target"]
    check("by rule", d["status"] == "TARGET" and d["by"] == "targeting rule", d)
    prev = C.read_json(r.c.folder("session-1", "import", "run_record.json"))
    samples = [(x["epoch"], x["folder"]["allocated"]) for x in
               C.read_jsonl(r.c.folder("session-1", "disk.jsonl")) if x.get("folder")]
    again = T.choose_target(prev, samples, C.read_json(r.c.cfg["gethIndex"])["archives"], C.limits(r.c.cfg["testLimits"]),
                            d["limitSeconds"], d["head"], d["folder"], d["free"], d["restartReserveD"], True)
    check("recomputed", again == d, (again, d))
    check("import reached it", s["Import"]["lastBlock"] == d["target"] and s["Query"]["head"] == d["target"], s["Import"])
    check("AC5 over all archives", s["Query"]["archiveEnds"] == (d["target"] + 1) // K.BPA and s["Query"]["status"] == "PASS")
    check("later restart reserve", s["ImportAdmission"]["reserve"] == 2 << 20 and s["PhaseDAdmission"]["reserve"] == 2 << 20)


def time_limit(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC4", "SC4" in s["Conditions"] and s["Import"]["stop"]["ids"] == ["SC4"], s["Import"]["stop"])
    check("phase D ran", s["Query"]["status"] == "PASS" and 0 < s["Query"]["head"] < K.D1, s["Query"])
    check("time limit kept", s["Time"]["sessionSeconds"] < s["Time"]["limitSeconds"])


def breach(r, what):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC1", "SC1" in s["Conditions"] and s["Breach"], (s["Conditions"], s["Breach"]))
    check("no phase D", "D" not in s["Phases"] and "Query" not in s, list(s["Phases"]))
    stop = C.read_json(r.c.folder("session-1", "import", "run_record.json"))
    check("stopped at once", stop["exitEpoch"] - s["Breach"]["epoch"] <= r.c.cfg["testLimits"]["containmentForceSeconds"] + 2,
          (stop["exitEpoch"], s["Breach"]))
    check("end reason", s["EndReason"] == "containment failed", s["EndReason"])
    end = r.c.ledger()[-1]
    check("ledger", end["containmentFailed"] and end["executionSuspended"] and not end["containmentEvidenceComplete"], end)
    check("next session refused", r.go("session", session=2, Target="D1", FirstBlock=1) == 2 and "IC5" in r.last, r.last)


def battery_back(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC12", "SC12" in s["Conditions"], s["Conditions"])
    check("phase D ran after mains came back", s["Query"]["status"] == "PASS", s.get("Query"))
    ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
    start_d = [e["epoch"] for e in ev if e["event"] == "processStart"][1]
    power = [x for x in C.read_jsonl(r.c.folder("session-1", "disk.jsonl")) if "power" in x]
    back = min(x["epoch"] for x in power if x["power"]["mains"] and any(y["epoch"] < x["epoch"] and not y["power"]["mains"] for y in power))
    check("after a steady minute (test: 2 s)", start_d - back >= r.c.cfg["testLimits"]["mainsBackSeconds"] - 0.1, start_d - back)


def battery_brief(r):
    """Mains power returns before the import has finished stopping: phase D must still wait for it to be steady."""
    battery_back(r)


def battery_gone(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("no phase D", "Query" not in s and "SC12" in s["Conditions"], (s["EndReason"], list(s["Conditions"])))
    check("only one node run", r.starts() == ["import"])
    check("reason", "mains" in s["EndReason"], s["EndReason"])


def disk_reserve(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC2", "SC2" in s["Conditions"] and s["Import"]["stop"]["ids"] == ["SC2"], s["Conditions"])
    check("phase D refused (CL-7)", "Query" not in s and s["PhaseDAdmission"]["diskProblems"], s.get("PhaseDAdmission"))
    check("the data is kept", os.path.isdir(r.c.cfg["dataDir"]))


def memory_missing(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC3b for missing readings", "SC3b" in s["Conditions"] and "no memory" in s["Conditions"]["SC3b"]["why"], s["Conditions"])
    check("phase D refused", "Query" not in s and any("memory" in p for p in s["PhaseDAdmission"]["problems"]), s.get("PhaseDAdmission"))


def import_error(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC6", "SC6" in s["Conditions"] and "Mismatched" in s["Import"]["importError"]["message"], s["Import"])
    check("the session ends there, and the database stays as it was", "Query" not in s and "SC6" in s["EndReason"] and r.starts() == ["import"], s["EndReason"])
    check("the next one waits for an evaluation", r.go("session", session=2, Target="D1") == 2 and "did not read the head" in r.last, r.last)


def node_exit(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC6", s["Conditions"].get("SC6", {}).get("why") == "the node exited by itself", s["Conditions"])
    check("exit code kept", s["Import"]["exitCode"] == 7, s["Import"])
    check("the session ends there", "Query" not in s and "SC6" in s["EndReason"] and r.starts() == ["import"], s["EndReason"])


def passes_target(r):
    """The client does not stop at its target: the node is stopped, the head is read, and it is recorded as a finding."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC8", "SC8" in s["Conditions"] and "SC8" in s["Import"]["stop"]["ids"] + [x["id"] for x in s["Import"]["stop"]["also"]], (list(s["Conditions"]), s["Import"]["stop"]))
    check("the head past the target is read", s["Import"]["target"] == K.D1 and s["Query"]["head"] > K.D1, s["Query"])


def stall(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("SC5", "SC5" in s["Conditions"] and s["Import"]["lastBlock"] == 40, (s["Conditions"], s["Import"]["lastBlock"]))
    check("phase D ran", s["Query"]["status"] == "PASS", s["Query"])


def forced(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("import forced", s["Import"]["forced"] and s["Import"]["stop"]["ids"] == ["target"], s["Import"])
    check("query forced", s["Query"]["forced"], s["Query"])


def wrong_root(r):
    check("exit", r.go("session", Target="D1") == 0, r.last)
    q = r.rec()["Query"]
    check("AC5 fails on archive 2 only", q["status"] == "FAIL" and len(q["failures"]) == 1 and q["failures"][0].startswith("archive 2:"), q)


def approvals(r):
    p, h = r.c.approval("AP5", 1, Target="D1")
    check("typed hash", r.go("session", approval=p, digest="0" * 64) == 2 and "not the one typed" in r.last, r.last)
    check("grouped hash accepted", r.go("session", session=2, Target="D1") == 2 and "for session 2" in r.last, r.last)
    check("other plan", r.go("session", session=1, PlanSha256="1" * 64, Target="D1") == 2 and "another plan" in r.last, r.last)
    check("other config", r.go("session", session=1, ConfigSha256="1" * 64, Target="D1") == 2 and "another config" in r.last, r.last)
    check("wrong kind", r.go("start-check", approval=p, digest=h) == 2 and "not an AP4" in r.last, r.last)
    check("wrong target", r.go("session", session=1, Target="rule") == 2 and "target" in r.last, r.last)
    check("nothing started", r.starts() == [] and not any(e["type"] == "approvalUsed" and e["session"] for e in r.c.ledger()), r.c.ledger())


def reconnected(r):
    now = time.time()
    r.use(offlineSince=C.utc(now - 7200), testNetEventsAt=C.utc(now - 3600))
    check("refused", r.go("session", Target="D1") == 2 and "suspended" in r.last, r.last)
    late, ok = ({"untilUTC": C.utc(now + s), "recordSha256": "a" * 64} for s in (3600, -1800))
    check("an evaluation cannot cover the future", r.go("session", Target="D1", EventsEvaluated=late) == 2 and "after the approval" in r.last, r.last)
    check("nothing started", r.starts() == [])
    check("going on after a written evaluation", r.go("session", Target="D1", EventsEvaluated=ok) == 0, r.last)
    check("it is recorded", r.rec()["PhaseA"]["eventsEvaluated"] == ok and r.rec()["Query"]["status"] == "PASS")


def not_offline(r):
    """Not offline at the first reading already: that is a containment failure, not something to wait for (F9-01)."""
    check("refused", r.go("session", Target="D1") == 2 and "not offline" in r.last and "IC5" in r.last, r.last)
    check("no node", r.starts() == [] and r.c.ledger()[-1]["containmentFailed"], r.c.ledger()[-1])


def cannot_check(r):
    """Offline or not, the laptop cannot be checked for the whole wait: nothing starts, and nobody calls it a failure."""
    check("refused", r.go("session", Target="D1") == 2 and "not shown to be offline" in r.last, r.last)
    check("no node, and no failure", r.starts() == [] and not r.c.ledger()[-1]["containmentFailed"], r.c.ledger()[-1])


def late_start(r):
    """A long wait before the import, here for mains power, is not a sleeping computer."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
    wait = next(e["epoch"] for e in ev if e["event"] == "processStart") - s["Phases"]["A"]["startEpoch"]
    check("it waited longer than the sleep rule's pause", wait > 2 * r.c.cfg["testLimits"]["sleepGapSeconds"], wait)
    check("and the session is whole", s["Paused"] is None and not s["Conditions"] and s["Query"]["status"] == "PASS", (s["Paused"], s["Conditions"]))


def sleeps(r):
    """The runner is frozen for 5 seconds in mid-import, as it is while the computer sleeps."""
    def freeze(p):
        r.importing()
        h = w.HANDLE(int(p._handle))
        NT.NtSuspendProcess(h)
        time.sleep(5)
        NT.NtResumeProcess(h)
    check("exit", r.go("session", Target="D1", hook=freeze) == 0, r.last)
    s = r.rec()
    check("SC9", "SC9" in s["Conditions"] and s["Paused"]["toEpoch"] - s["Paused"]["fromEpoch"] >= 4, (s["Conditions"], s["Paused"]))
    check("the session ends there", "Query" not in s and "paused" in s["EndReason"] and "PhaseE" in s, s["EndReason"])


def closed_window(r):
    """The runner ends at once, as when its window is closed: Windows ends the node with it, and nothing starts again
    until the case has been evaluated."""
    r.go("session", Target="D1", hook=lambda p: (r.importing(), p.kill()))
    node = next(e["pid"] for e in C.read_jsonl(r.c.folder("session-1", "events.jsonl")) if e["event"] == "processStart")
    time.sleep(1)
    check("the node ended with it", node not in W.processes(), node)
    check("no end entry", not any(e["type"] == "sessionEnd" for e in r.c.ledger()))
    check("the next session is refused", r.go("session", session=2, Target="D1") == 2 and "ended without its record" in r.last, r.last)
    check("a block named without an evaluation is refused", r.go("session", session=2, Target="D1", FirstBlock=1) == 2 and "evaluation" in r.last, r.last)
    check("with an evaluation, it runs", r.go("session", session=2, Target="D1", FirstBlock=1, **r.evaluation("session-1")) == 0, r.last)
    s = r.rec("session-2")
    a = s["PhaseA"]["sessions"]
    check("the hours count", a["before"] == 1 and a["secondsUsed"] > 0 and s["PhaseA"]["endedAbruptly"] == [1], s["PhaseA"])
    check("and it is whole", s["Query"]["status"] == "PASS" and s["Query"]["head"] == K.D1, s["Query"])


def node_refused(r):
    """Windows does not start the program: here it is no program at all; on the laptop, a security policy could refuse it."""
    good, bad = r.c.cfg["client"], K.write(os.path.join(r.c.root, "not-a-program.exe"), {})
    r.use(client=bad)
    check("start check", r.go("start-check") == 0, r.last)
    s = r.rec("start-check")
    check("it fails, with its final checks made", s["StartCheck"]["status"] == "FAIL" and len(s["StartCheck"]["probes"]) == 1
          and "did not start" in s["StartCheck"]["probes"][0]["why"] and "PhaseE" in s, s["StartCheck"])
    check("no session after that", r.go("session", Target="D1") == 2 and "start check did not pass" in r.last, r.last)
    r.use(client=good)
    r.start_check()
    check("session", r.go("session", Target="D1", fault="windows refuses the import") == 0, r.last)
    s = r.rec()
    check("no import run, with its final checks made", "Import" not in s and "did not start" in s["EndReason"] and "PhaseE" in s, s["EndReason"])
    check("the ledger says so", [e["type"] for e in r.c.ledger()].count("nodeStartRefused") == 1, r.c.ledger())
    check("the next session starts at block 1", r.go("session", session=2, Target="D1") == 0, r.last)
    s = r.rec("session-2")
    check("and is whole", s["Import"]["firstBlock"] == 1 and s["ImportAdmission"]["reserve"] == 0 and s["Query"]["status"] == "PASS", s["Import"])


def watcher_finds(r):
    """The real watcher runs, and its stop file appears: the node is stopped, no other starts, and RF4 has ended (SC1)."""
    r.c.real_parts(["watcher"], {})
    check("exit", r.go("session", Target="D1", hook=lambda p: r.finding("session-1", "import")) == 0, r.last)
    s = r.rec()
    check("SC1", "SC1" in s["Conditions"] and s["WatcherFinding"] and "watcher found" in s["EndReason"], (s["Conditions"], s["EndReason"]))
    check("no phase D, and the final checks made", "Query" not in s and r.starts() == ["import"] and "PhaseE" in s, r.starts())
    end = r.c.ledger()[-1]
    check("a finding about the client, not a containment failure", end["watcherFinding"] and end["executionSuspended"] and not end["containmentFailed"], end)
    check("RF4 has ended", r.go("session", session=2, Target="D1", FirstBlock=1) == 2 and "IC5" in r.last, r.last)


def start_check_finds(r):
    r.c.real_parts(["watcher"], {})
    check("exit", r.go("start-check", hook=lambda p: r.finding("start-check", "probe-version")) == 0, r.last)
    s = r.rec("start-check")
    check("the check fails at the first probe", s["StartCheck"]["status"] == "FAIL" and len(s["StartCheck"]["probes"]) == 1 and "SC1" in s["Conditions"], s["StartCheck"])
    check("RF4 has ended", r.go("session", Target="D1") == 2 and "IC5" in r.last, r.last)


def silent_watcher(r):
    """The watcher's program ends in mid-import. Without it, containment is not established, and no node may start."""
    def end_it(p):
        r.importing()
        ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
        os.kill(next(e["pid"] for e in ev if e["event"] == "watcherStart"), signal.SIGTERM)
    r.c.real_parts(["watcher"], {})
    check("exit", r.go("session", Target="D1", hook=end_it) == 0, r.last)
    s = r.rec()
    check("CL-1", "CL-1" in s["Conditions"] and "silent" in s["EndReason"], (s["Conditions"], s["EndReason"]))
    check("no phase D", "Query" not in s and r.starts() == ["import"])
    end = r.c.ledger()[-1]
    check("missing evidence, not a containment failure", not end["containmentFailed"] and not end["containmentEvidenceComplete"] and end["suspendedFor"] == "review", end)


def runner_fault(r):
    """The runner itself fails in mid-import: the node still gets its graceful stop, and the final checks are made."""
    r.use(testFaultAfter=3)
    check("exit code", r.go("session", Target="D1") == 8, r.last)
    s = r.rec()
    check("status", s["Status"] == "ERROR" and "a fault made for the test" in s["Error"] and "PhaseE" in s, (s["Status"], s.get("Error")))
    run = C.read_json(r.c.folder("session-1", "import", "run_record.json"))
    check("graceful stop", run["stop"]["ids"] == ["runner"] and run["exitCode"] == 0 and not run["forced"], run["stop"])
    r.use(testFaultAfter=1e9)
    check("the next one waits for an evaluation", r.go("session", session=2, Target="D1") == 2 and "did not read the head" in r.last, r.last)


# ------------------------------------------------------------- ChatGPT's review of freeze 7: TV4-01 to TV4-11

def tv01(r):
    """No session 1 without a client start check that passed, with the same identities and whole records."""
    check("none was made", r.go("session", Target="D1", prepare=False) == 2 and "start check" in r.last, r.last)
    bad = K.write(os.path.join(r.c.root, "dummy.json"), dict(r.c.dummy_conf, probeExit=3))
    r.go("start-check")
    K.write(bad, r.c.dummy_conf)
    check("it failed", r.go("session", Target="D1", prepare=False) == 2 and "start check" in r.last, r.last)
    r.start_check()
    r.use(dryRunSeconds=3)
    check("it was made with another configuration", r.go("session", Target="D1", prepare=False) == 2 and "start check" in r.last, r.last)
    r.use(dryRunSeconds=2)
    f = r.c.folder("start-check", "session_record.json")
    good = C.read_json(f)
    K.write(f, dict(good, Status="FINISHED", Edited=True))
    check("its record was changed", r.go("session", Target="D1", prepare=False) == 2 and "start check" in r.last, r.last)
    C.os.remove(f)
    C.write_json(f, good)
    check("with a good one, the session runs", r.go("session", Target="D1", prepare=False) == 0, r.last)


def tv02(r, fault, run):
    """A condition changes between admission and the start: the program must never run."""
    mode, name = ("start-check", "start-check") if run == "probe" else ("session", "session-1")
    r.go(mode, fault=fault, **({} if run == "probe" else {"Target": "D1"}))
    names = [e["run"].split("-")[0 if run == "probe" else -1] for e in r.ran(name)]
    check("the program never ran", run not in names, names)
    if run == "probe":
        check("the check failed", r.rec(name)["StartCheck"]["status"] == "FAIL", r.rec(name)["StartCheck"])
    else:
        check("the final checks were made", "PhaseE" in r.rec() and r.rec()["EndReason"], r.rec()["EndReason"])


def tv02_power(r):
    """Mains power goes after the admission check, and comes back 3 seconds later."""
    check("exit", r.go("session", Target="D1", fault="import: power after admission") == 0, r.last)
    ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
    admitted = next(e["epoch"] for e in ev if e["event"] == "admission" and e["admitted"])
    waited = r.ran()[0]["at"] - admitted
    check("it starts only once mains power is back and steady", waited >= 3 + r.c.cfg["testLimits"]["mainsBackSeconds"] - 0.2, waited)
    check("and the session is whole", r.rec()["Query"]["status"] == "PASS", r.rec().get("Query"))


def tv03(r, fault):
    """Only the last full check finds that containment failed."""
    check("exit", r.go("session", Target="D1", fault=fault) == 0, r.last)
    check("phase E saw it", not r.rec()["PhaseE"]["gate"]["passed"] or r.rec()["PhaseE"]["countersChanged"], r.rec()["PhaseE"]["gate"])
    p6, h6 = r.c.approval("AP6")
    check("no later session starts", r.go("session", session=2, Target="rule", Ap6Sha256=h6) == 2 and "IC5" in r.last, r.last)


def tv03_unmade(r):
    """The last full check cannot be made, twice: missing evidence (CL-1), not a containment failure."""
    check("exit", r.go("session", Target="D1", fault="final unmade") == 0, r.last)
    end = r.c.ledger()[-1]
    check("neither failed nor complete", not end["containmentFailed"] and not end["containmentEvidenceComplete"], end)
    check("it was tried twice", "gateFirst" in r.rec()["PhaseE"], list(r.rec()["PhaseE"]))


def tv05(r):
    """The import stops on time, and only the query-only run shows a head beyond its target."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("a resource stop, then a head past the target", s["Import"]["stop"]["ids"] == ["SC4"] and s["Query"]["head"] > K.D1, (s["Import"]["stop"], s["Query"]["head"]))
    check("SC8", "SC8" in s["Conditions"], list(s["Conditions"]))
    check("passing D1 does not replace AP6", r.go("session", session=2, Target="rule") == 2 and "AP6" in r.last, r.last)


def tv06(r):
    """The runner dies after the import's record is written: nothing it measured may be used."""
    check("it died", r.go("session", Target="D1", fault="crash after import") == 9, r.last)
    check("the import's record survives", os.path.isfile(r.c.folder("session-1", "import", "run_record.json")) and not os.path.isfile(r.c.folder("session-1", "session_record.json")))


def tv08(r):
    check("exit", r.go("session", Target="D1", fault="node unreadable") == 0, r.last)
    s = r.rec()
    check("the node is stopped", "SC3a" in s["Conditions"] and "could not be read" in s["Conditions"]["SC3a"]["why"], s["Conditions"])


def tv10(r):
    """An approval cannot move the first block when the head is known."""
    check("session 1", r.go("session", Target="D1") == 0, r.last)
    p6, h6 = r.c.approval("AP6")
    for block in (50, K.D1, K.D1 + 2):
        check("first block %d is refused" % block, r.go("session", session=2, FirstBlock=block, Ap6Sha256=h6) == 2 and "first block" in r.last, r.last)
    check("the head's own next block is accepted", r.go("session", session=2, FirstBlock=K.D1 + 1, Target="rule", Ap6Sha256=h6) == 0, r.last)


def tv11(r):
    """Without the job object, a closed window would leave the node running."""
    check("exit", r.go("session", Target="D1", fault="job fails") == 0, r.last)
    check("the program never ran", not r.ran(), r.ran())
    check("no import run", "Import" not in r.rec() and "PhaseE" in r.rec(), r.rec()["EndReason"])


def fault_deadline(r):
    """A fault in the runner, then critical memory: the shorter limit for a forced stop still applies."""
    r.use(testFaultAfter=3)
    r.go("session", Target="D1")
    run = C.read_json(r.c.folder("session-1", "import", "run_record.json"))
    took = run["exitEpoch"] - run["startEpoch"]
    check("ended by the critical-memory limit, not the long one", took < 13, (took, run["stop"], run["forced"]))


# ------------------------------------------------------------- ChatGPT's review of freeze 8: F8-01 to F8-06

def f8_back(r):
    """The gate cannot be read at the first last check. The program waits for one that was read and passed."""
    check("exit", r.go("session", Target="D1", fault="import: gate unavailable once") == 0, r.last)
    lines = [x for x in C.read_jsonl(r.c.folder("session-1", "gate.jsonl")) if str(x.get("note")).startswith("the last check before a start")]
    began = r.ran()[0]["at"]
    check("the first one could not be made", lines[0]["passed"] is None and lines[0]["epoch"] < began, lines[:3])
    check("the last one before the start passed", [x for x in lines if x["epoch"] <= began][-1]["passed"] is True, (began, lines))
    check("and the session is whole", r.rec()["Query"]["status"] == "PASS" and r.rec()["ContainmentState"]["containmentEvidenceComplete"], r.rec().get("Query"))


def f8_later(r, fault, least):
    """A reading that a start needs is missing, or no longer good, at its last check: the start waits until it is good again."""
    check("exit", r.go("session", Target="D1", fault=fault) == 0, r.last)
    ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
    admitted = next(e["epoch"] for e in ev if e["event"] == "admission" and e["admitted"])
    waited = r.ran()[0]["at"] - admitted
    check("it waited", waited >= least - 0.2, waited)
    check("and the session is whole", r.rec()["Query"]["status"] == "PASS", r.rec().get("Query"))


def f8_review(r):
    """Missing containment evidence is not a containment failure, but nothing goes on before it has been evaluated in writing."""
    check("exit", r.go("session", Target="D1", fault="final unmade") == 0, r.last)
    end = r.c.ledger()[-1]
    check("no failure, and no whole evidence", not end["containmentFailed"] and not end["containmentEvidenceComplete"], end)
    p6, h6 = r.c.approval("AP6")
    check("no later session without an evaluation", r.go("session", session=2, Target="rule", Ap6Sha256=h6) == 2 and "evaluation" in r.last, r.last)
    check("which is not called a containment failure", "IC5" not in r.last and end["executionSuspended"] and end["suspendedFor"] == "review", (end, r.last))
    check("with it, the next one runs", r.go("session", session=2, Target="rule", Ap6Sha256=h6, **r.evaluation("session-1")) == 0, r.last)
    check("and it is needed only once", r.go("session", session=3, Target="D1", Ap6Sha256=h6) == 2 and "evaluation" not in r.last, r.last)


def f8_start_check_review(r):
    """The same for the client start check, and for one whose window was closed."""
    check("the check's last gate reading cannot be made", r.go("start-check", fault="final unmade") == 0, r.last)
    right = r.evaluation("start-check")                  # of this check, not of the attempt that is refused next
    check("no second check without an evaluation", r.go("start-check") == 2 and "evaluation" in r.last, r.last)
    check("with it, the check can be made again", r.go("start-check", **right) == 0, r.last)
    r.go("start-check", fault="crash in a probe")
    check("one that left no record needs an evaluation too", r.go("start-check") == 2 and "evaluation" in r.last, r.last)


def f8_unknown(r):
    """The gate reports something nobody has described: the node is stopped, but nothing says that containment failed."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s, end = r.rec(), r.c.ledger()[-1]
    check("no containment failure is claimed", s["Breach"] is None and not end["containmentFailed"], (s["Breach"], end))
    check("the node was stopped for it at once", s["Import"]["stop"]["ids"] == ["CL-1"] and s["Import"]["stop"]["forceAt"] - s["Import"]["stop"]["requested"] <= 4.1, s["Import"]["stop"])
    check("no other node started", r.starts() == ["import"] and "Query" not in s, r.starts())
    check("the evidence is not whole", not end["containmentEvidenceComplete"], end)
    check("nothing goes on without an evaluation", r.go("session", session=2, Target="D1", FirstBlock=90) == 2 and "evaluat" in r.last, r.last)


def f8_changed_tools(r):
    """Question 4: once a node has run, the start check stays good for the same client. Other tools need a written assessment."""
    check("session 1", r.go("session", Target="D1") == 0, r.last)
    p6, h6 = r.c.approval("AP6")
    new = dict(session=2, Target="rule", Ap6Sha256=h6, ToolSumsSha256="1" * 64)
    check("other tools are refused without it", r.go("session", **new) == 2 and "compatib" in r.last, r.last)
    check("and accepted with it", r.go("session", CompatibilityAssessmentSha256="cd" * 32, **new) == 0, r.last)


# ------------------------------------------------------------- ChatGPT's review of freeze 9: F9-01 and F9-02

def wait_lines(r, name="session-1"):
    return C.read_jsonl(r.c.folder(name, "gate-wait.jsonl"))


def f9_clean(r):
    """The positive control: five clean readings and a clean full check, for a session and its start check."""
    check("the start check", r.go("start-check", fault="wait: clean") == 0 and r.rec("start-check")["StartCheck"]["status"] == "PASS", r.last)
    check("the session", r.go("session", Target="D1", fault="wait: clean") == 0, r.last)
    check("its evidence is whole", r.rec()["ContainmentState"]["containmentEvidenceComplete"] and r.rec()["Query"]["status"] == "PASS", r.rec()["ContainmentState"])
    check("and the next one may start", not r.c.ledger()[-1]["executionSuspended"], r.c.ledger()[-1])


def f9_violation(r, kind, probe=False):
    """A violation is seen during phase B's wait, and every reading after it is clean: nothing may clear it (IC5, I-3)."""
    mode, name = ("start-check", "start-check") if probe else ("session", "session-1")
    code = r.go(mode, fault="wait: %s" % kind, **({} if probe else {"Target": "D1"}))
    end = r.c.ledger()[-1]
    f = r.c.folder(name, "events.jsonl")
    got = {"programs that ran": [e["run"] for e in (r.ran(name) if os.path.isfile(f) else [])], "exit code": code,
           "the ledger": (end["containmentFailed"], end["containmentEvidenceComplete"], end["suspendedFor"])}
    check("nothing runs, and the ledger keeps the violation", got == {"programs that ran": [], "exit code": 2, "the ledger": (True, False, "RF4 has ended")}, got)
    check("the reason is given", "containment" in r.last.lower(), r.last)
    check("in the record as well", (r.rec(name)["Breach"] or {}).get("failures"), r.rec(name).get("Breach"))
    again = r.go(mode, **({} if probe else {"session": 2, "Target": "D1", "FirstBlock": 1}))
    check("nothing starts after it", again == 2 and "IC5" in r.last, r.last)


def f9_unknown(r):
    """An unknown failure in the wait, then clean readings: refused for review, for a start check whose approval is unused as well."""
    code = r.go("start-check", fault="wait: unknown")
    end = r.c.ledger()[-1]
    check("the start check is refused", code == 2 and end["type"] == "startCheckEnd" and end["status"] == "REFUSED", (code, r.last))
    check("for review, and not as a failure", end["suspendedFor"] == "review" and not end["containmentFailed"], end)
    right = r.evaluation("start-check")                  # of this check, not of the attempt that is refused next
    check("no second check without an evaluation", r.go("start-check") == 2 and "evaluation" in r.last and "IC5" not in r.last, r.last)
    check("with one, it passes", r.go("start-check", **right) == 0, r.last)
    check("a session is refused too", r.go("session", Target="D1", fault="wait: unknown") == 2 and not r.starts(), r.last)
    check("for review", r.c.ledger()[-1]["suspendedFor"] == "review" and not r.c.ledger()[-1]["containmentFailed"], r.c.ledger()[-1])


def f9_unmade(r):
    """The first reading of the wait cannot be made, and the next ones are clean. Missing evidence, not a failure (CL-1)."""
    p, h = r.c.approval("AP4")
    code = r.go("start-check", approval=p, digest=h, fault="wait: unmade")
    check("a start check does not begin with evidence missing", code == 2 and not r.c.ledger()[-1]["executionSuspended"], (code, r.last))
    check("its approval is not used up", r.go("start-check", approval=p, digest=h) == 0, r.last)
    check("a session may go on", r.go("session", Target="D1", fault="wait: unmade") == 0 and r.rec()["Query"]["status"] == "PASS", r.last)
    end = r.c.ledger()[-1]
    check("but the missing reading counts", not end["containmentFailed"] and not end["containmentEvidenceComplete"] and end["suspendedFor"] == "review", end)


def f9_closed(r, probe):
    """The window is closed right after the wait saw a violation: no record and no end, but the gate's own file holds it."""
    mode = "start-check" if probe else "session"
    code = r.go(mode, fault="wait: closed window", **({} if probe else {"Target": "D1"}))
    check("it died without a record", code == 9 and not any(e["type"] == ("startCheckEnd" if probe else "sessionEnd") for e in r.c.ledger()), (code, r.c.ledger()))
    again = r.go(mode, **({} if probe else {"session": 2, "Target": "D1", "FirstBlock": 1}))
    check("nothing starts after it", again == 2 and "IC5" in r.last and not r.starts(), r.last)


def f9_named(r):
    """F9-02: an evaluation counts only for the run it names, with that run's own record."""
    check("exit", r.go("session", Target="D1", fault="final unmade") == 0, r.last)
    p6, h6 = r.c.approval("AP6")
    new, right = dict(session=2, Target="rule", Ap6Sha256=h6), r.evaluation("session-1")
    for what, runs in (("without a run", []), ("of another run", [dict(right["EvaluatedRuns"][0], folder="session-9-20260101T000000Z")]),
                       ("with another record", [dict(right["EvaluatedRuns"][0], recordSha256="0" * 64)])):
        check("an evaluation %s" % what, r.go("session", **dict(new, SessionEvaluationSha256="ab" * 32, EvaluatedRuns=runs)) == 2 and "evaluation" in r.last, r.last)
    check("the right one", r.go("session", **dict(new, **right)) == 0, r.last)


# ------------------------------------------------------------- ChatGPT's review of the client start check: F10-01

def looked(rec, phase):
    return ((rec.get("Phase" + phase) or {}).get("programFiles") or {}).get("status")


def f10_whole(r):
    """The positive case: the start check finds nothing unpacked and leaves every file right; the session finds them so, twice."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    first, s, end = r.rec("start-check"), r.rec(), r.c.ledger()[-1]
    got = (looked(first, "A"), looked(first, "E"), looked(s, "A"), looked(s, "E"))
    check("looked at in both phases of both runs", got == ("ABSENT", "MATCH", "MATCH", "MATCH") and first["StartCheck"]["status"] == "PASS", got)
    a, e = s["PhaseA"]["programFiles"], s["PhaseE"]["programFiles"]
    check("the session", (e["expected"], e["unexpected"]) == (3, []), (a, e))
    check("Nethermind's own log is recorded, not ignored", a["log"] is None and e["log"]["bytes"] > 0, (a["log"], e["log"]))
    check("what was found is kept, both times", all(C.sha256_file(r.c.folder("session-1", x["listing"]["file"])) == x["listing"]["sha256"] for x in (a, e)), (a["listing"], e["listing"]))
    check("the ledger", end["programFilesIntact"] is True and not end["executionSuspended"], end)


def f10_start_check(r, kind):
    """The start check's own start leaves the files wrong: it does not pass, and no session may follow it."""
    check("exit", r.go("start-check") == 0, r.last)
    s, end = r.rec("start-check"), r.c.ledger()[-1]
    check("both probes ran, and the check still failed", all(p["passed"] for p in s["StartCheck"]["probes"]) and s["StartCheck"]["status"] == "FAIL" == end["status"], s["StartCheck"])
    check("the ledger says why", end["programFilesIntact"] is (False if kind == "change" else None) and end["suspendedFor"] == "review" and not end["containmentFailed"], end)
    check("no session follows", r.go("session", Target="D1", prepare=False, **r.evaluation("start-check")) == 2 and "start check" in r.last and not r.starts(), r.last)


def f10_before(r):
    """Something is wrong with the files before a session: nothing starts, nothing is repaired, and the approval stays unused."""
    r.start_check()
    d, p, h = r.c.unpacked, *r.c.approval("AP5", 1, Target="D1")
    program, home = os.path.join(d, "Program.dll"), os.path.dirname(os.path.dirname(d))

    def put(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)
    good = open(program, "rb").read()
    spoiled = [("a changed file", lambda: put(program, b"X" + good[1:]), lambda: put(program, good)), ("a missing file", lambda: os.remove(program), lambda: put(program, good)),
               ("another library", lambda: put(os.path.join(d, "Another.dll"), b"x"), lambda: os.remove(os.path.join(d, "Another.dll"))),
               ("another folder", lambda: os.makedirs(os.path.join(d, "plugins")), lambda: os.rmdir(os.path.join(d, "plugins"))),
               ("another program's files beside them", lambda: put(os.path.join(home, "nethermind", "other", "x.dll"), b"x"), lambda: shutil.rmtree(os.path.join(home, "nethermind", "other"))),
               ("a log that is a folder", lambda: os.makedirs(os.path.join(d, "log.txt")), lambda: os.rmdir(os.path.join(d, "log.txt"))),
               ("another list", lambda: shutil.copyfile(r.c.bundle, r.c.bundle + ".good") and open(r.c.bundle, "a").write(" "), lambda: os.replace(r.c.bundle + ".good", r.c.bundle)),
               ("no files at all", lambda: os.rename(home, home + "-away"), lambda: shutil.rmtree(home, ignore_errors=True) or os.rename(home + "-away", home))]
    got = {}
    for what, spoil, restore in spoiled:
        spoil()
        code = r.go("session", approval=p, digest=h)
        got[what] = (code, "the client's unpacked files" in r.last)
        if code != 2:
            break                                               # it ran: the rest would say nothing more
        restore()
    check("each is refused", got == {w: (2, True) for w, _, _ in spoiled}, got)
    check("nothing started", not r.starts() and not any(e["type"] == "approvalUsed" and e["session"] for e in r.c.ledger()), r.c.ledger())
    check("the same approval still works once all is right again", r.go("session", approval=p, digest=h) == 0, r.last)


def f10_after(r, fault, intact, status):
    """The files are not shown whole after a session: the ledger says so, and the next one waits for a written evaluation."""
    check("exit", r.go("session", Target="D1", fault=fault) == 0, r.last)
    s, end = r.rec(), r.c.ledger()[-1]
    got = (end.get("programFilesIntact", "not in the ledger"), end["containmentFailed"], end["suspendedFor"], looked(s, "E"))
    check("the ledger and the record", got == (intact, False, "review", status), got)
    p6, h6 = r.c.approval("AP6")
    check("the next one waits", r.go("session", session=2, Target="rule", Ap6Sha256=h6) == 2 and "evaluation" in r.last and "IC5" not in r.last, r.last)


def f10_forced(r):
    """A forced stop does not skip the check."""
    r.go("session", Target="D1")
    s = r.rec()
    check("forced", s["Import"]["forced"], s["Import"])
    check("and looked at all the same", looked(s, "E") == "MATCH" and r.c.ledger()[-1]["programFilesIntact"] is True, looked(s, "E"))


def f10_dry_run(r):
    """A dry run looks at the files as well, and refuses wrong ones."""
    check("nothing unpacked yet", r.go("dry-run") == 0 and looked(r.rec("dry-run"), "A") == "ABSENT", looked(r.rec("dry-run"), "A"))
    r.start_check()
    check("whole", r.go("dry-run") == 0 and looked(r.rec("dry-run"), "E") == "MATCH", r.last)
    with open(os.path.join(r.c.unpacked, "Native.dll"), "ab") as f:
        f.write(b"x")
    check("changed", r.go("dry-run") == 2 and "the client's unpacked files" in r.last, r.last)


def stuck_window(r):
    """Text is selected in the runner's window, so nothing it prints gets through. The session must run on regardless."""
    rd, wr = os.pipe()
    os.write(wr, b"x" * 4096)                              # the pipe is full: the next line printed is held up
    try:
        code = r.go("session", Target="D1", out=wr)
    finally:
        os.close(wr)
    with os.fdopen(rd, "rb") as f:
        shown = f.read()
    check("exit", code == 0, shown[-300:])
    check("the window was held up throughout", shown.strip(b"x") == b"", shown[4096:4300])
    s = r.rec()
    check("the session is whole", s["Status"] == "FINISHED" and s["Query"]["status"] == "PASS", s.get("Query"))
    with open(r.c.folder("session-1", "runner_log.txt"), encoding="utf-8") as f:
        check("the log file has every line", "FINISHED" in f.read())


def stopped_waiting(r):
    check("refused", r.go("session", Target="D1", ctrl_c_after=4) == 2 and "stopped by the owner" in r.last, r.last)
    check("no node", r.starts() == [])


def start_check_ok(r):
    check("exit", r.go("start-check") == 0, r.last)
    s = r.rec("start-check")["StartCheck"]
    check("both passed", s["status"] == "PASS" and [p["option"] for p in s["probes"]] == ["--version", "--help"], s)
    check("no session counted", not any(e["type"] == "phaseB" and e["mode"] == "session" for e in r.c.ledger()), r.c.ledger())
    check("no database", not os.path.exists(r.c.cfg["dataDir"]))


def start_check_exit(r):
    r.go("start-check")
    s = r.rec("start-check")["StartCheck"]
    check("failed and stopped there", s["status"] == "FAIL" and len(s["probes"]) == 1 and s["probes"][0]["exitCode"] == 3, s)
    check("a repeat needs a new approval", r.go("start-check", approval=r.approval[0], digest=r.approval[1]) == 2 and "used before" in r.last, r.last)


def start_check_timeout(r):
    r.go("start-check")
    p = r.rec("start-check")["StartCheck"]["probes"][0]
    check("timed out", p["timedOut"] and not p["passed"], p)


def start_check_db(r):
    r.go("start-check")
    p = r.rec("start-check")["StartCheck"]["probes"][0]
    check("a new database fails it", p["databaseCreated"] and not p["passed"], p)


def dry_run(r):
    check("exit", r.go("dry-run") == 0, r.last)
    s = r.rec("dry-run")
    check("finished", s["Status"] == "FINISHED" and "PhaseE" in s)
    check("no node, no session", r.c.ledger() == [])


def owner_stop(r):
    check("exit", r.go("session", Target="D1", hook=r.ctrl_c) == 0, r.last)
    s = r.rec()
    check("SC10", "SC10" in s["Conditions"], s["Conditions"])
    check("phase D still ran", s.get("Query", {}).get("status") == "PASS", s.get("Query"))


def real_parts(r):
    """The real watcher, Windows readings and file checks around the stand-in node (the gate stays a stand-in: this
    computer is online)."""
    import shutil
    import ppcr_c6b7d9_rf4_evaluate as V
    # In a frozen suite use the existing list verbatim. In source rehearsals pin a private copy.
    r.c.runner_dir = HERE
    sums = os.path.join(HERE, "SHA256SUMS.txt")
    if not os.path.isfile(sums):
        r.c.runner_dir = os.path.join(r.c.root, "test-tools")
        os.mkdir(r.c.runner_dir)
        sums = os.path.join(r.c.runner_dir, "SHA256SUMS.txt")
        with open(sums, "x", encoding="ascii", newline="\n") as dst:
            for name in sorted(os.listdir(HERE)):
                if name.endswith((".py", ".json", ".md")) and name.startswith("ppcr_"):
                    path = shutil.copyfile(os.path.join(HERE, name), os.path.join(r.c.runner_dir, name))
                    dst.write("%s  %s\n" % (C.sha256_file(path), name))
    r.c.test_tool_pin = C.sha256_file(sums)
    r.c.real_parts(["watcher", "readings", "manifests", "tools"], {"workingSetStop": 1 << 40, "workingSetBudget": 1 << 41, "commitStart": 1.0,
                   "availableStop": 1, "availableCritical": 0, "availableKeep": 0})
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("query", s["Query"]["status"] == "PASS", s.get("Query"))
    check("watcher", s["Watcher"]["started"] and s["Watcher"]["status"] == "NO_FINDINGS" and s["Watcher"]["readings"] > 10, s["Watcher"])
    check("file checks", all(s["PhaseA"][k]["files"] and not s["PhaseA"][k]["problems"] for k in ("inputs", "client", "expected", "python"))
          and all(s["PhaseE"][k]["unchanged"] for k in ("inputs", "client", "expected")), s["PhaseA"])
    mem = [x for x in C.read_jsonl(r.c.folder("session-1", "memory.jsonl"))]
    node = [x["node"]["workingSet"] for x in mem if x.get("node")]
    judged = V.Session(r.c.folder("session-1"), allow_test=True, expected=r.c.exp, strict=True)
    missing = judged.not_on_record()
    check("strict real parts evidence", not missing, missing)
    result = judged.evaluate()
    check("strict real parts measurement", result["verdict"] == "MEASURED" and result["eligible"], result["why"])
    check("real memory readings", min(x["memory"]["available"] for x in mem) > 0 and max(node) > 1 << 20, len(node))
    disk = [x for x in C.read_jsonl(r.c.folder("session-1", "disk.jsonl")) if "disk" in x]
    check("real disk and power readings", all(x["power"]["mains"] in (True, False) for x in disk) and all("queueLength" in x["disk"] for x in disk)
          and any(x.get("nodeIo") for x in disk), disk[:1])
    f = os.path.join(r.c.root, "headers.json")
    with open(f, "a") as h:
        h.write(" ")
    check("a changed input is refused", r.go("session", session=2, Target="D1", FirstBlock=100) == 2 and "differs: headers.json" in r.last, r.last)


SLOW = {"rate": 3}
SHORT = {"sessionSeconds": 34, "reserveSeconds": 14, "phaseDBeforeLimitSeconds": 8, "minSessionSeconds": 5}
CASES = {
    "d1": (d1, {}), "rule": (rule, {"dummy": {"rate": 10}}), "real parts": (real_parts, {"bundle": True}),
    "time limit": (time_limit, {"dummy": SLOW, "limits": SHORT}),
    "gate fails": (lambda r: breach(r, "gate"), {"dummy": SLOW, "gate": {"failAfter": 3}, "clock": "import"}),
    "adapter transmits": (lambda r: breach(r, "transmit"), {"dummy": SLOW, "gate": {"transmitAfter": 3}, "clock": "import"}),
    "battery comes back": (battery_back, {"dummy": SLOW, "clock": "import", "readings": {"power": [[0, {"mains": True}], [3, {"mains": False}], [10, {"mains": True}]]}}),
    "battery brief": (battery_brief, {"dummy": dict(SLOW, stopSeconds=2), "clock": "import", "readings": {"power": [[0, {"mains": True}], [3, {"mains": False}], [6, {"mains": True}]]}}),
    "battery stays": (battery_gone, {"dummy": SLOW, "clock": "import", "readings": {"power": [[0, {"mains": True}], [3, {"mains": False}]]}}),
    "disk reserve": (disk_reserve, {"dummy": {"rate": 10, "growPerBlock": 100_000}, "limits": {"folderStop": 12 << 20, "folderBudget": 14 << 20}}),
    "memory missing": (memory_missing, {"dummy": SLOW, "clock": "import", "readings": {"memory": [[0, K.PLENTY], [3, None]]}}),
    "import error": (import_error, {"dummy": {"failAt": 50}}),
    "node exits": (node_exit, {"dummy": {"exitAt": 50}}),
    "stall": (stall, {"dummy": {"stallAt": 40}}), "passes target": (passes_target, {"dummy": {"passTarget": 60, "rate": 25}}),
    "forced stop": (forced, {"dummy": {"ignoreCtrlC": True}}),
    "wrong state root": (wrong_root, {"dummy": {"wrongHashAt": 59}}),
    "approvals": (approvals, {}), "reconnected": (reconnected, {"net": "CONNECTED"}),
    "not offline": (not_offline, {"gate": {"failAfter": 0}}), "cannot check": (cannot_check, {"gate": {"failAfter": 0, "failText": "a check could not be made: x (test)"}}),
    "owner stops waiting": (stopped_waiting, {"gate": {"failAfter": 0, "failText": "a check could not be made: x (test)"}}),
    "late start": (late_start, {"limits": {"sleepGapSeconds": 3}, "readings": {"power": [[0, {"mains": True}], [0.01, {"mains": False}], [7, {"mains": True}]]}}),
    "sleeps": (sleeps, {"dummy": SLOW, "limits": {"sleepGapSeconds": 3}}), "closed window": (closed_window, {"dummy": {"rate": 12}}),
    "TV4-01 start check first": (tv01, {}),
    "TV4-02 gate": (lambda r: tv02(r, "import: gate after admission", "import"), {}), "TV4-02 watcher": (lambda r: tv02(r, "import: watcher after admission", "import"), {}),
    "TV4-02 owner": (lambda r: tv02(r, "import: owner after admission", "import"), {}), "TV4-02 power": (tv02_power, {}),
    "TV4-02 deadline": (lambda r: tv02(r, "query: deadline after admission", "query"), {"limits": SHORT, "dummy": {"rate": 60}}),
    "TV4-02 query": (lambda r: tv02(r, "query: gate after admission", "query"), {}), "TV4-02 probe": (lambda r: tv02(r, "probe: gate after admission", "probe"), {}),
    "TV4-03 final gate": (lambda r: tv03(r, "final gate"), {}), "TV4-03 final counters": (lambda r: tv03(r, "final counters"), {}),
    "TV4-03 final unmade": (tv03_unmade, {}),
    "TV4-05 query overshoot": (tv05, {"dummy": dict(SLOW, headExtra=90), "limits": SHORT}), "TV4-06 crash": (tv06, {}),
    "TV4-08 node unreadable": (tv08, {"dummy": SLOW}), "TV4-10 first block": (tv10, {"dummy": {"rate": 12}}), "TV4-11 job object": (tv11, {}),
    "fault deadline": (fault_deadline, {"dummy": dict(SLOW, ignoreCtrlC=True), "clock": "import", "limits": {"gracefulForceSeconds": 25, "criticalForceSeconds": 3, "availableCritical": 10},
                       "readings": {"memory": [[0, K.PLENTY], [4, dict(K.PLENTY, available=5)]]}}),
    "F8-01 import": (lambda r: tv02(r, "import: gate unavailable", "import"), {}), "F8-01 query": (lambda r: tv02(r, "query: gate unavailable", "query"), {}),
    "F8-01 probe": (lambda r: tv02(r, "probe: gate unavailable", "probe"), {}), "F8-01 comes back": (f8_back, {}),
    "F8-02 memory": (lambda r: f8_later(r, "import: memory after admission", 3), {}), "F8-02 mains": (lambda r: f8_later(r, "import: battery a moment ago", 2), {}),
    "F8-02 disk": (lambda r: tv02(r, "import: free space gone", "import"), {}),
    "F8-03 review pause": (f8_review, {"dummy": {"rate": 12}}), "F8-03 start check": (f8_start_check_review, {}),
    "F8-06 unknown failure": (f8_unknown, {"dummy": SLOW, "gate": {"failAfter": 3, "failText": "P9 a failure nobody has described (test)"}, "clock": "import"}),
    "F8-Q4 changed tools": (f8_changed_tools, {"dummy": {"rate": 12}}),
    "F9-01 clean": (f9_clean, {}), "F9-01 interface": (lambda r: f9_violation(r, "interface"), {}), "F9-01 interface, probe": (lambda r: f9_violation(r, "interface", True), {}),
    "F9-01 counters": (lambda r: f9_violation(r, "counters"), {}), "F9-01 counters, probe": (lambda r: f9_violation(r, "counters", True), {}),
    "F9-01 full check": (lambda r: f9_violation(r, "full check"), {}), "F9-01 unknown": (f9_unknown, {}), "F9-01 unmade": (f9_unmade, {}),
    "F9-01 closed window": (lambda r: f9_closed(r, False), {}), "F9-01 closed window, probe": (lambda r: f9_closed(r, True), {}),
    "F9-02 named evaluation": (f9_named, {"dummy": {"rate": 12}}),
    "F10-01 whole": (f10_whole, {"bundle": True}), "F10-01 before": (f10_before, {"bundle": True}), "F10-01 dry run": (f10_dry_run, {"bundle": True}),
    "F10-01 start check, changed": (lambda r: f10_start_check(r, "change"), {"bundle": True, "dummy": {"bundleFault": {"run": "probe", "kind": "change"}}}),
    "F10-01 start check, extra": (lambda r: f10_start_check(r, "extra"), {"bundle": True, "dummy": {"bundleFault": {"run": "probe", "kind": "extra"}}}),
    "F10-01 changed after": (lambda r: f10_after(r, None, False, "DIFFERENT"), {"bundle": True, "dummy": {"bundleFault": {"run": "query", "kind": "change"}}}),
    "F10-01 missing after": (lambda r: f10_after(r, None, False, "DIFFERENT"), {"bundle": True, "dummy": {"bundleFault": {"run": "import", "kind": "delete"}}}),
    "F10-01 extra after": (lambda r: f10_after(r, None, None, "NOT_ESTABLISHED"), {"bundle": True, "dummy": {"bundleFault": {"run": "query", "kind": "extra"}}}),
    "F10-01 folder after": (lambda r: f10_after(r, None, None, "NOT_ESTABLISHED"), {"bundle": True, "dummy": {"bundleFault": {"run": "query", "kind": "folder"}}}),
    "F10-01 unreadable after": (lambda r: f10_after(r, "final files unreadable", None, "NOT_ESTABLISHED"), {"bundle": True}),
    "F10-01 unlisted after": (lambda r: f10_after(r, "final files unlisted", None, "NOT_ESTABLISHED"), {"bundle": True}),
    "F10-01 not looked at": (lambda r: f10_after(r, "final files not looked at", None, None), {"bundle": True}),
    "F10-01 forced stop": (f10_forced, {"bundle": True, "dummy": {"ignoreCtrlC": True}}),
    "node refused": (node_refused, {}), "stuck window": (stuck_window, {}), "runner fault": (runner_fault, {"dummy": SLOW}),
    "watcher finds": (watcher_finds, {"dummy": SLOW}), "silent watcher": (silent_watcher, {"dummy": SLOW}),
    "start check finds": (start_check_finds, {"dummy": {"probeSeconds": 5}}),
    "start check": (start_check_ok, {}), "start check exit code": (start_check_exit, {"dummy": {"probeExit": 3}}),
    "start check timeout": (start_check_timeout, {"dummy": {"probeSeconds": 30}}),
    "start check database": (start_check_db, {}), "dry run": (dry_run, {}), "owner stops": (owner_stop, {"dummy": SLOW}),
}


def one(root, name):
    fn, kw = CASES[name]
    t = time.time()
    try:
        r = Run(root, name.replace(" ", "-"), **kw)
        if name == "start check database":
            conf = C.read_json(os.path.join(r.c.root, "dummy.json"))
            conf["newDbOnVersion"] = r.c.cfg["dataDir"]
            K.write(os.path.join(r.c.root, "dummy.json"), conf)
        fn(r)
        return name, True, "", round(time.time() - t, 1)
    except Exception as e:
        return name, False, "%s\n%s" % (e, traceback.format_exc(limit=3)), round(time.time() - t, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--out")
    a = ap.parse_args()
    names = a.only or list(CASES)
    root = tempfile.mkdtemp(prefix="rf4-runner-test-")
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(lambda n: one(root, n), names))
    bad = [r for r in res if not r[1]]
    for n, ok, why, s in res:
        print("%-22s %s %5.1f s%s" % (n, "PASS" if ok else "FAIL", s, "" if ok else "\n    " + why.replace("\n", "\n    ")[:3000]))
    print("runner test: %d cases, %d failed" % (len(res), len(bad)))
    if a.out:
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump({"cases": [{"name": n, "passed": ok, "seconds": s, "why": why[:2000]} for n, ok, why, s in res]}, f, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
