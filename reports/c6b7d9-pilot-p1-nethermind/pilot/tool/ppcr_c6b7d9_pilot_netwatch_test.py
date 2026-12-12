"""Test ppcr_c6b7d9_pilot_netwatch.py without any outside connection.

Part A feeds synthetic table rows to the watcher's rules (no Windows call). The addresses are documentation or
well-known public addresses, written only into this test's records; nothing is contacted.
Part B runs the watcher for real:
  B1 the process lookup finds a stand-in Python process by its image path, and nothing for a missing image;
  B2 the watcher, given the stand-in's PID and 127.0.0.2 as a "lookup service" address, records the stand-in's
     listener and connection on 127.0.0.2, follows the closed connection into TIME_WAIT, reports the lookup-service
     finding, writes the stop file and heartbeat, records no other program's entry, and ends on the until-file;
  B3 the watcher in --exe mode, with an image that does not exist, sees no process and reports nothing.
The stand-in uses only 127.0.0.2, a loopback address.

Usage: python -I ppcr_c6b7d9_pilot_netwatch_test.py --out NEW_DIR
"""
import argparse
import ipaddress
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ppcr_c6b7d9_pilot_netwatch as NW  # noqa: E402

A = ipaddress.ip_address
NODE, OTHER = 4242, 999
OWN4, OWN6 = A("192.0.2.10"), A("2001:db8::10")   # documentation addresses standing in for this computer's own
STAND_IN = r"""
import socket, sys, time
srv = socket.socket(); srv.bind(("127.0.0.2", 0)); srv.listen(1)
port = srv.getsockname()[1]; print(port, flush=True)
time.sleep(1.5)
c = socket.create_connection(("127.0.0.2", port)); s, _ = srv.accept()
time.sleep(1.5)
c.close(); time.sleep(0.5); s.close(); time.sleep(2.5); srv.close(); time.sleep(0.5)
"""


def t4(la, lp, ra, rp, st, pid):
    return ("tcp4", A(la) if isinstance(la, str) else la, lp, A(ra), rp, st, pid)


def t6(la, lp, ra, rp, st, pid):
    return ("tcp6", A(la) if isinstance(la, str) else la, lp, A(ra), rp, st, pid)


def no_process(ev):
    return [e for e in ev if e["kind"] != "process"]


def part_a():
    res = {}

    w = NW.Watcher(own=[OWN4, OWN6])
    ev = w.step(0, {NODE}, [t4("0.0.0.0", 0, "0.0.0.0", 0, "LISTEN", 4),
                            t4("127.0.0.1", 18545, "0.0.0.0", 0, "LISTEN", NODE),
                            t4("127.0.0.1", 18545, "127.0.0.1", 50000, "ESTABLISHED", NODE)])
    res["A1-loopback-only"] = not w.findings and w.counts["entriesRecorded"] == 2 and len(ev) == 3 \
        and w.listeners == {"tcp4 127.0.0.1:18545"}

    w = NW.Watcher(own=[OWN4, OWN6])
    w.step(0, {NODE}, [t6(OWN6, 54327, "2a00:1450:4001::1", 443, "SYN_SENT", NODE)])
    f = w.findings[0] if w.findings else {}
    res["A2-open-connection"] = len(w.findings) == 1 and f.get("rules") == ["open connection"] \
        and f.get("entry") == "tcp6 <own-address>:54327 -> [2a00:1450:4001::1]:443 SYN_SENT"

    w = NW.Watcher(own=[OWN4])
    w.step(0, {NODE}, [t4(OWN4, 50002, "93.184.215.14", 443, "ESTABLISHED", NODE)])
    w.step(1, set(), [t4(OWN4, 50002, "93.184.215.14", 443, "TIME_WAIT", 0)])
    res["A3-closed-on-node-port"] = len(w.findings) == 2 and w.findings[1]["rules"] == ["closed connection on a node port"] \
        and w.findings[1]["how"] == "closed, on a node port" and w.counts["closedEntriesFollowed"] == 1

    w = NW.Watcher(own=[OWN4])
    ev = w.step(0, {NODE}, [t4(OWN4, 50010, "93.184.215.14", 443, "TIME_WAIT", 0)])
    res["A4-unrelated-closed-ignored"] = not no_process(ev) and not w.findings and w.counts["entriesRecorded"] == 0

    w = NW.Watcher(known=["5.9.17.229"], own=[OWN4])
    w.step(0, set(), [t4(OWN4, 50020, "5.9.17.229", 443, "TIME_WAIT", 0)])
    first = list(w.findings)
    w.step(1, set(), [t4(OWN4, 50020, "5.9.17.229", 443, "TIME_WAIT", 0),
                      t4(OWN4, 50021, "5.9.17.229", 443, "TIME_WAIT", 0)])
    res["A5-lookup-service"] = not first and len(w.findings) == 1 and w.findings[0]["rules"] == ["lookup service"] \
        and w.findings[0]["entry"] == "tcp4 <own-address>:50021 -> 5.9.17.229:443 TIME_WAIT"

    w = NW.Watcher(known=["5.9.17.229"], own=[OWN4])
    ev = w.step(0, {NODE}, [t4(OWN4, 50030, "93.184.215.14", 443, "ESTABLISHED", OTHER),
                            t4(OWN4, 50031, "5.9.17.229", 443, "ESTABLISHED", OTHER)])
    res["A6-other-program-ignored"] = not no_process(ev) and not w.findings and w.counts["entriesRecorded"] == 0

    w = NW.Watcher(own=[OWN4])
    ev = w.step(0, {NODE}, [], [("udp4", A("0.0.0.0"), 30399, NODE), ("udp4", A("127.0.0.1"), 5353, OTHER)])
    res["A7-udp-recorded-not-finding"] = not w.findings and no_process(ev) == [{"kind": "udp", "pid": NODE,
                                                                   "endpoint": "udp4 0.0.0.0:30399", "bound": "wildcard"}]

    w = NW.Watcher(own=[OWN4])
    w.step(0, {NODE}, [t4(OWN4, 50040, "192.168.1.1", 80, "SYN_SENT", NODE),
                       t4("127.0.0.1", 50041, str(OWN4), 8545, "SYN_SENT", NODE)])
    text = json.dumps(w.findings)
    res["A8-redaction"] = len(w.findings) == 2 and "<non-global-address>:80" in text and "<own-address>:8545" in text \
        and "192.168.1.1" not in text and str(OWN4) not in text

    w = NW.Watcher(own=[OWN4])
    w.step(0, {NODE}, [t4(OWN4, 50050, "93.184.215.14", 443, "ESTABLISHED", NODE)])
    w.step(1, {NODE}, [t4(OWN4, 50050, "93.184.215.14", 443, "ESTABLISHED", NODE)])
    res["A9-same-entry-recorded-once"] = len(w.findings) == 1
    return res


def run_watcher(args, out):
    return subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_pilot_netwatch.py")] + args +
                            ["--out", os.path.join(out, "watch"), "--stop-file", os.path.join(out, "stop.json"),
                             "--until-file", os.path.join(out, "until"), "--heartbeat", os.path.join(out, "heartbeat.txt")],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def finish(proc, out):
    open(os.path.join(out, "until"), "x").close()
    so, se = proc.communicate(timeout=30)
    for n, t in (("watcher_stdout.txt", so), ("watcher_stderr.txt", se)):
        with open(os.path.join(out, n), "x", encoding="utf-8", newline="\n") as f:
            f.write(t)
    summary = json.load(open(os.path.join(out, "watch", "netwatch_summary.json"), encoding="utf-8"))
    events = [json.loads(x) for x in open(os.path.join(out, "watch", "netwatch_events.jsonl"), encoding="utf-8")]
    return proc.returncode, summary, events


def part_b(out):
    res, detail = {}, {}
    stand = subprocess.Popen([sys.executable, "-I", "-c", STAND_IN], stdout=subprocess.PIPE, text=True)
    stand.stdout.readline()
    pids = NW.find_pids(sys.executable)
    res["B1-process-lookup"] = stand.pid in pids and not NW.find_pids(os.path.join(out, "no-such", "nethermind.exe"))
    b2 = os.path.join(out, "b2")
    os.makedirs(b2)
    w = run_watcher(["--pid", str(stand.pid), "--known", "127.0.0.2", "--interval", "0.1", "--max-seconds", "60"], b2)
    stand.wait(timeout=30)
    time.sleep(1.0)
    code, s, ev = finish(w, b2)
    entries = [e for e in ev if e["kind"] in ("entry", "finding")]
    states = {e["entry"].rsplit(" ", 1)[1] for e in entries if e["pid"] == stand.pid}
    detail["B2"] = {"exit": code, "readings": s["Readings"], "errors": s["Errors"], "maxGap": (s["GapSeconds"] or {}).get("max"),
                    "ownedStates": sorted(states), "counts": s["Counts"], "findings": s["Findings"],
                    "pidsRecorded": sorted({e["pid"] for e in entries})}
    res["B2-live-watch"] = (code == 0 and s["Errors"] == 0 and s["Readings"] > 20 and str(stand.pid) in s["Processes"]
                            and {"LISTEN", "ESTABLISHED"} <= states and s["Counts"]["closedEntriesFollowed"] >= 1
                            and s["Findings"] >= 1 and all(e["rules"] == ["lookup service"] for e in entries if e["kind"] == "finding")
                            and s["StopFileWritten"] and os.path.isfile(os.path.join(b2, "stop.json"))
                            and os.path.isfile(os.path.join(b2, "heartbeat.txt"))
                            and {e["pid"] for e in entries} <= {stand.pid, 0} and s["EndReason"] == "until-file present")
    b3 = os.path.join(out, "b3")
    os.makedirs(b3)
    w = run_watcher(["--exe", os.path.join(out, "no-such", "nethermind.exe"), "--interval", "0.25"], b3)
    time.sleep(2.0)
    code, s, ev = finish(w, b3)
    detail["B3"] = {"exit": code, "readings": s["Readings"], "processes": s["Processes"], "findings": s["Findings"]}
    res["B3-exe-mode-no-process"] = code == 0 and s["Readings"] > 3 and not s["Processes"] and s["Findings"] == 0 \
        and not os.path.exists(os.path.join(b3, "stop.json"))
    return res, detail


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=False)
    res = part_a()
    rb, detail = part_b(out)
    res.update(rb)
    status = "PASS_NETWATCH_TEST" if all(res.values()) else "FAIL"
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), test of the second network watcher (plan revision 3)",
           "Python": sys.version.split()[0], "Cases": res, "Live": detail, "Status": status}
    with open(os.path.join(out, "ppcr_c6b7d9_pilot_netwatch_test.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    for k, v in res.items():
        print(k, "OK" if v else "FAILED")
    print(json.dumps(detail))
    print(status)
    return 0 if status.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
