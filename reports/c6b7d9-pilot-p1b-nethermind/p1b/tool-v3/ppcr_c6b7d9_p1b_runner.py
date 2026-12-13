"""C6B7D9 pilot P1B, environment E3: the one command the owner starts. It checks everything it will use, waits
until the owner has turned the network off, runs the P1B sequence with the network watcher beside it, and says
when the network can be turned back on.

1. Preflight, before anything waits or runs (any failure: exit 2, nothing started):
   - the tool folder's SHA256SUMS.txt has the SHA-256 given on the command line, and every tool matches it (T1);
   - every spec, input file, client file and the expected-values file matches the manifests named in the config
     (IC6), and every spec uses the real gate, the config's client and bundle folder, and loopback JSON-RPC;
   - no nethermind.exe is running; no run folder exists yet; the data drive has the free space the config asks.
2. Waiting: the containment gate (checks that send nothing) is read every 2 s, and every reading is written in
   full to gate-wait.jsonl. Every 10 s the console shows the time waited and what still fails. When the gate has
   passed 5 times in a row with the transmit counters of every hardware network interface unchanged, the full
   gate (with its active check, unless --no-active-check) must also pass, with the counters still unchanged
   (P1B plan revision 2). Waiting ends after --wait-minutes without containment: exit 3, no run started.
3. The network watcher (ppcr_c6b7d9_pilot_netwatch.py, unchanged from P1) starts and must write its heartbeat;
   then the sequencer (ppcr_c6b7d9_p1b_sequence.py) runs every named spec with the gate before and after each.
4. After the sequence: the watcher is stopped, the gate is read once more, the .NET extract folders are listed
   again, and runner_record.json is written. The console then says that the network can be turned back on.
A Ctrl+C stops the sequence after the run in progress is stopped and recorded; closing the window ends
everything, and the job object of the launcher terminates the node.
If the config's run folder already exists (an earlier attempt, kept under T5), the runner refuses at once and
starts nothing: exit 7.

Usage: python -I ppcr_c6b7d9_p1b_runner.py --config RUNNER_CONFIG.json --tool-sums SHA256
           [--no-active-check] [--wait-minutes 30] [--no-message-box] [--test-mode]
(--test-mode is for the runner's own test only: a stand-in replaces the gate, test specs are accepted and the
input and client manifests are not required. The evaluator rejects any record made with it.)
"""
import argparse
import ctypes
import hashlib
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import threading
import time
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_pilot_netwatch as W  # noqa: E402

K32 = ctypes.WinDLL("kernel32", use_last_error=True)
K32.SetThreadExecutionState.argtypes = [wintypes.DWORD]
K32.SetThreadExecutionState.restype = wintypes.DWORD
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
PASSES_NEEDED, WAIT_EVERY = 5, 2.0
OFFLINE_OPTIONS = ("--Init.DiscoveryEnabled", "--Init.PeerManagerEnabled", "--Network.MaxActivePeers",
                   "--Network.EnableExternalIpResolution", "--EthStats.Enabled")


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Out:
    """Console and log file together."""

    def __init__(self, path):
        self.f = open(path, "x", encoding="utf-8", newline="\n")

    def __call__(self, msg=""):
        line = "%s  %s" % (time.strftime("%H:%M:%S"), msg)
        print(line, flush=True)
        self.f.write(line + "\n")
        self.f.flush()


def read_sums(path):
    """{relative path: sha256} from a sha256sum-style file ("<hash>  <path>")."""
    out = {}
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.strip():
            h, p = line.split("  ", 1)
            out[p] = h
    return out


def verify_manifest(path, base):
    """Check every file of a JSON manifest {"files": {relative path: {"sha256": .., "bytes": ..}}} under base."""
    m = json.load(open(path, encoding="utf-8"))
    bad = []
    for rel, want in m["files"].items():
        p = os.path.join(base, rel)
        if not os.path.isfile(p):
            bad.append("missing: %s" % rel)
        elif os.path.getsize(p) != want["bytes"] or sha256(p) != want["sha256"]:
            bad.append("differs: %s" % rel)
    return {"manifest": os.path.basename(path), "sha256": sha256(path), "files": len(m["files"]), "problems": bad}


def temp_net_snapshot():
    """The .NET single-file extract folders under %TEMP%\\.net (DV1 check): names, file counts, newest change."""
    base = os.path.join(os.environ.get("TEMP", ""), ".net")
    out = {"exists": os.path.isdir(base), "folders": {}}
    if out["exists"]:
        for app in sorted(os.listdir(base)):
            ap = os.path.join(base, app)
            if not os.path.isdir(ap):
                continue
            for sub in sorted(os.listdir(ap)):
                sp = os.path.join(ap, sub)
                n, newest = 0, 0
                for root, _, files in os.walk(sp):
                    for f in files:
                        n += 1
                        try:
                            newest = max(newest, os.path.getmtime(os.path.join(root, f)))
                        except OSError:
                            pass
                out["folders"]["%s/%s" % (app, sub)] = {"files": n, "newestUTC": utc(newest) if newest else None}
    return out


def node_processes():
    return sorted(pid for pid, name in W.processes().items() if name.lower() == "nethermind.exe")


def check_spec(spec, cfg, test_mode):
    bad = []
    if not test_mode:
        if spec.get("gateSimulation") is not None or spec.get("gate", "required") != "required":
            bad.append("gate not required")
        if os.path.normcase(spec.get("exe", "")) != os.path.normcase(cfg["client"]):
            bad.append("exe is not the config's client")
        for opt in OFFLINE_OPTIONS:
            if opt not in spec.get("args", []):
                bad.append("missing option %s" % opt)
    if os.path.normcase(spec.get("bundleExtractDir", "")) != os.path.normcase(cfg["bundleExtractDir"]):
        bad.append("bundleExtractDir is not the config's")
    if not spec.get("rpcUrl", "").startswith(("http://127.0.0.1:", "http://[::1]:")):
        bad.append("JSON-RPC is not on loopback")
    if os.path.exists(spec["runDir"]):
        bad.append("run folder exists already")
    if spec.get("freeFloorBytes", 5 * 10 ** 9) < 5 * 10 ** 9:
        bad.append("freeFloorBytes below 5 GB")
    return bad


def preflight(cfg, a, log):
    res, problems = {}, []
    sums_path = os.path.join(HERE, "SHA256SUMS.txt")
    got = sha256(sums_path) if os.path.isfile(sums_path) else None
    res["toolSums"] = {"file": "SHA256SUMS.txt", "sha256": got, "expected": a.tool_sums}
    if got != a.tool_sums:
        problems.append("SHA256SUMS.txt of the tool folder is not the one given on the command line")
    else:
        sums = read_sums(sums_path)
        bad = [p for p, h in sums.items() if not os.path.isfile(os.path.join(HERE, p)) or sha256(os.path.join(HERE, p)) != h]
        mine = os.path.basename(__file__) in sums
        res["tools"] = {"files": len(sums), "problems": bad, "runnerListed": mine}
        if bad or not mine:
            problems.append("tool files differ from SHA256SUMS.txt: %s" % (bad or "runner not listed"))
    for key in ("specs", "inputs", "client", "expected"):
        m = cfg["manifests"].get(key)
        if m is None:
            if not a.test_mode:
                problems.append("no %s manifest in the config" % key)
            continue
        r = verify_manifest(m["path"], m["base"])
        res[key] = r
        if r["problems"]:
            problems.append("%s manifest: %s" % (key, r["problems"][:5]))
    spec_problems = {}
    for name in cfg["names"] + cfg.get("followups", []):
        sp = os.path.join(cfg["specs"], name + ".json")
        if not os.path.isfile(sp):
            if name in cfg["names"]:
                spec_problems[name] = ["spec missing"]
            continue
        bad = check_spec(json.load(open(sp, encoding="utf-8")), cfg, a.test_mode)
        if bad:
            spec_problems[name] = bad
    res["specChecks"] = spec_problems or "all specs pass"
    if spec_problems:
        problems.append("spec checks: %s" % spec_problems)
    running = node_processes()
    res["nethermindRunning"] = running
    if running:
        problems.append("nethermind.exe is running (process %s)" % running)
    free = shutil.disk_usage(os.path.splitdrive(cfg["root"])[0] + "\\").free
    res["diskFree"] = free
    if free < cfg["minFreeBytes"]:
        problems.append("only %d bytes free on the data drive, %d needed" % (free, cfg["minFreeBytes"]))
    res["problems"] = problems
    return res


def clock(seconds):
    s = int(seconds)
    return "%d:%02d" % (s // 60, s % 60)


def changes_text(moved):
    return "; ".join("%s %s" % (x["name"], x["change"]) for x in moved)


def wait_for_containment(a, log, wait_log):
    """Read the gate every 2 s until PASSES_NEEDED passive passes in a row, with the hardware interfaces' transmit
    counters unchanged across them, and then one full pass with the counters still unchanged."""
    t0, streak, last_say, readings, base = time.time(), 0, 0, 0, None
    sim = 0
    limit = clock(a.wait_minutes * 60)

    def write(g, **extra):
        wait_log.write(json.dumps(dict(g, reading=readings, waitedSeconds=round(time.time() - t0, 1), **extra)) + "\n")
        wait_log.flush()

    while time.time() - t0 < a.wait_minutes * 60:
        readings += 1
        if a.test_mode:
            sim += 1
            g = {"utc": utc(), "passed": sim > 2, "simulated": True, "failures": [] if sim > 2 else ["simulated"],
                 "hardwareCounters": []}
        else:
            g = G.check(active=False)
        write(g)
        if g["passed"]:
            moved = G.transmitted(base, g.get("hardwareCounters") or []) if streak else []
            if moved:
                log("[%s] A network adapter's transmit counters changed while the checks passed (%s). Counting again."
                    % (clock(time.time() - t0), changes_text(moved)))
                streak = 0
            if streak == 0:
                base = g.get("hardwareCounters") or []
                log("[%s] The checks pass: the network looks off. Confirming: %d readings 2 s apart, then the active "
                    "check ..." % (clock(time.time() - t0), PASSES_NEEDED))
            streak += 1
        else:
            if streak:
                log("[%s] A check failed again: %s" % (clock(time.time() - t0), "; ".join(g["failures"])[:300]))
            streak = 0
            if time.time() - last_say >= 10:
                last_say = time.time()
                log("[%s of %s] Still waiting for the network to be off. Not yet off: %s"
                    % (clock(time.time() - t0), limit, "; ".join(g["failures"])[:300]))
        if streak >= PASSES_NEEDED:
            full = g if a.test_mode else G.check(active=not a.no_active_check)
            moved = G.transmitted(base, full.get("hardwareCounters") or [])
            write(full, full=True, countersChangedSinceStreakStart=moved)
            if full["passed"] and not moved:
                return {"established": True, "atUTC": full["utc"], "waitedSeconds": round(time.time() - t0, 1),
                        "readings": readings, "fullCheck": full, "streakStartCounters": base}
            log("[%s] The full check did not pass: %s" % (clock(time.time() - t0), "; ".join(
                full["failures"] + (["transmit counters changed: %s" % changes_text(moved)] if moved else []))))
            streak = 0
        time.sleep(WAIT_EVERY)
    return {"established": False, "waitedSeconds": round(time.time() - t0, 1), "readings": readings}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--tool-sums", required=True)
    ap.add_argument("--no-active-check", action="store_true")
    ap.add_argument("--wait-minutes", type=float, default=30)
    ap.add_argument("--no-message-box", action="store_true")
    ap.add_argument("--test-mode", action="store_true")
    a = ap.parse_args()
    cfg = json.load(open(a.config, encoding="utf-8"))
    out_dir = cfg["runnerDir"]
    if os.path.exists(out_dir):
        print("The run folder %s already exists: it holds an earlier attempt, which is kept as it is (plan T5)."
              % out_dir, flush=True)
        print("Nothing was started. Each attempt needs a config whose run folder is new.", flush=True)
        return 7
    os.makedirs(out_dir, exist_ok=False)
    log = Out(os.path.join(out_dir, "runner_log.txt"))
    rec = {"Stage": "C6B7D9 pilot P1B (Nethermind), environment E3, runner", "Tool": os.path.basename(__file__),
           "Python": sys.version.split()[0], "StartedUTC": utc(), "TestMode": a.test_mode,
           "ActiveCheck": not a.no_active_check, "Config": {"file": os.path.basename(a.config), "sha256": sha256(a.config)},
           "Names": cfg["names"]}
    K32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    # A process can inherit "ignore Ctrl+C" from whatever started it; clear it, so that a Ctrl+C in this window
    # reaches the runner, the sequencer and the launcher (the network watcher has its own process group).
    rec["CtrlCProcessingEnabled"] = bool(ctypes.windll.kernel32.SetConsoleCtrlHandler(None, False))
    status, watcher, until = None, None, None
    try:
        log("PPCR C6B7D9 pilot P1B, environment E3 (this computer, network adapters off).")
        log("Checking the tools, specs, inputs and client before anything starts ...")
        pre = preflight(cfg, a, log)
        rec["Preflight"] = pre
        if pre["problems"]:
            for p in pre["problems"]:
                log("PREFLIGHT PROBLEM: %s" % p)
            status = "PREFLIGHT_FAILED"
            return 2
        log("Preflight passed: %d tools match their pins; %d specs checked; manifests checked: %s." %
            (pre["tools"]["files"], len(cfg["names"]),
             ", ".join(k for k in ("specs", "inputs", "client", "expected") if k in pre) or "none (test mode)"))
        rec["TempNetBefore"] = temp_net_snapshot()
        log("")
        log("NOW TURN THE NETWORK OFF: Airplane mode on (Win+A, then Airplane mode), or Wi-Fi off.")
        log("Do not plug in a network cable. The runs start by themselves once the network is off.")
        log("Waiting up to %g minutes ..." % a.wait_minutes)
        with open(os.path.join(out_dir, "gate-wait.jsonl"), "x", encoding="utf-8", newline="\n") as wl:
            w = wait_for_containment(a, log, wl)
        rec["Waiting"] = w
        if not w["established"]:
            log("The network did not go off within %g minutes. Nothing was run." % a.wait_minutes)
            status = "CONTAINMENT_NOT_ESTABLISHED"
            return 3
        log("Network off: the gate passed %d times in a row with no adapter transmitting, and its full check passed "
            "(after %s of waiting)." % (PASSES_NEEDED, clock(w["waitedSeconds"])))
        log("Starting P1B: %d runs (%s). Expected about %s minutes." % (len(cfg["names"]), ", ".join(cfg["names"]),
                                                                   cfg.get("expectedMinutes", "?")))
        log("DO NOT TURN THE NETWORK BACK ON until this window says FINISHED.")
        os.makedirs(cfg["logs"], exist_ok=False)
        nw = os.path.join(out_dir, "netwatch")
        os.makedirs(nw, exist_ok=False)
        stop_file, until, hb = (os.path.join(nw, "stop.json"), os.path.join(nw, "until"), os.path.join(nw, "heartbeat.txt"))
        with open(os.path.join(nw, "netwatch.stdout.txt"), "xb") as so, open(os.path.join(nw, "netwatch.stderr.txt"), "xb") as se:
            watcher = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_netwatch.py"),
                                        "--exe", cfg["client"], "--out", os.path.join(nw, "watch"),
                                        "--stop-file", stop_file, "--until-file", until, "--heartbeat", hb,
                                        "--known"] + cfg["netwatchKnown"] + ["--interval", "0.25",
                                                                             "--max-seconds", "14400"],
                                       stdout=so, stderr=se, creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        t_hb = time.time()
        while not os.path.exists(hb) and time.time() - t_hb < 20 and watcher.poll() is None:
            time.sleep(0.25)
        rec["Watcher"] = {"pid": watcher.pid, "heartbeatAfterSeconds": round(time.time() - t_hb, 1),
                          "started": os.path.exists(hb)}
        if not os.path.exists(hb):
            log("The network watcher did not start. Nothing was run.")
            status = "WATCHER_FAILED"
            return 4
        seq_args = [sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_sequence.py"), "--specs", cfg["specs"],
                    "--runs", cfg["runs"], "--logs", cfg["logs"], "--names", ",".join(cfg["names"]),
                    "--out", os.path.join(out_dir, "sequence.json"), "--db-root", cfg["dbRoot"],
                    "--total-cap-bytes", str(cfg["totalCapBytes"]), "--max-runs", str(cfg["maxRuns"]),
                    "--max-followups", str(cfg["maxFollowups"]), "--stop-file", stop_file, "--heartbeat", hb]
        if a.no_active_check:
            seq_args.append("--no-active-check")
        if a.test_mode:
            seq_args += ["--gate", "off"]
        t_seq = time.time()
        # From here a Ctrl+C only sets a flag: the launcher (which gets it too) stops its node at once and records
        # it, the sequencer ends after that run, and the runner keeps every line and finishes its records.
        ctrl_c = []
        signal.signal(signal.SIGINT, lambda signum, frame: ctrl_c.append(time.time()))
        with open(os.path.join(out_dir, "sequence.stderr.txt"), "xb") as se, \
                open(os.path.join(out_dir, "sequence.stdout.txt"), "x", encoding="utf-8", newline="\n") as so:
            seq = subprocess.Popen(seq_args, stdout=subprocess.PIPE, stderr=se, text=True, encoding="utf-8")
            lines = queue.Queue()

            def pump():
                for ln in seq.stdout:
                    lines.put(ln)
                lines.put(None)
            threading.Thread(target=pump, daemon=True).start()
            told = False
            while True:
                try:
                    line = lines.get(timeout=1)
                except queue.Empty:
                    line = ""
                if ctrl_c and not told:
                    told = True
                    rec["Interrupted"] = "Ctrl+C during the sequence"
                    log("Ctrl+C: the run in progress is being stopped and recorded; the sequence then ends.")
                if line is None:
                    break
                if line:
                    so.write(line)
                    so.flush()
                    say(log, line)
            code = seq.wait()
        rec["Sequence"] = {"exitCode": code, "seconds": round(time.time() - t_seq, 1), "record": "sequence.json"}
        until_stop(watcher, until)
        rec["Watcher"]["exitCode"] = watcher.returncode
        summ = os.path.join(nw, "watch", "netwatch_summary.json")
        if os.path.isfile(summ):
            s = json.load(open(summ, encoding="utf-8"))
            rec["Watcher"].update(status=s.get("Status"), readings=s.get("Readings"), errors=s.get("Errors"),
                                  findings=s.get("Findings"), maxGap=(s.get("GapSeconds") or {}).get("max"))
        final = G.check(active=not a.no_active_check) if not a.test_mode else {"passed": True, "simulated": True}
        rec["FinalGate"] = final
        rec["TempNetAfter"] = temp_net_snapshot()
        rec["NethermindRunningAfter"] = node_processes()
        try:
            sq = json.load(open(os.path.join(out_dir, "sequence.json"), encoding="utf-8"))
            rec["Sequence"].update(stoppedEarly=sq.get("StoppedEarly"), runsStarted=sq.get("RunsStarted"),
                                   followupsStarted=sq.get("FollowupsStarted"))
        except (OSError, ValueError) as e:
            rec["Sequence"]["readError"] = repr(e)
        status = "SEQUENCE_DONE" if code == 0 else "SEQUENCE_STOPPED"
        return 0 if code == 0 else 5
    except KeyboardInterrupt:
        status = "INTERRUPTED"
        rec["Error"] = "operator interrupt (Ctrl+C) outside a run"
        return 6
    except Exception as e:
        status = "RUNNER_ERROR"
        rec["Error"] = repr(e)
        raise
    finally:
        if watcher is not None and watcher.poll() is None:
            until_stop(watcher, until)
            rec.setdefault("Watcher", {})["exitCode"] = watcher.returncode
        rec["Status"] = status
        rec["FinishedUTC"] = utc()
        with open(os.path.join(out_dir, "runner_record.json"), "x", encoding="utf-8", newline="\n") as f:
            json.dump(rec, f, indent=2)
            f.write("\n")
        K32.SetThreadExecutionState(ES_CONTINUOUS)
        if status != "PREFLIGHT_FAILED":
            log("")
            log("FINISHED: %s. You can turn the network back on now (Airplane mode off)." % status)
            log("Then tell Claude that P1B has finished.")
            if not a.no_message_box:
                ctypes.windll.user32.MessageBoxW(None, "P1B has finished (%s).\n\nYou can turn the network back on now."
                                                 % status, "PPCR P1B", 0x40 | 0x1000 | 0x10000)
        elif status == "PREFLIGHT_FAILED":
            log("STOPPED before anything ran: the preflight found a problem. The network can stay on.")


def until_stop(watcher, until):
    with open(until, "w", encoding="utf-8") as f:
        f.write("stop\n")
    try:
        watcher.wait(timeout=30)
    except subprocess.TimeoutExpired:
        watcher.kill()
        watcher.wait(timeout=10)


def say(log, line):
    """One console line per sequence entry."""
    line = line.strip()
    try:
        e = json.loads(line)
    except ValueError:
        log(line)
        return
    if "skipped" in e:
        log("%s skipped: %s" % (e["name"], e["skipped"]))
        return
    w = e.get("wait") or {}
    log("%s finished after %s s: %s, head %s, checks %s, gate after %s%s" % (
        e["name"], e.get("seconds"), w.get("reason"), w.get("head"), e.get("checks"),
        "passed" if e.get("gateAfterPassed") else "FAILED",
        "" if not e.get("refused") else " (refused: %s)" % e["refused"]))


if __name__ == "__main__":
    sys.exit(main())
