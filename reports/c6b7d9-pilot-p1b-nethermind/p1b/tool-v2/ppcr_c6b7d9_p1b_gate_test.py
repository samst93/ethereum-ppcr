"""Test of ppcr_c6b7d9_p1b_gate.py.

1. The decision rule on synthetic readings: a contained reading passes; each kind of leak fails it; the active
   check passes only for a fast local error, and fails for a time-out, a connection, a reply code or a slow error.
2. The real gate on this computer while it is online: it must report the network (not contained), with P1 to P4.
3. The route table layout: the number of routes read here equals Windows' own count (Get-NetRoute).

Usage: python -I ppcr_c6b7d9_p1b_gate_test.py --out NEW_FILE.json
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402


def iface(name, status, loopback=False, dns=0):
    return {"name": name, "loopback": loopback, "status": status, "dnsServers": {"total": dns}}


CONTAINED_IFS = [iface("Loopback", "up", True, 3), iface("Wi-Fi", "down", dns=2), iface("Ethernet", "down", dns=3)]
NO_ROUTE = [{"destination": "outside address IPv4", "code": 1231}, {"destination": "outside address IPv6", "code": 1231}]


def canary(outcome, code, seconds):
    return {"destination": "doc", "outcome": outcome, "code": code, "seconds": seconds,
            "pass": outcome == "error" and code is not None and code not in G.REPLY_CODES and seconds < G.CANARY_FAST}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    results = {}

    def t(name, ok, detail=None):
        results[name] = {"pass": bool(ok), "detail": detail}

    t("containedPasses", G.decide(CONTAINED_IFS, [], NO_ROUTE) == [])
    f = G.decide(CONTAINED_IFS + [iface("Wi-Fi 2", "up")], [], NO_ROUTE)
    t("interfaceUpFails", len(f) == 1 and f[0].startswith("P1"), f)
    f = G.decide(CONTAINED_IFS, [{"family": "IPv6", "ifIndex": 9}], NO_ROUTE)
    t("defaultRouteFails", len(f) == 1 and f[0].startswith("P2"), f)
    f = G.decide(CONTAINED_IFS + [iface("Wi-Fi 2", "up", dns=1)], [], NO_ROUTE)
    t("dnsOnUpInterfaceFails", any(x.startswith("P3") for x in f), f)
    f = G.decide(CONTAINED_IFS, [], [{"destination": "outside address IPv4", "code": 0}, NO_ROUTE[1]])
    t("routeFoundFails", len(f) == 1 and f[0].startswith("P4"), f)
    t("loopbackDnsIgnored", G.decide([iface("Loopback", "up", True, 3)], [], NO_ROUTE) == [])
    t("downInterfaceDnsIgnored", G.decide([iface("Wi-Fi", "down", dns=2)], [], NO_ROUTE) == [])
    for name, c, want in (("canaryNetworkUnreachablePasses", canary("error", 10051, 0.01), True),
                          ("canaryHostUnreachablePasses", canary("error", 10065, 0.01), True),
                          ("canaryAccessDeniedPasses", canary("error", 10013, 0.01), True),
                          ("canaryTimeoutFails", canary("timed out", None, 3.0), False),
                          ("canaryConnectedFails", canary("connected", None, 0.05), False),
                          ("canaryRefusedFails", canary("error", 10061, 0.05), False),
                          ("canaryResetFails", canary("error", 10054, 0.05), False),
                          ("canarySlowErrorFails", canary("error", 10051, 1.5), False)):
        f = G.decide(CONTAINED_IFS, [], NO_ROUTE, [c, canary("error", 10051, 0.01)])
        t(name, (f == []) == want, f)
    real = G.check(active=False)
    kinds = sorted({x[:2] for x in real.get("failures", [])})
    t("realGateOnlineNotContained", real["passed"] is False and kinds == ["P1", "P2", "P3", "P4"], real.get("failures"))
    t("realGateFast", real.get("seconds", 99) < 1.0, real.get("seconds"))
    t("noActiveCheckWhenPassiveFails", G.check(active=True).get("canary") is None)
    ps = subprocess.run(["powershell.exe", "-NoProfile", "-Command",
                         "(Get-NetRoute -AddressFamily IPv4).Count + (Get-NetRoute -AddressFamily IPv6).Count"],
                        capture_output=True, text=True)
    try:
        windows_count = int(ps.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        windows_count = None
    t("routeTableLayout", windows_count is not None and real.get("routesInTable") == windows_count,
      {"read": real.get("routesInTable"), "windows": windows_count})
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
