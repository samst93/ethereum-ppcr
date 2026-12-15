"""C6B7D9 pilot P1, plan revision 3: a second network watcher, run beside the launcher's own 4-second sampling.

Every --interval seconds (default 0.25) it reads the IPv4 and IPv6 TCP connection tables, and once a second the
UDP endpoint tables, through the read-only Windows calls GetExtendedTcpTable and GetExtendedUdpTable. It watches
every process whose full image path is --exe (or, for its test, the one process --pid).

Findings (the first one also writes --stop-file, which the sequencer reads before every run):
  1. "open connection": a TCP entry owned by the node, in any state, whose remote address is not loopback;
  2. "closed connection on a node port": an entry with no owner (as Windows shows TIME_WAIT), on a local address
     and port the node was seen to use outside LISTEN, whose remote address is not loopback;
  3. "lookup service": a new entry, owned by the node or by no one, whose remote address is one of --known.
Entries owned by other programs are ignored and never recorded. This computer's own addresses are written as
<own-address>, remote addresses that are not public as <non-global-address>, public remote addresses in full.

Writes, in --out (a new folder), netwatch_events.jsonl (one JSON object per line, flushed as written) and, at the
end, netwatch_summary.json. --heartbeat is rewritten about once a second after a successful reading. The watcher
ends when --until-file exists or after --max-seconds.

Usage: python -I ppcr_c6b7d9_pilot_netwatch.py (--exe PATH | --pid N) --out NEW_DIR --stop-file PATH
           --until-file PATH --heartbeat PATH [--known ADDR ...] [--interval 0.25] [--max-seconds 7200]
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import ipaddress
import json
import os
import socket
import struct
import sys
import time

AF_INET, AF_INET6 = 2, 23
TCP_TABLE_OWNER_PID_ALL, UDP_TABLE_OWNER_PID = 5, 1
ERROR_INSUFFICIENT_BUFFER = 122
STATES = {1: "CLOSED", 2: "LISTEN", 3: "SYN_SENT", 4: "SYN_RCVD", 5: "ESTABLISHED", 6: "FIN_WAIT1", 7: "FIN_WAIT2",
          8: "CLOSE_WAIT", 9: "CLOSING", 10: "LAST_ACK", 11: "TIME_WAIT", 12: "DELETE_TCB"}
LIST_LIMIT = 200   # loopback entries listed individually; the rest are counted
GAP_NOTE = 1.0     # a gap between two readings longer than this many seconds is written as an event
LIMITS = ["UDP sends are not visible in these tables; only bound UDP endpoints are.",
          "DNS lookups are made by the Windows DNS Client service, so they are not attributed to the node.",
          "A connection to an address outside --known that opens and closes between two readings can be missed.",
          "The lookup services could answer from addresses other than those in --known."]

_ip = ctypes.WinDLL("iphlpapi")
_k32 = ctypes.WinDLL("kernel32", use_last_error=True)
for _fn in (_ip.GetExtendedTcpTable, _ip.GetExtendedUdpTable):
    _fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD), wt.BOOL, wt.ULONG, ctypes.c_int, wt.ULONG]
    _fn.restype = wt.DWORD


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", ctypes.c_wchar * 260)]


_k32.CreateToolhelp32Snapshot.argtypes = [wt.DWORD, wt.DWORD]
_k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
for _fn in (_k32.Process32FirstW, _k32.Process32NextW):
    _fn.argtypes = [wt.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    _fn.restype = wt.BOOL
_k32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
_k32.OpenProcess.restype = wt.HANDLE
_k32.QueryFullProcessImageNameW.argtypes = [wt.HANDLE, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
_k32.QueryFullProcessImageNameW.restype = wt.BOOL
_k32.CloseHandle.argtypes = [wt.HANDLE]
_k32.CloseHandle.restype = wt.BOOL
INVALID_HANDLE = ctypes.c_void_p(-1).value


def _table(fn, af, cls, size_of_row, fmt):
    size = wt.DWORD(1 << 16)
    for _ in range(10):
        buf = ctypes.create_string_buffer(size.value)
        r = fn(buf, ctypes.byref(size), False, af, cls, 0)
        if r == 0:
            raw = buf.raw
            n = struct.unpack_from("<I", raw, 0)[0]
            if 4 + n * size_of_row > len(raw):
                raise OSError("table shorter than its entry count")
            return [struct.unpack_from(fmt, raw, 4 + i * size_of_row) for i in range(n)]
        if r != ERROR_INSUFFICIENT_BUFFER:
            raise OSError("table call failed with code %d" % r)
        size = wt.DWORD(size.value + 4096)
    raise OSError("table kept growing")


def _port(v):
    return ((v & 0xFF) << 8) | ((v >> 8) & 0xFF)   # the low 16 bits hold the port in network byte order


def tcp_rows():
    """(proto, local address, local port, remote address, remote port, state, owning PID) for every TCP entry."""
    out = []
    for st, la, lp, ra, rp, pid in _table(_ip.GetExtendedTcpTable, AF_INET, TCP_TABLE_OWNER_PID_ALL, 24, "<I4sI4sII"):
        out.append(("tcp4", ipaddress.IPv4Address(la), _port(lp), ipaddress.IPv4Address(ra), _port(rp),
                    STATES.get(st, str(st)), pid))
    for la, _ls, lp, ra, _rs, rp, st, pid in _table(_ip.GetExtendedTcpTable, AF_INET6, TCP_TABLE_OWNER_PID_ALL, 56,
                                                    "<16sII16sIIII"):
        out.append(("tcp6", ipaddress.IPv6Address(la), _port(lp), ipaddress.IPv6Address(ra), _port(rp),
                    STATES.get(st, str(st)), pid))
    return out


def udp_rows():
    """(proto, local address, local port, owning PID) for every bound UDP endpoint."""
    out = []
    for la, lp, pid in _table(_ip.GetExtendedUdpTable, AF_INET, UDP_TABLE_OWNER_PID, 12, "<4sII"):
        out.append(("udp4", ipaddress.IPv4Address(la), _port(lp), pid))
    for la, _ls, lp, pid in _table(_ip.GetExtendedUdpTable, AF_INET6, UDP_TABLE_OWNER_PID, 28, "<16sIII"):
        out.append(("udp6", ipaddress.IPv6Address(la), _port(lp), pid))
    return out


def processes():
    """{pid: executable file name} of every running process."""
    snap = _k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == INVALID_HANDLE:
        raise OSError("process snapshot failed: %d" % ctypes.get_last_error())
    out = {}
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = _k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out[e.th32ProcessID] = e.szExeFile
            ok = _k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        _k32.CloseHandle(snap)
    return out


def image_path(pid):
    h = _k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return None
    try:
        buf = ctypes.create_unicode_buffer(32768)
        n = wt.DWORD(len(buf))
        return buf.value if _k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else None
    finally:
        _k32.CloseHandle(h)


def norm(p):
    return os.path.normcase(os.path.abspath(p))


def find_pids(exe, cache=None):
    """PIDs of running processes whose full image path is exe. cache ({pid: path}) is kept between calls."""
    want, base = norm(exe), os.path.basename(exe).lower()
    cache = {} if cache is None else cache
    procs = processes()
    for pid in [p for p in cache if p not in procs]:
        del cache[pid]
    found = set()
    for pid, name in procs.items():
        if name.lower() != base:
            continue
        if pid not in cache:
            cache[pid] = image_path(pid)
        if cache[pid] and norm(cache[pid]) == want:
            found.add(pid)
    return found


def own_addresses():
    """This computer's own addresses other than loopback, used only to write them as <own-address>."""
    out = set()
    for fam in (socket.AF_INET, socket.AF_INET6):
        try:
            for info in socket.getaddrinfo(socket.gethostname(), None, fam):
                out.add(ipaddress.ip_address(info[4][0].split("%")[0]))
        except (OSError, ValueError):
            pass
    return {a for a in out if not a.is_loopback}


def _hp(a, p):
    return ("[%s]:%d" if a.version == 6 else "%s:%d") % (a, p)


class Watcher:
    """The watcher's rules, applied to one reading at a time (kept apart from the Windows calls for testing)."""

    def __init__(self, known=(), own=()):
        self.known = {ipaddress.ip_address(k) for k in known}
        self.own = set(own)
        self.pids = {}        # pid -> {"firstSeenS", "lastSeenS"}
        self.ports = set()    # (proto, local address, local port) the node used outside LISTEN
        self.seen = set()     # entries already recorded (the whole row, so each new state is recorded once)
        self.udp_seen = set()
        self.baseline = None  # entries with no owner to a --known address at the first reading
        self.findings = []
        self.listeners = set()
        self.counts = {"entriesRecorded": 0, "loopbackEntries": 0, "loopbackEntriesListed": 0,
                       "closedEntriesFollowed": 0, "udpEndpoints": 0}

    def local(self, a, p):
        if a.is_loopback or a.is_unspecified:
            return _hp(a, p)
        self.own.add(a)
        return "<own-address>:%d" % p

    def remote(self, a, p):
        if a in self.own:
            return "<own-address>:%d" % p
        if a.is_loopback or a.is_unspecified or a.is_global:
            return _hp(a, p)
        return "<non-global-address>:%d" % p

    def step(self, t, alive, tcp, udp=None):
        """Apply the rules to one reading. t: seconds since the start; alive: the node's PIDs now running."""
        ev = []
        for pid in sorted(alive):
            if pid not in self.pids:
                self.pids[pid] = {"firstSeenS": round(t, 2)}
                ev.append({"kind": "process", "event": "seen", "pid": pid})
            self.pids[pid]["lastSeenS"] = round(t, 2)
        if self.baseline is None:
            self.baseline = {r for r in tcp if r[6] == 0 and r[3] in self.known}
        for proto, la, lp, ra, rp, state, pid in tcp:
            if pid in alive and state != "LISTEN":
                self.ports.add((proto, la, lp))
        for r in tcp:
            proto, la, lp, ra, rp, state, pid = r
            owned = pid in alive
            followed = pid == 0 and (proto, la, lp) in self.ports
            known = ra in self.known and (owned or pid == 0) and r not in self.baseline
            if not (owned or followed or known) or r in self.seen:
                continue
            self.seen.add(r)
            rclass = "none" if ra.is_unspecified else "loopback" if ra.is_loopback else "non-loopback"
            item = {"kind": "entry", "pid": pid, "entry": "%s %s -> %s %s" % (proto, self.local(la, lp), self.remote(ra, rp), state),
                    "remote": rclass, "how": "owned" if owned else "closed, on a node port" if followed else "no owner"}
            self.counts["entriesRecorded"] += 1
            if followed:
                self.counts["closedEntriesFollowed"] += 1
            if owned and state == "LISTEN":
                self.listeners.add("%s %s" % (proto, self.local(la, lp)))
            rules = []
            if owned and rclass == "non-loopback":
                rules.append("open connection")
            if followed and rclass == "non-loopback":
                rules.append("closed connection on a node port")
            if known:
                rules.append("lookup service")
            if rules:
                item.update(kind="finding", rules=rules)
                self.findings.append(item)
                ev.append(item)
            else:
                self.counts["loopbackEntries"] += 1
                if self.counts["loopbackEntriesListed"] < LIST_LIMIT:
                    self.counts["loopbackEntriesListed"] += 1
                    ev.append(item)
        for proto, la, lp, pid in udp or []:
            if pid in alive and (proto, la, lp) not in self.udp_seen:
                self.udp_seen.add((proto, la, lp))
                self.counts["udpEndpoints"] += 1
                bound = "loopback" if la.is_loopback else "wildcard" if la.is_unspecified else "own-address"
                ev.append({"kind": "udp", "pid": pid, "endpoint": "%s %s" % (proto, self.local(la, lp)), "bound": bound})
        return ev


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def stats(xs):
    if not xs:
        return None
    s = sorted(xs)
    return {"mean": round(sum(s) / len(s), 4), "p99": round(s[min(len(s) - 1, int(len(s) * 0.99))], 4),
            "max": round(s[-1], 4)}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--exe")
    g.add_argument("--pid", type=int)
    for x in ("--out", "--stop-file", "--until-file", "--heartbeat"):
        ap.add_argument(x, required=True)
    ap.add_argument("--known", nargs="*", default=[])
    ap.add_argument("--interval", type=float, default=0.25)
    ap.add_argument("--max-seconds", type=float, default=7200)
    a = ap.parse_args()
    for p in (a.stop_file, a.until_file):
        if os.path.exists(p):
            print("refusing to start: %s already exists" % os.path.basename(p), file=sys.stderr)
            return 1
    os.makedirs(a.out, exist_ok=False)
    w = Watcher(a.known, own_addresses())
    t0, start = time.monotonic(), time.time()
    cache, readings, errors, gaps, durations = {}, 0, 0, [], []
    last_start = last_udp = last_hb = None
    stop_written, reason = False, None
    with open(os.path.join(a.out, "netwatch_events.jsonl"), "x", encoding="utf-8", newline="\n") as evf:
        def emit(e):
            e.update(utc=utc(), epoch=round(time.time(), 3), s=round(time.monotonic() - t0, 3))
            evf.write(json.dumps(e) + "\n")
            evf.flush()

        emit({"kind": "start", "mode": "exe" if a.exe else "pid", "target": os.path.basename(a.exe) if a.exe else a.pid,
              "known": a.known, "intervalSeconds": a.interval})
        while True:
            if os.path.exists(a.until_file):
                reason = "until-file present"
                break
            p0 = time.monotonic()
            t = p0 - t0
            if t > a.max_seconds:
                reason = "max-seconds reached"
                break
            try:
                alive = find_pids(a.exe, cache) if a.exe else ({a.pid} if a.pid in processes() else set())
                tcp = tcp_rows()
                udp = None
                if last_udp is None or t - last_udp >= 1.0:
                    udp, last_udp = udp_rows(), t
                evs = w.step(t, alive, tcp, udp)
            except OSError as e:
                errors += 1
                emit({"kind": "error", "error": str(e)})
                time.sleep(a.interval)
                continue
            for e in evs:
                emit(e)
            if w.findings and not stop_written:
                with open(a.stop_file, "x", encoding="utf-8", newline="\n") as f:
                    json.dump({"netwatch": "finding", "first": w.findings[0]}, f)
                    f.write("\n")
                stop_written = True
                emit({"kind": "stop-file", "file": os.path.basename(a.stop_file)})
            if last_start is not None:
                gaps.append(p0 - last_start)
                if gaps[-1] > GAP_NOTE:
                    emit({"kind": "gap", "seconds": round(gaps[-1], 3)})
            last_start = p0
            readings += 1
            durations.append(time.monotonic() - p0)
            if last_hb is None or p0 - last_hb >= 1.0:
                tmp = a.heartbeat + ".tmp"
                with open(tmp, "w", encoding="utf-8", newline="\n") as f:
                    f.write("%s readings=%d\n" % (utc(), readings))
                os.replace(tmp, a.heartbeat)
                last_hb = p0
            time.sleep(max(0.0, a.interval - (time.monotonic() - p0)))
        emit({"kind": "end", "reason": reason})
    summary = {"Stage": "C6B7D9 pilot P1 (Nethermind), second network watcher (plan revision 3)",
               "Tool": os.path.basename(__file__), "Python": sys.version.split()[0],
               "StartedUTC": utc(start), "FinishedUTC": utc(), "Seconds": round(time.monotonic() - t0, 1),
               "Mode": "exe" if a.exe else "pid", "Target": os.path.basename(a.exe) if a.exe else a.pid,
               "Known": a.known, "IntervalSeconds": a.interval, "Readings": readings, "Errors": errors,
               "GapSeconds": stats(gaps), "ReadingSeconds": stats(durations),
               "Processes": {str(k): v for k, v in sorted(w.pids.items())}, "Counts": w.counts,
               "Listeners": sorted(w.listeners), "Findings": len(w.findings),
               "FirstFinding": w.findings[0] if w.findings else None, "StopFileWritten": stop_written,
               "EndReason": reason, "Limits": LIMITS, "Status": "FINDINGS" if w.findings else "NO_FINDINGS"}
    with open(os.path.join(a.out, "netwatch_summary.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")
    print(summary["Status"], "readings", readings, "errors", errors, "findings", len(w.findings),
          "max gap", (summary["GapSeconds"] or {}).get("max"), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
