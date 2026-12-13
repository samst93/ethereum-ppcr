"""C6B7D9 pilot P1B (from pilot P1's ppcr_c6b7d9_pilot_sequence.py): run the P1B launcher specs one after
another, applying the plan's rules between them.

As in P1:
- each spec runs through ppcr_c6b7d9_p1b_launch.py; its output and exit code go to LOGS/<name>.*;
- a launcher exit code other than 0 (the launcher failed or refused to start the node) stops the sequence;
- a non-loopback remote in a run's record stops the sequence;
- if a run's node exited by itself, its query-only follow-up "<name>q" runs next, if that spec exists;
- with --stop-file, nothing starts once that file exists (the network watcher writes it at its first finding);
  with --heartbeat, nothing starts unless the watcher rewrote that file within --heartbeat-max-age seconds.
P1B additions (plan sections 3, 5 and 6):
- IC3: the containment gate (ppcr_c6b7d9_p1b_gate.py) runs before and after every run and follow-up, with its
  active check unless --no-active-check; a failure stops the sequence. Each reading is kept in LOGS.
- RF3: nothing starts once the folder --db-root holds more than --total-cap-bytes, and each run's launcher is
  given --cap-bytes, the total cap less what the other data folders hold, so that no run takes the total past it.
- RF1/RF2: a run whose data folder already holds more than its spec's dataDirCapBytes is skipped (recorded).
- Caps: at most --max-runs runs and --max-followups follow-ups.
- A Ctrl+C does not abandon a running launcher: the sequencer waits for it to stop its node and write its
  record, then stops ("operator interrupt").
- Each entry is also appended, as it is made, to LOGS/sequence-progress.jsonl.
- For tests only: --gate off skips the gate; --gate simulate:FILE takes the gate's outcome from FILE, a JSON
  list of the readings that fail (such as "after:NAME"). The P1B runner always uses the real gate.

Usage: python -I ppcr_c6b7d9_p1b_sequence.py --specs DIR --runs DIR --logs DIR --names A,B,... --out NEW_FILE.json
           --db-root DIR [--total-cap-bytes N] [--max-runs 12] [--max-followups 9] [--no-active-check]
           [--stop-file PATH] [--heartbeat PATH] [--heartbeat-max-age 10] [--gate real|off|simulate:FILE]
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def folder_bytes(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


class Sequence:
    def __init__(self, a):
        self.a, self.entries, self.runs, self.followups, self.interrupted = a, [], 0, 0, False
        self.progress = open(os.path.join(a.logs, "sequence-progress.jsonl"), "x", encoding="utf-8", newline="\n")

    def note(self, entry):
        self.entries.append(entry)
        self.progress.write(json.dumps(entry) + "\n")
        self.progress.flush()
        print(json.dumps(entry), flush=True)

    def gate(self, label):
        a = self.a
        if a.gate == "off":
            res = {"passed": True, "mode": "off (test)"}
        elif a.gate.startswith("simulate:"):
            fails = json.load(open(a.gate[len("simulate:"):], encoding="utf-8"))
            ok = label not in fails
            res = {"passed": ok, "simulated": True, "failures": [] if ok else ["simulated failure (test stand-in)"]}
        else:
            res = G.check(active=not a.no_active_check)
        with open(os.path.join(a.logs, "gate-%s.json" % label.replace(":", "-")), "x", encoding="utf-8",
                  newline="\n") as f:
            json.dump(res, f, indent=2)
            f.write("\n")
        return res

    def watcher_block(self, before=True):
        a = self.a
        if a.stop_file and os.path.exists(a.stop_file):
            text = open(a.stop_file, encoding="utf-8", errors="replace").read(400).strip()
            return "network watcher stop file present: %s" % text
        if before and a.heartbeat:
            if not os.path.exists(a.heartbeat):
                return "network watcher heartbeat missing"
            age = time.time() - os.path.getmtime(a.heartbeat)
            if age > a.heartbeat_max_age:
                return "network watcher heartbeat %.1f s old" % age
        return None

    def before(self, name):
        """The reason not to start NAME, or None."""
        a = self.a
        why = self.watcher_block()
        if why:
            return why
        if a.total_cap_bytes and os.path.isdir(a.db_root):
            total = folder_bytes(a.db_root)
            if total > a.total_cap_bytes:
                return "RF3: the data folders hold %d bytes, over the cap of %d" % (total, a.total_cap_bytes)
        g = self.gate("before:%s" % name)
        if not g["passed"]:
            return "containment check failed before %s: %s" % (name, "; ".join(g.get("failures", [])))
        return None

    def launch(self, name):
        a = self.a
        spec = os.path.join(a.specs, name + ".json")
        extra, cap = [], None
        if a.total_cap_bytes and os.path.isdir(a.db_root):
            ddir = json.load(open(spec, encoding="utf-8")).get("dataDir")
            own = folder_bytes(ddir) if ddir and os.path.isdir(ddir) else 0
            cap = max(a.total_cap_bytes - (folder_bytes(a.db_root) - own), 1)
            extra = ["--cap-bytes", str(cap)]
        t0 = time.time()
        with open(os.path.join(a.logs, name + ".stdout.txt"), "xb") as fo, \
                open(os.path.join(a.logs, name + ".stderr.txt"), "xb") as fe:
            p = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_launch.py"), "--spec", spec]
                                 + extra, stdout=fo, stderr=fe)
            while True:
                try:
                    code = p.wait(timeout=1)
                    break
                except subprocess.TimeoutExpired:
                    continue
                except KeyboardInterrupt:   # only if the flag handler was not installed
                    self.interrupted = True
        with open(os.path.join(a.logs, name + ".exit.txt"), "x", encoding="utf-8", newline="\n") as f:
            f.write("exit=%d\n" % code)
        entry = {"name": name, "startedUTC": utc(t0), "seconds": round(time.time() - t0, 1), "launcherExitCode": code,
                 "capBytesPassed": cap}
        rec_path = os.path.join(a.runs, name, "launch_record.json")
        if os.path.isfile(rec_path):
            rec = json.load(open(rec_path, encoding="utf-8"))
            entry.update(wait=rec.get("WaitEnded"), checks=[(c["name"], c["status"]) for c in rec.get("Checks", [])],
                         exitCode=rec.get("ExitCode"), refused=rec.get("Refused"),
                         nonLoopbackRemotes=(rec.get("Network") or {}).get("nonLoopbackRemotes"),
                         containmentBreach=bool((rec.get("Containment") or {}).get("breach")),
                         dataDirBytes=rec.get("DataDirBytes"))
        return entry

    def step(self, name, followup=False):
        """Run NAME with the rules around it. Returns the reason to stop the sequence, or None."""
        a = self.a
        if followup and self.followups >= a.max_followups:
            return "follow-up cap (%d) reached before %s" % (a.max_followups, name)
        if not followup and self.runs >= a.max_runs:
            return "run cap (%d) reached before %s" % (a.max_runs, name)
        spec = json.load(open(os.path.join(a.specs, name + ".json"), encoding="utf-8"))
        cap, ddir = spec.get("dataDirCapBytes"), spec.get("dataDir")
        if not followup and cap and ddir and os.path.isdir(ddir) and folder_bytes(ddir) > cap:
            self.note({"name": name, "skipped": "its data folder holds more than its cap of %d bytes" % cap})
            return None
        why = self.before(name)
        if why:
            return why
        if self.interrupted:
            return "operator interrupt before %s" % name
        if followup:
            self.followups += 1
        else:
            self.runs += 1
        e = self.launch(name)
        g = self.gate("after:%s" % name)
        e["gateAfterPassed"] = g["passed"]
        self.note(e)
        if self.interrupted or (e.get("wait") or {}).get("reason") == "operator interrupt":
            return "operator interrupt during %s" % name
        if e["launcherExitCode"] != 0:
            return "launcher exit code %d in %s" % (e["launcherExitCode"], name)
        if e.get("containmentBreach"):
            return "containment check failed during %s" % name
        if e.get("nonLoopbackRemotes"):
            return "non-loopback remote in %s: %s" % (name, e["nonLoopbackRemotes"])
        if not g["passed"]:
            return "containment check failed after %s: %s" % (name, "; ".join(g.get("failures", [])))
        why = self.watcher_block(before=False)
        if why:
            return why + " (after %s)" % name
        if not followup and (e.get("wait") or {}).get("reason") == "process exited by itself":
            q = name + "q"
            if os.path.isfile(os.path.join(a.specs, q + ".json")):
                return self.step(q, followup=True)
        return None


def main():
    ap = argparse.ArgumentParser()
    for x in ("--specs", "--runs", "--logs", "--names", "--out", "--db-root"):
        ap.add_argument(x, required=True)
    ap.add_argument("--total-cap-bytes", type=int, default=150 * 10 ** 9)
    ap.add_argument("--max-runs", type=int, default=12)
    ap.add_argument("--max-followups", type=int, default=9)
    ap.add_argument("--no-active-check", action="store_true")
    ap.add_argument("--stop-file")
    ap.add_argument("--heartbeat")
    ap.add_argument("--heartbeat-max-age", type=float, default=10.0)
    ap.add_argument("--gate", default="real")
    a = ap.parse_args()
    if not (a.gate in ("real", "off") or a.gate.startswith("simulate:")):
        print("unknown --gate %r" % a.gate, file=sys.stderr)
        return 1
    import ctypes
    ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False)   # do not inherit "ignore Ctrl+C"
    seq, stopped = Sequence(a), None
    # A Ctrl+C only sets a flag: the launcher, which gets it too, stops its node at once and records the run; the
    # sequence then ends, and no new run starts.
    signal.signal(signal.SIGINT, lambda signum, frame: setattr(seq, "interrupted", True))
    t0 = time.time()
    try:
        for name in [n for n in a.names.split(",") if n]:
            stopped = seq.step(name)
            if stopped:
                break
    except KeyboardInterrupt:
        stopped = "operator interrupt"
    out = {"Stage": "C6B7D9 pilot P1B (Nethermind), run sequence", "Requested": a.names.split(","),
           "StartedUTC": utc(t0), "FinishedUTC": utc(time.time()), "Runs": seq.entries, "RunsStarted": seq.runs,
           "FollowupsStarted": seq.followups, "StoppedEarly": stopped,
           "Caps": {"runs": a.max_runs, "followups": a.max_followups, "totalBytes": a.total_cap_bytes},
           "Gate": a.gate if not a.gate.startswith("simulate:") else "simulate (test)",
           "ActiveCheck": not a.no_active_check,
           "StopFile": os.path.basename(a.stop_file) if a.stop_file else None,
           "Heartbeat": os.path.basename(a.heartbeat) if a.heartbeat else None}
    seq.progress.close()
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print("SEQUENCE_DONE" if not stopped else "SEQUENCE_STOPPED: " + stopped, flush=True)
    return 0 if not stopped else 2


if __name__ == "__main__":
    sys.exit(main())
