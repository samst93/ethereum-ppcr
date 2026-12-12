"""C6B7D9 pilot P1: run several launcher specs one after another, applying the plan's rules between them.

- Each spec runs through ppcr_c6b7d9_pilot_launch.py; its output and exit code go to LOGS/<name>.*.
- A launcher exit code other than 0 (the launcher itself failed) stops the sequence.
- Any non-loopback remote in a run's record stops the sequence (plan section 8).
- If a run's node exited by itself, its query-only follow-up "<name>q" runs next, if that spec exists.
Nothing is repeated and no run folder is reused: the launcher refuses an existing run folder.

Usage: python -I ppcr_c6b7d9_pilot_sequence.py --specs DIR --runs DIR --logs DIR --names P1-C0,P1-N1,... --out NEW_FILE.json
"""
import argparse
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def launch(name, a, seq):
    spec = os.path.join(a.specs, name + ".json")
    t0 = time.time()
    with open(os.path.join(a.logs, name + ".stdout.txt"), "xb") as fo, \
            open(os.path.join(a.logs, name + ".stderr.txt"), "xb") as fe:
        code = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_launch.py"), "--spec", spec],
                              stdout=fo, stderr=fe).returncode
    with open(os.path.join(a.logs, name + ".exit.txt"), "x", encoding="utf-8", newline="\n") as f:
        f.write("exit=%d\n" % code)
    entry = {"name": name, "startedUTC": utc(t0), "seconds": round(time.time() - t0, 1), "launcherExitCode": code}
    rec_path = os.path.join(a.runs, name, "launch_record.json")
    if os.path.isfile(rec_path):
        rec = json.load(open(rec_path, encoding="utf-8"))
        entry.update(wait=rec.get("WaitEnded"), checks=[(c["name"], c["status"]) for c in rec.get("Checks", [])],
                     exitCode=rec.get("ExitCode"), nonLoopbackRemotes=rec.get("Network", {}).get("nonLoopbackRemotes"))
    seq.append(entry)
    print(json.dumps(entry), flush=True)
    return entry


def main():
    ap = argparse.ArgumentParser()
    for x in ("--specs", "--runs", "--logs", "--names", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    seq, stopped = [], None
    for name in [n for n in a.names.split(",") if n]:
        e = launch(name, a, seq)
        if e["launcherExitCode"] != 0:
            stopped = "launcher exit code %d in %s" % (e["launcherExitCode"], name)
            break
        if e.get("nonLoopbackRemotes"):
            stopped = "non-loopback remote in %s: %s" % (name, e["nonLoopbackRemotes"])
            break
        if (e.get("wait") or {}).get("reason") == "process exited by itself":
            q = name + "q"
            if os.path.isfile(os.path.join(a.specs, q + ".json")):
                eq = launch(q, a, seq)
                if eq["launcherExitCode"] != 0:
                    stopped = "launcher exit code %d in %s" % (eq["launcherExitCode"], q)
                    break
                if eq.get("nonLoopbackRemotes"):
                    stopped = "non-loopback remote in %s: %s" % (q, eq["nonLoopbackRemotes"])
                    break
    out = {"Stage": "C6B7D9 pilot P1 (Nethermind), run sequence", "Requested": a.names.split(","), "Runs": seq,
           "StoppedEarly": stopped}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print("SEQUENCE_DONE" if not stopped else "SEQUENCE_STOPPED: " + stopped, flush=True)
    return 0 if not stopped else 2


if __name__ == "__main__":
    sys.exit(main())
