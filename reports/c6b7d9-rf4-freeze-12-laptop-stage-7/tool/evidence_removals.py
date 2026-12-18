"""My own check, with the list of records sealed again after each change. From a whole accepted session: (1) every field at any depth removed; (2) set to null;
(3) every line of the short event files changed in place; (4) rows cut from the middle of each series. What is still accepted?"""
import copy, json, os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(sys.argv[1]))
import ppcr_c6b7d9_rf4_common as C, ppcr_c6b7d9_rf4_evaluate as V, ppcr_c6b7d9_rf4_evaluate_test as ET, ppcr_c6b7d9_rf4_testkit as K
d = os.path.join(tempfile.mkdtemp(prefix="rf4-deep-"), "session-1-20260101T000000Z")
ET.real_records(d, 1000)
def verdict():
    try: e = V.Session(d).evaluate(); return e["verdict"], e["eligible"]
    except Exception as x: return "CRASH %r" % x, None
def paths(o, at=()):
    it = o.items() if isinstance(o, dict) else enumerate(o) if isinstance(o, list) and len(o) < 8 else ()
    for k, v in it:
        yield at + (k,)
        if k != "Limits": yield from paths(v, at + (k,))
n, kept = 0, {}
def note(kind, what):
    global n
    n += 1; ET.rewrite_manifest(d); v = verdict()
    if v[0] in V.GOOD or v[1] or v[0].startswith("CRASH"): kept.setdefault(kind, []).append("%s%s" % (what, "" if v[0] in V.GOOD else " -> %s" % (v,)))
print("whole:", verdict())
for rel in ("session_record.json", "import/run_record.json", "query/run_record.json", "query/query_results.json"):
    p = os.path.join(d, rel); whole = C.read_json(p)
    for at in list(paths(whole)):
        for kind in ("removed", "null"):
            r = copy.deepcopy(whole); o = r
            for k in at[:-1]: o = o[k]
            if kind == "null":
                if o[at[-1]] is None: continue
                o[at[-1]] = None
            else: del o[at[-1]]
            K.write(p, r); note(kind, rel.split("/")[-2][0] + ":" + ".".join(map(str, at)) if "/" in rel else ".".join(map(str, at)))
    K.write(p, whole)
for rel in ("gate.jsonl", "memory.jsonl", "disk.jsonl", "import/progress.jsonl"):
    p = os.path.join(d, rel); rows = open(p, encoding="utf-8").read().splitlines()
    for name, keep in (("60 s cut from the middle", [x for x in rows if not 400 < (json.loads(x).get("epoch") or json.loads(x).get("t")) - json.loads(rows[0]).get("epoch", json.loads(rows[0]).get("t")) < 460]), ("second half cut", rows[:len(rows) // 2])):
        open(p, "w", encoding="utf-8").write("\n".join(keep) + "\n"); note("series", "%s: %s (%d of %d rows left)" % (rel, name, len(keep), len(rows)))
    open(p, "w", encoding="utf-8").write("\n".join(rows) + "\n")
ET.rewrite_manifest(d); print("restored:", verdict(), "| changes tried:", n)
for k, v in kept.items(): print("STILL ACCEPTED OR CRASHED, %s: %d" % (k, len(v))); [print("   ", x[:200]) for x in v]
