"""Test of ppcr_c6b7d9_p1b_runner.py, end to end with the stand-in node; the client is not run.

Cases:
  ok          test mode, two stand-in runs: preflight passes, the stand-in gate establishes containment, the
              network watcher starts and stops, both runs are recorded, the runner says FINISHED; every waiting
              reading is in gate-wait.jsonl in full, and the console showed the waiting progress.
  existing    the ok case's config again: its run folder exists, so the runner refuses at once (exit 7), with a
              plain message and no traceback, and leaves every file of the earlier attempt as it was.
  badsums     a wrong --tool-sums: the preflight fails (exit 2) and nothing waits or runs.
  production  the same stand-in specs without --test-mode: the preflight refuses them (gate off, not the client,
              no manifests) and returns at once, without waiting for the network to go off.
  interrupt   test mode, the runner in its own console, a Ctrl+C to that console during the first run: the node
              is terminated at once, the sequence ends, the network watcher keeps running until the runner stops
              it, and every record is written.

The tool folder must hold SHA256SUMS.txt (the runner checks its own folder). Usage:
  python -I ppcr_c6b7d9_p1b_runner_test.py --root NEW_DIR --out NEW_FILE.json
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def make_config(root, case, slow=False):
    d = os.path.join(root, case)
    for sub in ("specs", "runs", "db"):
        os.makedirs(os.path.join(d, sub))
    port = 18640
    for name in ("A", "B"):
        port += 1
        s = {"name": name, "exe": sys.executable,
             "args": ["-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_dummy_node.py"), "--port", str(port), "--marker",
                      os.path.join(d, name + "-marker.txt"), "--rate", "1" if slow else "50",
                      "--pid-out", os.path.join(d, name + "-pid.txt")],
             "runDir": os.path.join(d, "runs", name), "dataDir": os.path.join(d, "db", name),
             "rpcUrl": "http://127.0.0.1:%d" % port, "expected": "unused", "target": 100000 if slow else 100,
             "stableSeconds": 20,
             "startupSeconds": 30, "timeoutSeconds": 120, "stopTimeoutSeconds": 20, "checks": [],
             "bundleExtractDir": os.path.join(d, "bundle"), "gate": "off"}
        with open(os.path.join(d, "specs", name + ".json"), "x", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    cfg = {"root": d, "client": sys.executable, "specs": os.path.join(d, "specs"), "runs": os.path.join(d, "runs"),
           "logs": os.path.join(d, "logs"), "dbRoot": os.path.join(d, "db"), "runnerDir": os.path.join(d, "runner"),
           "bundleExtractDir": os.path.join(d, "bundle"), "names": ["A", "B"], "followups": [], "netwatchKnown": [],
           "totalCapBytes": 10 ** 9, "maxRuns": 12, "maxFollowups": 9, "minFreeBytes": 10 ** 6,
           "expectedMinutes": "1", "manifests": {}}
    p = os.path.join(d, "runner_config.json")
    with open(p, "x", encoding="utf-8") as f:
        json.dump(cfg, f, indent=1)
    return d, p


def run(cfg_path, sums, *extra):
    t = time.time()
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_runner.py"), "--config", cfg_path,
                        "--tool-sums", sums, "--no-message-box", "--wait-minutes", "1"] + list(extra),
                       capture_output=True, timeout=600)
    return p, round(time.time() - t, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=False)
    sums = hashlib.sha256(open(os.path.join(HERE, "SHA256SUMS.txt"), "rb").read()).hexdigest()
    results = {}

    def t(name, ok, detail=None):
        results[name] = {"pass": bool(ok), "detail": detail}

    d, cfg = make_config(root, "ok")
    p, secs = run(cfg, sums, "--test-mode")
    rp = os.path.join(d, "runner", "runner_record.json")
    r = json.load(open(rp, encoding="utf-8")) if os.path.exists(rp) else {}
    t("ok:exit0", p.returncode == 0, {"exit": p.returncode, "stderr": p.stderr.decode("utf-8", "replace")[-400:]})
    t("ok:status", r.get("Status") == "SEQUENCE_DONE" and r.get("TestMode") is True, r.get("Status"))
    t("ok:preflightTools", (r.get("Preflight") or {}).get("tools", {}).get("problems") == [] and
      r["Preflight"]["tools"]["runnerListed"], (r.get("Preflight") or {}).get("tools"))
    t("ok:watcher", (r.get("Watcher") or {}).get("started") and r["Watcher"].get("exitCode") == 0 and
      r["Watcher"].get("status") in ("NO_FINDINGS", "FINDINGS"), r.get("Watcher"))
    seq = os.path.join(d, "runner", "sequence.json")
    s = json.load(open(seq, encoding="utf-8")) if os.path.exists(seq) else {}
    t("ok:bothRuns", [e.get("name") for e in s.get("Runs", [])] == ["A", "B"] and s.get("StoppedEarly") is None,
      s.get("StoppedEarly"))
    log = open(os.path.join(d, "runner", "runner_log.txt"), encoding="utf-8").read() if os.path.exists(
        os.path.join(d, "runner", "runner_log.txt")) else ""
    t("ok:finishedSaid", "FINISHED: SEQUENCE_DONE" in log and "NOW TURN THE NETWORK OFF" in log)
    t("ok:tempNetRecorded", "TempNetBefore" in r and "TempNetAfter" in r)
    wl = os.path.join(d, "runner", "gate-wait.jsonl")
    rows = [json.loads(x) for x in open(wl, encoding="utf-8") if x.strip()] if os.path.exists(wl) else []
    t("ok:waitLogFull", len(rows) >= 6 and all("reading" in x and "waitedSeconds" in x and "hardwareCounters" in x
                                               for x in rows) and rows[-1].get("full") is True, len(rows))
    t("ok:waitMessages", "Still waiting for the network to be off" in log and "The checks pass: the network looks off"
      in log and "Network off:" in log)

    def files(folder):
        out = {}
        for dp, dn, fn in os.walk(folder):
            for f in fn:
                out[os.path.relpath(os.path.join(dp, f), folder)] = hashlib.sha256(open(os.path.join(dp, f), "rb").read()).hexdigest()
        return out
    before = files(os.path.join(d, "runner"))
    p, secs = run(cfg, sums, "--test-mode")
    t("existing:refused", p.returncode == 7 and secs < 30 and b"already exists" in p.stdout and not p.stderr.strip()
      and files(os.path.join(d, "runner")) == before,
      {"exit": p.returncode, "seconds": secs, "stdout": p.stdout.decode("utf-8", "replace")[-300:],
       "stderr": p.stderr.decode("utf-8", "replace")[-300:]})

    d, cfg = make_config(root, "badsums")
    p, secs = run(cfg, "0" * 64, "--test-mode")
    r = json.load(open(os.path.join(d, "runner", "runner_record.json"), encoding="utf-8"))
    t("badsums:refused", p.returncode == 2 and r.get("Status") == "PREFLIGHT_FAILED" and
      not os.path.exists(os.path.join(d, "logs")) and os.listdir(os.path.join(d, "runs")) == [], r.get("Status"))

    d, cfg = make_config(root, "production")
    p, secs = run(cfg, sums)
    r = json.load(open(os.path.join(d, "runner", "runner_record.json"), encoding="utf-8"))
    probs = (r.get("Preflight") or {}).get("problems", [])
    t("production:refused", p.returncode == 2 and r.get("Status") == "PREFLIGHT_FAILED" and secs < 60 and
      "Waiting" not in r and any("spec checks" in x for x in probs) and any("manifest" in x for x in probs),
      {"seconds": secs, "problems": probs[:4]})

    d, cfg = make_config(root, "interrupt", slow=True)
    rp = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_runner.py"), "--config", cfg,
                           "--tool-sums", sums, "--no-message-box", "--wait-minutes", "1", "--test-mode"],
                          creationflags=subprocess.CREATE_NEW_CONSOLE)
    t0 = time.time()
    pidf = os.path.join(d, "A-pid.txt")
    while not os.path.exists(pidf) and time.time() - t0 < 90 and rp.poll() is None:
        time.sleep(0.5)
    time.sleep(4)
    h = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py"), str(rp.pid)],
                       capture_output=True, creationflags=subprocess.DETACHED_PROCESS)
    try:
        rp.wait(timeout=120)
    except subprocess.TimeoutExpired:
        rp.kill()
    rr = os.path.join(d, "runner", "runner_record.json")
    r = json.load(open(rr, encoding="utf-8")) if os.path.exists(rr) else {}
    la = os.path.join(d, "runs", "A", "launch_record.json")
    ra = json.load(open(la, encoding="utf-8")) if os.path.exists(la) else {}
    sq = os.path.join(d, "runner", "sequence.json")
    s = json.load(open(sq, encoding="utf-8")) if os.path.exists(sq) else {}
    ev = os.path.join(d, "runner", "netwatch", "watch", "netwatch_events.jsonl")
    ends = [json.loads(x) for x in open(ev, encoding="utf-8").read().splitlines() if '"end"' in x] if os.path.exists(ev) else []
    t("interrupt:nodeStoppedAtOnce", (ra.get("WaitEnded") or {}).get("reason") == "operator interrupt" and
      not os.path.exists(os.path.join(d, "A-marker.txt")), {"helper": h.returncode, "wait": ra.get("WaitEnded")})
    t("interrupt:sequenceStopped", (s.get("StoppedEarly") or "").startswith("operator interrupt") and
      not os.path.exists(os.path.join(d, "runs", "B")), s.get("StoppedEarly"))
    t("interrupt:runnerRecord", r.get("Status") == "SEQUENCE_STOPPED" and r.get("Interrupted") and
      rp.returncode == 5, {"status": r.get("Status"), "exit": rp.returncode})
    t("interrupt:watcherRanToTheEnd", ends and ends[-1].get("reason") == "until-file present" and
      (r.get("Watcher") or {}).get("exitCode") == 0, {"ends": ends, "watcher": r.get("Watcher")})

    ok = all(x["pass"] for x in results.values())
    out = {"Test": "ppcr_c6b7d9_p1b_runner_test.py", "ToolSums": sums, "Results": results, "Status": "PASS" if ok else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(out["Status"], "%d/%d" % (sum(x["pass"] for x in results.values()), len(results)))
    for k, x in results.items():
        if not x["pass"]:
            print("  FAIL", k, x["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
