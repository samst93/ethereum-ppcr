"""C6B7D9 RF4, laptop stage 3: did anything change on the Wi-Fi adapter between the offline checks of stage 2 and stage 3?

Reads the gate's records of both stages (local only) and keeps, for each reading: the time, the Wi-Fi adapter's state and
transmit and receive counters, how many DNS servers it has, and when its IPv6 default route would run out. No address, network
name or product name is read into the result.

Usage: python -I ppcr_c6b7d9_rf4_continuity.py STAGE2_DIR STAGE3_DIR OUT.json
"""
import glob
import json
import sys

LIFETIME = 900        # assumed: 896 s were left seconds after the owner turned Wi-Fi on


def load(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def reading(what, g):
    w = next(x for x in g["interfaces"] if x["name"] == "Wi-Fi")
    c = next(x for x in g["hardwareCounters"] if x["name"] == "Wi-Fi")
    r = next(x for x in g["defaultRoutes"] if x["family"] == "IPv6")
    end = g["epoch"] + r["validLifetime"]
    return {"what": what, "utc": g["utc"], "gatePassed": g["passed"], "wifi": w["status"], "media": c["media"],
            "counters": {k: c[k] for k in ("outOctets", "outUcastPkts", "outNUcastPkts", "inOctets")},
            "dnsServers": w["dnsServers"], "ipv6RouteSecondsLeft": r["validLifetime"], "routeEndEpoch": round(end, 1), "routeEndModulo900": round(end % LIFETIME, 1)}


def main(s2, s3, out):
    run = load(glob.glob(s3 + "/sessions/*/session_record.json")[0])
    rows = [reading(n, g) for n, g in (
        ("stage 2, Wi-Fi off before the online test", load(s2 + "/online_check_1.json")["Gate"]),
        ("stage 2, Wi-Fi on for the online test", load(s2 + "/online_check_2.json")["Gate"]),
        ("stage 2, offline", load(s2 + "/offline_check_1.json")["Gate"]),
        ("stage 3, before the tests", load(s3 + "/results/offline_check.json")["Gate"]),
        ("stage 3, the dry run's start", run["Containment"]["full"]),
        ("stage 3, the dry run's end", run["PhaseE"]["gate"]))]
    a, b = rows[2], rows[3]
    res = {"Stage": "C6B7D9 RF4, laptop stage 3: the Wi-Fi adapter between the two offline checks", "Readings": rows,
           "SecondsBetweenTheOfflineChecks": round(load(s3 + "/results/offline_check.json")["Gate"]["epoch"] - load(s2 + "/offline_check_1.json")["Gate"]["epoch"], 1),
           "CountersSame": a["counters"] == b["counters"], "RouteEndMovedBySeconds": round(b["routeEndEpoch"] - a["routeEndEpoch"], 1),
           "AssumedRouterLifetimeSeconds": LIFETIME,
           "Prediction": "If nothing renews the route and the adapter is not reset, a later offline reading gives routeEndModulo900 between 82 and 86 again"}
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    for r in rows:
        print(r["utc"], r["wifi"], r["counters"], r["dnsServers"], r["ipv6RouteSecondsLeft"], r["routeEndModulo900"])
    print("between", res["SecondsBetweenTheOfflineChecks"], "counters same", res["CountersSame"], "route end moved", res["RouteEndMovedBySeconds"])


if __name__ == "__main__":
    main(*sys.argv[1:4])
