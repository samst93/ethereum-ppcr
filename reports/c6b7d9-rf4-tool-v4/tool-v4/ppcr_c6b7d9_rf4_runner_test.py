"""C6B7D9 RF4, tool-v4: whole sessions of the runner against the stand-in node (TR8). No Nethermind, no genuine data.

Each case is a small RF4 folder of its own, run in test mode with test limits of seconds instead of hours; several run
side by side. Usage: python ppcr_c6b7d9_rf4_runner_test.py [--only NAME ...] [--out NEW_FILE.json]
"""
import argparse
import ctypes
import json
import os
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

    def go(self, mode, session=1, extra=None, approval=None, digest=None, ctrl_c_after=None, hook=None, out=subprocess.PIPE, **fields):
        """Run the runner to its end. hook(process) is called while it runs; out: where its window's text goes."""
        if mode == "dry-run":
            args = self.c.args(mode)
        else:
            if approval is None:
                kind = "AP4" if mode == "start-check" else "AP5"
                approval, digest = self.c.approval(kind, session if kind == "AP5" else None, **fields)
            args = self.c.args(mode, approval, digest)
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

    def starts(self):
        return [e["run"] for e in self.c.ledger() if e["type"] == "nodeStart"]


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
    check("ledger", r.c.ledger()[-1]["containmentBreach"] is True)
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
    check("nothing started", r.starts() == [] and not any(e["type"] == "approvalUsed" for e in r.c.ledger()), r.c.ledger())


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
    check("refused", r.go("session", Target="D1") == 2 and "not shown to be offline" in r.last, r.last)
    check("no node", r.starts() == [])


def late_start(r):
    """A long wait before the import, here for mains power, is not a sleeping computer."""
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    ev = C.read_jsonl(r.c.folder("session-1", "events.jsonl"))
    wait = next(e["epoch"] for e in ev if e["event"] == "processStart") - s["Phases"]["A"]["startEpoch"]
    check("it waited longer than the sleep rule's pause", wait > 2 * r.c.cfg["testLimits"]["sleepGapSeconds"], wait)
    check("and the session is whole", s["Slept"] is None and not s["Conditions"] and s["Query"]["status"] == "PASS", (s["Slept"], s["Conditions"]))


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
    check("SC9", "SC9" in s["Conditions"] and s["Slept"]["toEpoch"] - s["Slept"]["fromEpoch"] >= 4, (s["Conditions"], s["Slept"]))
    check("the session ends there", "Query" not in s and s["EndReason"] == "the computer slept" and "PhaseE" in s, s["EndReason"])


def closed_window(r):
    """The runner ends at once, as when its window is closed: Windows ends the node with it, and nothing starts again
    until the case has been evaluated."""
    r.go("session", Target="D1", hook=lambda p: (r.importing(), p.kill()))
    node = next(e["pid"] for e in C.read_jsonl(r.c.folder("session-1", "events.jsonl")) if e["event"] == "processStart")
    time.sleep(1)
    check("the node ended with it", node not in W.processes(), node)
    check("no end entry", not any(e["type"] == "sessionEnd" for e in r.c.ledger()))
    check("the next session is refused", r.go("session", session=2, Target="D1") == 2 and "ended without its record" in r.last, r.last)
    check("with the block named, it runs", r.go("session", session=2, Target="D1", FirstBlock=1) == 0, r.last)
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
    check("session", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("no import run, with its final checks made", "Import" not in s and "did not start" in s["EndReason"] and "PhaseE" in s, s["EndReason"])
    check("the ledger says so", [e["type"] for e in r.c.ledger()].count("nodeStartRefused") == 1, r.c.ledger())
    r.use(client=good)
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
    check("not a containment failure", r.c.ledger()[-1]["containmentBreach"] is False, r.c.ledger()[-1])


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
    check("no session counted", not any(e["type"] == "phaseB" for e in r.c.ledger()), r.c.ledger())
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
    r.c.real_parts(["watcher", "readings", "manifests"], {"workingSetStop": 1 << 40, "workingSetBudget": 1 << 41, "commitStart": 1.0,
                   "availableStop": 1, "availableCritical": 0, "availableKeep": 0})
    check("exit", r.go("session", Target="D1") == 0, r.last)
    s = r.rec()
    check("query", s["Query"]["status"] == "PASS", s.get("Query"))
    check("watcher", s["Watcher"]["started"] and s["Watcher"]["status"] == "NO_FINDINGS" and s["Watcher"]["readings"] > 10, s["Watcher"])
    check("file checks", all(s["PhaseA"][k]["files"] and not s["PhaseA"][k]["problems"] for k in ("inputs", "client", "expected", "python"))
          and all(s["PhaseE"][k]["unchanged"] for k in ("inputs", "client", "expected")), s["PhaseA"])
    mem = [x for x in C.read_jsonl(r.c.folder("session-1", "memory.jsonl"))]
    node = [x["node"]["workingSet"] for x in mem if x.get("node")]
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
    "d1": (d1, {}), "rule": (rule, {}), "real parts": (real_parts, {}),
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
    "not offline": (not_offline, {"gate": {"failAfter": 0}}), "owner stops waiting": (stopped_waiting, {"gate": {"failAfter": 0}}),
    "late start": (late_start, {"limits": {"sleepGapSeconds": 3}, "readings": {"power": [[0, {"mains": True}], [0.01, {"mains": False}], [7, {"mains": True}]]}}),
    "sleeps": (sleeps, {"dummy": SLOW, "limits": {"sleepGapSeconds": 3}}), "closed window": (closed_window, {"dummy": {"rate": 12}}),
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
