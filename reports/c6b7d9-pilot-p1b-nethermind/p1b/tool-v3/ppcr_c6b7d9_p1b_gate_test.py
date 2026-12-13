"""Test of ppcr_c6b7d9_p1b_gate.py (P1B plan revision 2).

1. The decision rule on synthetic readings: a contained reading passes, including default routes and route
   lookups that point to an interface that is down (as Windows keeps them in Airplane mode); a route that can carry
   traffic out (on an interface that is up, or on one in neither list) fails, one on loopback is recorded; the
   status comes from the full interface table when the adapter list lacks the interface; the active check fails for a
   connection or a reply, or when a hardware interface transmitted during it or its counters could not be
   compared, and passes for a time-out or a local error with nothing transmitted.
2. The transmit-counter comparison on synthetic counters.
3. The real gate on this computer while it is online: it must report the network (not contained), with P1 to P4.
4. Layouts read from Windows' tables: the number of routes equals Get-NetRoute's count; the default routes' interface,
   metric and lifetime agree with Get-NetRoute; the hardware interfaces are Get-NetAdapter -Physical's adapters, and
   their transmit counters bracket Get-NetAdapterStatistics' (read in between).

Usage: python -I ppcr_c6b7d9_p1b_gate_test.py --out NEW_FILE.json
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402


def iface(name, status, idx, loopback=False, dns=0, idx6=None):
    return {"name": name, "ifIndex": idx, "ipv6IfIndex": idx if idx6 is None else idx6, "loopback": loopback,
            "status": status, "dnsServers": {"total": dns}}


CONTAINED_IFS = [iface("Loopback", "up", 1, True, 3), iface("Wi-Fi", "down", 9, dns=2), iface("Ethernet", "down", 20, dns=3)]
NO_ROUTE = [{"destination": "outside address IPv4", "code": 1231, "ifIndex": None},
            {"destination": "outside address IPv6", "code": 1231, "ifIndex": None}]
STALE = [{"family": "IPv4", "ifIndex": 9}, {"family": "IPv6", "ifIndex": 9}]


def best(idx4, idx6=None):
    return [{"destination": "outside address IPv4", "family": "IPv4", "code": 0, "ifIndex": idx4},
            {"destination": "outside address IPv6", "family": "IPv6", "code": 0 if idx6 else 1231, "ifIndex": idx6}]


def canary(outcome, code, seconds):
    return {"destination": "doc", "outcome": outcome, "code": code, "seconds": seconds,
            "pass": outcome in ("error", "timed out") and code not in G.REPLY_CODES}


def hw(**counts):
    """Hardware counters: Wi-Fi (9) and Ethernet (20), with Wi-Fi's values changed by counts."""
    wifi = {"ifIndex": 9, "name": "Wi-Fi", "outOctets": 1000, "outUcastPkts": 10, "outNUcastPkts": 2, "inOctets": 5}
    wifi.update(counts)
    return [wifi, {"ifIndex": 20, "name": "Ethernet", "outOctets": 0, "outUcastPkts": 0, "outNUcastPkts": 0, "inOctets": 0}]


def ps(command):
    p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", command], capture_output=True, text=True)
    return p.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    results = {}

    def t(name, ok, detail=None):
        results[name] = {"pass": bool(ok), "detail": detail}

    def kinds(f):
        return sorted({x[:2] for x in f})

    # 1. The decision rule.
    t("containedPasses", G.decide(CONTAINED_IFS, [], NO_ROUTE) == [])
    f = G.decide(CONTAINED_IFS + [iface("Wi-Fi 2", "up", 21)], [], NO_ROUTE)
    t("interfaceUpFails", kinds(f) == ["P1"], f)
    t("staleDefaultRoutesOnDownInterfacePass", G.decide(CONTAINED_IFS, STALE, NO_ROUTE) == [])
    up_wifi = [iface("Loopback", "up", 1, True, 3), iface("Wi-Fi", "up", 9, dns=2)]
    f = G.decide(up_wifi, STALE, NO_ROUTE)
    t("defaultRouteOnUpInterfaceFails", "P2" in kinds(f) and "(up)" in " ".join(f), f)
    f = G.decide(CONTAINED_IFS, [{"family": "IPv4", "ifIndex": 77}], NO_ROUTE)
    t("defaultRouteOnUnlistedInterfaceFails", kinds(f) == ["P2"] and "not listed" in f[0], f)
    t("defaultRouteOnLoopbackRecorded", G.decide(CONTAINED_IFS, [{"family": "IPv6", "ifIndex": 1}], NO_ROUTE) == [])
    no_wifi = [x for x in CONTAINED_IFS if x["name"] != "Wi-Fi"]
    t("routeOnInterfaceOnlyInTableDownPasses",
      G.decide(no_wifi, STALE, best(9, 9), table={9: {"status": "down", "loopback": False}}) == [])
    f = G.decide(no_wifi, STALE, NO_ROUTE, table={9: {"status": "up", "loopback": False}})
    t("routeOnInterfaceOnlyInTableUpFails", kinds(f) == ["P2"] and "(up)" in f[0], f)
    f = G.decide(no_wifi, STALE, NO_ROUTE, table={})
    t("routeOnInterfaceInNeitherListFails", kinds(f) == ["P2"] and "not listed" in f[0], f)
    t("routeOnDormantInterfacePasses", G.decide([iface("Wi-Fi", "dormant", 9)], STALE, best(9, 9)) == [])
    split = CONTAINED_IFS + [iface("Tunnel", "up", 30, idx6=31)]
    f = G.decide(split, [{"family": "IPv6", "ifIndex": 31}], NO_ROUTE)
    t("ipv6IndexMatched", "P2" in kinds(f) and "interface 31 (up)" in " ".join(f), f)
    f = G.decide(CONTAINED_IFS + [iface("Wi-Fi 2", "up", 21, dns=1)], [], NO_ROUTE)
    t("dnsOnUpInterfaceFails", "P3" in kinds(f), f)
    t("loopbackDnsIgnored", G.decide([iface("Loopback", "up", 1, True, 3)], [], NO_ROUTE) == [])
    t("downInterfaceDnsIgnored", G.decide([iface("Wi-Fi", "down", 9, dns=2)], [], NO_ROUTE) == [])
    t("lookupThroughDownInterfacePasses", G.decide(CONTAINED_IFS, STALE, best(9, 9)) == [])
    f = G.decide(CONTAINED_IFS + [iface("Wi-Fi 2", "up", 21)], [], best(21))
    t("lookupThroughUpInterfaceFails", kinds(f) == ["P1", "P4"] and "(up)" in f[1], f)
    f = G.decide(CONTAINED_IFS, [], best(55))
    t("lookupThroughUnlistedInterfaceFails", kinds(f) == ["P4"] and "not listed" in f[0], f)
    t("lookupThroughLoopbackRecorded", G.decide(CONTAINED_IFS, [], best(1)) == [])
    for name, c, want in (("canaryNetworkUnreachablePasses", canary("error", 10051, 0.01), True),
                          ("canaryHostUnreachablePasses", canary("error", 10065, 0.01), True),
                          ("canaryTimeoutWithoutTransmitPasses", canary("timed out", None, 3.0), True),
                          ("canarySlowErrorWithoutTransmitPasses", canary("error", 10065, 2.5), True),
                          ("canaryErrorWithoutCodePasses", canary("error", None, 0.01), True),
                          ("canaryConnectedFails", canary("connected", None, 0.05), False),
                          ("canaryRefusedFails", canary("error", 10061, 0.05), False),
                          ("canaryResetFails", canary("error", 10054, 0.05), False)):
        f = G.decide(CONTAINED_IFS, STALE, best(9, 9), [c, canary("error", 10051, 0.01)], [])
        t(name, (f == []) == want, f)
    f = G.decide(CONTAINED_IFS, STALE, best(9, 9), [canary("timed out", None, 3.0)] * 2,
                 [{"ifIndex": 9, "name": "Wi-Fi", "change": {"outUcastPkts": 1}}])
    t("canaryWithTransmitFails", len(f) == 1 and "transmitted" in f[0], f)
    f = G.decide(CONTAINED_IFS, STALE, best(9, 9), [canary("error", 10051, 0.01)] * 2, None)
    t("canaryCountersNotComparedFails", len(f) == 1 and "could not be compared" in f[0], f)
    f = G.decide(CONTAINED_IFS, STALE, best(9, 9), [], None)
    t("canaryNotMadeFails", len(f) == 1 and "could not be compared" in f[0], f)

    # 2. The transmit-counter comparison.
    t("countersUnchanged", G.transmitted(hw(), hw()) == [])
    d = G.transmitted(hw(), hw(outUcastPkts=12, outOctets=1100))
    t("countersIncreased", d == [{"ifIndex": 9, "name": "Wi-Fi", "change": {"outOctets": 100, "outUcastPkts": 2}}], d)
    t("receiveOnlyIgnored", G.transmitted(hw(), hw(inOctets=500)) == [])
    d = G.transmitted(hw(), hw() + [{"ifIndex": 30, "name": "New", "outOctets": 5, "outUcastPkts": 1, "outNUcastPkts": 0}])
    t("newInterfaceThatTransmittedCounts", len(d) == 1 and d[0]["ifIndex"] == 30, d)
    d = G.transmitted(hw() + [{"ifIndex": 30, "name": "Gone", "outOctets": 0, "outUcastPkts": 0, "outNUcastPkts": 0}], hw())
    t("vanishedIdleInterfaceIgnored", d == [], d)
    d = G.transmitted(hw(), hw(outOctets=0, outUcastPkts=0, outNUcastPkts=0))
    t("counterResetCounts", len(d) == 1 and d[0]["change"]["outOctets"] == -1000, d)

    # 3. The real gate, online.
    real = G.check(active=False)
    t("realGateOnlineNotContained", real["passed"] is False and kinds(real.get("failures", [])) == ["P1", "P2", "P3", "P4"],
      real.get("failures"))
    t("realGateFast", real.get("seconds", 99) < 1.0, real.get("seconds"))
    t("noActiveCheckWhenPassiveFails", G.check(active=True).get("canary") is None)
    t("realReadingHasHardwareCounters", bool(real.get("hardwareCounters")), real.get("hardwareCounters"))
    t("realReadingAnnotatesRoutes", all(r.get("ifStatus") == "up" for r in real.get("defaultRoutes", [])) and
      all(b.get("ifStatus") == "up" for b in real.get("routing", []) if b["code"] == 0),
      {"routes": real.get("defaultRoutes"), "routing": real.get("routing")})
    table, hw2 = G.if_table()
    t("interfaceTableCoversAdapters", all(i["ifIndex"] in table for i in real.get("interfaces", [])),
      sorted(i["ifIndex"] for i in real.get("interfaces", []) if i["ifIndex"] not in table))

    # 4. Layouts.
    try:
        windows_count = int(ps("(Get-NetRoute -AddressFamily IPv4).Count + (Get-NetRoute -AddressFamily IPv6).Count")
                            .strip().splitlines()[-1])
    except (ValueError, IndexError):
        windows_count = None
    t("routeTableLayout", windows_count is not None and real.get("routesInTable") == windows_count,
      {"read": real.get("routesInTable"), "windows": windows_count})
    win_routes = []
    for line in ps("Get-NetRoute -DestinationPrefix '0.0.0.0/0','::/0' | ForEach-Object { '{0} {1} {2} {3}' -f "
                   "$_.AddressFamily, $_.ifIndex, $_.RouteMetric, [int]$_.ValidLifetime.TotalSeconds }").splitlines():
        p = line.split()
        if len(p) == 4:
            win_routes.append({"family": p[0], "ifIndex": int(p[1]), "metric": int(p[2]), "validLifetime": int(p[3])})
    mine = G.default_routes()[1]
    pairs = [(m, w) for m in mine for w in win_routes if m["family"] == w["family"] and m["ifIndex"] == w["ifIndex"]]
    t("defaultRouteFieldsAgree", len(pairs) == len(mine) == len(win_routes) and
      all(m["metric"] == w["metric"] and abs(m["validLifetime"] - w["validLifetime"]) <= 5 for m, w in pairs),
      {"read": mine, "windows": win_routes})
    c1 = {x["name"]: x for x in G.hardware_counters()}
    stats = {}
    for line in ps("Get-NetAdapterStatistics | ForEach-Object { '{0}|{1}|{2}' -f $_.Name, $_.SentBytes, "
                   "$_.SentUnicastPackets }").splitlines():
        p = line.split("|")
        if len(p) == 3:
            stats[p[0]] = (int(p[1]), int(p[2]))
    c2 = {x["name"]: x for x in G.hardware_counters()}
    physical = sorted(x for x in ps("Get-NetAdapter -Physical | ForEach-Object { $_.Name }").splitlines() if x.strip())
    t("hardwareInterfacesArePhysicalAdapters", sorted(c1) == physical, {"read": sorted(c1), "windows": physical})
    t("transmitCountersBracketWindows", bool(c1) and all(
        n in stats and c1[n]["outOctets"] <= stats[n][0] <= c2[n]["outOctets"] and
        c1[n]["outUcastPkts"] <= stats[n][1] <= c2[n]["outUcastPkts"] for n in c1),
      {n: {"before": (c1[n]["outOctets"], c1[n]["outUcastPkts"]), "windows": stats.get(n),
           "after": (c2[n]["outOctets"], c2[n]["outUcastPkts"])} for n in c1})

    ok = all(r["pass"] for r in results.values())
    out = {"Test": "ppcr_c6b7d9_p1b_gate_test.py", "Results": results, "Status": "PASS" if ok else "FAIL",
           "RealReadingFailures": real.get("failures")}
    with open(a.out, "x", encoding="utf-8", newline="\n") as fh:
        json.dump(out, fh, indent=2)
        fh.write("\n")
    print(out["Status"], "%d/%d" % (sum(r["pass"] for r in results.values()), len(results)))
    for k, r in results.items():
        if not r["pass"]:
            print("  FAIL", k, r["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
