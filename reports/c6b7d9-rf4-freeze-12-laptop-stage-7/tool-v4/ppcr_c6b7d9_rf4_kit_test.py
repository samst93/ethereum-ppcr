"""C6B7D9 RF4, tool-v4: tests of the transfer, setup and collection tools (TR7, TR9, TR10), with made-up files only.

Usage: python ppcr_c6b7d9_rf4_kit_test.py [--out NEW_FILE.json]
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import traceback
import zipfile

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ppcr_c6b7d9_rf4_check as CK  # noqa: E402
import ppcr_c6b7d9_rf4_collect as CO  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_kit as KIT  # noqa: E402
import ppcr_c6b7d9_rf4_pe as PE  # noqa: E402
import ppcr_c6b7d9_rf4_setup as SU  # noqa: E402
import ppcr_c6b7d9_rf4_stage as ST  # noqa: E402

TMP = tempfile.mkdtemp(prefix="rf4-kit-test-")
AT = chr(64)            # the made-up addresses are built here, so that the kit screen does not see one in this file


def eq(name, got, want):
    assert got == want, "%s: got %r, want %r" % (name, got, want)


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode())
    return path


def checker():
    root = os.path.join(TMP, "kit")
    for rel, b in (("a.txt", b"one"), ("sub/b.bin", b"\0\1\2")):
        put(os.path.join(root, rel), b)
    m = put(os.path.join(root, "M.json"), json.dumps({"files": KIT.files_of(root)}))
    with open(m, encoding="utf-8") as f:
        files = {k: v for k, v in json.load(f)["files"].items() if k != "M.json"}
    put(m, json.dumps({"files": files}))
    eq("unchanged", CK.check(m, root)["problems"], [])
    put(os.path.join(root, "a.txt"), b"two")
    put(os.path.join(root, "extra.txt"), b"x")
    os.remove(os.path.join(root, "sub", "b.bin"))
    eq("changed, missing, extra", CK.check(m, root)["problems"],
       ["differs: a.txt", "missing: sub/b.bin", "not in the manifest: extra.txt"])
    other = put(os.path.join(TMP, "other.json"), json.dumps({"files": {"extra.txt": {"bytes": 1, "sha256": hashlib.sha256(b"x").hexdigest()}}}))
    eq("another kit's file is known", [p for p in CK.check(m, root, (), [other])["problems"] if "extra" in p], [])
    put(os.path.join(root, "python", "x.py"), b"x")
    eq("ignored folder", [p for p in CK.check(m, root, ["python"])["problems"] if "python" in p], [])


def kit1_screen():
    genuine = b"genuine archive bytes"
    root_hex, state = "ab" * 32, "cd" * 32
    forb = {"Hashes": {hashlib.sha256(genuine).hexdigest(): "archive 7"}, "Values": {root_hex: "accumulator root of archive 7", state: "state root"}}
    d = os.path.join(TMP, "k1")
    put(os.path.join(d, "tool-v4", "ok.py"), "print('fine')\n")
    eq("clean", KIT.screen(KIT.files_of(d), d, forb), [])
    put(os.path.join(d, "archive.era1"), genuine)
    put(os.path.join(d, "notes.txt"), "the root is 0x%s" % root_hex.upper())
    put(os.path.join(d, "raw.bin"), b"xx" + bytes.fromhex(state) + b"yy")
    put(os.path.join(d, "mail.txt"), "write to somebody%sexample.org" % AT)
    bad = KIT.screen(KIT.files_of(d), d, forb)
    eq("every kind is found", bad, ["archive.era1 is archive 7", "mail.txt holds personal data (<email>)",
                                    "notes.txt holds the accumulator root of archive 7", "raw.bin holds the state root"])


def collector():
    src = os.path.join(TMP, "records")
    put(os.path.join(src, "session", "runner_log.txt"), r"C:\Users\pat\Desktop, user pat, computer PAT-LAPTOP, mail pat%sexample.org" % AT)
    put(os.path.join(src, "session", "data", "keystore", "UTC--key"), "secret")
    put(os.path.join(src, "session", "jwt-secret"), "secret")
    dest = os.path.join(TMP, "collected")
    r = CO.collect(src, dest, r"C:\Users\pat", "pat", "PAT-LAPTOP")
    with open(os.path.join(dest, "session", "runner_log.txt"), encoding="utf-8") as f:
        eq("replaced", f.read(), r"<laptop-home>\Desktop, user <laptop-user>, computer <laptop-computer>, mail <email>")
    eq("key files", (os.path.exists(os.path.join(dest, "session", "data")) and os.listdir(os.path.join(dest, "session", "data")), len(r["Skipped"])), ([], 2))
    eq("the laptop's names are not in the record", any(n in json.dumps(r) for n in ("Users\\\\pat", "PAT-LAPTOP")), False)


def library_check():
    machine, is64, managed, imports = PE.read_pe(sys.executable)
    eq("this Python is 64-bit native code", (machine, is64, managed), (0x8664, True, False))
    assert any("kernel32" in x or x.startswith("api-ms-") for x in imports), imports
    r = PE.look(["kernel32.dll", "no-such-library-rf4.dll"])
    eq("missing", r["missing"][:1], ["no-such-library-rf4.dll"])
    k = [x for x in r["files"] if x["name"] == "kernel32.dll"][0]
    assert k["found"] and k["x64"] and k["version"] and k["direct"], k
    assert len(r["files"]) > 5, "the libraries kernel32 names in turn are looked at too"


def client_unpacking():
    z = os.path.join(TMP, "client.zip")
    files = {"nethermind.exe": b"MZ stand-in", "plugins/a.dll": b"dll"}
    with zipfile.ZipFile(z, "w") as f:
        for n, b in files.items():
            f.writestr(n, b)
    man = put(os.path.join(TMP, "client.json"), json.dumps({"files": {n: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in files.items()}}))
    tool = os.path.join(HERE, "ppcr_c6b7d9_rf4_setup.py")

    def run(manifest, dest, out):
        return subprocess.run([sys.executable, "-I", tool, "client", "--zip", z, "--manifest", manifest, "--dest", dest, "--out", out],
                              capture_output=True).returncode
    eq("unpacked and checked", run(man, os.path.join(TMP, "c1"), os.path.join(TMP, "c1.json")), 0)
    eq("a second time is refused", run(man, os.path.join(TMP, "c1"), os.path.join(TMP, "c1b.json")) != 0, True)
    bad = put(os.path.join(TMP, "bad.json"), json.dumps({"files": {"nethermind.exe": {"bytes": 1, "sha256": "0" * 64}}}))
    eq("a wrong list fails", run(bad, os.path.join(TMP, "c2"), os.path.join(TMP, "c2.json")), 1)


def power_options():
    shown = ("Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)\r\n    Power Setting GUID: 5ca83367-6e45-459f-a27b-476b1d01c936"
             "  (Lid close action)\r\n      Possible Setting Index: 003\r\n    Current AC Power Setting Index: 0x00000000\r\n"
             "    Current DC Power Setting Index: 0x00000001\r\n\r\n")
    real = SU.tool
    try:
        for text, want in ((shown, (0, 1)), ("Power Scheme GUID: 381b4222-f694-41f0-9685-ff5bb260df2e  (Balanced)\r\n", (None, None))):
            SU.tool = lambda args, text=text: (0, text)
            r = SU.power_setting("SUB_BUTTONS", "LIDACTION")
            eq("the lid option", (r["onMains"], r["onBattery"]), want)
    finally:
        SU.tool = real
    return "here: lid %s, sleep %s, hibernate %s" % tuple(SU.power_setting(*x)["onMains"] for x in (
        ("SUB_BUTTONS", "LIDACTION"), ("SUB_SLEEP", "STANDBYIDLE"), ("SUB_SLEEP", "HIBERNATEIDLE")))


def approval_records():
    tool = os.path.join(HERE, "ppcr_c6b7d9_rf4_approval.py")
    cfg = put(os.path.join(TMP, "cfg.json"), "{}")
    out = os.path.join(TMP, "ap5.json")

    def run(*extra):
        return subprocess.run([sys.executable, "-I", tool, "--tool-sums", "ab" * 32, "--config", cfg, "--given", "2026-12-20T10:00:00Z", "--out", out]
                              + list(extra), capture_output=True, text=True)
    eq("AP5 without a session is refused", run("--kind", "AP5", "--words", "yes").returncode != 0, True)
    eq("past D1 without AP6 is refused", run("--kind", "AP5", "--words", "yes", "--session", "2", "--target", "rule").returncode != 0, True)
    p = run("--kind", "AP5", "--words", "Go ahead with session 1", "--session", "1", "--target", "D1")
    eq("written", p.returncode, 0)
    r = C.read_json(out)
    eq("fields", (r["Approval"], r["Session"], r["Target"], r["PlanSha256"], r["ConfigSha256"], r["OwnerWords"]),
       ("AP5", 1, "D1", C.PLAN_SHA256, C.sha256_file(cfg), "Go ahead with session 1"))
    eq("the hash shown", C.clean_hash(p.stdout.split("  ")[0]), C.sha256_file(out))
    eq("no evaluation unless given", r["EventsEvaluated"], None)
    note = put(os.path.join(TMP, "evaluation.md"), "what the network logs showed, and why")
    out = os.path.join(TMP, "ap5-after.json")
    ask = ("--kind", "AP5", "--words", "Go on", "--session", "1", "--target", "D1", "--events-evaluated-until", "2026-12-20T09:00:00Z")
    eq("an evaluation without its record is refused", run(*ask).returncode != 0, True)
    eq("with its record", run(*ask, "--evaluation", note, "--out", out).returncode, 0)
    eq("named by its hash", C.read_json(out)["EventsEvaluated"], {"untilUTC": "2026-12-20T09:00:00Z", "recordSha256": C.sha256_file(note)})
    ask, one = ask[:-2], {"folder": "session-1-20261220T000000Z", "recordSha256": "cd" * 32, "reason": "no final gate check"}
    good = {"Type": "C6B7D9 RF4 evaluation record", "Runs": [one], "Decision": "session 2 may be asked for"}
    for what, rec in (("prose", None), ("no run", dict(good, Runs=[])), ("no hash for a run", dict(good, Runs=[{"folder": "x", "reason": "y"}])), ("no decision", dict(good, Decision=" "))):
        f = note if rec is None else put(os.path.join(TMP, "evaluation-%s.json" % what.replace(" ", "-")), json.dumps(rec))
        eq("an evaluation with %s is refused" % what, run(*ask, "--session-evaluation", f, "--out", os.path.join(TMP, "never.json")).returncode != 0, True)
    f, out = put(os.path.join(TMP, "evaluation.json"), json.dumps(good)), os.path.join(TMP, "ap5-evaluated.json")
    eq("a whole one is accepted", run(*ask, "--session-evaluation", f, "--out", out).returncode, 0)
    eq("and the approval names its runs", (C.read_json(out)["EvaluatedRuns"], C.read_json(out)["SessionEvaluationSha256"]), ([one], C.sha256_file(f)))


def approvals_manifest():
    d, m = os.path.join(TMP, "approvals"), os.path.join(TMP, "APPROVALS_MANIFEST.json")
    tool = os.path.join(HERE, "ppcr_c6b7d9_rf4_kit.py")

    def run(out):
        return subprocess.run([sys.executable, "-I", tool, "approvals", "--dir", d, "--out", out], capture_output=True, text=True).returncode
    put(os.path.join(d, "ap5-1.json"), json.dumps({"Type": "C6B7D9 RF4 approval record", "Approval": "AP5"}))
    eq("written", run(m), 0)
    eq("checked on arrival", CK.check(m, d)["status"], "PASS")
    put(os.path.join(d, "notes.txt"), "something else")
    eq("anything else is refused", run(m + ".2") != 0, True)


def publishing_screen():
    d = os.path.join(TMP, "publish")
    put(os.path.join(d, "ok", "a.json"), "{}")
    put(os.path.join(d, "ok", "deep", "b.txt"), "fine")
    put(os.path.join(d, "laptop.txt"), "run by pat on PAT-LAPTOP in C:/Users/pat/x")
    put(os.path.join(d, "mail.txt"), "from somebody%sexample.org" % AT)
    put(os.path.join(d, "node.key.plain"), "0123")
    lst = put(os.path.join(TMP, "list.txt"), "# a comment\nok/ -> run/\nlaptop.txt\nmail.txt\nnode.key.plain\ngone.txt\n")
    pats = ST.V3.personal_patterns() + CO.laptop_patterns(r"C:\Users\pat", "pat", "PAT-LAPTOP")
    r = ST.stage(d, ST.entries(d, lst), os.path.join(TMP, "staged"), pats, [])
    eq("staged", [x["dest"] for x in r["Files"]], ["run/a.json", "run/deep/b.txt"])
    eq("refused and missing", ([x["source"] for x in r["Refused"]], r["Missing"], r["Status"]), (["laptop.txt", "mail.txt", "node.key.plain"], ["gone.txt"], "FAIL"))
    eq("the names themselves are not recorded", "PAT-LAPTOP" in json.dumps(r), False)
    lst = put(os.path.join(TMP, "list2.txt"), "ok/ -> run/\n")
    r = ST.stage(d, ST.entries(d, lst), os.path.join(TMP, "staged2"), pats, [])
    sums = C.read_sums(os.path.join(TMP, "staged2", "SHA256SUMS.txt"))
    eq("clean files pass, with their hashes", (r["Status"], sums), ("PASS_STAGED", {x["dest"]: x["sha256"] for x in r["Files"]}))


def archive_pins():
    last = C.LIMITS["lastArchive"]
    pins = {k: "%064x" % k for k in range(550)}
    files = {"archives/mainnet-%05d-abcdef12.era1" % k: {"bytes": 1, "sha256": pins[k]} for k in range(last + 1)}
    files["trusted/accumulators.txt"] = {"bytes": 1, "sha256": "0" * 64}
    eq("all as pinned", KIT.archive_problems(files, pins), [])
    files["archives/mainnet-00007-abcdef12.era1"] = {"bytes": 1, "sha256": "f" * 64}
    files["archives/mainnet-%05d-abcdef12.era1" % (last + 1)] = {"bytes": 1, "sha256": pins[last + 1]}
    del files["archives/mainnet-00003-abcdef12.era1"]
    eq("changed, missing and extra", KIT.archive_problems(files, pins),
       ["archive 3 is missing", "archive %d is not wanted" % (last + 1), "archive 7 differs from C6B7D8's pin"])


def tool_pins():
    d = os.path.join(TMP, "tools")
    put(os.path.join(d, "x.py"), "x = 1\n")
    h = hashlib.sha256(b"x = 1\n").hexdigest()
    s = put(os.path.join(d, "SHA256SUMS.txt"), "%s  x.py\n" % h)
    pin = C.sha256_file(s)
    eq("pinned", C.check_tool_pins(d, pin)["problems"], [])
    eq("another pin", C.check_tool_pins(d, "0" * 64)["problems"], ["SHA256SUMS.txt is not the approved one"])
    put(os.path.join(d, "y.py"), "y")
    eq("an unlisted file", C.check_tool_pins(d, pin)["problems"], ["not listed: y.py"])
    eq("typed in groups, with a dash", C.clean_hash("AB" * 8 + " " + "cd" * 8 + "-" + "01" * 16), "ab" * 8 + "cd" * 8 + "01" * 16)


TESTS = [checker, kit1_screen, collector, library_check, client_unpacking, power_options, approval_records, approvals_manifest, publishing_screen, archive_pins,
         tool_pins]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    a = ap.parse_args()
    res = []
    for t in TESTS:
        try:
            note = t() or ""
            res.append({"name": t.__name__, "passed": True, "note": note})
        except Exception as e:
            res.append({"name": t.__name__, "passed": False, "note": "%s\n%s" % (e, traceback.format_exc(limit=2))})
        print("%-20s %s %s" % (t.__name__, "PASS" if res[-1]["passed"] else "FAIL", res[-1]["note"][:1200]))
    bad = [r for r in res if not r["passed"]]
    print("kit test: %d tests, %d failed" % (len(res), len(bad)))
    if a.out:
        with open(a.out, "x", encoding="utf-8") as f:
            json.dump({"tests": res}, f, indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
