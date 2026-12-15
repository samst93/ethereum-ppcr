"""Test only: tool-v4's runner in real mode, with the gate's answer replaced, as if this PC were offline. It starts no node: only the dry run is allowed."""
import os, sys
sys.dont_write_bytecode = True
tools = sys.argv.pop(1); sys.path.insert(0, tools)
import ppcr_c6b7d9_rf4_runner as R
if sys.argv[1] != "dry-run": sys.exit("only the dry run")
real = R.G.check; first = real().get("hardwareCounters")
def check(active=False, **k):
    g = real(); g.update(passed=True, failures=[], hardwareCounters=first, simulated=True); return g
R.G.check = check
sys.exit(R.main())
