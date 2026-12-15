"""C6B7D9 RF4, tool-v4: tests of the evaluator (TR8). The statistics are checked against numbers worked out by hand; the
verdicts against whole test sessions of the runner with the stand-in node, evaluated with test mode allowed here only.

Usage: python ppcr_c6b7d9_rf4_evaluate_test.py [--out NEW_FILE.json]
"""
import argparse
import json
import math
import os
import subprocess
import sys
import tempfile
import traceback
from concurrent.futures import ThreadPoolExecutor

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_evaluate as V  # noqa: E402
import ppcr_c6b7d9_rf4_runner_test as RT  # noqa: E402
import ppcr_c6b7d9_rf4_testkit as K  # noqa: E402

ROOT = tempfile.mkdtemp(prefix="rf4-evaluate-test-")


def eq(name, got, want):
    assert got == want, "%s: got %r, want %r" % (name, got, want)


def near(name, got, want, tol=1e-9):
    assert got is not None and abs(got - want) <= tol, "%s: got %r, want %r" % (name, got, want)


def least_squares():
    f = V.ols([1, 2, 3, 4], [2, 4, 5, 4])
    near("slope", f["b"], 0.7), near("intercept", f["a"], 2.0)
    near("standard error of the slope", f["seB"], math.sqrt(1.15 / 5))          # residuals -0.7, 0.6, 0.9, -0.8
    near("R squared", f["r2"], 1 - 2.3 / 4.75)
    eq("the same x everywhere", V.ols([1, 1, 1], [1, 2, 3]), None)
    eq("two points", V.ols([1, 2], [1, 2]), None)
    eq("all y the same", V.ols([1, 2, 3], [5, 5, 5])["r2"], None)


def squared_term():
    c, se = V.quadratic_term([1, 2, 3, 4, 5], [1, 4, 9, 16, 25])
    near("exact square", c, 1.0, 1e-9)
    assert se < 1e-6, se
    # y = x^2 plus (0.1, -0.2, 0, 0.2, -0.1): solved by hand from the normal equations in centred x
    c, se = V.quadratic_term([1, 2, 3, 4, 5], [1.1, 3.8, 9.0, 16.2, 24.9])
    x, y = [-2, -1, 0, 1, 2], [1.1, 3.8, 9.0, 16.2, 24.9]
    s0, s2, s4 = 5, 10, 34
    t0, t1, t2 = sum(y), sum(a * b for a, b in zip(x, y)), sum(a * a * b for a, b in zip(x, y))
    c2 = (s0 * t2 - s2 * t0) / (s0 * s4 - s2 * s2)
    c0, c1 = (t0 - c2 * s2) / s0, t1 / s2
    rss = sum((b - c0 - c1 * a - c2 * a * a) ** 2 for a, b in zip(x, y))
    near("the squared term", c, c2, 1e-9)
    near("its standard error", se, math.sqrt(rss / 2 * s0 / (s0 * s4 - s2 * s2)), 1e-9)
    eq("too few values", V.quadratic_term([1, 1, 2, 2], [1, 2, 3, 4]), None)


def time_model_checks():
    geth = [5.0 + (e % 7) * 2 for e in range(550)]
    geth[300:310] = [500.0] * 10
    exact = {e: 2.0 + 3.0 * geth[e] for e in range(16, 60)}
    m = V.time_model(exact, geth, 59)
    near("slope", m["fit"]["b"], 3.0, 1e-6)
    near("central: 550 a + b x the sum", m["central"], 1100.0 + 3.0 * sum(geth), 1e-3)
    near("ratio", m["ratioModel"]["ratio"], sum(exact.values()) / sum(geth[16:60]), 1e-9)
    near("ratio model: the measured seconds, then geth's remaining time", V.time_model(exact, geth, 59, 7000.0)["ratioModel"]["import"],
         7000.0 + m["ratioModel"]["ratio"] * sum(geth[60:]), 1e-6)
    eq("a residual for every archive in the fit", sorted(map(int, m["fit"]["residuals"])), list(range(16, 60)))
    eq("held-out archives", m["heldOut"]["archives"], 11)                      # ceil(44 / 4)
    eq("only far extrapolation is flagged", [x[:17] for x in m["flags"]], ["far extrapolation"])
    near("its factor", m["farExtrapolation"], round(500 / 17, 1))
    curved = {e: geth[e] ** 2 for e in range(16, 60)}
    f = V.time_model(curved, geth, 59)["flags"]
    assert any("curve" in x for x in f), f
    few = V.time_model({e: 1.0 * e for e in range(16, 40)}, geth, 39)
    assert any("fewer than 32" in x for x in few["flags"]), few["flags"]
    drift = {e: 10 + 0.5 * e + (1 if e % 2 else -1) for e in range(16, 60)}
    f = V.time_model(drift, geth, 59)["flags"]
    assert any("residuals by height" in x for x in f), f


def geth_figures():
    p = K.write(os.path.join(ROOT, "c5i.json"), K.c5i_record(lambda e: float(e), lambda e: 10 ** 9 + e))
    g = V.geth_record(p, C.sha256_file(p))
    eq("archives 0 to 15 take 16's seconds, 299 the mean of its neighbours", (g["seconds"][0], g["seconds"][15], g["seconds"][298:301]), (16.0, 16.0, [298.0, 299.0, 300.0]))
    eq("the database after each archive", (g["database"][15], g["database"][16], g["database"][549], len(g["seconds"])), (None, 10 ** 9 + 16, 10 ** 9 + 549, 550))
    try:
        V.geth_record(p)
        raise AssertionError("another record was accepted")
    except SystemExit:
        pass


GEN_T = 1_000_000.0


def made_up(n, first, last, geth, start, before, arenas, adds):
    """One made-up session at full scale: Nethermind takes 2 + 3 t_G seconds an archive, and its folder is 1.2 times geth's
    database, plus arena files. before: the folder when it starts; adds: the growth of (its import run's start, its query run)."""
    s = V.Session.__new__(V.Session)
    t, ends, disk = start + 100.0, {}, [{"epoch": start, "folder": before}]
    size = lambda e, extra: {"allocated": int(1.2 * geth["database"][e]) + extra, "arenaFiles": 0, "arenaAllocated": arenas}  # noqa: E731
    disk.append({"epoch": t, "folder": dict(before, allocated=before["allocated"] + adds[0])})
    for e in range(first, last + 1):
        t += 2.0 + 3.0 * geth["seconds"][e]
        ends[str(e)] = {"t": t, "seen": t, "block": C.archive_end(e, C.LIMITS)}
        if geth["database"][e]:
            disk.append({"epoch": t + 1.0, "folder": size(e, arenas + before["drift"] + adds[0])})
    stop = disk[-1]["folder"]
    disk.append({"epoch": t + 50.0, "folder": stop})
    new = 25 * C.GIB if n == 1 else 0
    after = dict(stop, allocated=stop["allocated"] + adds[1] + new, arenaAllocated=stop["arenaAllocated"] + new, arenaFiles=25 if n == 1 else 0,
                 drift=before["drift"] + sum(adds))
    disk.append({"epoch": t + 120.0, "folder": after})
    fb, lb = first * 8192 or 1, C.archive_end(last, C.LIMITS)
    s.dir, s.expected, s.gaps, s.notes, s.gate, s.events, s.allow_test = "x", None, [], [], [], [], False
    s.rec = {"Approval": {"session": n}, "Limits": C.LIMITS}
    s.disk, s.query = disk, {}
    s.mem = [{"epoch": t, "memory": {"available": 5 * C.GB, "commit": 14 * C.GB, "commitShare": 0.45},
              "node": {"workingSet": 1_500_000_000, "private": 2_000_000_000, "commit": 3_000_000_000}}]
    s.runs = {"import": {"startEpoch": start + 1, "exitEpoch": t + 40, "firstBlock": fb, "target": lb, "archiveEnds": ends, "problems": [],
                         "firstProgress": {"t": start + 100.0, "seen": start + 100.0, "block": fb}, "lastProgress": {"t": t, "seen": t, "block": lb}},
              "query": {"startEpoch": t + 60, "exitEpoch": t + 110}}
    e = {"session": n, "verdict": "MEASURED", "why": [], "AC": {"AC1": "CONTAINED", "AC5": True}, "lastBlock": lb, "head": lb, "peaks": s.peaks(),
         "overheads": {"importSeconds": t - start - 100.0, "overheadSeconds": 3600.0 if n == 1 else 5400.0}}
    return s, e, t + 1000.0, after


def worked_example():
    """Section 14 on two made-up sessions whose answers follow by hand: t_N = 2 + 3 t_G, r = 1.2, and known restarts."""
    seconds = lambda e: 5.0 + (e % 7) * 2 + (400.0 if 300 <= e < 310 else 0.0)  # noqa: E731
    geth = V.full_geth({e: seconds(e) for e in range(16, 550)}, {e: 3 * 10 ** 9 + e * 600_000_000 for e in range(16, 550)})
    empty = {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}
    s1, e1, t, folder = made_up(1, 0, 127, geth, GEN_T, empty, 0, (0, 1_000))
    s2, e2, _, folder = made_up(2, 128, 167, geth, t, folder, 25 * C.GIB, (776_089, 500_000))
    r = V.estimates([s1, s2], [e1, e2], geth, 776_089)
    total, db, arena, g = sum(geth["seconds"]), geth["database"][549], C.GIB, 776_089
    eq("restarts in order", [(x["restart"], x["session"], x["run"], x["folderGrowth"]) for x in r["restarts"]["all"]],
       [(1, 1, "query", 25 * arena + 1_000), (2, 2, "import", g), (3, 2, "query", 500_000)])
    eq("g is the largest later one", r["restarts"]["g"], g)
    eq("the first archive of each run is left out of the fit", [x["archive"] for x in r["leftOut"]], [0, 128])
    eq("archives measured, and K", (r["measuredArchives"], r["lastArchive"], r["time"]["model"]["usable"]), (166, 167, 151))
    imp = 1100.0 + 3.0 * total
    n = math.ceil(imp / (23.25 * 3600))
    near("time, central", r["time"]["central"]["importSeconds"], imp, 1e-2)
    near("with overheads", r["time"]["central"]["seconds"], imp + n * 4500.0, 1e-2)
    near("high: the largest overhead", r["time"]["high"]["seconds"], imp + n * 5400.0, 1.0)
    near("the intercept's part", r["time"]["interceptPart"], 1100.0, 1e-2)
    assert r["time"]["flags"] and any("far" in x for x in r["time"]["flags"]), r["time"]["flags"]
    d = r["disk"]
    near("r(K), net of the 25 arena files", d["r"]["value"], 1.2, 1e-4)
    near("a new database", d["central"]["newDatabase"], d["r"]["value"] * db + 26 * arena + (2 * n - 2) * g, 1.0)
    near("high", d["high"]["newDatabase"], 1.25 * d["r"]["largest"] * db + 26 * arena + (2 * n - 2) * g, 1.0)
    near("RF4's database continued", d["central"]["continuedTotal"], d["r"]["value"] * db + 25 * arena + arena + 2 * n * g, 1.0)
    near("the extra space", d["central"]["continuedExtra"], d["central"]["continuedTotal"] - folder["allocated"], 1.0)
    eq("memory", {k: v["high"] for k, v in r["memory"]["values"].items()}, {"workingSet": V.GETH_PEAK, "privateBytes": V.GETH_PEAK, "commit": 6_000_000_000,
                                                                          "computerCommitHighest": 28 * C.GB})
    near("the table of archives", r["archives"]["table"]["100"]["seconds"], 2.0 + 3.0 * seconds(100), 1e-6)
    c = V.continuity([s1, s2], [e1, e2])
    eq("the resume", [(x["headRead"], x["nextFirstBlock"], x["resumedAtHeadPlusOne"], x["stateAfterResumingEqualsGeth"], x["everyBlockExecutedOnceInOrder"]) for x in c],
       [(1048575, 1048576, "VERIFIED", "VERIFIED", "NOT_ESTABLISHED")])
    ends = s2.runs["import"]["archiveEnds"]
    s2.gaps = [{"series": "progress lines", "from": ends["139"]["t"] + 1, "to": ends["139"]["t"] + 2}]
    e2["verdict"] = "INCOMPLETE"
    r = V.estimates([s1, s2], [e1, e2], geth, 776_089)
    eq("an archive that spans a gap is left out, and listed", ([x["archive"] for x in r["leftOut"]], r["measuredArchives"], r["incompleteSessionsUsed"]), ([0, 140, 128], 165, [2]))
    r = V.estimates([s1], [e1], geth, 776_089)
    assert r["restarts"]["gUnavailable"] and any("not measured" in x for x in r["disk"]["flags"]), r["disk"]["flags"]
    e1["verdict"] = e2["verdict"] = "INVALID"
    eq("INVALID sessions are never used", V.estimates([s1, s2], [e1, e2], geth, 776_089)["made"], False)


def whole_verdicts():
    """CL-13's table, in its order."""
    e = lambda v, ac1="CONTAINED", last=0: {"verdict": v, "AC": {"AC1": ac1}, "lastBlock": last}  # noqa: E731
    top = C.ceiling_block(C.LIMITS)
    for evals, want in (([], "NOT_RUN"), ([e("NOT_RUN")], "NOT_RUN"), ([e("INVALID")], "INVALID"),
                        ([e("INVALID"), e("NOT_RUN")], "INVALID"), ([e("INCOMPLETE")], "INCOMPLETE"), ([e("INCOMPLETE"), e("INVALID")], "INCOMPLETE"),
                        ([e("INCOMPLETE"), e("MEASURED_TO_CAP")], "PARTIAL"), ([e("MEASURED", last=1048575)], "PARTIAL"),
                        ([e("MEASURED", last=1048575), e("MEASURED", last=top)], "MEASURED"),
                        ([e("MEASURED", last=1048575), e("INCOMPLETE", last=top)], "PARTIAL"),
                        ([e("MEASURED"), e("VALIDITY_FAILED")], "FINDING"), ([e("INCOMPLETE"), e("IMPORT_REJECTED")], "FINDING"),
                        ([e("MEASURED"), e("INVALID", ac1="FAILED")], "FAILED_CONTAINMENT")):
        eq(str([x["verdict"] for x in evals]), V.rf4_verdict(evals), want)
    eq("a containment failure in the start check", V.rf4_verdict([], True), "FAILED_CONTAINMENT")


CASES = {"d1": "MEASURED", "time limit": "MEASURED_TO_CAP", "gate fails": "INVALID", "battery stays": "INCOMPLETE",
         "wrong state root": "VALIDITY_FAILED", "import error": "IMPORT_REJECTED", "node exits": "INCOMPLETE", "disk reserve": "INCOMPLETE",
         "owner stops": "MEASURED_TO_CAP"}


def session_verdicts():
    def one(name):
        fn, kw = RT.CASES[name]
        r = RT.Run(ROOT, "v-" + name.replace(" ", "-"), **kw)
        r.go("session", Target="D1", hook=r.ctrl_c if name == "owner stops" else None)
        s = V.Session(r.c.folder("session-1"), allow_test=True)
        return name, s.evaluate(), V.Session(r.c.folder("session-1")).evaluate()["verdict"]
    with ThreadPoolExecutor(5) as ex:
        got = list(ex.map(one, CASES))
    for name, e, strict in got:
        eq("%s: verdict (%s)" % (name, e["why"]), e["verdict"], CASES[name])
        eq("%s: test mode is refused" % name, strict, "INVALID")
    by = {n: e for n, e, _ in got}
    good = os.path.join(ROOT, "v-d1", "sessions")
    good = os.path.join(good, sorted(os.listdir(good))[0])
    exp = C.read_json(os.path.join(ROOT, "v-d1", "expected.json"))
    eq("AC5 checked again from the recorded hashes", V.Session(good, allow_test=True, expected=exp).evaluate()["verdict"], "MEASURED")
    q = os.path.join(good, "query", "query_results.json")
    r = C.read_json(q)
    r["archiveEnds"][2]["stateRoot"] = "0x" + "12" * 32                  # still marked as passed by the runner
    K.write(q, r)
    e = V.Session(good, allow_test=True, expected=exp).evaluate()
    eq("a wrong state root is found here", (e["verdict"], "[2]" in e["why"][0]), ("VALIDITY_FAILED", True))
    eq("containment failure ends RF4", V.rf4_verdict([by["gate fails"]]), "FAILED_CONTAINMENT")
    eq("no gaps in the good session", by["d1"]["AC"], {"AC1": "CONTAINED", "AC2": True, "AC3": True, "AC4": True, "AC5": True, "AC6": True})
    assert by["d1"]["overheads"]["importSeconds"] > 0 and by["d1"]["overheads"]["overheadSeconds"] > 0, by["d1"]["overheads"]


def bad_endings():
    """Sessions that end badly, and the sessions after them: a sleeping computer, a closed window, a node Windows refuses."""
    want = {"sleeps": ["INCOMPLETE"], "closed window": ["INCOMPLETE", "MEASURED"], "node refused": ["NOT_RUN", "MEASURED"],
            "runner fault": ["INCOMPLETE"], "watcher finds": ["INCOMPLETE"], "passes target": ["INCOMPLETE"]}

    def one(name):
        fn, kw = RT.CASES[name]
        r = RT.Run(ROOT, "b-" + name.replace(" ", "-"), **kw)
        fn(r)
        return name, r, [V.Session(os.path.join(r.c.root, "sessions", f), allow_test=True) for f in V.session_folders(r.c.ledger())]
    with ThreadPoolExecutor(5) as ex:
        got = {n: (r, s) for n, r, s in ex.map(one, want)}
    for name, (r, sessions) in got.items():
        e = [s.evaluate() for s in sessions]
        eq("%s (%s)" % (name, [x["why"] for x in e]), [x["verdict"] for x in e], want[name])
        V.margins(sessions)
    r, sessions = got["closed window"]
    e = [s.evaluate() for s in sessions]
    eq("sessions by number", [x["session"] for x in e], [1, 2])
    eq("RF4 after it", V.rf4_verdict(e), "PARTIAL")
    nw = os.path.join(got["watcher finds"][1][0].dir, "netwatch", "watch", "netwatch_events.jsonl")
    with open(nw, "a", encoding="utf-8") as f:
        f.write(json.dumps({"kind": "finding", "entry": "tcp <own-address>:1 -> 203.0.113.1:2 ESTABLISHED", "rules": ["open connection"]}) + "\n" + '{"cut short')
    e = V.Session(got["watcher finds"][1][0].dir, allow_test=True).evaluate()
    eq("a connection that was made", (e["verdict"], e["AC"]["AC1"], V.rf4_verdict([e])), ("INVALID", "FAILED", "FAILED_CONTAINMENT"))
    with open(os.path.join(sessions[0].dir, "gate.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps({"epoch": 1.0, "passed": False, "failures": ["x"], "breach": True}) + "\n")
    eq("a containment failure before the window closed", V.Session(sessions[0].dir).evaluate()["AC"], {"AC1": "FAILED"})
    c5i = K.write(os.path.join(ROOT, "c5i-2.json"), K.c5i_record(lambda e: 10.0 + e % 9, lambda e: e * 10 ** 8))
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_rf4_evaluate.py"), "--sessions", r.c.cfg["sessionsDir"], "--ledger",
                        r.c.cfg["ledger"], "--geth-index", r.c.cfg["gethIndex"], "--c5i-record", c5i, "--test-c5i-sha256", C.sha256_file(c5i),
                        "--expected", r.c.cfg["expected"], "--out",
                        os.path.join(ROOT, "evaluation.json")], capture_output=True, text=True)
    eq("the whole evaluation (%s)" % (p.stdout + p.stderr)[-600:], (p.returncode, p.stdout.splitlines()[0]), (0, "RF4: FAILED_CONTAINMENT"))


def margin_triggers():
    class S:
        def __init__(self, folder, ws, h, breaches=()):
            self.runs, self.rec = {"import": {}}, {"BudgetBreaches": list(breaches), "Approval": {"session": 1}}
            self._r = {"folder": folder, "workingSet": ws, "duringShutdown": h, "inStartUps": {"folder": 25 * C.GIB, "workingSet": 0}}

        def rises(self):
            return self._r

        def overshoots(self):
            return []

        def peaks(self):
            return dict.fromkeys(("freeLowest", "availableLowest", "privateBytes", "commit", "commitShareHighest"))
    G5, H2 = 5 * 10 ** 9, 2 * (1 << 30)
    m = V.margins([S(G5, 500_000_000, H2)])
    eq("at the margins, with the first restart's arena files reported apart", (m["status"], m["inStartUps"]["folder"]), ("MARGINS_HOLD", 25 * C.GIB))
    eq("folder", V.margins([S(G5 + 1, 0, None)])["status"], "REVISE_THRESHOLDS")
    eq("shutdown", V.margins([S(0, 0, H2 + 1)])["status"], "REVISE_THRESHOLDS")
    lim, GB = C.LIMITS, 10 ** 9
    s = V.Session.__new__(V.Session)
    s.rec = {"ImportAdmission": {"reserve": 0}, "Limits": lim}
    s.disk = [{"epoch": t, "folder": {"allocated": x}} for t, x in ((100, 78 * GB), (115, 79 * GB), (130, 80 * GB), (900, 99 * GB))]
    s.mem, s.runs = [], {"import": {"stop": {"ids": ["SC2"], "requested": 116}, "exitEpoch": 140}}
    eq("the overshoot of session 1's data threshold", [(x["threshold"], x["overshoot"]) for x in s.overshoots()], [(78_861_487_104, 80 * GB - 78_861_487_104)])
    eq("a budget reached", V.margins([S(0, 0, None, [{"budget": "workingSetBudget"}])])["status"], "REVISE_THRESHOLDS")


TESTS = [least_squares, squared_term, time_model_checks, geth_figures, worked_example, whole_verdicts, margin_triggers, session_verdicts, bad_endings]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    res = []
    for t in TESTS:
        try:
            t()
            res.append({"name": t.__name__, "passed": True, "note": ""})
        except Exception as e:
            res.append({"name": t.__name__, "passed": False, "note": "%s\n%s" % (e, traceback.format_exc(limit=2))})
        print("%-22s %s %s" % (t.__name__, "PASS" if res[-1]["passed"] else "FAIL", res[-1]["note"][:1500]))
    bad = [r for r in res if not r["passed"]]
    print("evaluate test: %d tests, %d failed" % (len(res), len(bad)))
    if a.out:
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump({"tests": res}, f, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
