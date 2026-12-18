"""Verdict, eligibility and reasons for many session endings. Usage: elig_all.py TOOLS"""
import os, sys, tempfile
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.abspath(sys.argv[1]))
from concurrent.futures import ThreadPoolExecutor
import ppcr_c6b7d9_rf4_evaluate as V, ppcr_c6b7d9_rf4_runner_test as RT
root = tempfile.mkdtemp(prefix="rf4-el-")
N = ["d1","time limit","battery stays","battery comes back","disk reserve","node exits","stall","passes target","forced stop","late start","sleeps","closed window","TV4-02 deadline","TV4-02 query","TV4-03 final unmade","TV4-05 query overshoot","F8-01 query","F9-01 unmade","silent watcher","runner fault","import error","owner stops"]
def one(n):
    fn, kw = RT.CASES[n]; r = RT.Run(root, "c-" + n.replace(" ", "-"), **kw)
    try: fn(r)
    except BaseException as x: print("CASE", n, repr(x)[:200])
    return n, [V.Session(os.path.join(r.c.root, "sessions", f), allow_test=True) for f in V.session_folders(r.c.ledger())]
with ThreadPoolExecutor(5) as ex:
    for n, ss in ex.map(one, N):
        for s in ss:
            e = s.evaluate(); print("%-22s %-16s used %-5s | %s | LACKS %s | WHY %s" % (n, e["verdict"], e["eligible"], str(e.get("notCollected", ""))[:60], "; ".join(e.get("notOnRecord", []))[-330:], "; ".join(e["why"])[-200:]))
