"""C6B7D9 RF4, tool-v4: tests of the single parts (TR8). Expected values are worked out here by hand or by plain
arithmetic, not by calling the code under test. Synthetic data only; Nethermind is never started.

Usage: python ppcr_c6b7d9_rf4_parts_test.py [--out NEW_FILE.json]
"""
import argparse
import hashlib
import json
import os
import random
import sys
import tempfile
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_p1b_gate as G  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_keccak as KK  # noqa: E402
import ppcr_c6b7d9_rf4_monitor as M  # noqa: E402
import ppcr_c6b7d9_rf4_netevents as E  # noqa: E402
import ppcr_c6b7d9_rf4_node as N  # noqa: E402
import ppcr_c6b7d9_rf4_sysread as S  # noqa: E402
import ppcr_c6b7d9_rf4_target as T  # noqa: E402

GIB = 1 << 30
TMP = tempfile.mkdtemp(prefix="rf4-parts-test-")


def eq(name, got, want):
    assert got == want, "%s: got %r, want %r" % (name, got, want)


def near(name, got, want, tol=1e-6):
    assert abs(got - want) <= tol, "%s: got %r, want %r" % (name, got, want)


# -------------------------------------------------------------------------------------------- Keccak (TR11, CL-14)

def keccak_vectors():
    h = lambda b: KK.keccak256(b).hex()  # noqa: E731
    eq("empty", h(b""), "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")
    eq("abc", h(b"abc"), "4e03657aea45a94fc7d47ba826c8d667c0d1e6e33a64a036ec44f58fa12d6c45")
    eq("quick brown fox", h(b"The quick brown fox jumps over the lazy dog"),
       "4d741b6f1eb29cb2a9b9911c82f56fa8d73b04959d3d9d222895df6c0b28aa15")
    eq("empty string list RLP (uncles hash)", h(bytes([0xC0])), "1dcc4de8dec75d7aab85b567b6ccd41ad312451b948a7413f0a142fd40d49347")
    assert KK.keccak256(b"") != hashlib.sha3_256(b"").digest(), "must not be SHA3-256"
    assert KK.keccak256(b"abc") != hashlib.sha3_256(b"abc").digest(), "must not be SHA3-256"


def keccak_differential():
    """Against PyCryptodome where it is installed (this computer, not the laptop's embedded Python)."""
    try:
        from Crypto.Hash import keccak
    except ImportError:
        return "skipped: PyCryptodome is not installed here"
    rnd = random.Random(0x5246_34)
    lengths = list(range(0, 300)) + [407, 408, 409, 543, 544, 545, 1000, 4096, 10000]
    for n in lengths:
        d = rnd.randbytes(n)
        eq("length %d" % n, KK.keccak256(d), keccak.new(digest_bits=256, data=d).digest())
    return "%d lengths agree with PyCryptodome" % len(lengths)


# ---------------------------------------------------------------------------------------------- targeting (CL-9)

def run_of(first, start_archive, times, bpa=20):
    """An import run whose archive k ends at times[k - start_archive]."""
    return {"firstBlock": first, "archiveEnds": {str(start_archive + i): {"t": t, "block": (start_archive + i + 1) * bpa - 1}
                                                 for i, t in enumerate(times)}}


LIM = C.limits({"blocksPerArchive": 20, "lastArchive": 60, "d1Block": 99, "reserveSeconds": 0, "recentArchives": 2,
                "folderStop": 10 ** 9, "freeStop": 0, "shutdownAllowance": 0, "minProjectedGrowth": 1, "archiveEndSampleSeconds": 60})
GETH = {str(k): {"seconds": float(k + 1), "growth": 100} for k in range(61)}


def samples(times, sizes):
    """One disk sample a second before and after each archive end, with the size at the end."""
    out = []
    for t, s in zip(times, sizes):
        out += [(t - 1, s - 10), (t + 1, s)]
    return out


def target_worked_example():
    ends = [100.0, 110.0, 122.0, 136.0, 152.0]           # archives 4 to 8; 4 is the first reached, so it is left out
    sizes = [1000, 1100, 1250, 1450, 1700]               # growths 100, 150, 200, 250 for archives 5 to 8
    r = T.choose_target(run_of(80, 4, ends), samples(ends, sizes), GETH, LIM, 100, 179, 1700, 10 ** 9, 0, True)
    eq("status", r["status"], "TARGET")
    eq("archives with times", r["archivesWithTimes"], 4)
    near("base seconds", r["baseSeconds"], 15.0)                          # max(mean(14,16), mean(10,12,14,16))
    near("slowing", r["slowing"], 15 / 11, 1e-4)                         # mean(14,16) / mean(10,12)
    near("base growth", r["baseGrowth"], 225)                            # max(mean(200,250), mean(all))
    near("growth slowing", r["growthSlowing"], 225 / 125, 1e-4)
    # geth's mean for archives 7 and 8 is 8.5; archive 9 is 10 / 8.5 = 1.18, archive 10 1.29, archive 11 1.41
    per = [15 * max(15 / 11, (k + 1) / 8.5) for k in range(9, 61)]
    total, k = 0.0, 8
    for i, s in enumerate(per):
        if total + s > 85.0:
            break
        total, k = total + s, 9 + i
    eq("target", (r["archive"], r["target"]), (k, (k + 1) * 20 - 1))
    eq("steps are cumulative", [round(x[1], 1) for x in r["steps"][:2]], [round(per[0], 1), round(per[0] + per[1], 1)])


def target_few_archives():
    lim = C.limits({"blocksPerArchive": 20, "lastArchive": 60, "d1Block": 99, "reserveSeconds": 0, "folderStop": 10 ** 9,
                    "freeStop": 0, "shutdownAllowance": 0, "minProjectedGrowth": 1})         # recentArchives stays 8
    one = run_of(80, 4, [100.0, 110.0])
    r = T.choose_target(one, samples([100.0, 110.0], [1, 2]), GETH, lim, 100, 119, 2, 10 ** 9, 0, True)
    eq("one eligible archive", r["status"], "UNDEFINED")
    three = run_of(80, 4, [100.0, 110.0, 130.0, 160.0])
    r = T.choose_target(three, samples([100.0, 110.0, 130.0, 160.0], [10, 20, 30, 40]), GETH, lim, 100, 159, 40, 10 ** 9, 0, True)
    eq("slowing with 3 archives", r["slowing"], 1.0)
    near("base with 3 archives", r["baseSeconds"], 20.0)                 # mean of 10, 20 and 30
    eq("geth archives used", r["recentForTimes"], [5, 6, 7])


def target_partial_first_archive():
    ends = [100.0, 110.0, 121.0]
    r = T.archive_times(run_of(90, 4, ends), LIM)                        # the run began inside archive 4 (blocks 80-99)
    eq("only whole archives after the first end", sorted(r), [5, 6])
    r = T.archive_times({"firstBlock": 100, "archiveEnds": {"4": {"t": 5.0}, "6": {"t": 50.0}}}, LIM)
    eq("a gap in the ends is not an archive time", r, {})


def target_growth_rules():
    ends = [100.0, 110.0, 120.0, 130.0, 140.0]
    sizes = [500, 400, 400, 400, 450]                                    # shrinks, then flat, then grows by 50
    r = T.choose_target(run_of(80, 4, ends), samples(ends, sizes), GETH, LIM, 100, 179, 450, 10 ** 9, 0, True)
    near("negative growth counts as zero", r["baseGrowth"], 25)          # last two are 0 and 50
    eq("no growth before: slowing 1 (I-1)", (r["growthSlowing"], "I-1" in r["growthSlowingHow"]), (1.0, True))
    flat = [500, 400, 300, 200, 100]
    r = T.choose_target(run_of(80, 4, ends), samples(ends, flat), GETH, LIM, 100, 179, 100, 10 ** 9, 0, True)
    eq("a shrinking folder projects no shrinking", r["baseGrowth"], 0)
    eq("the least projected growth", r["steps"][0][2], 1)


def target_missing_size():
    ends = [100.0, 110.0, 120.0, 130.0]
    s = [(100.5, 10), (110.5, 20), (200.0, 30), (200.5, 40)]             # no sample within 60 s of archive 6 and 7
    eq("only sizes sampled in time", T.archive_sizes(run_of(80, 4, ends), s, LIM), {4: 10, 5: 20})


def target_geth_edge_cases():
    ends = [100.0, 110.0, 120.0, 130.0]
    run, smp = run_of(80, 4, ends), samples(ends, [1, 2, 3, 4])
    g = dict(GETH, **{"9": {"seconds": 10.0, "growth": -500}})
    r = T.choose_target(run, smp, g, LIM, 100, 159, 4, 10 ** 9, 0, True)
    eq("negative geth growth for a coming archive counts as zero", r["status"], "TARGET")
    g = dict(GETH, **{"9": {"seconds": None, "growth": 100}})
    r = T.choose_target(run, smp, g, LIM, 100, 159, 4, 10 ** 9, 0, True)
    eq("missing geth value", (r["status"], "missing" in r["why"]), ("UNDEFINED", True))
    g = dict(GETH, **{"6": {"seconds": 7.0, "growth": -300}, "7": {"seconds": 8.0, "growth": 100}})
    r = T.choose_target(run, smp, g, LIM, 100, 159, 4, 10 ** 9, 0, True)
    eq("geth's mean growth not positive", (r["status"], "not positive" in r["why"]), ("UNDEFINED", True))


def target_limits():
    ends = [100.0, 110.0, 120.0, 130.0]
    run, smp = run_of(80, 4, ends), samples(ends, [100, 200, 300, 400])
    r = T.choose_target(run, smp, GETH, LIM, 100, 159, 400, 10 ** 9, 10 ** 9 - 400 - 50, True)
    eq("the folder's limit leaves no room", r["status"], "NO_ROOM")
    r = T.choose_target(run, smp, GETH, LIM, 100, 159, 400, 120, 50, True)
    eq("the free space leaves no room", r["status"], "NO_ROOM")          # 120 - 100 (one archive) - 50 < 0
    r = T.choose_target(run, smp, GETH, LIM, 100, 159, 400, 300, 50, True)
    eq("free space for two archives only", r["archive"], 9)              # 300 - 2 x 100 - 50 = 50; a third would pass 0
    r = T.choose_target(run, smp, GETH, LIM, 100, 98, 0, 10 ** 9, 0, False)
    eq("before D1", (r["status"], r["by"], r["target"]), ("TARGET", "D1", 99))
    eq("after D1 without AP6", T.choose_target(run, smp, GETH, LIM, 100, 99, 0, 10 ** 9, 0, False)["status"], "NEEDS_AP6")
    eq("at the ceiling", T.choose_target(run, smp, GETH, LIM, 100, 1219, 0, 10 ** 9, 0, True)["status"], "NO_ROOM")


def target_full_session_window():
    lim = C.limits()
    near("19 h 45 min 45 s", lim["targetShare"] * (lim["sessionSeconds"] - lim["reserveSeconds"]), 19 * 3600 + 45 * 60 + 45)


# -------------------------------------------------------------------------------------- monitor and admission (CL-8)

def quiet_monitor(lim, readings):
    """A monitor whose threads are not started, given readings by hand."""
    out = tempfile.mkdtemp(dir=TMP)
    m = M.Monitor(out, os.path.join(TMP, "no-data"), lim, lambda: {"passed": True, "hardwareCounters": []}, G.transmitted, [],
                  {"disk": lambda t: {}})
    now = time.time()
    for k, v in readings.items():
        m.ok[k] = (now, v)
    return m, now


def r4_numbers():
    """Session 1's import stops at 78,861,487,104 bytes of data, or 91,138,512,896 free (plan R4 section 10)."""
    lim = C.limits()
    ok = {"memory": {"available": 8 * GIB, "commitShare": 0.5}, "power": {"mains": True}, "gate": {}, "node": None}
    for folder, free, next_reserve, stops in ((78_861_487_104, 10 ** 12, lim["firstRestartReserve"], False),
                                               (78_861_487_105, 10 ** 12, lim["firstRestartReserve"], True),
                                               (10 ** 9, 91_138_512_896, lim["firstRestartReserve"], False),
                                               (10 ** 9, 91_138_512_895, lim["firstRestartReserve"], True),
                                               (104_631_290_880, 10 ** 12, lim["laterRestartReserve"], False),
                                               (104_631_290_881, 10 ** 12, lim["laterRestartReserve"], True),
                                               (10 ** 9, 65_368_709_120, lim["laterRestartReserve"], False),
                                               (10 ** 9, 65_368_709_119, lim["laterRestartReserve"], True)):
        m, now = quiet_monitor(lim, dict(ok, disk={"folder": {"allocated": folder}, "free": free}))
        got = any(c["id"] == "SC2" for c in m.conditions(now, next_reserve))
        eq("folder %d, free %d" % (folder, free), got, stops)
        admitted, _ = m.admission(next_reserve, {"folder": {"allocated": folder}, "free": free}, now)
        eq("admission with the same figures", admitted, not stops)


def admission_rules():
    lim = C.limits()
    base = {"memory": {"available": 8 * GIB, "commitShare": 0.5}, "power": {"mains": True}}
    disk = {"folder": {"allocated": 10 ** 9}, "free": 10 ** 12}
    cases = [(base, True), (dict(base, memory={"available": 1_499_999_999, "commitShare": 0.5}), False),
             (dict(base, memory={"available": 8 * GIB, "commitShare": 0.81}), False), (dict(base, power={"mains": False}), False)]
    for rd, want in cases:
        m, now = quiet_monitor(lim, rd)
        eq("admission %s" % rd, m.admission(0, disk, now)[0], want)
    m, now = quiet_monitor(lim, base)
    eq("no memory reading for 11 s", m.admission(0, disk, now + 11)[0], False)
    eq("no disk reading", m.admission(0, {"folder": None, "free": None}, now)[0], False)


def stop_rules():
    lim = C.limits()
    base = {"memory": {"available": 8 * GIB, "commitShare": 0.5}, "power": {"mains": True}, "gate": {},
            "disk": {"folder": {"allocated": 10 ** 9}, "free": 10 ** 12}}
    m, now = quiet_monitor(lim, base)
    eq("nothing holds", m.conditions(now), [])
    m._hold("available", True, now - 31)
    eq("30 s below 1.5 GB", [c["id"] for c in m.conditions(now)], ["SC3b"])
    m._hold("available", False, now)
    m.critical["commit"] = 2
    c = m.conditions(now)[0]
    eq("critical commit", (c["id"], c["force"]), ("SC3c", 60))
    m.critical["commit"] = 1
    eq("one critical sample is not enough", m.conditions(now), [])
    m.breach = {"failures": ["x"], "epoch": now, "utc": ""}
    c = [x for x in m.conditions(now) if x["id"] == "SC1"][0]
    eq("containment force", c["force"], 30)
    m.breach = None
    eq("missing memory for 31 s", [x["id"] for x in m.conditions(now + 31) if "memory" in x["why"]], ["SC3b"])
    eq("missing power for 61 s", [x["id"] for x in m.conditions(now + 61) if "power" in x["why"]], ["SC12"])
    m, now = quiet_monitor(lim, base)
    m._hold("battery", True, now - 59.9)
    eq("59.9 s on battery", [x["id"] for x in m.conditions(now) if x["id"] == "SC12"], [])
    eq("60 s on battery", [x["id"] for x in m.conditions(now + 0.2) if x["id"] == "SC12"], ["SC12"])
    m.paused = {"fromEpoch": now - 100, "toEpoch": now}
    eq("after a long pause", [(x["id"], x["force"]) for x in m.conditions(now) if x["id"] == "SC9"], [("SC9", 300)])
    m._budget("folderBudget", 120_000_000_001, True, now)
    eq("a budget breach is kept", (m.breaches[0]["budget"], m.breaches[0]["value"]), ("folderBudget", 120_000_000_001))


def watched(gate, seconds, lim=None, test=None, during=None):
    """A monitor whose threads run for a while. Returns it, the gate's lines and the events."""
    out = tempfile.mkdtemp(dir=TMP)
    m = M.Monitor(out, os.path.join(TMP, "no-data"), dict(C.limits(), gateEvery=0.05, memoryEvery=0.5, diskEvery=0.5, **(lim or {})), gate, G.transmitted, [],
                  dict({"disk": lambda t: {}}, **(test or {})))
    m.hits = []
    m.on_breach = lambda: m.hits.append(1)
    m.start()
    got = during(m) if during else time.sleep(seconds)
    m.stop()
    m.events.close()
    return m, C.read_jsonl(os.path.join(out, "gate.jsonl")), C.read_jsonl(os.path.join(out, "events.jsonl")), got


def gate_failures():
    """TV4-04, I-3: an observed violation is a containment failure at once, and no later reading clears it. A reading that
    could not be made is tried again 0.25 s later, and is missing evidence if that fails too (CL-1)."""
    ok = {"passed": True, "failures": [], "hardwareCounters": []}
    up = {"passed": False, "failures": ["P1 interface up: Wi-Fi"], "hardwareCounters": []}
    unmade = {"passed": False, "failures": ["a check could not be made: GetIfTable2 failed with code 1"]}
    blind = {"passed": True, "failures": []}                                        # the counters are missing from it
    sent = {"passed": True, "failures": [], "hardwareCounters": [{"ifIndex": 3, "name": "Wi-Fi", "outOctets": 60, "outUcastPkts": 1, "outNUcastPkts": 0}]}

    def run(*script):
        left = list(script)

        def gate():
            v = left.pop(0) if left else ok
            if isinstance(v, Exception):
                raise v
            return dict(v, epoch=round(time.time(), 3))
        m, lines, _, _ = watched(gate, 1.0)
        assert len(lines) > 5, lines
        return m.breach is not None, len(m.hits), m.missing("gate", time.time()) < 5
    for name, script, want in (("an interface up once", (ok, up, ok), True), ("counters that moved once", (ok, sent, ok), True), ("twice", (ok, up, up), True),
                               ("then no reading", (ok, up, ValueError("x")), True), ("a check that could not be made, once", (ok, unmade, ok), False),
                               ("and twice", (ok, unmade, unmade), False), ("no counters, once", (ok, blind, ok), False), ("an error, twice", (ok, ValueError("x"), ValueError("y")), False),
                               ("no reading, then a violation", (ok, unmade, up), True)):
        eq("%s: a containment failure?" % name, run(*script)[:2], (want, int(want)))


def known_gate_texts():
    """F8-06: every failure text the gate's own code can write is known: each violation as one, each check not made as that."""
    def face(**k):
        return dict({"name": "Wi-Fi", "loopback": False, "status": "down", "ifIndex": 5, "ipv6IfIndex": 5, "dnsServers": {"total": 0}}, **k)
    up, down = [face(status="up", dnsServers={"total": 1})], [face()]
    route, best = [{"ifIndex": 5, "family": "IPv4"}], [{"code": 0, "ifIndex": 5, "family": "IPv4", "destination": "outside address IPv4"}]
    reply = [{"pass": False, "destination": "documentation address %s" % x, "outcome": o, "code": c, "seconds": 0.1}
             for x, o, c in (("IPv4 (RFC 5737)", "connected", None), ("IPv6 (RFC 3849)", "error", 10061))]
    moved = [{"name": "Wi-Fi", "change": "outOctets +60"}]
    seen = G.decide(up, route, best, reply, moved)
    eq("the texts", [x.split(" ")[0] for x in seen], ["P1", "P2", "P3", "P4", "A1", "A1", "A1"])
    eq("each is a violation by itself", [C.gate_says([x]) for x in seen], ["violation"] * 7)
    eq("counters that could not be compared", [C.gate_says([x]) for x in G.decide(down, [], [], [], None)], ["unmade"])
    eq("a pass has no failures", G.decide(down, [], [], [], []), [])
    with open(G.__file__, encoding="utf-8") as f:
        src = f.read()
    eq("and no other text is written", (src.count("fails.append("), src.count("failures=[")), (7, 1))
    eq("the one for a check that could not be made", C.gate_says(["a check could not be made: x"]), "unmade")


def unknown_failures():
    """F8-06: a failure the gate's known texts do not cover stops the node and every later start, but proves no violation."""
    ok = {"passed": True, "failures": [], "hardwareCounters": []}
    odd, mute = dict(ok, passed=False, failures=["P9 a failure nobody has described"]), dict(ok, passed=False)
    up = dict(ok, passed=False, failures=["P1 interface up: Wi-Fi"])
    both = dict(ok, passed=False, failures=["P9 a failure nobody has described", "P1 interface up: Wi-Fi"])

    def run(*script):
        left = list(script)
        m, lines, ev, stops = watched(lambda: dict(left.pop(0) if left else ok, epoch=round(time.time(), 3)), 0, during=lambda m: (time.sleep(1.0), m.conditions(time.time()))[1])
        return m.breach is not None, sorted({c["id"] for c in stops if c["id"] in ("SC1", "CL-1")}), [c["force"] for c in stops if c["id"] in ("SC1", "CL-1")]
    for name, script, want in (("an unknown text, then passes", (ok, odd, ok), (False, ["CL-1"], [30])), ("a failure without any text", (ok, mute, ok), (False, ["CL-1"], [30])),
                               ("an unknown text beside a known violation", (ok, both, ok), (True, ["SC1"], [30])),
                               ("an unknown text, then a known violation", (ok, odd, up), (True, ["CL-1", "SC1"], [30, 30])), ("nothing but passes", (ok, ok), (False, [], []))):
        eq("%s: a containment failure, and which stop" % name, run(*script), want)


def program_files():
    """F10-01: the look at the client's unpacked files: the real list, and folders that are whole, spoiled or cannot be read."""
    import subprocess
    import ppcr_c6b7d9_rf4_bundle as B
    m = B.load()
    eq("the fixed list", (len(m["files"]), sum(v["bytes"] for v in m["files"].values()), m["Executable"][:8], m["Folder"]), (596, 254_558_151, "e0ebb5a5", "dotnet-extract/nethermind/1cQcSG76FcIB"))
    eq("no two paths alike but for their case", len({k.lower() for k in m["files"]}), 596)
    other = os.path.join(TMP, "other-list.json")
    with open(B.MANIFEST, "rb") as f, open(other, "wb") as g:
        g.write(f.read() + b" ")
    try:
        B.load(other)
        raise AssertionError("another list was accepted")
    except ValueError:
        pass
    base, want = os.path.join(TMP, "extract"), {}
    for n, data in (("One.dll", b"one"), ("sub/Two.dll", b"two")):
        p = os.path.join(base, "nethermind", "id", n)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)
        want[n] = {"bytes": 3, "sha256": hashlib.sha256(data).hexdigest()}
    small = {"Executable": "e", "Folder": "dotnet-extract/nethermind/id", "files": want}
    state = lambda exe="e", **k: B.compare(B.listing(base), small, exe, **k)  # noqa: E731
    eq("whole", (state()["status"], state()["found"]), ("MATCH", 2))
    eq("another case of a name is the same file", B.compare({"files": {k.upper(): v for k, v in B.listing(base)["files"].items()}, "dirs": [], "others": [], "errors": []}, small, "e")["status"], "MATCH")
    eq("another executable", state("f")["status"], "DIFFERENT")
    eq("a folder that is not there", B.compare(B.listing(base + "-none"), small, "e")["status"], "ABSENT")
    eq("a library beside the executable", (state(client={"names": ["n.exe", "x.dll"], "expected": ["n.exe"], "errors": []})["status"], state(client={"names": ["n.exe"], "expected": ["n.exe"], "errors": []})["status"]),
       ("NOT_ESTABLISHED", "MATCH"))
    link = os.path.join(base, "nethermind", "id", "linked")
    subprocess.run(["cmd", "/c", "mklink", "/J", link, TMP], capture_output=True, check=True)
    s = state()
    eq("a junction is not followed, and not accepted", (s["status"], s["unexpected"], s["found"]), ("NOT_ESTABLISHED", ["nethermind/id/linked (a link)"], 2))
    os.rmdir(link)
    real = os.scandir

    def blind(path="."):
        if str(path).endswith("sub"):
            raise PermissionError(13, "Access is denied (test)")
        return real(path)
    os.scandir = blind
    try:
        s = state()
        eq("a folder that cannot be listed", (s["status"], s["errors"]), ("NOT_ESTABLISHED", ["nethermind/id/sub: could not be listed (PermissionError)"]))
        import ppcr_c6b7d9_rf4_check as CK
        lst = os.path.join(TMP, "extract-list.json")
        with open(lst, "w", encoding="utf-8") as f:
            json.dump({"files": {"nethermind/id/One.dll": want["One.dll"], "nethermind/id/sub/Two.dll": want["sub/Two.dll"]}}, f)
        try:
            CK.check(lst, base)
            raise AssertionError("the kits' checker passed over a folder it could not list")
        except PermissionError:
            pass
    finally:
        os.scandir = real
    with open(os.path.join(base, "nethermind", "id", "One.dll"), "r+b") as f:
        import msvcrt
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 3)                  # another program holds the file
        s = state()
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 3)
    eq("a file that cannot be read", (s["status"], s["errors"]), ("NOT_ESTABLISHED", ["nethermind/id/One.dll: could not be read (PermissionError)"]))
    os.remove(os.path.join(base, "nethermind", "id", "One.dll"))
    eq("a file that is gone", (state()["status"], state()["missing"]), ("DIFFERENT", ["One.dll"]))


def missing_disk():
    """TV4-07, CL-8: 30 seconds of failed disk readings, from the first scheduled one that failed. Here 1.5 s stand for 30."""
    good, t0 = {"allocated": 1, "bytes": 1, "files": 0, "arenaFiles": 0, "arenaAllocated": 0, "arenaBytes": 0}, time.time()

    def folder(t):
        if time.time() - t0 > 1.2:
            raise S.ReadingError("no reading (test)")
        return good

    def until_stop(m):
        while time.time() - t0 < 8:
            c = [x for x in m.conditions(time.time()) if "disk" in x["why"] and "reading" in x["why"]]
            if c:
                return time.time()
            time.sleep(0.02)
    m, _, ev, stop = watched(lambda: {"passed": True, "failures": [], "hardwareCounters": []}, 0, {"missingSeconds": 1.5}, {"folder": folder}, until_stop)
    disk = [x["epoch"] for x in C.read_jsonl(os.path.join(os.path.dirname(m.events.f.name), "disk.jsonl")) if x.get("folder") is None]
    assert stop, "no stop"
    assert 1.5 <= stop - disk[0] < 2.1, "stopped %.2f s after the first failed reading, not 1.5 to 2.1" % (stop - disk[0])
    first = [x for x in ev if x["event"] == "readingsFailing" and x["series"] == "disk"]
    assert first and abs(first[0]["firstFailed"] - disk[0]) < 0.01, "the first failed reading is not recorded: %s" % ev


def node_memory_missing():
    """TV4-08: the node's own memory can be unreadable while the computer's is fine. A new node starts with a clean slate."""
    real, plenty = M.S.process, {"available": 8 * GIB, "commitShare": 0.1}

    def broken(handle):
        raise S.ReadingError("GetProcessMemoryInfo failed (test)")

    def look(m):
        M.S.process = broken
        m.attach(-1, "first")
        time.sleep(2.6)
        first = [c["id"] for c in m.conditions(time.time())]
        m.detach()
        none = [c["id"] for c in m.conditions(time.time())]
        m.attach(-1, "second")
        time.sleep(0.3)
        fresh = [c["id"] for c in m.conditions(time.time())]
        M.S.process = real
        time.sleep(2.2)
        return first, none, fresh, [c["id"] for c in m.conditions(time.time())]
    try:
        _, _, _, got = watched(lambda: {"passed": True, "failures": [], "hardwareCounters": []}, 0, {"missingSeconds": 1.5},
                               {"memory": lambda t: plenty, "power": lambda t: {"mains": True}}, look)
    finally:
        M.S.process = real
    eq("unreadable for the limit; no node; a new node; readable again", got, (["SC3a"], [], [], []))


def day_of_readings():
    """A whole day's number of readings through the monitor at full speed: 43,200 of the gate and memory, 5,760 of the disk."""
    ok, plenty = {"passed": True, "failures": [], "hardwareCounters": [{"ifIndex": i, "name": "a", "outOctets": 1, "outUcastPkts": 1, "outNUcastPkts": 1} for i in (1, 2)]}, \
        {"available": 8 * GIB, "commit": 1, "commitShare": 0.1}
    out, want = tempfile.mkdtemp(dir=TMP), {"gate": 43200, "memory": 43200, "disk": 5760}
    m = M.Monitor(out, os.path.join(TMP, "no-data"), dict(C.limits(), gateEvery=0.0, memoryEvery=0.0, diskEvery=0.0), lambda: dict(ok, epoch=time.time()), G.transmitted,
                  ok["hardwareCounters"], {"disk": lambda t: {}, "memory": lambda t: plenty, "power": lambda t: {"mains": True}})
    counts = {k: 0 for k in want}
    for k, f in m.files.items():
        def write(obj, k=k, real=f.write):
            real(obj)
            counts[k] += 1
        f.write = write
    before, t, slowest = S.process(-1)["private"], time.time(), 0.0
    m.start()
    while any(counts[k] < want[k] for k in want) and time.time() - t < 240:
        a = time.perf_counter()
        bad = m.conditions(time.time())
        slowest = max(slowest, time.perf_counter() - a)
        assert not bad and m.breach is None, (bad, m.breach)
        time.sleep(0.05)
    took = time.time() - t
    m.stop()
    m.events.close()
    assert all(counts[k] >= want[k] for k in want), counts
    grew = (S.process(-1)["private"] - before) / 2 ** 20
    assert grew < 100, "the monitor's memory grew by %.0f MB" % grew
    return "%.0f s; memory %+.0f MB; slowest rule check %.0f ms" % (took, grew, 1000 * slowest)


def mains_steady():
    lim = C.limits()
    m, now = quiet_monitor(lim, {"power": {"mains": True}})
    m.since["mains"] = now - 59
    eq("59 s", m.mains_steady(now), False)
    m.since["mains"] = now - 60
    eq("60 s", m.mains_steady(now), True)


# ------------------------------------------------------------------------------------------------ node log parsing

def progress_lines():
    line = "\x1b[97m\x1b[37m13 Dec 09:06:17\x1b[97m\x1b[37m | \x1b[97mEra import        1,053 /     49,151 (  \x1b[33m2.14 %\x1b[97m) [bar] current     160 Blk/s \x1b[0m"
    m = N.PROGRESS.search(N.ANSI.sub("", line))
    eq("fields", m.groups(), ("13 Dec 09:06:17", "1,053", "49,151"))
    t = N.node_epoch("13 Dec 09:06:17", time.mktime(time.strptime("2026-12-13 09:06:20", "%Y-%m-%d %H:%M:%S")))
    eq("time", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)), "2026-12-13 09:06:17")
    t = N.node_epoch("31 Dec 23:59:59", time.mktime(time.strptime("2027-01-01 00:00:02", "%Y-%m-%d %H:%M:%S")))
    eq("year change", time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(t)), "2026-12-31 23:59:59")
    f = N.IMPORT_FAILED.search("13 Dec 09:33:40 | The import failed with the message: Mismatched receipt root. Block number 46147.")
    eq("import error", f.group(1), "Mismatched receipt root. Block number 46147.")


# ------------------------------------------------------------------------------------------------ Windows readings

def windows_readings():
    m = S.memory()
    assert 0 < m["available"] <= m["physicalTotal"] and 0 < m["commitShare"] <= 1, m
    p = S.process(-1)
    assert p["workingSet"] > 0 and p["private"] > 0, p
    S.process_io(-1), S.process_cpu(-1), S.system_times()
    d = os.path.join(TMP, "folder")
    os.makedirs(os.path.join(d, "keystore"))
    with open(os.path.join(d, "arena_0000.bin"), "wb") as f:
        f.write(bytes(1 << 20))
    with open(os.path.join(d, "other.bin"), "wb") as f:
        f.write(bytes(10))
    with open(os.path.join(d, "keystore", "key"), "wb") as f:
        f.write(bytes(1 << 20))
    r = S.folder(d)
    eq("arena files", (r["files"], r["arenaFiles"], r["arenaAllocated"], r["arenaBytes"], r["bytes"]), (2, 1, 1 << 20, 1 << 20, (1 << 20) + 10))
    c = S.DiskCounters(HERE)
    time.sleep(1.1)
    eq("disk counters", sorted(c.read()), ["queueLength", "readBytesPerSec", "secPerRead", "secPerWrite", "writeBytesPerSec"])
    c.close()


def windows_state_rules():
    def reader(present, control):
        def read(path, value=None):
            if value is None:
                if path not in present:
                    raise FileNotFoundError(path)
                return True
            if isinstance(control, Exception):
                raise control
            return control
        return read
    update, servicing = S.RESTART_KEYS["windowsUpdate"], S.RESTART_KEYS["servicing"]
    eq("a quiet computer", S.windows_state(reader([], 0)), {"pendingRestart": {"windowsUpdate": False, "servicing": False},
                                                          "restartPending": False, "smartAppControl": {"value": 0, "state": "off"}})
    for keys in ([update], [servicing], [update, servicing]):
        eq("a restart is waiting", S.windows_state(reader(keys, 0))["restartPending"], True)
    for v, want in ((1, "on"), (2, "evaluation"), (7, "unknown"), (FileNotFoundError("x"), "not set"), (PermissionError("x"), "unreadable")):
        eq("Smart App Control %r" % (v,), S.windows_state(reader([], v))["smartAppControl"]["state"], want)
    return "here: %s" % S.windows_state()["smartAppControl"]["state"]


# ------------------------------------------------------------------------------------------- network event logs

def network_events():
    ns = "http://schemas.microsoft.com/win/2004/08/events/event"
    xml = ('<Events><Event xmlns="%s"><System><EventID>8001</EventID><TimeCreated SystemTime="2026-12-20T10:00:00.1234567Z"/></System>'
           '<EventData><Data Name="SSID">Home Network</Data></EventData></Event><Event xmlns="%s"><System><EventID>8003</EventID>'
           '<TimeCreated SystemTime="2026-12-20T09:00:00Z"/></System></Event></Events>') % (ns, ns)
    ev, err = E.parse(xml, E.LOGS["Microsoft-Windows-WLAN-AutoConfig/Operational"])
    eq("events", ev, [{"utc": "2026-12-20T09:00:00Z", "event": 8003, "meaning": "disconnected"},
                      {"utc": "2026-12-20T10:00:00Z", "event": 8001, "meaning": "connected"}])
    assert "Home Network" not in json.dumps(ev), "network names must not be read"
    eq("empty", E.parse("<Events/>", {}), ([], None))
    eq("unreadable", E.parse("<broken", {})[0], None)


def private_keystore():
    import ppcr_c6b7d9_rf4_bundle as B
    with tempfile.TemporaryDirectory() as d:
        client = os.path.join(d, "client")
        key = os.path.join(client, "keystore")
        root = os.path.join(d, "extract")
        os.makedirs(key)
        os.makedirs(os.path.join(root, "app", "id"))
        exe = os.path.join(client, "dummy.exe")
        for path in (exe, os.path.join(root, "app", "id", "one.dll")):
            with open(path, "wb") as f:
                f.write(b"x")
        h = hashlib.sha256(b"x").hexdigest()
        m = {"Executable": h, "Folder": "extract/app/id", "files": {"one.dll": {"bytes": 1, "sha256": h}}}

        def inspect(status, n):
            result, record = B.look(root, exe, m, ["dummy.exe"])
            eq("private directory", (result["status"], record["client"].get("keystoreEntries")), (status, n))
            eq("repeat", B.compare(record["extractDir"], m, h, record["client"]), result)
            if any(z in json.dumps([result, record]) for z in ("never-list-this", "private-data")):
                raise AssertionError("private data recorded")
        inspect("MATCH", 0)
        with open(os.path.join(key, "never-list-this"), "wb") as f:
            f.write(b"private-data")
        inspect("NOT_ESTABLISHED", 1)
        os.mkdir(os.path.join(key, "never-list-this-too"))
        inspect("NOT_ESTABLISHED", 2)


TESTS = [private_keystore, keccak_vectors, keccak_differential, target_worked_example, target_few_archives, target_partial_first_archive,
         target_growth_rules, target_missing_size, target_geth_edge_cases, target_limits, target_full_session_window,
         r4_numbers, admission_rules, stop_rules, gate_failures, known_gate_texts, unknown_failures, program_files, missing_disk, node_memory_missing, day_of_readings, mains_steady, progress_lines, windows_readings, windows_state_rules,
         network_events]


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
        print("%-30s %s %s" % (t.__name__, "PASS" if res[-1]["passed"] else "FAIL", res[-1]["note"][:1500]))
    bad = [r for r in res if not r["passed"]]
    print("parts test: %d tests, %d failed" % (len(res), len(bad)))
    if a.out:
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump({"tests": res}, f, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
