"""C6B7D9 RF4, tool-v4: the laptop's setup steps (TR10, plan R4 section 9). Read-only except for its own records and,
for "client", the folder it unpacks Nethermind into.

  record   while the laptop is online: Windows, processors, memory, page file and commit limit, free bytes, network
           adapters, power options, the connections in the last 48 hours (which the reconnection check must find), and
           the system-library check. Beyond TR10's list: a pending restart, Smart App Control, and background facts;
  offline  once the laptop is offline: the gate's full check; its time is where the reconnection check starts;
  client   with kit 2 in place: Nethermind unpacked from P1's verified zip, and every file checked against P1's list.

Usage: python.exe -I ppcr_c6b7d9_rf4_setup.py record --needed libs_needed.json --root DIR --out NEW.json
       python.exe -I ppcr_c6b7d9_rf4_setup.py offline --out NEW.json
       python.exe -I ppcr_c6b7d9_rf4_setup.py client --zip ZIP --manifest manifests\\client.json --dest NEW_DIR --out NEW.json
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_netevents as E  # noqa: E402
import ppcr_c6b7d9_rf4_pe as PE  # noqa: E402
import ppcr_c6b7d9_rf4_sysread as S  # noqa: E402


def tool(args):
    try:
        p = subprocess.run(args, capture_output=True, timeout=60)
        return p.returncode, p.stdout.decode("utf-8", "replace")
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, repr(e)


def power_setting(sub, setting):
    """(on mains, on battery) values of a power option from powercfg, as numbers; None if it cannot be read. /qh, because
    Windows hides some options, such as the lid's, from /query."""
    code, out = tool(["powercfg.exe", "/qh", "SCHEME_CURRENT", sub, setting])
    vals = re.findall(r":\s*(0x[0-9a-fA-F]{8})\s*$", out, re.M)
    return {"exitCode": code, "onMains": int(vals[-2], 16) if len(vals) >= 2 else None, "onBattery": int(vals[-1], 16) if vals else None}


def page_files():
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Memory Management") as k:
            return {"setting": winreg.QueryValueEx(k, "PagingFiles")[0],
                    "automatic": bool(winreg.QueryValueEx(k, "AutomaticManagedPagefile")[0]) if _has(k, "AutomaticManagedPagefile") else None}
    except OSError as e:
        return {"error": repr(e)}


def _has(k, name):
    import winreg
    try:
        winreg.QueryValueEx(k, name)
        return True
    except OSError:
        return False


def windows():
    import winreg
    v = sys.getwindowsversion()
    out = {"version": "%d.%d.%d" % (v.major, v.minor, v.build)}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
            for n in ("DisplayVersion", "UBR", "EditionID"):
                out[n] = winreg.QueryValueEx(k, n)[0] if _has(k, n) else None
    except OSError as e:
        out["error"] = repr(e)
    return out


BACKGROUND = (
    "$o=@{}; "
    "try{$o.antivirus=@(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction Stop"
    "|ForEach-Object{@{name=$_.displayName;state=[int]$_.productState}})}catch{$o.antivirusError=$_.Exception.Message}; "
    "try{$o.defenderRealTime=[bool](Get-MpComputerStatus -ErrorAction Stop).RealTimeProtectionEnabled}catch{$o.defenderError=$_.Exception.Message}; "
    "try{$o.encryptionOfC=(New-Object -ComObject Shell.Application).NameSpace('C:').Self.ExtendedProperty('System.Volume.BitLockerProtection')}"
    "catch{$o.encryptionError=$_.Exception.Message}; "
    "$o.region=(Get-Culture).Name; $o|ConvertTo-Json -Depth 4 -Compress")


def background():
    """What else may change the laptop's speed or the wording of the node's log: the registered antivirus programs, the
    encryption of C: (1 on, 2 off) and the regional format. Read through PowerShell; no check depends on it."""
    code, out = tool(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", BACKGROUND])
    if code != 0:
        raise OSError("PowerShell exit code %s: %s" % (code, out[:200]))
    return json.loads(out)


def attempt(fn):
    try:
        return fn()
    except Exception as e:
        return {"error": repr(e)}


def cmd_record(a):
    since = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 48 * 3600))
    libs = PE.look([x["name"] for x in C.read_json(a.needed)["libraries"]])
    direct_missing = [n for n in libs["missing"] if any(r["name"] == n and r["direct"] for r in libs["files"])]
    hw = attempt(G.hardware_counters)
    rec = {
        "Stage": C.STAGE + ", the laptop's setup record", "RecordedUTC": C.utc(), "Python": C.python_info(),
        "Windows": attempt(windows), "LogicalProcessors": os.cpu_count(), "Processor": os.environ.get("PROCESSOR_IDENTIFIER"),
        "Memory": attempt(S.memory), "PageFiles": page_files(),
        "FreeBytesC": attempt(lambda: S.free_bytes(a.root)), "RootFolderOutsideOneDrive":
            not any(os.path.normcase(os.path.abspath(a.root)).startswith(os.path.normcase(os.environ[k])) for k in ("OneDrive", "OneDriveConsumer") if os.environ.get(k)),
        "Adapters": attempt(lambda: [{k: x[k] for k in ("name", "ifType", "status", "loopback")} for x in G.interfaces()]),
        "HardwareAdapters": [{k: x[k] for k in ("name", "status", "media")} for x in hw] if isinstance(hw, list) else hw,
        "Power": attempt(S.power), "PowerOptions": {
            "sleepAfterSeconds": power_setting("SUB_SLEEP", "STANDBYIDLE"), "hibernateAfterSeconds": power_setting("SUB_SLEEP", "HIBERNATEIDLE"),
            "lidClose": power_setting("SUB_BUTTONS", "LIDACTION"), "meaning": "0 = never (sleep) or do nothing (lid); what counts is onMains"},
        "WindowsState": S.windows_state(), "Background": attempt(background), "NetworkEventsLast48h": E.connections(since), "SystemLibraries": libs, "DirectLibrariesMissing": direct_missing}
    p, control = rec["PowerOptions"], rec["WindowsState"]["smartAppControl"]
    checks = {
        "sleepNeverOnMains": p["sleepAfterSeconds"]["onMains"] == 0,
        "hibernateNeverOnMains": p["hibernateAfterSeconds"]["onMains"] == 0, "lidDoesNothingOnMains": p["lidClose"]["onMains"] == 0,
        "noRestartPending": not rec["WindowsState"]["restartPending"], "smartAppControlOff": control["state"] == "off",
        "reconnectionCheckSeesConnections": rec["NetworkEventsLast48h"]["status"] == "CONNECTED",
        "allDirectLibrariesFound": not direct_missing, "directLibraries64bit": not any(r["direct"] and r.get("found") and not r.get("x64") for r in libs["files"]),
        "windows11_64bit": isinstance(rec["Windows"], dict) and int(str(rec["Windows"].get("version", "0.0.0")).split(".")[-1]) >= 22000,
        "freeBytesAtLeast140GB": isinstance(rec["FreeBytesC"], int) and rec["FreeBytesC"] >= 140 * C.GB,
        "outsideOneDrive": rec["RootFolderOutsideOneDrive"]}
    rec["Checks"] = checks
    rec["Status"] = "PASS" if all(checks.values()) else "NEEDS_ATTENTION"
    C.write_json(a.out, rec)
    print(rec["Status"])
    for k, v in checks.items():
        print("  %-32s %s" % (k, "yes" if v else "NO"))
    unread = [k for k, x in p.items() if isinstance(x, dict) and x["onMains"] is None]
    if unread:
        print("  Windows did not show these power options: " + ", ".join(unread))
    if direct_missing:
        print("  Missing system libraries Nethermind needs: " + ", ".join(direct_missing))
    if not checks["smartAppControlOff"]:
        print("  Smart App Control: %s. Change nothing. Claude must look at this first: Windows may refuse Nethermind's files." % control["state"])
    return 0


def cmd_offline(a):
    g = G.check(active=True)
    ev = E.connections(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - 60)))
    rec = {"Stage": C.STAGE + ", the laptop offline", "ConfirmedUTC": C.utc(), "Gate": g, "EventsLastMinute": ev["status"], "WindowsState": S.windows_state(),
           "Status": "PASS" if g["passed"] else "NOT_OFFLINE"}
    C.write_json(a.out, rec)
    print("The laptop is offline: confirmed at %s." % rec["ConfirmedUTC"] if g["passed"] else "NOT offline: %s" % "; ".join(g["failures"]))
    if rec["WindowsState"]["restartPending"]:
        print("Windows is waiting to restart. Restart the laptop now, still offline, and run this step again with a new --out name.")
    return 0 if g["passed"] else 1


def cmd_client(a):
    want = C.read_json(a.manifest)["files"]
    if os.path.exists(a.dest):
        sys.exit("refusing to unpack into a folder that exists: " + a.dest)
    problems = []
    with zipfile.ZipFile(a.zip) as z:
        names = [i for i in z.infolist() if not i.is_dir()]
        for i in names:
            n = i.filename.replace("\\", "/")
            if os.path.isabs(n) or ".." in n.split("/"):
                problems.append("unsafe name: " + n)
        if problems:
            sys.exit("the zip holds unsafe names")
        z.extractall(a.dest)
    got = {}
    for r, _, fs in os.walk(a.dest):
        for f in fs:
            p = os.path.join(r, f)
            got[os.path.relpath(p, a.dest).replace("\\", "/")] = {"bytes": os.path.getsize(p), "sha256": C.sha256_file(p)}
    problems += ["missing: " + k for k in want if k not in got] + ["not in P1's list: " + k for k in got if k not in want]
    problems += ["differs: " + k for k in want if k in got and got[k] != want[k]]
    rec = {"Stage": C.STAGE + ", Nethermind unpacked on the laptop", "RecordedUTC": C.utc(), "Zip": {"file": os.path.basename(a.zip),
           "sha256": C.sha256_file(a.zip)}, "Files": len(got), "Problems": problems, "Status": "PASS" if not problems else "FAIL"}
    C.write_json(a.out, rec)
    print("%s: %d files unpacked and checked, %d problems" % (rec["Status"], len(got), len(problems)))
    return 0 if not problems else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("record")
    for x in ("--needed", "--root", "--out"):
        s.add_argument(x, required=True)
    s = sub.add_parser("offline")
    s.add_argument("--out", required=True)
    s = sub.add_parser("client")
    for x in ("--zip", "--manifest", "--dest", "--out"):
        s.add_argument(x, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    return {"record": cmd_record, "offline": cmd_offline, "client": cmd_client}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
