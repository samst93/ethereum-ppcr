"""C6B7D9 RF4, tool-v4: the runner with one fault put into it, for the tests only (TR8, ChatGPT's reviews, TV4-01 to F10-01).

It works in test mode only, and changes nothing in the runner's files: it replaces one function in memory, then runs the
runner. The same faults can therefore be put into an earlier freeze, to see what it did with them.

Usage: python -I ppcr_c6b7d9_rf4_patched_runner.py FAULT (the runner's own arguments, with --test-mode)
"""
import os
import sys
import threading
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_rf4_runner as R  # noqa: E402

S = R.Session
WHAT = {"import": "The import", "query": "The query-only run", "probe": "The client start check"}


def counters(octets=0):
    return [{"ifIndex": 1, "name": "test adapter", "outOctets": octets, "outUcastPkts": 0, "outNUcastPkts": 0}]


def calm():
    """Nothing the test configuration makes happen does happen: for the start check that comes before a test's session."""
    S.gate = lambda self, active=False: {"utc": R.C.utc(), "epoch": round(time.time(), 3), "passed": True, "simulated": True, "failures": [],
                                         "hardwareCounters": counters()}
    R.stand_in = lambda schedule: lambda t: schedule[0][1]
    S.events_since = lambda self, res, bad: "99999"


def final(failures, octets):
    """Only phase E's own full check sees the fault."""
    real = S.gate

    def gate(self, active=False):
        g = real(self, active)
        if active and "E" in self.rec["Phases"]:
            g.update(passed=not failures, failures=failures, hardwareCounters=counters(octets))
            if octets is None:
                del g["hardwareCounters"]
        return g
    S.gate = gate


def after_admission(run, kind):
    """A condition changes after the admission check has passed, and before the program is started."""
    real = S.admit

    def admit(self, reserve, what, *a, **k):
        ok, det = real(self, reserve, what, *a, **k)
        if ok and what == WHAT[run] and not getattr(self, "fault_made", False):
            self.fault_made = True
            if kind == "gate":
                self.mon.breach = {"epoch": round(time.time(), 3), "utc": R.C.utc(), "failures": ["P1 interface up: test adapter"]}
            elif kind == "watcher":
                self.watch_found = {"epoch": round(time.time(), 3), "utc": R.C.utc()}
            elif kind == "owner":
                self.owner_stops = 2
            elif kind == "power":
                back = time.time() + 3
                self.mon.test["power"] = lambda t: {"mains": time.time() >= back}
            elif kind == "memory":
                until, good = time.time() + 3, self.mon.test["memory"]
                self.mon.test["memory"] = lambda t: good(t) if time.time() >= until else None
            elif kind == "deadline":
                time.sleep(max(0.0, k["not_after"] - time.time()) + 0.3)
        return ok, det
    S.admit = admit


def at_the_last_check(run, kind):
    """Something changes, or cannot be read, only while the last check before a start is made (F8-01, F8-02)."""
    run_node, last_check, gate = S.run_node, S.last_check, S.gate

    def which(self, what, *a, **k):
        self.starting = what
        return run_node(self, what, *a, **k)

    def check(self, *a, **k):
        if (self.starting if self.a.mode == "session" else "probe") != run:
            return last_check(self, *a, **k)
        self.tries = getattr(self, "tries", 0) + 1
        if kind == "free space gone":
            self.mon.test["free"] = lambda t: 1
        elif kind == "battery a moment ago" and self.tries == 1:
            self.mon._note_power({"mains": False}, time.time())
        self.blind = kind == "gate unavailable" or kind == "gate unavailable once" and self.tries == 1
        try:
            return last_check(self, *a, **k)
        finally:
            self.blind = False

    def blind_gate(self, active=False):
        if getattr(self, "blind", False) and threading.current_thread() is threading.main_thread():
            return {"utc": R.C.utc(), "epoch": round(time.time(), 3), "passed": False, "simulated": True,
                    "failures": ["a check could not be made: GetIfTable2 failed with code 1 (test)"]}
        return gate(self, active)
    S.run_node, S.last_check, S.gate = which, check, blind_gate


def in_the_wait(kind):
    """Phase B's wait sees one reading that is not a pass, or a counter that moved, and only clean readings after it (F9-01)."""
    real = S.gate

    def gate(self, active=False):
        g = real(self, active)
        if "B" not in self.rec["Phases"]:
            return g
        if self.mon is None:
            self.waits = getattr(self, "waits", 0) + 1
        n, waiting = getattr(self, "waits", 0), self.mon is None
        if kind == "counters" and n >= 3:                      # once moved, they stay where they are
            g.update(hardwareCounters=counters(1000))
        elif waiting and kind == "interface" and n == 3:
            g.update(passed=False, failures=["P1 interface up: test adapter"])
        elif waiting and kind == "unknown" and n == 3:
            g.update(passed=False, failures=["P9 a failure nobody has described (test)"])
        elif waiting and kind == "full check" and active and not getattr(self, "replied", False):
            self.replied = True
            g.update(passed=False, failures=["A1 documentation address IPv4 (RFC 5737): connected after 0.01 s"])
        elif waiting and kind == "unmade" and n == 1:
            g.update(passed=False, failures=["a check could not be made: GetIfTable2 failed with code 1 (test)"])
            del g["hardwareCounters"]
        return g
    S.gate = gate


def closed_in_the_wait():
    """Phase B's wait sees a violation, and the window is closed before the runner can write anything more."""
    in_the_wait("interface")
    real = R.C.judge_gate

    def judge(*a):
        out = real(*a)
        if out[0] is False:
            os._exit(9)
        return out
    R.C.judge_gate = judge


def final_files(kind):
    """Phase E cannot read one of the client's unpacked files, cannot list a folder of them, or does not look at all (F10-01)."""
    real, look = R.B.listing, S.program_files
    phase = {"now": None}

    def program_files(self, name):
        phase["now"] = name
        return None if kind == "not looked at" and name == "E" else look(self, name)

    def listing(base, hashes=True):
        out = real(base, hashes)
        if phase["now"] == "E" and hashes:
            n = next(x for x in out["files"] if x.endswith("Program.dll"))
            if kind == "unreadable":
                del out["files"][n]
                out["errors"].append("%s: could not be read (PermissionError)" % n)
            elif kind == "unlisted":
                out["files"] = {}
                out["errors"].append("nethermind: could not be listed (PermissionError)")
        return out
    R.B.listing, S.program_files = listing, program_files


def crash_after_import():
    """The runner dies after the import's record is written, and before the session's."""
    real = S.run_node

    def run_node(self, kind, *a, **k):
        out = real(self, kind, *a, **k)
        if kind == "import" and out is not None:
            os._exit(9)
        return out
    S.run_node = run_node


def crash_in_a_probe():
    """The start check's window is closed while its first probe is being looked after."""
    S.watcher_conditions = lambda self, now: os._exit(9) if any(e.get("sha256") == self.rec["Approval"]["sha256"] for e in self.ledger_entries()) else []


def job_fails():
    """Windows does not put the program into the job object that ends it with the runner."""
    R.N.K.AssignProcessToJobObject = lambda job, process: 0


def node_unreadable():
    """The node's own memory cannot be read, while the computer's can."""
    def process(handle):
        raise R.S.ReadingError("GetProcessMemoryInfo failed (test)")
    R.M.S.process = process


def windows_refuses():
    """Windows does not start the program, as under an application control policy."""
    real = R.N.subprocess.Popen

    def popen(args, *a, **k):
        if "--Era.From" in args:
            raise OSError(22, "An Application Control policy has blocked this file (test)", None, 4551)
        return real(args, *a, **k)
    R.N.subprocess = type("P", (), {**{n: getattr(R.N.subprocess, n) for n in dir(R.N.subprocess) if not n.startswith("__")}, "Popen": staticmethod(popen)})


FAULTS = {"calm": calm, "windows refuses the import": windows_refuses, "final gate": lambda: final(["P1 interface up: test adapter"], 0), "final counters": lambda: final([], 1000),
          "final unmade": lambda: final(["a check could not be made: GetIfTable2 failed with code 1 (test)"], None),
          "crash after import": crash_after_import, "crash in a probe": crash_in_a_probe, "wait: closed window": closed_in_the_wait, "job fails": job_fails, "node unreadable": node_unreadable}
for _run, _kind in (("import", "gate"), ("import", "watcher"), ("import", "owner"), ("import", "power"), ("import", "memory"), ("query", "deadline"), ("query", "gate"), ("probe", "gate")):
    FAULTS["%s: %s after admission" % (_run, _kind)] = lambda r=_run, k=_kind: after_admission(r, k)
for _run, _kind in (("import", "gate unavailable"), ("query", "gate unavailable"), ("probe", "gate unavailable"), ("import", "gate unavailable once"),
                    ("import", "free space gone"), ("import", "battery a moment ago")):
    FAULTS["%s: %s" % (_run, _kind)] = lambda r=_run, k=_kind: at_the_last_check(r, k)


for _kind in ("clean", "interface", "counters", "full check", "unknown", "unmade"):
    FAULTS["wait: %s" % _kind] = lambda k=_kind: in_the_wait(k)


for _kind in ("unreadable", "unlisted", "not looked at"):
    FAULTS["final files %s" % _kind] = lambda k=_kind: final_files(k)


if __name__ == "__main__":
    if "--test-mode" not in sys.argv:
        sys.exit("a fault can be put into the runner in test mode only")
    FAULTS[sys.argv.pop(1)]()
    sys.exit(R.main())
