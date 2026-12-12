"""C6B7D9 pilot P1: run one node process for one step of the pilot, and record everything about it.

The spec (JSON) names the executable, its arguments, a new run folder, the loopback JSON-RPC URL, the block
to wait for and the checks to run. The launcher:
- refuses a run folder that already exists, and removes NETHERMIND_* variables from the child's environment;
- starts the process in its own hidden console, with stdout and stderr to files in the run folder;
- asks Windows to keep the computer awake for the duration (SetThreadExecutionState; no setting changes);
- every 2 s records the head (eth_blockNumber) and the process's peak working set and commit;
- every 4 s samples the process's TCP and UDP sockets (netstat -ano) and flags any non-loopback remote;
- stops waiting when the head reaches the target, the head stays unchanged for stableSeconds, the
  process exits, JSON-RPC never comes up, or the run times out;
- runs the checks (ppcr_c6b7d9_pilot_rpc.py) while the process is still up;
- stops the process with a console Ctrl+C (ppcr_c6b7d9_pilot_ctrlc.py) and waits; only if it has not
  exited after stopTimeoutSeconds is it terminated, through the handle of the process this launcher started;
- records the exit code, durations, data folder size, power events (Kernel-Power, from the System log) and
  extracts of the log lines that matter, in launch_record.json.

Usage: python -I ppcr_c6b7d9_pilot_launch.py --spec SPEC.json
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from ctypes import wintypes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_rpc as R  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
LOG_PATTERNS = {
    "invalid": r"invalid", "stateRoot": r"state ?root", "checksum": r"checksum", "trusted": r"trusted",
    "accumulator": r"accumulator", "era": r"\bera\b|era1|EraImport|EraStore|EraCli", "import": r"import",
    "exception": r"exception", "error": r"\berror\b|\bERROR\b", "warn": r"\bwarn", "seal": r"seal|ethash|pow\b",
    "peers": r"peer", "discovery": r"discovery|bootnode", "network": r"external ip|ipify|ethstats|upnp|nat\b",
    "shutdown": r"shut ?down|stopping|exiting|exit", "processed": r"processed|processing",
}


class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


K32 = ctypes.WinDLL("kernel32", use_last_error=True)
K32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
K32.SetThreadExecutionState.argtypes = [wintypes.DWORD]
K32.SetThreadExecutionState.restype = wintypes.DWORD
K32.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, wintypes.BOOL]
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001


HOME = os.path.expanduser("~")
HOME_FORMS = sorted({HOME, HOME.replace("\\", "/"),
                     re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), HOME.replace("\\", "/"))},
                    key=len, reverse=True)


def redact(x):
    """Replace the user's home folder with <home> in every string, so that records carry no personal path."""
    if isinstance(x, str):
        for form in HOME_FORMS:
            x = re.sub(re.escape(form), "<home>", x, flags=re.I)
        return x
    if isinstance(x, list):
        return [redact(v) for v in x]
    if isinstance(x, tuple):
        return tuple(redact(v) for v in x)
    if isinstance(x, dict):
        return {k: redact(v) for k, v in x.items()}
    return x


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def memory(proc):
    c = PMC()
    c.cb = ctypes.sizeof(PMC)
    if K32.K32GetProcessMemoryInfo(wintypes.HANDLE(int(proc._handle)), ctypes.byref(c), c.cb):
        return c.PeakWorkingSetSize, c.PeakPagefileUsage
    return None


def folder_bytes(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total


def is_loopback(addr):
    host = addr.rsplit(":", 1)[0].strip("[]")
    return host.startswith("127.") or host in ("::1", "0:0:0:0:0:0:0:1")


def unspecified(addr):
    host = addr.rsplit(":", 1)[0].strip("[]")
    return host in ("0.0.0.0", "::", "*") or addr in ("*:*", "0.0.0.0:0", "[::]:0")


def netstat_sample(pid):
    try:
        out = subprocess.run(["netstat", "-ano"], capture_output=True, timeout=30).stdout.decode("ascii", "replace")
    except Exception as e:
        return {"error": repr(e)}
    tcp, udp = [], []
    for line in out.splitlines():
        f = line.split()
        if len(f) >= 5 and f[0] == "TCP" and f[-1] == str(pid):
            tcp.append((f[1], f[2], f[3]))
        elif len(f) >= 4 and f[0] == "UDP" and f[-1] == str(pid):
            udp.append((f[1], f[2]))
    return {"tcp": tcp, "udp": udp}


def power_events(start, end):
    q = ("*[System[Provider[@Name='Microsoft-Windows-Kernel-Power' or @Name='Microsoft-Windows-Power-Troubleshooter']"
         " and TimeCreated[@SystemTime>='%s' and @SystemTime<='%s']]]" % (utc(start - 60), utc(end + 60)))
    p = subprocess.run(["wevtutil", "qe", "System", "/q:" + q, "/f:text", "/c:200"], capture_output=True)
    text = p.stdout.decode("utf-8", "replace")
    events = []
    for block in text.split("Event[")[1:]:
        ev = {}
        for key in ("Date", "Event ID", "Source"):
            m = re.search(r"^\s*%s:\s*(.+)$" % key, block, re.M)
            ev[key] = m.group(1).strip() if m else None
        events.append(ev)
    return {"exitCode": p.returncode, "events": events, "query": "Kernel-Power and Power-Troubleshooter, run window +-60 s"}


def log_extracts(path, limit=25):
    out = {name: {"count": 0, "first": []} for name in LOG_PATTERNS}
    rx = {name: re.compile(p, re.I) for name, p in LOG_PATTERNS.items()}
    lines = 0
    tail = []
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            lines += 1
            line = line.rstrip("\n")
            tail.append(line[:400])
            if len(tail) > 60:
                tail.pop(0)
            for name, r in rx.items():
                if r.search(line):
                    out[name]["count"] += 1
                    if len(out[name]["first"]) < limit:
                        out[name]["first"].append(line[:400])
    return {"lines": lines, "patterns": out, "tail": tail}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    run_dir = os.path.abspath(spec["runDir"])
    os.makedirs(run_dir, exist_ok=False)
    with open(os.path.join(run_dir, "spec.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(redact(spec), f, indent=2)
        f.write("\n")
    rpc = R.Rpc(spec["rpcUrl"], timeout=5)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NETHERMIND_")}
    removed = sorted(k for k in os.environ if k.upper().startswith("NETHERMIND_"))
    dotnet_env = sorted(k for k in env if k.upper().startswith(("DOTNET_", "COMPLUS_", "CORECLR_")))
    exe = spec["exe"]
    rec = {"Run": spec["name"], "Spec": spec, "Executable": {"file": os.path.basename(exe),
           "sha256": file_sha256(exe)}, "Command": [os.path.basename(exe)] + spec["args"],
           "EnvironmentRemoved": removed, "DotnetEnvironmentPresent": dotnet_env,
           "Launcher": {f: file_sha256(os.path.join(HERE, f)) for f in
                        ("ppcr_c6b7d9_pilot_launch.py", "ppcr_c6b7d9_pilot_ctrlc.py", "ppcr_c6b7d9_pilot_rpc.py",
                         "ppcr_c6b7d9_pilot_lib.py")}}
    du = shutil.disk_usage(os.path.splitdrive(os.path.abspath(run_dir))[0] + "\\")
    rec["DiskFreeAtStart"] = du.free
    K32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    # A process inherits "ignore Ctrl+C" (SetConsoleCtrlHandler(NULL, TRUE)) from its parent, and the shell
    # that starts this launcher may have it set. Clear it here so the node can receive the console Ctrl+C.
    rec["CtrlCProcessingEnabledForChild"] = bool(K32.SetConsoleCtrlHandler(None, False))
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    fo = open(os.path.join(run_dir, "stdout.txt"), "wb")
    fe = open(os.path.join(run_dir, "stderr.txt"), "wb")
    t0 = time.time()
    rec["StartedUTC"] = utc(t0)
    proc = subprocess.Popen([exe] + spec["args"], cwd=run_dir, env=env, stdin=subprocess.DEVNULL, stdout=fo,
                            stderr=fe, creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=si)
    rec["Pid"] = proc.pid
    timeline, head, head_changed, rpc_up, reason = [], None, None, None, None
    peak_ws = peak_commit = 0
    tcp_seen, udp_seen, flagged, samples, last_net = set(), set(), set(), 0, 0
    target = spec.get("target")
    while True:
        now = time.time()
        if proc.poll() is not None:
            reason = "process exited by itself"
            break
        m = memory(proc)
        if m:
            peak_ws, peak_commit = max(peak_ws, m[0]), max(peak_commit, m[1])
        if now - last_net >= 4:
            last_net = now
            s = netstat_sample(proc.pid)
            samples += 1
            for loc, rem, state in s.get("tcp", []):
                tcp_seen.add((loc, rem, state if unspecified(rem) else "connection"))
                if not unspecified(rem) and not is_loopback(rem):
                    flagged.add("tcp %s -> %s %s" % (loc, rem, state))
            for loc, rem in s.get("udp", []):
                udp_seen.add(loc)
        try:
            h = R.L.qty(rpc.call("eth_blockNumber"))
            if rpc_up is None:
                rpc_up = now
            if h != head:
                head, head_changed = h, now
                timeline.append([round(now - t0, 1), h])
        except Exception:
            h = None
        if target is not None and head is not None and head >= target:
            reason = "target reached"
            break
        if rpc_up is not None and head_changed is not None and now - head_changed >= spec.get("stableSeconds", 120):
            reason = "head unchanged for %d s" % spec.get("stableSeconds", 120)
            break
        if rpc_up is None and now - t0 >= spec.get("startupSeconds", 600):
            reason = "JSON-RPC did not come up"
            break
        if now - t0 >= spec.get("timeoutSeconds", 3600):
            reason = "timeout"
            break
        time.sleep(2)
    t_wait = time.time()
    rec["WaitEnded"] = {"reason": reason, "seconds": round(t_wait - t0, 1), "head": head,
                        "rpcUpAfterSeconds": round(rpc_up - t0, 1) if rpc_up else None}
    rec["HeadTimeline"] = timeline
    rec["RpcPollCalls"] = len(rpc.log)
    checks = []
    for c in spec.get("checks", []):
        out = os.path.join(run_dir, "check-%s.json" % c["name"])
        if proc.poll() is not None or rpc_up is None:
            checks.append({"name": c["name"], "status": "SKIPPED", "why": "process not running or JSON-RPC never up"})
            continue
        res = R.run(spec["rpcUrl"], spec["expected"], c["checkpoints"], c.get("proofsAt", []), out)
        checks.append({"name": c["name"], "status": res["status"], "failures": len(res["failures"]),
                       "informational": bool(c.get("informational")), "file": os.path.basename(out)})
    rec["Checks"] = checks
    stop = {"method": None}
    if proc.poll() is None:
        m = memory(proc)
        if m:
            peak_ws, peak_commit = max(peak_ws, m[0]), max(peak_commit, m[1])
        t_stop = time.time()
        h = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py"), str(proc.pid)],
                           capture_output=True, creationflags=subprocess.DETACHED_PROCESS)
        stop.update(method="console Ctrl+C", helperExitCode=h.returncode,
                    helperOutput=h.stdout.decode("utf-8", "replace").strip())
        try:
            proc.wait(timeout=spec.get("stopTimeoutSeconds", 180))
            stop["exitedAfterSeconds"] = round(time.time() - t_stop, 1)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=60)
            stop.update(method="console Ctrl+C, then terminated after %d s" % spec.get("stopTimeoutSeconds", 180),
                        forced=True)
    else:
        stop["method"] = "none needed: the process had exited"
    t_end = time.time()
    fo.close()
    fe.close()
    K32.SetThreadExecutionState(ES_CONTINUOUS)
    rec["Stop"] = stop
    rec["ExitCode"] = proc.returncode
    rec["FinishedUTC"] = utc(t_end)
    rec["Seconds"] = round(t_end - t0, 1)
    rec["PeakWorkingSetBytes"] = peak_ws
    rec["PeakCommitBytes"] = peak_commit
    rec["Network"] = {"samples": samples, "tcp": sorted(" ".join(x) for x in tcp_seen), "udpBound": sorted(udp_seen),
                      "nonLoopbackRemotes": sorted(flagged),
                      "note": "netstat samples every 4 s; short-lived connections and UDP datagrams can be missed"}
    data_dir = spec.get("dataDir")
    rec["DataDirBytes"] = folder_bytes(data_dir) if data_dir and os.path.isdir(data_dir) else None
    rec["RunDirBytes"] = folder_bytes(run_dir)
    try:
        rec["PowerEvents"] = power_events(t0, t_end)
    except Exception as e:
        rec["PowerEvents"] = {"error": repr(e)}
    rec["KeepAwake"] = "SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED) for the run, reset afterwards"
    rec["Log"] = log_extracts(os.path.join(run_dir, "stdout.txt"))
    rec["StderrBytes"] = os.path.getsize(os.path.join(run_dir, "stderr.txt"))
    rec["PathNote"] = ("The user's home folder is written as <home> in this record and in spec.json. "
                       "stdout.txt and stderr.txt are the process's own output, unedited.")
    with open(os.path.join(run_dir, "launch_record.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(redact(rec), f, indent=2)
        f.write("\n")
    print(json.dumps({"run": spec["name"], "wait": rec["WaitEnded"], "checks": checks, "stop": stop,
                      "exitCode": proc.returncode, "peakWorkingSet": peak_ws, "dataDirBytes": rec["DataDirBytes"],
                      "nonLoopbackRemotes": sorted(flagged)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
