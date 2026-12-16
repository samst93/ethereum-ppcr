"""C6B7D9 RF4, laptop stage 5: the Wi-Fi adapter in the gate records of stages 2 to 5, and the route prediction fixed in stage 4.

Reads the gate's records (local only). For each reading it keeps the time, the Wi-Fi adapter's state and counters, how many addresses and
DNS servers of each kind it has, and the seconds left of its IPv6 default route. No address, network name or product name is read
into the result.

Usage: python -I ppcr_c6b7d9_rf4_continuity_3.py STAGE2_DIR STAGE3_DIR STAGE4_DIR STAGE5_DIR OUT.json
"""
import glob
import json
import sys


def load(p):
    with open(p, encoding="utf-8-sig") as f:
        return json.load(f)


def main(s2, s3, s4, s5, out):
    r3, r4 = load(glob.glob(s3 + "/sessions/*/session_record.json")[0]), load(sorted(glob.glob(s4 + "/sessions/*/session_record.json"))[-1])
    r5 = load(sorted(glob.glob(s5 + "/sessions/*/session_record.json"))[-1])
    gates = [("stage 2, Wi-Fi on for the online test", load(s2 + "/online_check_2.json")["Gate"]), ("stage 2, offline", load(s2 + "/offline_check_1.json")["Gate"]),
             ("stage 3, before the tests", load(s3 + "/results/offline_check.json")["Gate"]), ("stage 3, the dry run's start", r3["Containment"]["full"]),
             ("stage 3, the dry run's end", r3["PhaseE"]["gate"]), ("stage 4, the first reading", load(s4 + "/first_reading.json")["Gate"]),
             ("stage 4, before the update", load(s4 + "/offline_check.json")["Gate"]), ("stage 4, the dry run's start", r4["Containment"]["full"]),
             ("stage 4, the dry run's end", r4["PhaseE"]["gate"]), ("stage 5, the first reading (the prediction's test)", load(s5 + "/first_reading.json")["Gate"]),
             ("stage 5, before the update", load(s5 + "/offline_check.json")["Gate"]), ("stage 5, the dry run's start", r5["Containment"]["full"]),
             ("stage 5, the dry run's end", r5["PhaseE"]["gate"])]
    rows, end = [], None
    for what, g in gates:
        w = next(x for x in g["interfaces"] if x["name"] == "Wi-Fi")
        c = next(x for x in g["hardwareCounters"] if x["name"] == "Wi-Fi")
        left = next(x for x in g["defaultRoutes"] if x["family"] == "IPv6")["validLifetime"]
        if what == "stage 2, offline":
            end = g["epoch"] + left                       # when the route should have run out
        rows.append({"what": what, "utc": g["utc"], "gatePassed": g["passed"], "wifi": w["status"], "media": c["media"],
                     "counters": {k: c[k] for k in ("outOctets", "outUcastPkts", "outNUcastPkts", "inOctets")}, "addresses": w["unicast"], "dnsServers": w["dnsServers"],
                     "ipv6RouteSecondsLeft": left, "routeEndModulo900": round((g["epoch"] + left) % 900, 1), "routeEndModulo3600": round((g["epoch"] + left) % 3600, 1),
                     "expectedIfItStartsAgainAt900": None if end is None else round((end - g["epoch"]) % 900), "expectedIfItCyclesEvery3600": None if end is None else round((end - g["epoch"]) % 3600)})
    off = rows[1:]
    first = rows[9]
    res = {"Stage": "C6B7D9 RF4, laptop stage 5: the Wi-Fi adapter in stages 2 to 5", "Readings": rows, "CountersSameInAllOfflineReadings": all(r["counters"] == off[0]["counters"] for r in off),
           "Prediction": {"fixedIn": "the stage 4 report, section 3", "was": "routeEndModulo3600 between 1882 and 1886", "got": first["routeEndModulo3600"], "held": 1882 <= first["routeEndModulo3600"] <= 1886},
           "Explanations": {"it starts again at 900 seconds": "REFUTED" if any(abs(r["ipv6RouteSecondsLeft"] - r["expectedIfItStartsAgainAt900"]) > 2 for r in off) else "fits",
                            "it runs in a cycle of 3600 seconds": "fits every reading to within 2 s, those of stage 5 included, which came after the prediction was fixed"
                            if all(abs(r["ipv6RouteSecondsLeft"] - r["expectedIfItCyclesEvery3600"]) <= 2 for r in off) else "does not fit", "why Windows shows it so": "NOT_ESTABLISHED"}}
    with open(out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    for r in rows:
        print(r["utc"], "left", r["ipv6RouteSecondsLeft"], "| 900:", r["expectedIfItStartsAgainAt900"], "| 3600:", r["expectedIfItCyclesEvery3600"], "|", r["routeEndModulo3600"], r["addresses"])
    print(res["CountersSameInAllOfflineReadings"], res["Prediction"], res["Explanations"])


if __name__ == "__main__":
    main(*sys.argv[1:6])
