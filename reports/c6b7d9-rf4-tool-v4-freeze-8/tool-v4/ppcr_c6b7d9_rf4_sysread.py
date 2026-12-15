"""C6B7D9 RF4, tool-v4: the Windows readings plan R4 section 6 asks for, through ctypes and the standard library only.

Every function either returns a reading or raises ReadingError; nothing guesses (CL-8). They need no administrator
rights, and change nothing on the computer.
"""
import ctypes
import os
import shutil
import winreg
from ctypes import wintypes as w

K = ctypes.WinDLL("kernel32", use_last_error=True)
ARENA_PREFIXES = ("arena_", "small_arena_")


class ReadingError(Exception):
    pass


class MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [("dwLength", w.DWORD), ("dwMemoryLoad", w.DWORD)] + [(n, ctypes.c_uint64) for n in (
        "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile", "ullTotalVirtual",
        "ullAvailVirtual", "ullAvailExtendedVirtual")]


class PERFORMANCE_INFORMATION(ctypes.Structure):
    _fields_ = [("cb", w.DWORD)] + [(n, ctypes.c_size_t) for n in (
        "CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal", "PhysicalAvailable", "SystemCache",
        "KernelTotal", "KernelPaged", "KernelNonpaged", "PageSize")] + [(n, w.DWORD) for n in (
            "HandleCount", "ProcessCount", "ThreadCount")]


class PMC_EX(ctypes.Structure):
    _fields_ = [("cb", w.DWORD), ("PageFaultCount", w.DWORD)] + [(n, ctypes.c_size_t) for n in (
        "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
        "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage", "PrivateUsage")]


class IO_COUNTERS(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                                                "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte), ("BatteryLifePercent", ctypes.c_ubyte),
                ("SystemStatusFlag", ctypes.c_ubyte), ("BatteryLifeTime", w.DWORD), ("BatteryFullLifeTime", w.DWORD)]


class FILETIME(ctypes.Structure):
    _fields_ = [("lo", w.DWORD), ("hi", w.DWORD)]

    def value(self):
        return (self.hi << 32) | self.lo


K.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MEMORYSTATUSEX)]
K.K32GetPerformanceInfo.argtypes = [ctypes.POINTER(PERFORMANCE_INFORMATION), w.DWORD]
K.K32GetProcessMemoryInfo.argtypes = [w.HANDLE, ctypes.POINTER(PMC_EX), w.DWORD]
K.GetProcessIoCounters.argtypes = [w.HANDLE, ctypes.POINTER(IO_COUNTERS)]
K.GetProcessTimes.argtypes = [w.HANDLE] + [ctypes.POINTER(FILETIME)] * 4
K.GetSystemTimes.argtypes = [ctypes.POINTER(FILETIME)] * 3
K.GetSystemPowerStatus.argtypes = [ctypes.POINTER(SYSTEM_POWER_STATUS)]
K.GetCompressedFileSizeW.argtypes = [w.LPCWSTR, ctypes.POINTER(w.DWORD)]
K.GetCompressedFileSizeW.restype = w.DWORD
for _f in (K.GlobalMemoryStatusEx, K.K32GetPerformanceInfo, K.K32GetProcessMemoryInfo, K.GetProcessIoCounters,
           K.GetProcessTimes, K.GetSystemTimes, K.GetSystemPowerStatus):
    _f.restype = w.BOOL


def _err(name):
    raise ReadingError("%s failed (code %d)" % (name, ctypes.get_last_error()))


def memory():
    """Available physical memory, and the commit charge, its limit and their ratio, from one moment."""
    m = MEMORYSTATUSEX()
    m.dwLength = ctypes.sizeof(m)
    if not K.GlobalMemoryStatusEx(ctypes.byref(m)):
        _err("GlobalMemoryStatusEx")
    p = PERFORMANCE_INFORMATION()
    if not K.K32GetPerformanceInfo(ctypes.byref(p), ctypes.sizeof(p)):
        _err("GetPerformanceInfo")
    commit, limit = p.CommitTotal * p.PageSize, p.CommitLimit * p.PageSize
    if limit <= 0 or limit < commit:
        raise ReadingError("commit limit %d with a commit charge of %d" % (limit, commit))
    return {"available": m.ullAvailPhys, "physicalTotal": m.ullTotalPhys, "commit": commit, "commitLimit": limit,
            "commitShare": round(commit / limit, 6)}


def process(handle):
    c = PMC_EX()
    c.cb = ctypes.sizeof(c)
    if not K.K32GetProcessMemoryInfo(w.HANDLE(handle), ctypes.byref(c), c.cb):
        _err("GetProcessMemoryInfo")
    return {"workingSet": c.WorkingSetSize, "peakWorkingSet": c.PeakWorkingSetSize, "private": c.PrivateUsage,
            "commit": c.PagefileUsage, "pageFaults": c.PageFaultCount}


def process_io(handle):
    c = IO_COUNTERS()
    if not K.GetProcessIoCounters(w.HANDLE(handle), ctypes.byref(c)):
        _err("GetProcessIoCounters")
    return {"readOps": c.ReadOperationCount, "writeOps": c.WriteOperationCount, "readBytes": c.ReadTransferCount,
            "writeBytes": c.WriteTransferCount}


def process_cpu(handle):
    t = [FILETIME() for _ in range(4)]
    if not K.GetProcessTimes(w.HANDLE(handle), *(ctypes.byref(x) for x in t)):
        _err("GetProcessTimes")
    return {"kernelSeconds": round(t[2].value() / 1e7, 3), "userSeconds": round(t[3].value() / 1e7, 3)}


def system_times():
    """(idle, busy) processor time in seconds, summed over all processors; differences give the processor use."""
    i, k, u = FILETIME(), FILETIME(), FILETIME()
    if not K.GetSystemTimes(ctypes.byref(i), ctypes.byref(k), ctypes.byref(u)):
        _err("GetSystemTimes")
    idle = i.value() / 1e7
    return idle, k.value() / 1e7 + u.value() / 1e7 - idle


def power():
    """Mains or battery. A source Windows does not know counts as a failed reading."""
    s = SYSTEM_POWER_STATUS()
    if not K.GetSystemPowerStatus(ctypes.byref(s)):
        _err("GetSystemPowerStatus")
    if s.ACLineStatus not in (0, 1):
        raise ReadingError("power source unknown (%d)" % s.ACLineStatus)
    return {"mains": s.ACLineStatus == 1, "batteryPercent": None if s.BatteryLifePercent == 255 else s.BatteryLifePercent}


RESTART_KEYS = {"windowsUpdate": r"SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired",
                "servicing": r"SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending"}
APP_CONTROL_KEY, APP_CONTROL_VALUE = r"SYSTEM\CurrentControlSet\Control\CI\Policy", "VerifiedAndReputablePolicyState"
APP_CONTROL = {0: "off", 1: "on", 2: "evaluation"}       # as Microsoft's page "Test your app with Smart App Control" lists them


def _registry(path, value=None):
    """A value under HKEY_LOCAL_MACHINE, or True for a key that exists."""
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path) as k:
        return True if value is None else winreg.QueryValueEx(k, value)[0]


def windows_state(read=_registry):
    """Two states of Windows that could end a run or prevent one. They are read and recorded, never changed.

    pendingRestart: Windows waits to restart, for example after an update, and could do so during a session.
    smartAppControl: when it is on, Windows blocks programs and libraries that carry no trusted signature, unless
    Microsoft's online service vouches for them. Nethermind's own files carry none, and an offline computer cannot ask.
    In evaluation it blocks nothing, but Windows may switch it on by itself."""
    restart = {}
    for name, path in RESTART_KEYS.items():
        try:
            restart[name] = bool(read(path))
        except FileNotFoundError:
            restart[name] = False
        except OSError as e:
            restart[name] = repr(e)
    try:
        v = read(APP_CONTROL_KEY, APP_CONTROL_VALUE)
        control = {"value": v, "state": APP_CONTROL.get(v, "unknown")}
    except FileNotFoundError:
        control = {"value": None, "state": "not set"}
    except OSError as e:
        control = {"value": None, "state": "unreadable", "error": repr(e)}
    return {"pendingRestart": restart, "restartPending": any(v is True for v in restart.values()), "smartAppControl": control}


def free_bytes(path):
    """Free bytes on the volume that holds path, as this user can use them."""
    drive = os.path.splitdrive(os.path.abspath(path))[0] + "\\"
    try:
        return shutil.disk_usage(drive).free
    except OSError as e:
        raise ReadingError("free space of %s: %s" % (drive, e))


def allocated(path):
    """Bytes a file takes up on the disk (GetCompressedFileSizeW)."""
    high = w.DWORD(0)
    ctypes.set_last_error(0)
    low = K.GetCompressedFileSizeW(path, ctypes.byref(high))
    if low == 0xFFFFFFFF and ctypes.get_last_error() != 0:
        raise ctypes.WinError(ctypes.get_last_error())
    return (high.value << 32) | low


def folder(path):
    """The data folder in allocated bytes and in bytes, and its arena files. The keystore folder is neither read nor listed
    (IC7). A file that vanishes while being read is skipped; any other error makes the reading fail."""
    out = {"allocated": 0, "bytes": 0, "files": 0, "arenaFiles": 0, "arenaAllocated": 0, "arenaBytes": 0}
    if not os.path.isdir(path):
        return out
    for root, dirs, files in os.walk(path, onerror=_walk_error):
        if os.path.normcase(root) == os.path.normcase(path):
            dirs[:] = [d for d in dirs if d.lower() != "keystore"]
        for f in files:
            p = os.path.join(root, f)
            try:
                a, b = allocated(p), os.path.getsize(p)
            except OSError as e:
                if isinstance(e, FileNotFoundError) or e.winerror in (2, 3):
                    continue
                raise ReadingError("size of a data file: %s" % e)
            out["allocated"] += a
            out["bytes"] += b
            out["files"] += 1
            if f.startswith(ARENA_PREFIXES):
                out["arenaFiles"] += 1
                out["arenaAllocated"] += a
                out["arenaBytes"] += b
    return out


def _walk_error(e):
    if getattr(e, "winerror", None) in (2, 3):
        return
    raise ReadingError("data folder: %s" % e)


class DiskCounters:
    """Windows' performance counters for the volume that holds the data folder (PDH): average time per read and per
    write, queue length, bytes read and written a second, over the time since the last call."""
    NAMES = {"secPerRead": "Avg. Disk sec/Read", "secPerWrite": "Avg. Disk sec/Write",
             "queueLength": "Current Disk Queue Length", "readBytesPerSec": "Disk Read Bytes/sec",
             "writeBytesPerSec": "Disk Write Bytes/sec"}

    class VALUE(ctypes.Structure):
        _fields_ = [("CStatus", w.DWORD), ("pad", w.DWORD), ("doubleValue", ctypes.c_double)]

    def __init__(self, path):
        self.pdh = ctypes.WinDLL("pdh")
        self.pdh.PdhAddEnglishCounterW.argtypes = [w.HANDLE, w.LPCWSTR, ctypes.c_void_p, ctypes.POINTER(w.HANDLE)]
        self.pdh.PdhGetFormattedCounterValue.argtypes = [w.HANDLE, w.DWORD, ctypes.POINTER(w.DWORD), ctypes.POINTER(self.VALUE)]
        self.q = w.HANDLE()
        if self.pdh.PdhOpenQueryW(None, 0, ctypes.byref(self.q)) != 0:
            raise ReadingError("PdhOpenQuery failed")
        self.handles, vol = {}, os.path.splitdrive(os.path.abspath(path))[0]
        for key, name in self.NAMES.items():
            h = w.HANDLE()
            r = self.pdh.PdhAddEnglishCounterW(self.q, r"\LogicalDisk(%s)\%s" % (vol, name), 0, ctypes.byref(h))
            if r != 0:
                raise ReadingError("counter %s: code %#x" % (name, r & 0xFFFFFFFF))
            self.handles[key] = h
        self.pdh.PdhCollectQueryData(self.q)

    def read(self):
        if self.pdh.PdhCollectQueryData(self.q) != 0:
            raise ReadingError("PdhCollectQueryData failed")
        out = {}
        for key, h in self.handles.items():
            v, t = self.VALUE(), w.DWORD()
            r = self.pdh.PdhGetFormattedCounterValue(h, 0x00000200, ctypes.byref(t), ctypes.byref(v))
            out[key] = round(v.doubleValue, 6) if r == 0 and v.CStatus in (0, 1) else None
        return out

    def close(self):
        if self.q:
            self.pdh.PdhCloseQuery(self.q)
            self.q = None
