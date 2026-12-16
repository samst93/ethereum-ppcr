"""C6B7D9 RF4, tool-v4: did this computer connect to a network in a given period? (plan R4 section 8, TR4, TR10)

Reads two Windows event logs with Windows' own wevtutil:
- Microsoft-Windows-WLAN-AutoConfig/Operational: event 8001, connected to a wireless network; 8003, disconnected;
- Microsoft-Windows-NetworkProfile/Operational: event 10000, a network connected (wireless, wired or other); 10001,
  disconnected.
Only each event's number and time are kept: the events also hold network names, which are personal and are not read
into any record. A log that cannot be read makes the result NOT_ESTABLISHED.

Usage: python -I ppcr_c6b7d9_rf4_netevents.py --since 2026-12-15T00:00:00Z [--until ...] --out NEW_FILE.json
"""
import argparse
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

LOGS = {"Microsoft-Windows-WLAN-AutoConfig/Operational": {8001: "connected", 8003: "disconnected"},
        "Microsoft-Windows-NetworkProfile/Operational": {10000: "connected", 10001: "disconnected"}}
NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"


def parse(text, ids):
    """(events, error) from wevtutil's XML. Only numbers and times are read; the network names in the events are not."""
    out = []
    try:
        for ev in ET.fromstring(text).iter(NS + "Event"):
            sysx = ev.find(NS + "System")
            eid = int(sysx.find(NS + "EventID").text)
            out.append({"utc": sysx.find(NS + "TimeCreated").get("SystemTime")[:19] + "Z", "event": eid,
                        "meaning": ids.get(eid, "?")})
    except (ET.ParseError, AttributeError, ValueError, TypeError) as e:
        return None, "the log's answer could not be read: %r" % e
    return sorted(out, key=lambda x: x["utc"]), None


def query(log, ids, since, until):
    cond = " or ".join("EventID=%d" % i for i in ids)
    q = "*[System[(%s) and TimeCreated[@SystemTime>='%s' and @SystemTime<='%s']]]" % (cond, since, until)
    p = subprocess.run(["wevtutil.exe", "qe", log, "/q:" + q, "/f:xml", "/e:Events"], capture_output=True, timeout=120)
    if p.returncode != 0:
        return None, "wevtutil exit code %d: %s" % (p.returncode, p.stderr.decode("utf-8", "replace").strip()[:200])
    return parse(p.stdout.decode("utf-8", "replace").strip() or "<Events/>", ids)


def connections(since, until=None):
    """The connection events between two UTC times. "connected" is True, False, or None when a log cannot be read."""
    until = until or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    res = {"since": since, "until": until, "logs": {}, "namesKept": False}
    unreadable = False
    for log, ids in LOGS.items():
        ev, err = query(log, ids, since, until)
        res["logs"][log] = {"error": err} if ev is None else {"events": ev}
        unreadable |= ev is None
    n = sum(e["meaning"] == "connected" for x in res["logs"].values() for e in x.get("events", []))
    res["connections"] = n
    res["connected"] = True if n else (None if unreadable else False)
    res["status"] = "CONNECTED" if n else ("NOT_ESTABLISHED" if unreadable else "NO_CONNECTION_FOUND")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", required=True)
    ap.add_argument("--until")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    res = connections(a.since, a.until)
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    print(res["status"], "connections:", res["connections"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
