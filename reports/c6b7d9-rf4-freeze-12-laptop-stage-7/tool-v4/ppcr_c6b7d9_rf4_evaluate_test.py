"""C6B7D9 RF4, tool-v4: tests of the evaluator (TR8). The statistics are checked against numbers worked out by hand; the
verdicts against whole test sessions of the runner with the stand-in node, evaluated with test mode allowed here only.

Usage: python ppcr_c6b7d9_rf4_evaluate_test.py [--out NEW_FILE.json]
"""
import argparse
import copy
import json
import math
import os
import subprocess
import sys
import tempfile
import time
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


def overshoot_after_a_stop():
    """TV4-05: an import stopped by a resource limit, whose head then turns out to lie beyond its target."""
    fn, kw = RT.CASES["TV4-05 query overshoot"]
    r = RT.Run(ROOT, "overshoot", **kw)
    r.go("session", Target="D1")
    e = V.Session(r.c.folder("session-1"), allow_test=True).evaluate()
    eq("verdict (%s)" % e["why"], e["verdict"], "INCOMPLETE")
    assert any("SC8" in x for x in e["notes"] + e["why"]), e


def interrupted_sessions():
    """TV4-06: a runner that dies after the import's record is written, and one that fails: their figures are never used."""
    for name, n in (("TV4-06 crash", 1), ("runner fault", 1)):
        fn, kw = RT.CASES[name]
        r = RT.Run(ROOT, "x-" + name.replace(" ", "-"), **kw)
        if name == "runner fault":
            r.use(testFaultAfter=8)
        r.go("session", Target="D1", fault="crash after import" if n and "crash" in name else None)
        s = V.Session(r.c.folder("session-1"), allow_test=True)
        e = s.evaluate()
        old, V.C.LIMITS = V.C.LIMITS, dict(V.C.LIMITS, blocksPerArchive=K.BPA)
        try:
            w = V.walk([s], [e])
        finally:
            V.C.LIMITS = old
        assert s.runs["import"]["archiveEnds"], "the surviving record holds archive ends"
        eq("%s: what is used of it" % name, (e["verdict"], w["times"], w["sizes"], w["last"]), ("INCOMPLETE", {}, {}, None))


def finding_sessions():
    """F8-04: a session with a finding stays a finding. What it measured is kept apart, and enters no ordinary estimate."""
    geth = V.full_geth({e: 5.0 + e % 7 for e in range(16, 550)}, {e: 3 * 10 ** 9 + e * 600_000_000 for e in range(16, 550)})
    got, all_kept = {}, {}
    for name, dummy, verdict in (("import error", {"failAt": 70, "rate": 12}, "IMPORT_REJECTED"), ("wrong state root", {"wrongHashAt": 59, "rate": 12}, "VALIDITY_FAILED")):
        r = RT.Run(ROOT, "f-" + name.replace(" ", "-"), dummy=dummy)
        r.go("session", Target="D1")
        s = V.Session(r.c.folder("session-1"), allow_test=True)
        e = s.evaluate()
        old, V.C.LIMITS = V.C.LIMITS, dict(V.C.LIMITS, blocksPerArchive=K.BPA)
        try:
            assert V.T.archive_times(s.runs["import"], V.C.LIMITS), "the record holds usable times"
            w, est = V.walk([s], [e]), V.estimates([s], [e], geth, 1)
        finally:
            V.C.LIMITS = old
        got[name] = (e["verdict"], w["times"], w["sizes"], est["made"]) == (verdict, {}, {}, False) or (e["verdict"], "used", w["times"])
        all_kept[name] = (e, est.get("setAside"))
    eq("nothing of them enters an ordinary estimate", got, {"import error": True, "wrong state root": True})
    for (name, (e, kept)), verdict in zip(all_kept.items(), ("IMPORT_REJECTED", "VALIDITY_FAILED")):
        eq("%s: kept apart" % name, [(x["session"], x["verdict"], bool(x["archiveSeconds"]), x["peaks"] == e["peaks"]) for x in kept], [(1, verdict, True, True)])


def import_time_accounts():
    """F8-05: the ratio model's measured part, and where every other second of import time went."""
    geth = V.full_geth({e: 5.0 + (e % 7) * 2 for e in range(16, 550)}, {e: 3 * 10 ** 9 + e * 600_000_000 for e in range(16, 550)})
    g, empty = geth["seconds"], {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}
    tn = lambda es: sum(2.0 + 3.0 * g[e] for e in es)  # noqa: E731
    s1, e1, t, folder = made_up(1, 0, 127, geth, GEN_T, empty, 0, (0, 1_000))
    s2, e2, t, folder = made_up(2, 128, 167, geth, t, folder, 25 * C.GIB, (776_089, 500_000))
    s3, e3, _, _ = made_up(3, 168, 200, geth, t, folder, 25 * C.GIB, (1_000, 1_000))
    ends = s2.runs["import"]["archiveEnds"]
    s2.gaps = [{"series": "progress lines", "from": ends["139"]["t"] + 1, "to": ends["139"]["t"] + 2}]
    e2["verdict"] = "INCOMPLETE"
    r = V.estimates([s1, s2, s3], [e1, e2, e3], geth, 1)
    fit = [e for e in range(16, 201) if e not in (128, 140, 168)]
    ratio = tn(fit) / sum(g[e] for e in fit)
    gap = (r["time"]["ratioModelImport"], tn(e for e in range(201) if e != 140) + ratio * (g[140] + sum(g[201:])))
    unused = dict(e2, verdict="INCOMPLETE", eligible=False, notEligible="the runner's own fault ended it")
    r2 = V.estimates([s1, s2, s3], [e1, unused, e3], geth, 1)
    fit2 = [e for e in range(16, 201) if not 128 <= e <= 168]
    ratio2 = tn(fit2) / sum(g[e] for e in fit2)
    hole = (r2["time"]["ratioModelImport"], tn([*range(128), *range(168, 201)]) + ratio2 * (sum(g[128:168]) + sum(g[201:])))
    assert abs(gap[0] - gap[1]) < 1e-3 and abs(hole[0] - hole[1]) < 1e-3, "got and want, for an archive that spans a gap and for a session that is not used: %s, %s" % (gap, hole)
    a = r["time"]["importTime"]
    near("observed", a["observedSeconds"], tn(range(201)), 1e-3)
    near("used as measured", a["measuredPartSeconds"], tn(e for e in range(201) if e != 140), 1e-3)
    eq("what was left out of it", [(x["session"], x["archives"], x["why"][:12]) for x in a["leftOutOfTheMeasuredPart"]], [(2, [140, 140], "it spans a g")])
    near("the two add up", a["measuredPartSeconds"] + sum(x["seconds"] for x in a["leftOutOfTheMeasuredPart"]), a["observedSeconds"], 1e-6)
    near("the ratio's numerator", a["ratioNumeratorSeconds"], tn(fit), 1e-3)
    near("what is in the measured part, but not in the ratio", sum(x["seconds"] for x in a["notInTheRatio"]), tn([*range(16), 128, 168]), 1e-3)
    e2, r = unused, r2
    eq("the archives of a session that is not used are named", r["time"]["importTime"]["estimatedUpToK"]["archives"], [[128, 167]])
    up, want = r["time"]["importTime"]["estimatedUpToK"], ratio2 * sum(g[128:168])
    near("what the ratio stands in for up to K", up["seconds"], want, 1e-3)
    near("and its share", up["shareOfTheTimeUpToK"], want / (want + tn([*range(128), *range(168, 201)])), 1e-4)
    eq("its class", up["class"], "ASSUMPTION")
    ends = s3.runs["import"]["archiveEnds"]
    last = s3.runs["import"]["lastProgress"]
    s3.runs["import"]["lastProgress"] = dict(last, t=last["t"] + 33.0, block=last["block"] + 4000)
    e3["overheads"]["importSeconds"] += 33.0
    e3["lastBlock"] = e3["head"] = last["block"] + 4000
    again = V.estimates([s1, s2, s3], [e1, e2, e3], geth, 1)["time"]
    near("time after the last whole archive is beyond K", again["ratioModelImport"], r["time"]["ratioModelImport"], 1e-6)


def launch_checks():
    """F8-01, seen by the evaluator: a program that ran without a last gate check that passed has no whole containment evidence."""
    r = RT.Run(ROOT, "launch")
    r.go("session", Target="D1")
    d = r.c.folder("session-1")
    f = os.path.join(d, "gate.jsonl")
    lines = C.read_jsonl(f)
    eq("as recorded", V.Session(d, allow_test=True).ac1()[0], "CONTAINED")
    last = [i for i, x in enumerate(lines) if str(x.get("note")).startswith("the last check before a start")]
    assert len(last) == 2, len(last)

    def again(new):
        with open(f, "w", encoding="utf-8") as h:
            h.writelines(json.dumps(x) + "\n" for x in new)
        return V.Session(d, allow_test=True).ac1()[0]
    eq("the import's last check could not be made", again([dict(x, passed=None) if i == last[0] else x for i, x in enumerate(lines)]), "NOT_ESTABLISHED")
    eq("the query-only run's is missing", again([x for i, x in enumerate(lines) if i != last[1]]), "NOT_ESTABLISHED")
    eq("as it was", again(lines), "CONTAINED")
    e = V.Session(d, allow_test=True).evaluate()
    eq("each start, with its own gate reading", [(x["run"], x["gatePassed"], 0 <= x["gateToStartSeconds"] < 2) for x in e["launches"]], [("session1-import", True, True), ("session1-query", True, True)])


def wait_records():
    """F9-01, seen by the evaluator: phase B's own readings count for AC1, from the first one on."""
    r = RT.Run(ROOT, "wait")
    r.go("session", Target="D1")
    d = r.c.folder("session-1")
    f = os.path.join(d, "gate-wait.jsonl")
    lines = C.read_jsonl(f)
    up, odd = {"passed": False, "failures": ["P1 interface up: x"]}, {"passed": False, "failures": ["P9 something else"]}
    moved = [dict(lines[0]["hardwareCounters"][0], outOctets=7)]

    def again(new):
        with open(f, "w", encoding="utf-8") as h:
            h.writelines(json.dumps(x) + "\n" for x in new)
        return V.Session(d, allow_test=True).ac1()[0]
    got = {"as recorded": again(lines), "an interface up before the passes": again([dict(lines[0], **up)] + lines), "an unknown failure before them": again([dict(lines[0], **odd)] + lines),
           "a reading that could not be made": again([{"passed": False, "failures": ["a check could not be made: x"]}] + lines), "other counters at first": again([dict(lines[0], hardwareCounters=moved)] + lines),
           "no record of the wait": again([]), "a minute between the wait and the checks that follow": again([dict(x, epoch=x["epoch"] - 60) for x in lines])}
    eq("AC1", got, {"as recorded": "CONTAINED", "an interface up before the passes": "FAILED", "an unknown failure before them": "NOT_ESTABLISHED", "a reading that could not be made": "NOT_ESTABLISHED",
                    "other counters at first": "FAILED", "no record of the wait": "NOT_ESTABLISHED", "a minute between the wait and the checks that follow": "NOT_ESTABLISHED"})
    again(lines)


def no_time_fit():
    """TV4-09: without a time fit there is no number of sessions, and none may be made up."""
    geth = V.full_geth({e: 5.0 + e % 7 for e in range(16, 550)}, {e: 3 * 10 ** 9 + e * 600_000_000 for e in range(16, 550)})
    empty = {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}
    s1, e1, t, folder = made_up(1, 0, 65, geth, GEN_T, empty, 0, (0, 1_000))
    s2, e2, _, _ = made_up(2, 66, 68, geth, t, folder, 25 * C.GIB, (776_089, 500_000))
    for k in [k for k in s1.runs["import"]["archiveEnds"] if int(k) < 64]:
        del s1.runs["import"]["archiveEnds"][k]                          # only a few times are left: 65, 67 and 68
    s2.runs["import"]["archiveEnds"].pop("67")
    r = V.estimates([s1, s2], [e1, e2], geth, 776_089)
    assert not r["time"]["model"].get("fit"), r["time"]["model"]
    d = r["disk"]["central"]
    eq("no number of sessions, and no total that needs one", (d["sessions"], d["newDatabase"], d["continuedTotal"]), (None, None, None))
    near("what does not depend on it is given", d["newDatabaseWithoutSessionTerm"], r["disk"]["r"]["value"] * geth["database"][549] + 26 * C.GIB, 1.0)


def odd_durations_and_partial_imports():
    """Question 2: archives that seem to take no time, and an archive imported in parts over three sessions."""
    geth = V.full_geth({e: 5.0 + e % 7 for e in range(16, 550)}, {e: 3 * 10 ** 9 + e * 600_000_000 for e in range(16, 550)})
    empty = {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}
    s1, e1, t, folder = made_up(1, 0, 127, geth, GEN_T, empty, 0, (0, 1_000))
    s2, e2, t, folder = made_up(2, 128, 130, geth, t, folder, 25 * C.GIB, (776_089, 500_000))
    s3, e3, _, _ = made_up(3, 130, 170, geth, t, folder, 25 * C.GIB, (1_000, 1_000))
    s2.runs["import"]["archiveEnds"].pop("130")                          # session 2 stopped inside archive 130; session 3 finished it
    ends = s3.runs["import"]["archiveEnds"]
    ends["150"]["t"] = ends["149"]["t"]                                  # two ends in the same second
    ends["160"]["t"] = ends["159"]["t"] - 5                              # a clock that went back
    w = V.walk([s1, s2, s3], [e1, e2, e3])
    eq("the archive imported in parts is not timed", 130 in w["times"], False)
    eq("nor those that took no time or less", [k for k in (150, 160) if k in w["times"]], [])
    assert min(w["times"].values()) > 0 and 149 in w["times"] and 129 in w["times"], min(w["times"].values())
    listed = {x["archive"] for x in w["leftOut"]}
    assert {128, 130, 150, 160} <= listed, listed
    assert V.estimates([s1, s2, s3], [e1, e2, e3], geth, 1)["made"]


def rewrite_manifest(d):
    import ppcr_c6b7d9_rf4_bundle as B
    path = os.path.join(d, "RECORDS_MANIFEST.json")
    found = B.listing(d)
    assert not found["errors"] and not found["others"]
    found["files"].pop("RECORDS_MANIFEST.json", None)
    K.write(path, {"Stage": C.STAGE, "Folder": os.path.basename(d), "files": found["files"]})


def real_records(d, length=83_700, program_files=True):
    """The records of a real session of that length, up to its time limit, made up. program_files: with the evidence for the client's
    unpacked files (F10-01)."""
    t0 = 1_800_000_000.0
    for x in ("import", "query", os.path.join("netwatch", "watch")):
        os.makedirs(os.path.join(d, x))
    end, lim, n_gate, n_disk, n_prog = t0 + length, C.LIMITS, (length + 1_700) // 2, (length + 1_800) // 15, length - 99
    head = 12 * (length - 100)
    ends = range((head + 1) // 8192)
    hw = [[7, 5, 5, 5], [9, 0, 0, 0]]

    def lines(name, it):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x) + "\n" for x in it)
    node = {"workingSet": 10 ** 9, "private": 10 ** 9, "commit": 2 * 10 ** 9, "pageFaults": 5, "peakWorkingSet": 10 ** 9}
    starts = {10, (length + 70) // 2}                                                 # the last checks before the import and the query-only run
    lines("gate.jsonl", (dict({"epoch": t0 + 2 * i, "passed": True, "failures": [], "counters": hw}, **({"note": C.LAST_CHECK} if i in starts else {})) for i in range(n_gate)))
    lines("gate-wait.jsonl", ({"epoch": t0 - 10 + 2 * i, "passed": True, "failures": [], "reading": min(5, i + 1), "full": i == 5, "hardwareCounters": [
        {"ifIndex": k, "name": "x", "outOctets": a, "outUcastPkts": b, "outNUcastPkts": c} for k, a, b, c in hw]} for i in range(6)))
    lines("memory.jsonl", ({"epoch": t0 + 2 * i, "memory": {"available": 5 * 10 ** 9, "commit": 10 ** 10, "commitShare": 0.4}, "node": node} for i in range(n_gate)))
    lines("disk.jsonl", ({"epoch": t0 + 15 * i, "folder": {"allocated": 10 ** 6 * i, "arenaFiles": 0, "arenaAllocated": 0}, "free": 10 ** 11, "power": {"mains": True}} for i in range(n_disk)))
    lines(os.path.join("import", "progress.jsonl"), ({"t": t0 + 100 + i, "seen": t0 + 100 + i, "n": 12 * i, "of": 1_048_575, "block": 12 * i} for i in range(n_prog)))
    first, last = {"t": t0 + 100, "seen": t0 + 100, "block": 0}, {"t": end, "seen": end, "block": head}
    stop = {"ids": ["SC4"], "also": [], "requested": end}
    points = {}
    for k in ends:
        i = (C.archive_end(k, lim) + 11) // 12
        points[str(k)] = {"t": t0 + 100 + i, "seen": t0 + 100 + i, "block": 12 * i}
    run = {"startEpoch": t0 + 20, "exitEpoch": end + 60, "exitCode": 0, "firstBlock": 1, "target": 1_048_575,
           "firstProgress": first, "lastProgress": last, "stop": stop, "lastBlock": head, "importDone": None,
           "importError": None, "forced": None, "problems": [], "bundleExtractDir": "x", "archiveEnds": points}
    qr = {"startEpoch": end + 70, "exitEpoch": end + 600, "rpcUpSeconds": 30, "bundleExtractDir": "x",
          "exitCode": 0, "stop": {"ids": ["query complete"], "requested": end + 590}, "forced": None, "problems": []}
    answers = {"head": head, "complete": True, "status": "PASS", "failures": [], "archiveEnds": [
        {"archive": k, "block": C.archive_end(k, lim), "hash": "0x" + "ab" * 32,
         "stateRoot": "0x" + "cd" * 32, "pass": True} for k in ends]}
    K.write(os.path.join(d, "import", "run_record.json"), run)
    K.write(os.path.join(d, "query", "run_record.json"), qr)
    K.write(os.path.join(d, "query", "query_results.json"), answers)
    ev = [("containmentEstablished", None, t0)] + [(x, "session1-import", t0 + 20) for x in ("processStart", "firstProgress", "stopRequested", "exit")]
    ev += [(x, "session1-query", end + 70) for x in ("processStart", "rpcUp", "stopRequested", "exit")] + [("finalChecksDone", None, end + 700)]
    events = [{"epoch": t, "event": x, "run": r} for x, r, t in ev]
    events += [{"epoch": t, "event": "phase", "phase": p} for p, t in zip("BCDE", (t0, t0 + 10, end + 65, end + 640))]
    lines("events.jsonl", sorted(events, key=lambda x: x["epoch"]))
    lines(os.path.join("netwatch", "watch", "netwatch_events.jsonl"),
          [{"kind": "start", "epoch": t0}] + [{"kind": "entry", "pid": 1, "entry": "tcp 127.0.0.1:%d" % i}
          for i in range(3000 if length == 83700 else 2)] + [{"kind": "end", "epoch": end + 650}])
    base = [{"ifIndex": i, "name": "x", "outOctets": a, "outUcastPkts": b, "outNUcastPkts": c} for i, a, b, c in hw]
    import ppcr_c6b7d9_rf4_bundle as B
    pin = "a" * 64
    before, after = {"files": 1, "problems": [], "sha256": pin}, {"files": 1, "problems": [], "unchanged": True}
    summary = {k: run[k] for k in ("firstBlock", "target", "lastBlock", "importDone", "importError", "exitCode", "stop", "forced", "problems")}
    rec = {
        "Status": "FINISHED", "Mode": "session", "TestMode": False, "Folder": os.path.basename(d),
        "Identity": {"plan": C.PLAN_SHA256, "clarifications": C.CLARIFICATIONS_SHA256, "tools": pin,
                     "configuration": pin, "client": B.load()["Executable"]},
        "Approval": {"approval": "AP5", "session": 1, "sha256": pin}, "Limits": lim, "LimitSeconds": 86_400,
        "Phases": {k: {"startEpoch": t} for k, t in zip("ABCDE", (t0 - 20, t0 - 10, t0 + 10, end + 65, end + 640))},
        "Containment": {"established": True, "base": base, "readingsNotMade": 0},
        "PhaseA": {"inputs": before, "expected": before, "client": before, "python": before, "tools": {"sha256": pin},
                   "networkEvents": {"status": "NO_CONNECTION_FOUND"}, "power": {"mains": True}},
        "PhaseE": {"gate": {"passed": True, "failures": [], "hardwareCounters": base}, "countersChanged": [], "inputs": after,
                   "expected": after, "client": after, "powerEvents": {"events": []}, "seconds": 60},
        "Watcher": {"started": True, "status": "NO_FINDINGS", "errors": 0, "readings": 4 * length, "maxGap": 0.5},
        "Breach": None, "GateFailureUnexplained": None, "WatcherFinding": None, "Paused": None, "Conditions": {},
        "BudgetBreaches": [], "OwnerStops": 0, "Import": dict(summary, headAfterImport=head),
        "Query": dict(answers, archiveEnds=len(ends), exitCode=0, stop=qr["stop"], forced=None),
        "Time": {"sessionSeconds": length + 800}}
    if program_files:
        import ppcr_c6b7d9_rf4_bundle as B
        for x in "AE":
            m = B.load()
            top = m["Folder"].split("/", 1)[1]
            found = {"files": {"%s/%s" % (top, k): dict(v) for k, v in m["files"].items()}, "dirs": ["nethermind", top, top + "/chainspec"], "others": [], "errors": []}
            put_files(d, rec, x, found, m)
    K.write(os.path.join(d, "session_record.json"), rec)
    rewrite_manifest(d)
    return rec


def put_files(d, rec, phase, found, m, executable=None, **other):
    """Write one look at the client's files as the runner does: what was found, and its own judgement."""
    import ppcr_c6b7d9_rf4_bundle as B
    f = "program_files_%s.json" % phase
    side = {"names": ["nethermind.exe", "keystore/"], "expected": ["nethermind.exe"], "errors": [], "keystoreEntries": 0}
    K.write(os.path.join(d, f), {"extractDir": found, "client": side})
    rec["Phase" + phase]["programFiles"] = dict(B.compare(found, m, executable or m["Executable"]), manifestSha256=B.MANIFEST_SHA256, listing={"file": f, "sha256": C.sha256_file(os.path.join(d, f))}, **other)


def full_day():
    """The records of a 24-hour session at their real number of lines, read and judged by the evaluator."""
    d = os.path.join(ROOT, "day", "session-1-20260101T000000Z")
    real_records(d)
    t = time.time()
    e = V.Session(d).evaluate()
    took = time.time() - t
    eq("the verdict (%s)" % e["why"], (e["verdict"], e["AC"]["AC1"]), ("MEASURED_TO_CAP", "CONTAINED"))
    assert took < 60, "the evaluation took %.0f s" % took
    return "%.1f s for %d lines" % (took, 42_700 * 2 + 5_700 + 83_601 + 3_000)


def no_evidence_for_the_files():
    """F10-01: a session whose records say nothing about the client's 596 unpacked files is not accepted, whatever else is right."""
    d = os.path.join(ROOT, "no-files", "session-1-20260101T000000Z")
    real_records(d, 3_700, program_files=False)
    e = V.Session(d).evaluate()
    eq("verdict, AC3, used in the estimates", (e["verdict"], e["AC"]["AC3"], e["eligible"]), ("INCOMPLETE", None, False))


def files_in_ac3():
    """F10-01: what each state of the evidence means for AC3, the verdict and the estimates."""
    import copy
    import ppcr_c6b7d9_rf4_bundle as B
    d = os.path.join(ROOT, "files", "session-1-20260101T000000Z")
    whole, m = real_records(d, 3_700), B.load()
    top, f = m["Folder"].split("/", 1)[1], os.path.join(d, "session_record.json")
    base = C.read_json(os.path.join(d, "program_files_E.json"))["extractDir"]
    dll = top + "/" + next(k for k in m["files"] if k.endswith(".dll"))

    def judged(spoil):
        rec, found = copy.deepcopy(whole), copy.deepcopy(base)
        keep = spoil(rec, found)
        if keep is not False:
            put_files(d, rec, "E", found, m)
            if callable(keep):
                keep(rec)
        K.write(f, rec)
        rewrite_manifest(d)
        e = V.Session(d).evaluate()
        put_files(d, whole, "E", base, m)                      # as it was
        return e["verdict"], e["AC"]["AC3"], e["eligible"], V.rf4_verdict([e])

    def lose(rec, found):
        rec["PhaseE"]["programFiles"] = None
        return False

    def lie(rec, found):                                       # the runner says MATCH, and what it found says otherwise
        found["files"][dll] = {"bytes": 1, "sha256": "0" * 64}
        return lambda r: r["PhaseE"]["programFiles"].update(status="MATCH")

    def doubt(rec, found):                                     # the runner says DIFFERENT, and what it found is right
        return lambda r: r["PhaseE"]["programFiles"].update(status="DIFFERENT")
    ok, bad, open_ = ("MEASURED_TO_CAP", True, True, "PARTIAL"), ("INVALID", False, False, "INVALID"), ("INCOMPLETE", None, False, "INCOMPLETE")
    cases = {"as recorded": (lambda r, x: None, ok), "with Nethermind's log": (lambda r, x: x["files"].update({top + "/log.txt": {"bytes": 5, "sha256": "ab" * 32}}), ok),
             "a changed file": (lambda r, x: x["files"].update({dll: {"bytes": 1, "sha256": "0" * 64}}), bad), "a missing file": (lambda r, x: x["files"].pop(dll) and None, bad),
             "an extra library": (lambda r, x: x["files"].update({top + "/Another.dll": {"bytes": 5, "sha256": "ab" * 32}}), open_), "an extra folder": (lambda r, x: x["dirs"].append(top + "/plugins"), open_),
             "a link": (lambda r, x: x["others"].append(top + "/x"), open_), "an unreadable file": (lambda r, x: x["files"].pop(dll) and x["errors"].append(dll + ": could not be read (PermissionError)"), open_),
             "a changed file beside an unreadable one": (lambda r, x: x["errors"].append("y: could not be read") or x["files"].update({dll: {"bytes": 1, "sha256": "0" * 64}}), bad),
             "no look in phase E": (lose, open_), "no look in phase A": (lambda r, x: r["PhaseA"].pop("programFiles") and False, open_),
             "nothing unpacked in phase A": (lambda r, x: r["PhaseA"]["programFiles"].update(status="ABSENT") or False, open_),
             "the list of another program": (lambda r, x: lambda q: q["PhaseE"]["programFiles"].update(manifestSha256="0" * 64), open_),
             "another executable": (lambda r, x: lambda q: q["PhaseE"]["programFiles"].update(executable="0" * 64, status="DIFFERENT"), bad),
             "what was found is not what was recorded": (lambda r, x: lambda q: q["PhaseE"]["programFiles"]["listing"].update(sha256="0" * 64), open_),
             "the runner's word against what it found, changed": (lie, bad), "the runner's word against what it found, right": (doubt, open_),
             "no check of the zip's files in phase E": (lambda r, x: r["PhaseE"].pop("client") and None, open_), "no check of the inputs in phase E": (lambda r, x: r["PhaseE"].pop("inputs") and None, ("INCOMPLETE", True, False, "INCOMPLETE")),
             "a changed file and a containment failure": (lambda r, x: r.update(Breach={"failures": ["P1 interface up: x"]}) or x["files"].update({dll: {"bytes": 1, "sha256": "0" * 64}}), ("INVALID", False, False, "FAILED_CONTAINMENT")),
             "a changed file and a rejected import": (lambda r, x: r["Import"].update(importError={"message": "x"}) or x["files"].update({dll: {"bytes": 1, "sha256": "0" * 64}}), bad),
             "no evidence and a rejected import": (lambda r, x: r["Import"].update(importError={"message": "x"}) or lose(r, x), ("IMPORT_REJECTED", None, False, "FINDING"))}
    got = {k: judged(s) for k, (s, _) in cases.items()}
    wrong = {k: (got[k], want) for k, (_, want) in cases.items() if got[k] != want}
    eq("got and want, where they differ", wrong, {})
    return "%d cases" % len(cases)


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
            "runner fault": ["INCOMPLETE"], "watcher finds": ["INCOMPLETE"], "passes target": ["INCOMPLETE"],
            "TV4-03 final unmade": ["INCOMPLETE"], "TV4-03 final gate": ["INVALID"], "TV4-11 job object": ["NOT_RUN"]}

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


def sample(name):
    d = os.path.join(ROOT, name, "session-1-20260101T000000Z")
    real_records(d, 1000)
    e = V.Session(d).evaluate()
    eq("whole baseline", (e["verdict"], e["eligible"]), ("MEASURED_TO_CAP", True))
    return d


def nothing_is_taken_for_granted():
    """Re-seal after each deletion so it is the evidence rule itself that is exercised."""
    d = sample("removals")
    # These two synthetic loopback examples are diagnostics. Neither is a boundary or a finding.
    allowed = {"netwatch/watch/netwatch_events.jsonl:%d" % i: "optional synthetic loopback detail" for i in (1, 2)}
    checked, accepted = [], []

    def check(key, reseal=True):
        if reseal:
            rewrite_manifest(d)
        e = V.Session(d).evaluate()
        checked.append(key)
        if key in allowed:
            eq("optional evidence " + key, (e["verdict"], e["eligible"]), ("MEASURED_TO_CAP", True))
        if e["verdict"] in V.GOOD or e["eligible"]:
            accepted.append(key)

    def paths(o, depth, prefix=()):
        if isinstance(o, dict) and depth:
            for key, value in o.items():
                path = prefix + (key,)
                yield path
                if key != "Limits":
                    yield from paths(value, depth - 1, path)

    for rel in ("session_record.json", "import/run_record.json", "query/run_record.json", "query/query_results.json"):
        path = os.path.join(d, rel)
        original = C.read_json(path)
        for keys in paths(original, 3 if rel == "session_record.json" else 1):
            obj = copy.deepcopy(original)
            parent = obj
            for k in keys[:-1]:
                parent = parent[k]
            del parent[keys[-1]]
            K.write(path, obj)
            check(rel + ":" + ".".join(keys))
        K.write(path, original)
    rewrite_manifest(d)
    files = sorted(os.path.relpath(os.path.join(a, n), d) for a, _, ns in os.walk(d) for n in ns)
    for rel in files:
        path = os.path.join(d, rel)
        with open(path, "rb") as f:
            data = f.read()
        try:
            os.remove(path)
            check("removed " + rel, rel != "RECORDS_MANIFEST.json")
            if rel.endswith(".jsonl"):
                with open(path, "wb"):
                    pass
                check("empty " + rel)
        finally:
            with open(path, "wb") as f:
                f.write(data)
    for rel in ("events.jsonl", "netwatch/watch/netwatch_events.jsonl"):
        path = os.path.join(d, rel)
        events = C.read_jsonl(path)
        for i, item in enumerate(events):
            with open(path, "w", encoding="utf-8") as f:
                f.writelines(json.dumps(x) + "\n" for j, x in enumerate(events) if i != j)
            check(rel + ":" + str(i))
        with open(path, "w", encoding="utf-8") as f:
            f.writelines(json.dumps(x) + "\n" for x in events)
    rewrite_manifest(d)
    eq("no unexplained acceptance", sorted(accepted), sorted(allowed))
    eq("restored fixture", V.Session(d).evaluate()["verdict"], "MEASURED_TO_CAP")
    return "%d mutations" % len(checked)


def contradiction(name, file, change, reason, seal=True):
    d = sample(name)
    p = os.path.join(d, file)
    record = C.read_json(p)
    change(record)
    K.write(p, record)
    if seal:
        rewrite_manifest(d)
    e = V.Session(d).evaluate()
    eq(name, (e["verdict"], e["eligible"]), ("INCOMPLETE", False))
    assert any(reason in x for x in e["notOnRecord"]), e["why"]


def conflicting_records():
    contradiction("conflict", "session_record.json", lambda r: r["Import"].update(lastBlock=123), "differ in lastBlock")


def inconsistent_progress():
    contradiction("progress", "import/run_record.json", lambda r: r["archiveEnds"]["0"].update(block=1), "do not follow")


def stale_manifest():
    contradiction("stale", "session_record.json", lambda r: r.update(comment="extra"), "not as the runner listed", False)


def missing_answer():
    contradiction("answer", "query/query_results.json", lambda q: q["archiveEnds"].pop(), "archive answers missing")


def unreadable_session():
    bad, good = sample("broken"), sample("intact")
    with open(os.path.join(bad, "query", "run_record.json"), "w", encoding="ascii") as f:
        f.write("{")
    rewrite_manifest(bad)
    sessions = [V.Session(p) for p in (bad, good)]
    results = [s.evaluate() for s in sessions]
    eq("one damaged record", [(e["verdict"], e["eligible"]) for e in results],
       [("INCOMPLETE", False), ("MEASURED_TO_CAP", True)])
    eq("other session retained", V.rf4_verdict(results), "PARTIAL")


def early_ends_count():
    """Plan R4, section 7: an INCOMPLETE session's measurements are kept, labelled and used, also when phase D never ran. That holds only
    while the session's own record says so: a query run that is missing without a word rules the session out."""
    def silent(r):
        assert r.go("session", Target="D1") == 0, r.last

    def one(name):
        fn, kw = RT.CASES.get(name) or (silent, {"dummy": {"rpcDelay": 600}, "limits": {"startupSeconds": 8}})     # phase D's node never answers
        r = RT.Run(ROOT, "e-" + name.replace(" ", "-"), **kw)
        fn(r)
        s = V.Session(r.c.folder("session-1"), allow_test=True)
        return name, s, s.evaluate()
    names = ("battery stays", "disk reserve", "node exits", "forced stop", "passes target", "TV4-02 deadline", "TV4-03 final unmade", "F9-01 unmade", "no answers")
    with ThreadPoolExecutor(4) as ex:
        got = {n: (s, e) for n, s, e in ex.map(one, names)}
    eq("used", {n: (e["verdict"], e["eligible"], e["notOnRecord"]) for n, (_, e) in got.items()}, {n: ("INCOMPLETE", True, []) for n in names})
    assert any("phase D" in x for x in got["battery stays"][1]["notCollected"]), got["battery stays"][1]["notCollected"]
    d = got["no answers"][0].dir                                  # what the records of an unfinished phase D contradict is not excused
    for what, name, change in (("the record says it was complete", "session_record.json", lambda o: o["Query"].update(complete=True)),
                               ("the record names a head", "session_record.json", lambda o: o["Query"].update(head=5)),
                               ("the record says nothing about the head", "session_record.json", lambda o: o["Query"].pop("head")),
                               ("the answers are gone", "query/query_results.json", None)):
        p = os.path.join(d, name)
        whole = C.read_json(p)
        o = json.loads(json.dumps(whole))
        if change:
            change(o)
            K.write(p, o)
        else:
            os.remove(p)
        e = V.Session(d, allow_test=True).evaluate()
        eq(what, (e["verdict"], e["eligible"]), ("INCOMPLETE", False))
        K.write(p, whole)
    d = got["node exits"][0].dir
    with open(os.path.join(d, "events.jsonl"), "a", encoding="utf-8") as x:
        x.write(json.dumps({"epoch": 1.0, "event": "stopRequested", "run": "session1-import"}) + "\n")
    eq("a stop that the events show and the record does not", V.Session(d, allow_test=True).evaluate()["eligible"], False)
    f = os.path.join(got["battery stays"][0].dir, "session_record.json")
    rec = C.read_json(f)
    K.write(f, {k: v for k, v in rec.items() if k != "EndReason"})
    e = V.Session(os.path.dirname(f), allow_test=True).evaluate()
    eq("no reason on record", (e["verdict"], e["eligible"]), ("INCOMPLETE", False))
    K.write(f, rec)
    with open(os.path.join(os.path.dirname(f), "events.jsonl"), "a", encoding="utf-8") as x:
        x.write(json.dumps({"epoch": 1.0, "event": "processStart", "run": "session1-query"}) + "\n")
    e = V.Session(os.path.dirname(f), allow_test=True).evaluate()
    eq("a query run that started, without its records", (e["verdict"], e["eligible"]), ("INCOMPLETE", False))


def every_session_reaches_the_estimates():
    """I-22, F8-04, CL-4, through main() itself: sessions 1 and 3 are whole. Session 2 ended without its record, after its start had added
    2 arena files; it reached a budget, was a finding, cannot be read, or its growth was not measured. Section 4.6 and CL-9: what follows
    from a session whose records are not whole is listed as not established or not made, and a session that ran nothing is passed over."""
    sec, db = (lambda e: 5.0 + (e % 7) * 2), (lambda e: 3 * 10 ** 9 + e * 600_000_000)
    geth = V.full_geth({e: sec(e) for e in range(16, 550)}, {e: db(e) for e in range(16, 550)})

    index = {str(e): {"seconds": sec(e), "growth": 600_000_000} for e in range(16, 550)}

    def build(kind):
        s1, e1, t, f = made_up(1, 0, 127, geth, GEN_T, {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}, 0, (0, 1_000))
        s2 = V.Session.__new__(V.Session)
        odd = {"unreadable": {"arenaFiles": 0}, "half read": dict(f, arenaAllocated=None), "unmeasured": {}}
        after = dict(f, allocated=f["allocated"] + 2 * C.GIB, arenaAllocated=f["arenaAllocated"] + 2 * C.GIB)
        s2.dir, s2.expected, s2.gaps, s2.notes, s2.gate, s2.allow_test, s2.query, s2.mem, s2.runs = "x", None, [], [], [], False, None, [], {}
        s2.disk = [{"epoch": t, "folder": f}, {"epoch": t + 60, "folder": odd.get(kind, after)}]
        s2.events = [] if kind == "not run" else [{"event": "processStart", "run": "session2-import", "epoch": t + 1}, {"event": "firstProgress", "run": "session2-import", "epoch": t + 50}]
        s2.rec = {"Approval": {"session": 2}, "BudgetBreaches": [{"budget": "folderBudget"}]}
        e2 = {"session": 2, "verdict": "INCOMPLETE", "why": [], "AC": {}, "peaks": None, "overheads": {}, "eligible": False, "notEligible": "no record", "notOnRecord": ["no import record"]}
        if kind == "not run":
            e2["verdict"] = "NOT_RUN"
        if kind == "finding":
            s2.runs = {"import": {"startEpoch": t + 1, "exitEpoch": t + 55, "firstBlock": 1048576, "archiveEnds": {}, "firstProgress": {"t": t + 50, "seen": t + 50, "block": 1048576},
                                  "lastProgress": {"t": t + 52, "seen": t + 52, "block": 1048577}}}
            e2["verdict"] = "IMPORT_REJECTED"
        s3, e3, _, _ = made_up(3, 128, 167, geth, t + 1000, dict(after, drift=f["drift"]), 27 * C.GIB, (776_089, 500_000))
        samples = [(x["epoch"], x["folder"]["allocated"]) for x in s1.disk]
        s3.rec["Target"] = V.T.choose_target(s1.runs["import"], samples, index, C.LIMITS, 86400, e1["head"], 0, 10 ** 13, C.GIB, True)
        eq("the rule gave the target", s3.rec["Target"].get("by"), "targeting rule")
        return [(s1, dict(e1, eligible=True, notOnRecord=[]))] + ([] if kind == "whole" else [(s2, e2)]) + [(s3, dict(e3, eligible=True, notOnRecord=[]))]

    def run(kind):
        made = build(kind)
        for s, e in made:
            s.broken, s.evaluate = False, (lambda e=e: dict(e))
        d = os.path.join(ROOT, "main-" + kind)
        os.makedirs(os.path.join(d, "sessions"))
        put = lambda n, o: K.write(os.path.join(d, n), o)  # noqa: E731
        with open(os.path.join(d, "ledger.jsonl"), "w"):
            pass
        c5i = put("c5i.json", K.c5i_record(sec, db))
        args = ["x", "--sessions", os.path.join(d, "sessions"), "--ledger", os.path.join(d, "ledger.jsonl"), "--geth-index", put("g.json", {"archives": index}), "--c5i-record", c5i,
                "--test-c5i-sha256", C.sha256_file(c5i), "--expected", put("e.json", {}), "--out", os.path.join(d, "out.json")]
        kept = V.Session, V.session_folders, sys.argv
        V.Session, V.session_folders, sys.argv = (lambda p, expected=None: made[int(os.path.basename(p))][0]), (lambda ledger: [str(i) for i in range(len(made))]), args
        try:
            V.main()
        finally:
            V.Session, V.session_folders, sys.argv = kept
        return C.read_json(os.path.join(d, "out.json"))
    for kind in ("interrupted", "finding"):
        x = run(kind)
        est = x["Estimates"]
        near("%s: r(K), net of every arena file" % kind, est["disk"]["r"]["value"], 1.2, 1e-4)
        eq("%s: arena files, restarts, what is left out, the budget" % kind,
           (est["disk"]["restartArenasSoFar"], len(est["restarts"]["all"]), [q["session"] for q in est["leftOut"] if q["archive"] is None], [q["session"] for q in est["setAside"]],
            any("session 2 reached a budget" in q for q in x["Margins"]["triggers"])), (27 * C.GIB, 4, [2], [2] if kind == "finding" else [], True))
        eq("%s: nothing is concluded across it" % kind, [(c["from"], c["to"], c["resumedAtHeadPlusOne"], "why" in c) for c in x["Continuity"]], [(1, 2, "NOT_ESTABLISHED", True), (2, 3, "NOT_ESTABLISHED", True)])
        eq("%s: the target after it was not checked, and that is said" % kind, [(q["session"], q["same"]) for q in x["Targets"]], [(3, None)])
    for kind in ("unreadable", "half read"):
        x = run(kind)
        eq("%s: named, with a flag" % kind, ([q["session"] for q in x["Estimates"]["notRead"]], len(x["Sessions"]), any("could not be read" in q for q in x["Estimates"]["disk"]["flags"])), ([2], 3, True))
    x = run("unmeasured")
    eq("growth that was not measured is flagged", (x["Estimates"]["notRead"], [q[:37] for q in x["Estimates"]["disk"]["flags"] if q.startswith("not measured")]), ([], ["not measured: what the restarts in ses"[:37]]))
    x = run("not run")
    eq("a session that ran nothing is passed over", [(c["from"], c["to"], c["resumedAtHeadPlusOne"]) for c in x["Continuity"]], [(1, 3, "VERIFIED")])
    x = run("whole")
    eq("whole sessions: the target again, the chain, no such flag", ([q["same"] for q in x["Targets"]], len(x["Continuity"]), any(q.startswith("not measured") for q in x["Estimates"]["disk"]["flags"])), ([True], 1, False))


TESTS = [early_ends_count, every_session_reaches_the_estimates, nothing_is_taken_for_granted, conflicting_records, inconsistent_progress, stale_manifest, missing_answer, unreadable_session,
         least_squares, squared_term, time_model_checks, geth_figures, worked_example, no_time_fit, odd_durations_and_partial_imports, full_day, no_evidence_for_the_files, files_in_ac3,
         overshoot_after_a_stop, interrupted_sessions, finding_sessions, import_time_accounts, launch_checks, wait_records, whole_verdicts, margin_triggers, session_verdicts, bad_endings]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    res = []
    for t in [x for x in TESTS if not a.only or x.__name__ in a.only]:
        try:
            note = t() or ""
            res.append({"name": t.__name__, "passed": True, "note": note})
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
