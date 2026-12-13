"""C6B7D9 pilot P1B (from pilot P1's ppcr_c6b7d9_pilot_launch.py): run one node process for one step of the
pilot, and record everything about it.

As in P1, the launcher refuses a run folder that already exists, removes NETHERMIND_* variables from the
child's environment, starts the node in its own hidden console with stdout and stderr to files, keeps the
computer awake, records the head and the memory every 2 s and the node's sockets (netstat) every 4 s, waits for
the target, a stable head, the node's own exit, a JSON-RPC time-out or the run's time-out, runs the checks while
the node is up, stops it with a console Ctrl+C (terminating it only if it has not exited in time) and writes
launch_record.json.

P1B changes:
- T2: the launcher sets DOTNET_BUNDLE_EXTRACT_BASE_DIR to the spec's bundleExtractDir itself, and refuses to
  start the node (exit code 4) if the spec has none, if it is not an absolute path or if it cannot be written.
- IC3: the containment gate (ppcr_c6b7d9_p1b_gate.py, the checks that send nothing) must pass before the node
  starts, or the launcher refuses to start it (exit code 5). While the node runs the gate is read every 2 s; a
  failure confirmed by an immediate second reading terminates the node at once (no graceful stop), and the wait
  ends with "containment check failed during the run". The gate is read again after the node has stopped.
- The node runs in a Windows job object that terminates it when the job's last handle closes, so that it cannot
  outlive this launcher, however the launcher ends.
- RF1, RF2 and RF3: the data folder's size is read every 5 s, and the node is stopped (gracefully) if it passes
  its cap: the spec's dataDirCapBytes, or the smaller --cap-bytes the sequencer passes so that the data folders'
  total stays within the RF3 cap. At the same readings the free space on the data folder's drive is read, and the
  node is stopped (gracefully) if it falls below the spec's freeFloorBytes (default 5 GB). After the run the data folder is measured: logical size and size on disk, per database
  folder, and every arena file and every file of 32 MiB or more by name, size, size on disk, sparse flag and
  modification time. The keystore folder is neither read nor listed (IC7).
- A Ctrl+C in the launcher's console terminates the node at once and is recorded ("operator interrupt").
- The check tool is ppcr_c6b7d9_p1b_rpc.py, which also records the receipt fields the node returned.
- For tests only: spec "gate": "off" skips the gate, and spec "gateSimulation": {"failAfterSeconds": S} replaces
  it with a stand-in that passes until S seconds after the start. The P1B runner refuses specs with either.

Exit codes: 0 the run was recorded; 4 refused (T2); 5 refused (containment gate failed before the start).

Usage: python -I ppcr_c6b7d9_p1b_launch.py --spec SPEC.json [--cap-bytes N]
"""
import argparse
import ctypes
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from ctypes import wintypes

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_p1b_rpc as R  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = ("ppcr_c6b7d9_p1b_launch.py", "ppcr_c6b7d9_p1b_gate.py", "ppcr_c6b7d9_p1b_rpc.py",
         "ppcr_c6b7d9_pilot_lib.py", "ppcr_c6b7d9_pilot_ctrlc.py")
LOG_PATTERNS = {
    "invalid": r"invalid", "stateRoot": r"state ?root", "checksum": r"checksum", "trusted": r"trusted",
    "accumulator": r"accumulator", "era": r"\bera\b|era1|EraImport|EraStore|EraCli", "import": r"import",
    "exception": r"exception", "error": r"\berror\b|\bERROR\b", "warn": r"\bwarn", "seal": r"seal|ethash|pow\b",
    "peers": r"peer", "discovery": r"discovery|bootnode", "network": r"external ip|ipify|ethstats|upnp|nat\b",
    "shutdown": r"shut ?down|stopping|exiting|exit", "processed": r"processed|processing",
    "receipt": r"receipt", "unreachable": r"unreachable|no such host|name resolution|socketexception|network is",
}
GATE_EVERY, SIZE_EVERY, NET_EVERY = 2.0, 5.0, 4.0
FREE_FLOOR = 5 * 10 ** 9
BIG_FILE = 32 << 20
EXIT_REFUSED_T2, EXIT_REFUSED_GATE = 4, 5


class PMC(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t)]


class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", wintypes.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", wintypes.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", wintypes.DWORD), ("SchedulingClass", wintypes.DWORD)]


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", BASIC_LIMIT), ("IoInfo", IO_COUNTERS),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


K32 = ctypes.WinDLL("kernel32", use_last_error=True)
K32.K32GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(PMC), wintypes.DWORD]
K32.SetThreadExecutionState.argtypes = [wintypes.DWORD]
K32.SetThreadExecutionState.restype = wintypes.DWORD
K32.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, wintypes.BOOL]
K32.CreateJobObjectW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR]
K32.CreateJobObjectW.restype = wintypes.HANDLE
K32.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
K32.SetInformationJobObject.restype = wintypes.BOOL
K32.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
K32.AssignProcessToJobObject.restype = wintypes.BOOL
K32.CloseHandle.argtypes = [wintypes.HANDLE]
K32.CloseHandle.restype = wintypes.BOOL
K32.GetCompressedFileSizeW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
K32.GetCompressedFileSizeW.restype = wintypes.DWORD
ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, JOB_EXTENDED_LIMIT_INFORMATION = 0x2000, 9
FILE_ATTRIBUTE_SPARSE_FILE = 0x200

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


def write_record(run_dir, rec):
    with open(os.path.join(run_dir, "launch_record.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(redact(rec), f, indent=2)
        f.write("\n")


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


def on_disk(path):
    """Bytes the file occupies on the disk (GetCompressedFileSizeW: smaller than the size for sparse files)."""
    high = wintypes.DWORD(0)
    low = K32.GetCompressedFileSizeW(path, ctypes.byref(high))
    if low == 0xFFFFFFFF and ctypes.get_last_error() != 0:
        return None
    return (high.value << 32) + low


def data_listing(path):
    """RF1/RF2: the data folder measured, keystore excepted (neither read nor listed, IC7)."""
    if not path or not os.path.isdir(path):
        return None
    out = {"files": 0, "bytes": 0, "bytesOnDisk": 0, "byFolder": {}, "large": [], "keystore": "not read, not listed"}
    for root, dirs, files in os.walk(path):
        rel = os.path.relpath(root, path)
        if rel == ".":
            dirs[:] = [d for d in dirs if d.lower() != "keystore"]
        top = "." if rel == "." else os.path.join(*rel.split(os.sep)[:3])
        for f in files:
            p = os.path.join(root, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            disk = on_disk(p)
            out["files"] += 1
            out["bytes"] += st.st_size
            out["bytesOnDisk"] += disk or 0
            b = out["byFolder"].setdefault(top.replace("\\", "/"), {"files": 0, "bytes": 0, "bytesOnDisk": 0})
            b["files"] += 1
            b["bytes"] += st.st_size
            b["bytesOnDisk"] += disk or 0
            if st.st_size >= BIG_FILE or "arena" in f.lower():
                out["large"].append({"file": os.path.relpath(p, path).replace("\\", "/"), "bytes": st.st_size,
                                     "bytesOnDisk": disk, "sparse": bool(st.st_file_attributes & FILE_ATTRIBUTE_SPARSE_FILE),
                                     "modifiedUTC": utc(st.st_mtime)})
    out["large"].sort(key=lambda x: x["file"])
    out["arenaFiles"] = sum(1 for x in out["large"] if "arena" in x["file"].lower())
    return out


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
    lines, tail = 0, []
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


def make_gate(spec, t0_holder):
    """The containment check used before, during and after the run: the real gate, or a test stand-in."""
    sim = spec.get("gateSimulation")
    if sim is not None:
        after = float(sim.get("failAfterSeconds", 0))

        def simulated():
            t = 0.0 if t0_holder[0] is None else time.time() - t0_holder[0]
            ok = after > 0 and t < after
            return {"utc": utc(), "epoch": round(time.time(), 3), "passed": ok, "simulated": True,
                    "failures": [] if ok else ["simulated failure (test stand-in, %.1f s after the start)" % t]}
        return simulated
    if spec.get("gate", "required") == "off":
        return None
    return lambda: G.check(active=False)


def bundle_dir(spec):
    """T2: the folder for DOTNET_BUNDLE_EXTRACT_BASE_DIR, made ready, or (None, reason) to refuse the run."""
    d = spec.get("bundleExtractDir")
    if not d:
        return None, "the spec has no bundleExtractDir"
    if not os.path.isabs(d):
        return None, "bundleExtractDir is not an absolute path"
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write-test-%d" % os.getpid())
        with open(probe, "x") as f:
            f.write("t")
        os.remove(probe)
    except OSError as e:
        return None, "bundleExtractDir cannot be written: %r" % e
    return d, None


def count_files(path):
    return sum(len(fs) for _, _, fs in os.walk(path)) if path and os.path.isdir(path) else 0


def make_job():
    job = K32.CreateJobObjectW(None, None)
    if not job:
        return None, "CreateJobObjectW failed: %d" % ctypes.get_last_error()
    info = EXTENDED_LIMIT()
    info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not K32.SetInformationJobObject(job, JOB_EXTENDED_LIMIT_INFORMATION, ctypes.byref(info), ctypes.sizeof(info)):
        err = ctypes.get_last_error()
        K32.CloseHandle(job)
        return None, "SetInformationJobObject failed: %d" % err
    return job, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--cap-bytes", type=int, help="a cap for the data folder, used if smaller than the spec's (RF3)")
    a = ap.parse_args()
    spec = json.load(open(a.spec, encoding="utf-8"))
    run_dir = os.path.abspath(spec["runDir"])
    os.makedirs(run_dir, exist_ok=False)
    with open(os.path.join(run_dir, "spec.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(redact(spec), f, indent=2)
        f.write("\n")
    exe = spec["exe"]
    rec = {"Run": spec["name"], "Spec": spec, "Executable": {"file": os.path.basename(exe), "sha256": file_sha256(exe)},
           "Command": [os.path.basename(exe)] + spec["args"],
           "Launcher": {f: file_sha256(os.path.join(HERE, f)) for f in TOOLS}, "LauncherFolder": HERE}
    t0_holder = [None]
    gate = make_gate(spec, t0_holder)
    rec["Containment"] = {"mode": "simulated (test)" if spec.get("gateSimulation") is not None else
                          "off (test)" if gate is None else "ppcr_c6b7d9_p1b_gate.py, checks that send nothing",
                          "everySeconds": GATE_EVERY}

    # T2: the extract folder of the .NET single-file bundle.
    bdir, why = bundle_dir(spec)
    if bdir is None:
        rec.update(Refused="T2: %s; the node was not started" % why, ExitCode=None, StartedUTC=None)
        write_record(run_dir, rec)
        print(json.dumps({"run": spec["name"], "refused": rec["Refused"]}))
        return EXIT_REFUSED_T2
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NETHERMIND_")}
    env["DOTNET_BUNDLE_EXTRACT_BASE_DIR"] = bdir
    rec["EnvironmentRemoved"] = sorted(k for k in os.environ if k.upper().startswith("NETHERMIND_"))
    rec["DotnetEnvironmentPresent"] = sorted(k for k in env if k.upper().startswith(("DOTNET_", "COMPLUS_", "CORECLR_")))
    rec["BundleExtract"] = {"DOTNET_BUNDLE_EXTRACT_BASE_DIR": bdir, "setBy": "the launcher (T2)",
                            "filesBefore": count_files(bdir)}

    # IC3: the gate must pass before the node starts.
    if gate is not None:
        g = gate()
        rec["Containment"]["beforeStart"] = g
        if not g["passed"]:
            rec.update(Refused="containment gate failed before the start; the node was not started", ExitCode=None,
                       StartedUTC=None)
            write_record(run_dir, rec)
            print(json.dumps({"run": spec["name"], "refused": rec["Refused"], "failures": g["failures"]}))
            return EXIT_REFUSED_GATE

    rpc = R.Rpc(spec["rpcUrl"], timeout=5)
    du = shutil.disk_usage(os.path.splitdrive(os.path.abspath(run_dir))[0] + "\\")
    rec["DiskFreeAtStart"] = du.free
    data_dir = spec.get("dataDir")
    spec_cap = spec.get("dataDirCapBytes")
    caps = [c for c in (spec_cap, a.cap_bytes) if c]
    cap = min(caps) if caps else None
    cap_from_total = bool(a.cap_bytes) and cap == a.cap_bytes and (not spec_cap or a.cap_bytes < spec_cap)
    floor = spec.get("freeFloorBytes", FREE_FLOOR)
    drive = os.path.splitdrive(os.path.abspath(data_dir or run_dir))[0] + "\\"
    rec["DataDirCapBytes"] = cap
    rec["DataDirCap"] = {"spec": spec_cap, "fromSequencer": a.cap_bytes, "used": cap, "fromTotalCap": cap_from_total}
    rec["FreeFloorBytes"] = floor
    rec["DataDirBefore"] = data_listing(data_dir)
    K32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    # A process inherits "ignore Ctrl+C" from its parent; clear it so that the node can receive the console Ctrl+C.
    rec["CtrlCProcessingEnabledForChild"] = bool(K32.SetConsoleCtrlHandler(None, False))
    job, job_err = make_job()
    si = subprocess.STARTUPINFO()
    si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 0
    fo = open(os.path.join(run_dir, "stdout.txt"), "wb")
    fe = open(os.path.join(run_dir, "stderr.txt"), "wb")
    t0 = time.time()
    t0_holder[0] = t0
    rec["StartedUTC"] = utc(t0)
    proc = subprocess.Popen([exe] + spec["args"], cwd=run_dir, env=env, stdin=subprocess.DEVNULL, stdout=fo,
                            stderr=fe, creationflags=subprocess.CREATE_NEW_CONSOLE, startupinfo=si)
    rec["Pid"] = proc.pid
    if job:
        assigned = bool(K32.AssignProcessToJobObject(job, wintypes.HANDLE(int(proc._handle))))
        rec["Job"] = {"killOnClose": True, "assigned": assigned,
                      "error": None if assigned else ctypes.get_last_error()}
    else:
        rec["Job"] = {"killOnClose": False, "assigned": False, "error": job_err}
    timeline, head, head_changed, rpc_up, reason = [], None, None, None, None
    peak_ws = peak_commit = 0
    tcp_seen, udp_seen, flagged, samples, last_net = set(), set(), set(), 0, 0
    gate_reads, gate_fail_first, gate_breach, last_gate = 0, 0, None, 0
    last_size, size_seen, killed_at_once = t0, None, None   # first size reading 5 s after the start
    target = spec.get("target")
    try:
        while True:
            now = time.time()
            if proc.poll() is not None:
                reason = "process exited by itself"
                break
            if gate is not None and now - last_gate >= GATE_EVERY:
                last_gate = now
                g = gate()
                gate_reads += 1
                if not g["passed"]:
                    gate_fail_first += 1
                    time.sleep(0.25)
                    g2 = gate()
                    gate_reads += 1
                    if not g2["passed"]:
                        proc.kill()
                        killed_at_once = "containment check failed during the run"
                        gate_breach = {"first": g, "confirmation": g2, "atSeconds": round(now - t0, 1)}
                        reason = "containment check failed during the run"
                        break
            m = memory(proc)
            if m:
                peak_ws, peak_commit = max(peak_ws, m[0]), max(peak_commit, m[1])
            if now - last_net >= NET_EVERY:
                last_net = now
                s = netstat_sample(proc.pid)
                samples += 1
                for loc, rem, state in s.get("tcp", []):
                    tcp_seen.add((loc, rem, state if unspecified(rem) else "connection"))
                    if not unspecified(rem) and not is_loopback(rem):
                        flagged.add("tcp %s -> %s %s" % (loc, rem, state))
                for loc, rem in s.get("udp", []):
                    udp_seen.add(loc)
            if now - last_size >= SIZE_EVERY:
                last_size = now
                if cap and data_dir:
                    size_seen = folder_bytes(data_dir)
                    if size_seen > cap:
                        reason = "data folder cap (%d bytes%s) passed: %d bytes" % (
                            cap, ", from the RF3 total cap" if cap_from_total else "", size_seen)
                        break
                free_seen = shutil.disk_usage(drive).free
                if free_seen < floor:
                    reason = "free disk space below the floor (%d bytes): %d bytes free" % (floor, free_seen)
                    break
            try:
                h = R.L.qty(rpc.call("eth_blockNumber"))
                if rpc_up is None:
                    rpc_up = now
                if h != head:
                    head, head_changed = h, now
                    timeline.append([round(now - t0, 1), h])
            except Exception:
                pass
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
    except KeyboardInterrupt:
        proc.kill()
        killed_at_once = "operator interrupt (Ctrl+C in the launcher's console)"
        reason = "operator interrupt"
        signal.signal(signal.SIGINT, signal.SIG_IGN)   # the node is gone; let the record be finished
    t_wait = time.time()
    rec["WaitEnded"] = {"reason": reason, "seconds": round(t_wait - t0, 1), "head": head,
                        "rpcUpAfterSeconds": round(rpc_up - t0, 1) if rpc_up else None}
    rec["HeadTimeline"] = timeline
    rec["RpcPollCalls"] = len(rpc.log)
    checks = []
    for c in spec.get("checks", []):
        out = os.path.join(run_dir, "check-%s.json" % c["name"])
        if killed_at_once or proc.poll() is not None or rpc_up is None:
            checks.append({"name": c["name"], "status": "SKIPPED",
                           "why": killed_at_once or "process not running or JSON-RPC never up"})
            continue
        try:
            res = R.run(spec["rpcUrl"], spec["expected"], c["checkpoints"], c.get("proofsAt", []), out)
            checks.append({"name": c["name"], "status": res["status"], "failures": len(res["failures"]),
                           "informational": bool(c.get("informational")), "file": os.path.basename(out)})
        except KeyboardInterrupt:
            proc.kill()
            killed_at_once = "operator interrupt (Ctrl+C in the launcher's console)"
            checks.append({"name": c["name"], "status": "SKIPPED", "why": killed_at_once})
    rec["Checks"] = checks
    # From here on the node is stopped and recorded: a Ctrl+C now would only cut the record short.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    stop = {"method": None}
    if killed_at_once:
        try:
            proc.wait(timeout=60)
        except subprocess.TimeoutExpired:
            pass
        stop.update(method="terminated at once: %s" % killed_at_once, forced=True)
    elif proc.poll() is None:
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
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            proc.kill()
            proc.wait(timeout=60)
            stop.update(method="console Ctrl+C, then terminated", forced=True)
    else:
        stop["method"] = "none needed: the process had exited"
    t_end = time.time()
    fo.close()
    fe.close()
    if job:
        K32.CloseHandle(job)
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
    cont = rec["Containment"]
    cont.update(readingsDuringRun=gate_reads, firstReadingsFailed=gate_fail_first, breach=gate_breach)
    if gate is not None:
        cont["afterStop"] = gate()
    rec["DataDirBytes"] = folder_bytes(data_dir) if data_dir and os.path.isdir(data_dir) else None
    rec["DataDirLastSizeReading"] = size_seen
    rec["DataDirAfter"] = data_listing(data_dir)
    rec["BundleExtract"]["filesAfter"] = count_files(bdir)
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
    write_record(run_dir, rec)
    print(json.dumps({"run": spec["name"], "wait": rec["WaitEnded"], "checks": checks, "stop": stop,
                      "exitCode": proc.returncode, "peakWorkingSet": peak_ws, "dataDirBytes": rec["DataDirBytes"],
                      "nonLoopbackRemotes": sorted(flagged), "containmentBreach": bool(gate_breach)}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
