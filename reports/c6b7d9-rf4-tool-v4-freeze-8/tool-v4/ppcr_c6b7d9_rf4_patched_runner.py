"""C6B7D9 RF4, tool-v4: the runner with one fault put into it, for the tests only (TR8, ChatGPT's review TV4-01 to TV4-11).

It works in test mode only, and changes nothing in the runner's files: it replaces one function in memory, then runs the
runner. The same faults can therefore be put into an earlier freeze, to see what it did with them.

Usage: python -I ppcr_c6b7d9_rf4_patched_runner.py FAULT (the runner's own arguments, with --test-mode)
"""
import os
import sys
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
            elif kind == "deadline":
                time.sleep(max(0.0, k["not_after"] - time.time()) + 0.3)
        return ok, det
    S.admit = admit


def crash_after_import():
    """The runner dies after the import's record is written, and before the session's."""
    real = S.run_node

    def run_node(self, kind, *a, **k):
        out = real(self, kind, *a, **k)
        if kind == "import" and out is not None:
            os._exit(9)
        return out
    S.run_node = run_node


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
          "crash after import": crash_after_import, "job fails": job_fails, "node unreadable": node_unreadable}
for _run, _kind in (("import", "gate"), ("import", "watcher"), ("import", "owner"), ("import", "power"), ("query", "deadline"), ("query", "gate"), ("probe", "gate")):
    FAULTS["%s: %s after admission" % (_run, _kind)] = lambda r=_run, k=_kind: after_admission(r, k)


if __name__ == "__main__":
    if "--test-mode" not in sys.argv:
        sys.exit("a fault can be put into the runner in test mode only")
    FAULTS[sys.argv.pop(1)]()
    sys.exit(R.main())
