"""C6B7D7 runner: runs every C6B7D7 check as its own process and records each one's exit code, duration and
output hashes in ppcr_c6b7d7_run_record.json. Native programs (geth) are started only through Python's
subprocess module, which keeps exit codes and stderr intact; no PowerShell stream handling is involved.
Every output is UTF-8 without a byte-order mark. Paths are recorded by file name only.

Usage: python -I ppcr_c6b7d7_run_checks.py --geth GETH_EXE --datadir DATADIR --dump DUMP_JSONL
                                          --installer INSTALLER_EXE --out OUT_DIR
"""
import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
B_STREAM_DIGEST = "240a491888c5829d084d8cfd5e38fa70250e576002e62d77f18d5d6961c19362"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def main():
    ap = argparse.ArgumentParser()
    for name in ("geth", "datadir", "dump", "installer", "out"):
        ap.add_argument("--" + name, required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    def out(*parts):
        return os.path.join(a.out, *parts)

    checks = [
        ("stream_digest", "ppcr_c6b7d7_stream_digest.py",
         [a.dump, out("ppcr_c6b7d7_stream_digest_result.json"), B_STREAM_DIGEST],
         "ppcr_c6b7d7_stream_digest_result.json"),
        ("log_gap", "ppcr_c6b7d7_log_gap_check.py", [a.geth, a.datadir, out("log_gap")],
         "log_gap/ppcr_c6b7d7_log_gap_result.json"),
        ("library_snapshot", "ppcr_c6b7d7_library_snapshot.py", [a.geth, a.datadir, a.dump, out("library")],
         "library/ppcr_c6b7d7_library_snapshot_result.json"),
        ("geth_installer", "ppcr_c6b7d7_geth_installer_check.py",
         [a.installer, a.geth, out("ppcr_c6b7d7_geth_installer_result.json")],
         "ppcr_c6b7d7_geth_installer_result.json"),
        ("gethstore_listing", "ppcr_c6b7d7_gethstore_check.py", [a.installer, out("gethstore")],
         "gethstore/ppcr_c6b7d7_gethstore_result.json"),
    ]
    records = []
    for name, script, args, result in checks:
        started, t0 = utc(), time.time()
        p = subprocess.run([sys.executable, "-I", os.path.join(HERE, script)] + args, capture_output=True)
        for stream, data in (("stdout", p.stdout), ("stderr", p.stderr)):
            with open(out(f"{name}.{stream}.txt"), "wb") as f:
                f.write(data)
        result_path = out(*result.split("/"))
        status = None
        if os.path.exists(result_path):
            with open(result_path, encoding="utf-8") as f:
                status = json.load(f).get("status")
        records.append({
            "check": name,
            "script": script,
            "scriptSha256": sha256_file(os.path.join(HERE, script)),
            "arguments": [os.path.basename(x.rstrip("/\\")) for x in args],
            "startedUtc": started,
            "elapsedSeconds": round(time.time() - t0, 2),
            "exitCode": p.returncode,
            "stdoutSha256": hashlib.sha256(p.stdout).hexdigest(),
            "stderrSha256": hashlib.sha256(p.stderr).hexdigest(),
            "result": result,
            "resultSha256": sha256_file(result_path) if os.path.exists(result_path) else None,
            "resultStatus": status,
        })
        print(name, "exit", p.returncode, status, flush=True)
    ok = all(r["exitCode"] == 0 and (r["resultStatus"] or "").startswith("PASS") for r in records)
    record = {
        "stage": "C6B7D7",
        "runner": os.path.basename(__file__),
        "runnerSha256": sha256_file(__file__),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "finishedUtc": utc(),
        "checks": records,
        "status": "PASS_ALL_CHECKS_EXIT_0" if ok else "FAIL",
    }
    with open(out("ppcr_c6b7d7_run_record.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(record, f, indent=2)
        f.write("\n")
    print(record["status"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
