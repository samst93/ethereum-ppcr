"""Run an RF4 evaluator's section 14 on made-up sessions with geth's real C5I record, on the PC that holds it.

The sessions are invented (2 + 3 t_G seconds an archive, a folder 1.2 times geth's database), so the estimates printed here
say nothing about Nethermind. The point is only that the real record can be read and every figure computed.
Usage: python -I THIS.py TOOL_DIR TEST_DIR C5I_RECORD GETH_INDEX
"""
import json
import sys
import traceback

sys.dont_write_bytecode = True
tool, tests, record, index = sys.argv[1:]
sys.path[:0] = [tool, tests]
import ppcr_c6b7d9_rf4_evaluate as V
print("evaluator:", tool.replace("\\", "/").rsplit("/", 1)[-1])
if not hasattr(V, "geth_record"):          # freeze 5 and before: the index of archives 16 to 234 is all the evaluator is given
    class S:
        rec, disk, mem, gaps = {}, [], [], []
        runs = {"import": {"firstBlock": 1, "archiveEnds": {str(k): {"t": 1000.0 + 20 * k} for k in range(128)}}}
        def arena_growth(self): return None
        def peaks(self): return {"workingSet": None, "privateBytes": None, "commit": None}
    try:
        V.estimates([S()], [{"session": 1, "verdict": "MEASURED", "why": [], "overheads": {}}], json.load(open(index, encoding="utf-8"))["archives"], 776089)
        print("no error")
    except Exception as e:
        print("FAILED:", repr(e), "at", traceback.extract_tb(e.__traceback__)[-1].line)
    sys.exit(1)
import ppcr_c6b7d9_rf4_evaluate_test as VT
g = V.geth_record(record)
empty = {"allocated": 0, "arenaFiles": 0, "arenaAllocated": 0, "drift": 0}
s1, e1, t, folder = VT.made_up(1, 0, 127, g, 1e6, empty, 0, (0, 1000))
s2, e2, _, folder = VT.made_up(2, 128, 234, g, t, folder, 25 * V.C.GIB, (776089, 500000))
r = V.estimates([s1, s2], [e1, e2], g, 776089)
m = r["time"]["model"]
print("geth: %.2f hours in all, database %.2f GB after archive 549, %.1f%% of its time beyond archive %d" % (sum(g["seconds"]) / 3600, g["database"][549] / 1e9, 100 * r["time"]["gethShareBeyondK"], r["lastArchive"]))
print("fit on %d archives: a = %.4f, b = %.4f (made up as 2 and 3); far extrapolation %.1f; flags %s" % (m["usable"], m["fit"]["a"], m["fit"]["b"], m["farExtrapolation"], m["flags"]))
print("every part computed:", sorted(k for k in ("time", "disk", "memory", "restarts", "archives") if k in r), "| archives in the table:", len(r["archives"]["table"]))
