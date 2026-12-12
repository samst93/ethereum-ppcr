"""C6B7D9 pilot P1: run nethermind.exe once with arguments that start no node (--version, --help), and record
the exit code, duration and output. The run folder must be new; NETHERMIND_* variables are removed from the
child's environment; DOTNET_* variable names (not values) are recorded.

Usage: python -I ppcr_c6b7d9_pilot_probe.py --exe NETHERMIND.EXE --out NEW_DIR --name NAME -- ARG...
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--exe", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("args", nargs=argparse.REMAINDER)
    a = ap.parse_args()
    args = a.args[1:] if a.args[:1] == ["--"] else a.args
    os.makedirs(a.out, exist_ok=False)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NETHERMIND_")}
    t0 = time.time()
    try:
        p = subprocess.run([a.exe] + args, cwd=a.out, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                           timeout=a.timeout)
        code, out, err, timed_out = p.returncode, p.stdout, p.stderr, False
    except subprocess.TimeoutExpired as e:
        code, out, err, timed_out = None, e.stdout or b"", e.stderr or b"", True
    t1 = time.time()
    for n, data in (("stdout.txt", out), ("stderr.txt", err)):
        with open(os.path.join(a.out, n), "xb") as f:
            f.write(data)
    rec = {"Probe": a.name, "Executable": {"file": os.path.basename(a.exe),
                                            "sha256": hashlib.sha256(open(a.exe, "rb").read()).hexdigest()},
           "Args": args, "ExitCode": code, "TimedOut": timed_out, "Seconds": round(t1 - t0, 2),
           "StartedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0)),
           "StdoutBytes": len(out), "StderrBytes": len(err),
           "DotnetEnvironmentPresent": sorted(k for k in env if k.upper().startswith("DOTNET_"))}
    with open(os.path.join(a.out, "probe_record.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(json.dumps(rec))
    return 0


if __name__ == "__main__":
    sys.exit(main())
