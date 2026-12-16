"""C6B7D9 RF4, tool-v4: one run of the node, from its start to its exit.

From tool-v3's launcher:
- the node runs in its own hidden console and in a Windows job object that terminates it if the runner ends in any way;
- new for RF4: the program is created suspended. It runs only once it is in that job object, and a last check has passed;
- NETHERMIND_* variables are removed from its environment, and the launcher sets DOTNET_BUNDLE_EXTRACT_BASE_DIR
  itself, or refuses to start it (T2);
- it is stopped with a console Ctrl+C, sent by tool-v3's unchanged helper, and terminated only at its deadline.

New for RF4: the import is followed in the node's own log, because JSON-RPC starts only after an import ends. Each
"Era import N / M" line counts the blocks imported in this run, so block = first block - 1 + N. Every line is kept in
progress.jsonl with the node's own time, and an archive ends at the first line at or past its last block (CL-9).
"""
import ctypes
import os
import re
import subprocess
import sys
import threading
import time
from ctypes import wintypes as w

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_rf4_common as C  # noqa: E402

CTRLC = os.path.join(HERE, "ppcr_c6b7d9_pilot_ctrlc.py")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
STAMP = r"(\d{1,2} [A-Z][a-z]{2} \d{2}:\d{2}:\d{2})"
PROGRESS = re.compile(STAMP + r".*?Era import\s+([\d,]+)\s*/\s*([\d,]+)")
IMPORT_FAILED = re.compile(r"The import failed with the message:\s*(.*)")
LOG_PATTERNS = {"network": r"external ip|ipify|ethstats|upnp|\bnat\b|unreachable|no such host|socketexception",
                "exception": r"exception", "invalid": r"invalid|mismatch", "warn": r"\bwarn", "era": r"era\b.*(import|store)",
                "shutdown": r"shut ?down|disposing"}


class StartRefused(Exception):
    """The node did not run: rule T2 was not met, Windows refused the program, or the last check called the start off."""

    def __init__(self, why, called_off=False, ended=True):
        super().__init__(why)
        self.called_off, self.ended = called_off, ended        # ended: the suspended program is known to be gone


class THREADENTRY32(ctypes.Structure):
    _fields_ = [("dwSize", w.DWORD), ("cntUsage", w.DWORD), ("th32ThreadID", w.DWORD), ("th32OwnerProcessID", w.DWORD),
                ("tpBasePri", w.LONG), ("tpDeltaPri", w.LONG), ("dwFlags", w.DWORD)]


class BASIC_LIMIT(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64), ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", w.DWORD), ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t), ("ActiveProcessLimit", w.DWORD),
                ("Affinity", ctypes.c_size_t), ("PriorityClass", w.DWORD), ("SchedulingClass", w.DWORD)]


class EXTENDED_LIMIT(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", BASIC_LIMIT), ("IoInfo", ctypes.c_uint64 * 6),
                ("ProcessMemoryLimit", ctypes.c_size_t), ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t), ("PeakJobMemoryUsed", ctypes.c_size_t)]


K = ctypes.WinDLL("kernel32", use_last_error=True)
K.CreateJobObjectW.argtypes, K.CreateJobObjectW.restype = [ctypes.c_void_p, w.LPCWSTR], w.HANDLE
K.SetInformationJobObject.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
K.SetInformationJobObject.restype = w.BOOL
K.AssignProcessToJobObject.argtypes, K.AssignProcessToJobObject.restype = [w.HANDLE, w.HANDLE], w.BOOL
K.CloseHandle.argtypes, K.CloseHandle.restype = [w.HANDLE], w.BOOL
K.SetConsoleCtrlHandler.argtypes = [ctypes.c_void_p, w.BOOL]


K.CreateToolhelp32Snapshot.argtypes, K.CreateToolhelp32Snapshot.restype = [w.DWORD, w.DWORD], w.HANDLE
K.Thread32First.argtypes = K.Thread32Next.argtypes = [w.HANDLE, ctypes.POINTER(THREADENTRY32)]
K.OpenThread.argtypes, K.OpenThread.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
K.ResumeThread.argtypes, K.ResumeThread.restype = [w.HANDLE], w.DWORD
CREATE_SUSPENDED, TH32CS_SNAPTHREAD, THREAD_SUSPEND_RESUME = 0x4, 0x4, 0x2


def let_run(pid):
    """Resume a program created suspended. Returns None, or why it could not be done."""
    snap = K.CreateToolhelp32Snapshot(TH32CS_SNAPTHREAD, 0)
    if snap in (None, w.HANDLE(-1).value):
        return "its thread could not be found (code %d)" % ctypes.get_last_error()
    ids, e = [], THREADENTRY32()
    e.dwSize = ctypes.sizeof(e)
    try:
        more = K.Thread32First(snap, ctypes.byref(e))
        while more:
            if e.th32OwnerProcessID == pid:
                ids.append(e.th32ThreadID)
            more = K.Thread32Next(snap, ctypes.byref(e))
    finally:
        K.CloseHandle(snap)
    if len(ids) != 1:
        return "it has %d threads, not one" % len(ids)
    h = K.OpenThread(THREAD_SUSPEND_RESUME, False, ids[0])
    if not h:
        return "its thread could not be opened (code %d)" % ctypes.get_last_error()
    try:
        before = K.ResumeThread(h)
    finally:
        K.CloseHandle(h)
    return None if before == 1 else "its thread was not resumed (%d)" % before


def kill_on_close_job():
    job = K.CreateJobObjectW(None, None)
    if not job:
        raise OSError("CreateJobObject failed (code %d)" % ctypes.get_last_error())
    info = EXTENDED_LIMIT()
    info.BasicLimitInformation.LimitFlags = 0x2000      # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not K.SetInformationJobObject(job, 9, ctypes.byref(info), ctypes.sizeof(info)):
        raise OSError("SetInformationJobObject failed (code %d)" % ctypes.get_last_error())
    return job


def node_epoch(stamp, now):
    """The node prints its local time without a year: the year that puts it nearest to now."""
    best = None
    year = time.localtime(now).tm_year
    for y in (year, year - 1, year + 1):
        try:
            t = time.mktime(time.strptime("%d %s" % (y, stamp), "%Y %d %b %H:%M:%S"))
        except ValueError:
            continue
        if best is None or abs(t - now) < abs(best - now):
            best = t
    return best


def bundle_dir_problem(d):
    """T2: the .NET extraction folder must be an absolute, writable path."""
    if not d or not os.path.isabs(d):
        return "the .NET extraction folder is not an absolute path"
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".write-test-%d" % os.getpid())
        with open(probe, "x") as f:
            f.write("t")
        os.remove(probe)
    except OSError as e:
        return "the .NET extraction folder cannot be written: %r" % e
    return None


class NodeRun:
    def __init__(self, name, exe, args, run_dir, bundle_dir, lim, monitor, first_block=None, target=None, cwd=None):
        os.makedirs(run_dir, exist_ok=False)
        self.name, self.exe, self.args, self.run_dir, self.lim, self.mon = name, exe, args, run_dir, lim, monitor
        self.bundle_dir, self.cwd = bundle_dir, cwd or run_dir
        self.first_block, self.target = first_block, target
        self.proc = self.job = self.helper = None
        self.t_start = self.t_exit = None
        self.stop = None
        self.forced = None
        self.progress_n, self.progress_total, self.progress_seen = 0, None, None
        self.first_progress = self.last_progress = None
        self.import_done = None
        self.import_error = None
        self.last_block = None if first_block is None else first_block - 1
        self.archive_ends = {}
        self.next_archive = None if first_block is None else C.archive_of(first_block, lim)
        self.partial = b""
        self.problems = []
        self.lock = threading.Lock()                    # the gate's thread may ask for a stop as well as the main loop

    # ------------------------------------------------------------------------------------- start and log

    def start(self, last_check=None):
        """Create the program suspended, put it in its job object, ask last_check() once more, and only then let it run.
        last_check returns None or why the start is off. It is asked with the monitor's lock held, so that no containment
        failure can slip in between its answer and the start."""
        why = bundle_dir_problem(self.bundle_dir)
        if why:
            raise StartRefused("T2: %s" % why)
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith("NETHERMIND_")}
        env["DOTNET_BUNDLE_EXTRACT_BASE_DIR"] = self.bundle_dir
        K.SetConsoleCtrlHandler(None, False)            # a child would inherit "ignore Ctrl+C"
        self.job = kill_on_close_job()
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        self.fo = open(os.path.join(self.run_dir, "stdout.txt"), "wb")
        self.fe = open(os.path.join(self.run_dir, "stderr.txt"), "wb")
        self.progress = C.JsonLines(os.path.join(self.run_dir, "progress.jsonl")) if self.first_block is not None else None
        created = time.time()
        try:
            proc = subprocess.Popen([self.exe] + self.args, cwd=self.cwd, env=env, stdin=subprocess.DEVNULL, stdout=self.fo,
                                    stderr=self.fe, creationflags=subprocess.CREATE_NEW_CONSOLE | CREATE_SUSPENDED, startupinfo=si)
        except OSError as e:                            # for example code 4551: blocked by an application control policy
            self._call_off(None, "Windows refused it: %s" % e, code=getattr(e, "winerror", None))
        if not K.AssignProcessToJobObject(self.job, w.HANDLE(int(proc._handle))):
            self._call_off(proc, "it could not be put in the job object that ends it with the runner (code %d)" % ctypes.get_last_error())
        try:
            with self.mon.lock:
                off = last_check() if last_check else None
                why = off or let_run(proc.pid)
                if why is None:
                    self.proc, self.t_start = proc, time.time()
        except Exception as e:
            self._call_off(proc, "the last check could not be made: %r" % e)
        if why is not None:
            self._call_off(proc, why, called_off=bool(off))
        self.mon.attach(int(self.proc._handle), self.name)
        self.mon.event("processStart", run=self.name, pid=self.proc.pid, at=round(self.t_start, 3), created=round(created, 3))
        self.tail = open(os.path.join(self.run_dir, "stdout.txt"), "rb")

    def _call_off(self, proc, why, called_off=False, code=None):
        """The program never ran. End it, make sure that it is gone, close what was opened, and say why."""
        ended = True
        if proc is not None:
            proc.kill()
            try:
                proc.wait(timeout=15)
            except subprocess.TimeoutExpired:
                ended = False
        for f in (self.fo, self.fe, self.progress):
            if f:
                f.close()
        K.CloseHandle(self.job)
        self.job = None
        self.mon.event("startRefused", run=self.name, code=code, why=why[:300], calledOff=called_off, ended=ended)
        raise StartRefused(why if ended else why + ". The program could not be ended", called_off, ended) from None

    def _lines(self):
        data = self.partial + self.tail.read()
        parts = data.split(b"\n")
        self.partial = parts.pop()
        return [ANSI.sub("", p.decode("utf-8", "replace")).strip() for p in parts]

    def poll(self, now):
        """Read what the node has printed since the last call."""
        for text in self._lines():
            m = PROGRESS.search(text)
            if m and self.first_block is not None:
                self._progress(now, m)
                continue
            f = IMPORT_FAILED.search(text)
            if f and self.import_error is None:
                self.import_error = {"seen": round(now, 3), "message": f.group(1).strip()}
                self.mon.event("importError", run=self.name, message=self.import_error["message"][:300])

    def _progress(self, now, m):
        n, total = (int(x.replace(",", "")) for x in m.groups()[1:])
        t = node_epoch(m.group(1), now)
        block = self.first_block - 1 + n
        self.progress.write({"t": t, "seen": round(now, 3), "n": n, "of": total, "block": block})
        if self.progress_total is None:
            self.progress_total = total
            if self.target is not None and total != self.target - self.first_block + 1:
                self.problems.append("the node counts to %d blocks, not %d" % (total, self.target - self.first_block + 1))
        if self.first_progress is None:
            self.first_progress = {"t": t, "seen": round(now, 3), "block": block}
            self.progress_seen = now                    # a first line may count 0 blocks
            self.mon.event("firstProgress", run=self.name, block=block)
        if n > self.progress_n:                         # only a higher count is progress (SC5)
            self.progress_n, self.progress_seen = n, now
            self.last_block = block
        self.last_progress = {"t": t, "seen": round(now, 3), "block": block}
        while self.next_archive <= self.lim["lastArchive"] and block >= C.archive_end(self.next_archive, self.lim):
            self.archive_ends[self.next_archive] = {"t": t, "seen": round(now, 3), "block": block}
            self.next_archive += 1
        if n >= total and self.import_done is None:
            self.import_done = {"t": t, "seen": round(now, 3), "block": block}
            self.mon.event("importDone", run=self.name, block=block)

    # ---------------------------------------------------------------------------------------------- stop

    def request_stop(self, ids, why, force, now):
        """Send a console Ctrl+C and set the forced deadline; a stop in progress only gets an earlier deadline."""
        with self.lock:
            self._request_stop(ids, why, force, now)

    def _request_stop(self, ids, why, force, now):
        deadline = now + force
        if self.stop is None:
            self.stop = {"ids": ids, "why": why, "requested": round(now, 3), "forceAt": round(deadline, 3), "also": []}
            self.mon.event("stopRequested", run=self.name, ids=ids, why=why, forceSeconds=force)
            self.helper = subprocess.Popen([sys.executable, "-I", CTRLC, str(self.proc.pid)], stdout=subprocess.PIPE,
                                           stderr=subprocess.STDOUT, creationflags=subprocess.DETACHED_PROCESS)
        else:
            new = [i for i in ids if i not in self.stop["ids"] and i not in [x["id"] for x in self.stop["also"]]]
            for i in new:
                self.stop["also"].append({"id": i, "why": why, "at": round(now, 3)})
            if deadline < self.stop["forceAt"]:
                self.stop["forceAt"] = round(deadline, 3)
                self.mon.event("stopDeadlineShortened", run=self.name, ids=ids, forceSeconds=force)

    def kill(self, why, now):
        self.forced = {"why": why, "at": round(now, 3)}
        self.mon.event("forcedStop", run=self.name, why=why)
        self.proc.kill()

    def tick(self, now, limit_at=None):
        """Apply deadlines and note the exit. Returns True once the node has exited."""
        if self.proc.poll() is None:
            if self.stop and now >= self.stop["forceAt"] and self.forced is None:
                self.kill("the forced deadline of %s" % ", ".join(self.stop["ids"]), now)
            elif limit_at is not None and now >= limit_at and self.forced is None:
                self.kill("the session's time limit", now)
            return False
        self._finish(now)
        return True

    def _finish(self, now):
        if self.t_exit is not None:
            return
        self.t_exit = now
        self.mon.detach()
        self.fo.close()
        self.fe.close()
        self.poll(now)
        if self.partial:
            text = ANSI.sub("", self.partial.decode("utf-8", "replace"))
            m = PROGRESS.search(text)
            if m and self.first_block is not None:
                self._progress(now, m)
            self.partial = b""
        self.tail.close()
        if self.progress:
            self.progress.close()
        if self.helper:
            try:
                out, _ = self.helper.communicate(timeout=10)
                self.stop["helper"] = {"exitCode": self.helper.returncode, "output": out.decode("utf-8", "replace").strip()[:300]}
            except subprocess.TimeoutExpired:
                self.helper.kill()
                self.stop["helper"] = {"exitCode": None, "output": "the helper did not end"}
        if self.job:
            K.CloseHandle(self.job)
            self.job = None
        self.mon.event("exit", run=self.name, exitCode=self.proc.returncode)

    def record(self):
        text = os.path.join(self.run_dir, "stdout.txt")
        counts = {k: 0 for k in LOG_PATTERNS}
        first = {k: [] for k in LOG_PATTERNS}
        rx = {k: re.compile(p, re.I) for k, p in LOG_PATTERNS.items()}
        with open(text, encoding="utf-8", errors="replace") as f:
            for line in f:
                line = ANSI.sub("", line)
                for k, r in rx.items():
                    if r.search(line):
                        counts[k] += 1
                        if len(first[k]) < 10:
                            first[k].append(line.strip()[:300])
        return {"name": self.name, "exe": os.path.basename(self.exe), "args": self.args, "pid": self.proc.pid if self.proc else None,
                "firstBlock": self.first_block, "target": self.target, "startEpoch": round(self.t_start, 3),
                "startUTC": C.utc(self.t_start), "exitEpoch": None if self.t_exit is None else round(self.t_exit, 3),
                "exitCode": None if self.proc is None else self.proc.returncode, "firstProgress": self.first_progress,
                "lastProgress": self.last_progress, "lastBlock": self.last_block, "importDone": self.import_done,
                "importError": self.import_error, "archiveEnds": {str(k): v for k, v in self.archive_ends.items()},
                "stop": self.stop, "forced": self.forced, "problems": self.problems, "bundleExtractDir": self.bundle_dir,
                "stdoutBytes": os.path.getsize(text), "stderrBytes": os.path.getsize(os.path.join(self.run_dir, "stderr.txt")),
                "logCounts": counts, "logFirst": first}
