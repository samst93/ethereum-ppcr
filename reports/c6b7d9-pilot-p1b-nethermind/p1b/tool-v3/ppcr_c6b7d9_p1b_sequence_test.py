"""Test of ppcr_c6b7d9_p1b_sequence.py with the stand-in node; the client is not run.

Cases (the sequencer's own gate is a test stand-in: "simulate:FILE", FILE naming the readings that fail):
  normal       two runs, every gate reading passes: both run, a gate reading is kept before and after each.
  gatebefore   the reading before the second run fails: the sequence stops before it.
  gateafter    the reading after the first run fails: the sequence stops after it.
  followup     the first run's node exits by itself: its follow-up runs, with gate readings around it.
  capskip      a run whose data folder is over its cap is skipped; the next run still runs.
  totalcap     the data root is over the total cap: nothing runs.
  runcap       a run cap of 1 with two runs: the second does not start.
  refusal      the launcher refuses the first run (no bundleExtractDir, T2): the sequence stops.
  breach       the launcher's gate stand-in fails during the first run: the sequence stops.
  totalshare   the total cap leaves the first run less room than its own cap: its launcher gets --cap-bytes, the
               run stops at that share, and the next run does not start (RF3).

Usage: python -I ppcr_c6b7d9_p1b_sequence_test.py --root NEW_DIR --out NEW_FILE.json
"""
import argparse
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def make_case(root, case, runs, fails=(), total_cap=None, max_runs=None, names=None):
    d = os.path.join(root, case)
    for sub in ("specs", "runs", "logs", "db"):
        os.makedirs(os.path.join(d, sub))
    port = 18620
    for name, opts in runs.items():
        port += 1
        node = [os.path.join(HERE, "ppcr_c6b7d9_p1b_dummy_node.py"), "--port", str(port), "--marker",
                os.path.join(d, name + "-marker.txt")] + opts.pop("node", ["--rate", "50"])
        s = {"name": name, "exe": sys.executable, "args": ["-I"] + node, "runDir": os.path.join(d, "runs", name),
             "dataDir": os.path.join(d, "db", opts.pop("db", name)), "rpcUrl": "http://127.0.0.1:%d" % port,
             "expected": "unused", "target": 100, "stableSeconds": 20, "startupSeconds": 30, "timeoutSeconds": 120,
             "stopTimeoutSeconds": 20, "checks": [], "bundleExtractDir": os.path.join(d, "bundle"), "gate": "off"}
        s.update(opts)
        for k in [k for k, v in s.items() if v is None]:
            del s[k]
        with open(os.path.join(d, "specs", name + ".json"), "x", encoding="utf-8") as f:
            json.dump(s, f, indent=1)
    gf = os.path.join(d, "gate-fails.json")
    with open(gf, "x", encoding="utf-8") as f:
        json.dump(list(fails), f)
    args = [sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_sequence.py"), "--specs", os.path.join(d, "specs"),
            "--runs", os.path.join(d, "runs"), "--logs", os.path.join(d, "logs"),
            "--names", ",".join(names or [n for n in runs if not n.endswith("q")]), "--out", os.path.join(d, "sequence.json"),
            "--db-root", os.path.join(d, "db"), "--gate", "simulate:" + gf]
    if total_cap is not None:
        args += ["--total-cap-bytes", str(total_cap)]
    if max_runs is not None:
        args += ["--max-runs", str(max_runs)]
    return d, args


def run_case(d, args):
    p = subprocess.run(args, capture_output=True)
    seq = json.load(open(os.path.join(d, "sequence.json"), encoding="utf-8"))
    gates = sorted(f for f in os.listdir(os.path.join(d, "logs")) if f.startswith("gate-"))
    return p, seq, gates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=False)
    results = {}

    def t(name, ok, detail=None):
        results[name] = {"pass": bool(ok), "detail": detail}

    d, args = make_case(root, "normal", {"A": {}, "B": {}})
    p, seq, gates = run_case(d, args)
    t("normal:done", p.returncode == 0 and seq["StoppedEarly"] is None and [e["name"] for e in seq["Runs"]] == ["A", "B"],
      seq["StoppedEarly"])
    t("normal:gateReadings", gates == ["gate-after-A.json", "gate-after-B.json", "gate-before-A.json", "gate-before-B.json"], gates)
    t("normal:progressFile", len(open(os.path.join(d, "logs", "sequence-progress.jsonl")).read().splitlines()) == 2)

    d, args = make_case(root, "gatebefore", {"A": {}, "B": {}}, fails=["before:B"])
    p, seq, gates = run_case(d, args)
    t("gatebefore:stopped", p.returncode == 2 and "containment check failed before B" in (seq["StoppedEarly"] or "")
      and [e["name"] for e in seq["Runs"]] == ["A"] and not os.path.exists(os.path.join(d, "runs", "B")), seq["StoppedEarly"])

    d, args = make_case(root, "gateafter", {"A": {}, "B": {}}, fails=["after:A"])
    p, seq, gates = run_case(d, args)
    t("gateafter:stopped", p.returncode == 2 and "containment check failed after A" in (seq["StoppedEarly"] or "")
      and not os.path.exists(os.path.join(d, "runs", "B")), seq["StoppedEarly"])

    d, args = make_case(root, "followup", {"A": {"node": ["--rate", "50", "--exit-at", "20"], "db": "a"},
                                           "Aq": {"db": "a"}, "B": {}})
    p, seq, gates = run_case(d, args)
    t("followup:ran", p.returncode == 0 and [e["name"] for e in seq["Runs"]] == ["A", "Aq", "B"] and
      seq["FollowupsStarted"] == 1 and "gate-before-Aq.json" in gates and "gate-after-Aq.json" in gates,
      [e["name"] for e in seq["Runs"]])

    d, args = make_case(root, "capskip", {"C": {"dataDirCapBytes": 1000}, "D": {}})
    os.makedirs(os.path.join(d, "db", "C"))
    with open(os.path.join(d, "db", "C", "big.bin"), "wb") as f:
        f.write(bytes(5000))
    p, seq, gates = run_case(d, args)
    t("capskip:skippedThenRan", p.returncode == 0 and "skipped" in seq["Runs"][0] and seq["Runs"][1]["name"] == "D"
      and seq["RunsStarted"] == 1, seq["Runs"])

    d, args = make_case(root, "totalcap", {"A": {}}, total_cap=1000)
    os.makedirs(os.path.join(d, "db", "other"))
    with open(os.path.join(d, "db", "other", "big.bin"), "wb") as f:
        f.write(bytes(5000))
    p, seq, gates = run_case(d, args)
    t("totalcap:nothingRan", p.returncode == 2 and (seq["StoppedEarly"] or "").startswith("RF3") and seq["Runs"] == [],
      seq["StoppedEarly"])

    d, args = make_case(root, "runcap", {"A": {}, "B": {}}, max_runs=1)
    p, seq, gates = run_case(d, args)
    t("runcap:stopped", p.returncode == 2 and (seq["StoppedEarly"] or "").startswith("run cap") and seq["RunsStarted"] == 1,
      seq["StoppedEarly"])

    d, args = make_case(root, "refusal", {"A": {"bundleExtractDir": None}, "B": {}})
    p, seq, gates = run_case(d, args)
    t("refusal:stopped", p.returncode == 2 and "launcher exit code 4 in A" in (seq["StoppedEarly"] or ""), seq["StoppedEarly"])

    d, args = make_case(root, "breach", {"A": {"node": ["--rate", "1"], "target": 100000, "gate": "required",
                                               "gateSimulation": {"failAfterSeconds": 3}}, "B": {}})
    p, seq, gates = run_case(d, args)
    t("breach:stopped", p.returncode == 2 and "containment check failed during A" in (seq["StoppedEarly"] or "")
      and not os.path.exists(os.path.join(d, "runs", "B")), seq["StoppedEarly"])

    gdir = os.path.join(root, "totalshare", "db", "A")
    d, args = make_case(root, "totalshare", {"A": {"node": ["--rate", "1", "--grow-bytes", "30000000", "--grow-dir", gdir],
                                                   "target": 100000, "dataDirCapBytes": 10 ** 9}, "B": {}},
                        total_cap=10 ** 7 + 5000)
    os.makedirs(os.path.join(d, "db", "other"))
    with open(os.path.join(d, "db", "other", "big.bin"), "wb") as f:
        f.write(bytes(5000))
    p, seq, gates = run_case(d, args)
    ra = json.load(open(os.path.join(d, "runs", "A", "launch_record.json"))) if os.path.exists(
        os.path.join(d, "runs", "A", "launch_record.json")) else {}
    t("totalshare:capPassed", seq["Runs"] and seq["Runs"][0].get("capBytesPassed") == 10 ** 7 and
      (ra.get("WaitEnded") or {}).get("reason", "").startswith("data folder cap (10000000 bytes, from the RF3 total cap)"),
      (seq["Runs"][:1], ra.get("WaitEnded")))
    t("totalshare:nextNotStarted", p.returncode == 2 and (seq["StoppedEarly"] or "").startswith("RF3") and
      not os.path.exists(os.path.join(d, "runs", "B")), seq["StoppedEarly"])

    ok = all(x["pass"] for x in results.values())
    out = {"Test": "ppcr_c6b7d9_p1b_sequence_test.py", "Results": results, "Status": "PASS" if ok else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, indent=2)
        f.write("\n")
    print(out["Status"], "%d/%d" % (sum(x["pass"] for x in results.values()), len(results)))
    for k, x in results.items():
        if not x["pass"]:
            print("  FAIL", k, x["detail"])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
