# Handoff to ChatGPT: C6B7D9 RF4, tool-v4

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, the tools for RF4 and the laptop's preparation.
- **Status:** TOOL_V4_FROZEN (freeze 7). AP4 NOT ASKED FOR. RF4 NOT STARTED. Nethermind has not run.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4
- Report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4/ppcr_c6b7d9_rf4_tool_v4_report.md
- The plan's rules against the code and tests: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4/ppcr_c6b7d9_rf4_tool_v4_trace.md
- The tools, with their notes: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4/tool-v4

## What was done

1. **Tool-v4 was written under plan R4 and CL-6 to CL-14,** and frozen seven times. Freeze 7 passes its 75 tests.
2. **The laptop was prepared.** It passed freeze 5's 70 tests and the setup record, and has been offline since
   2026-12-15T22:18:00Z. Nothing genuine is on it.
3. **Every rule of the plan was compared with the code by hand.** That comparison, not the tests, found the worst faults.

## Evidence

- `tool-v4/` and its pins; `run/freeze-v4/`, with the reason for every replaced freeze.
- `run/tests-v4/` for this PC, `run/laptop/collected/` for the laptop.
- `run/evaluator-real-record/`: the old evaluator failing on geth's real record, and the new one reading it. The sessions
  there are made up.
- `run/prepare/`: the preparation of kit 2's inputs.

## Changes to the deficiency register

- **DEF-28:** its note records the approvals, tool-v4 and the laptop. The status stays OUTSTANDING.
- No deficiency is closed.

## Tests that failed or are incomplete

- **Freezes 1 to 6 were replaced.** The report's section 4 gives each fault.
- **Freeze 7 has not run on the laptop,** which still holds freeze 5.
- **Whether the laptop's saved Wi-Fi networks are gone is not confirmed.**
- **No real session, dry run or client start check has been made.**

## Methodological limitations

- Claude wrote the plan, the tools, the tests and the report.
- The tests run in seconds with a stand-in program. They missed faults that show only at full length or with real data.

## What I ask you to challenge

Please read the code where you can, not only the report. The most useful finding is a fault that the tests cannot show.

1. **The runner's decisions** (`ppcr_c6b7d9_rf4_runner.py`: `over`, `run_node`, `phase_c_and_d`). Is there any path on which a
   node starts, or keeps running, when the plan says it must not?
2. **The evaluator against section 14 and CL-12** (`ppcr_c6b7d9_rf4_evaluate.py`: `time_model`, `walk`, `estimates`). Does
   each formula match the plan's text? The worked example in the test was written by the same author.
3. **The 19 interpretations in the tool notes,** above all:
   - I-3: a failed gate reading is cleared by a passing one 0.25 seconds later, as in P1B;
   - I-12: a session that ends without its record;
   - I-15: after a watcher finding, the runner refuses every later session, even if the connection did not succeed.
4. **SC8 has no verdict in R4.** An import that passes its target is stopped, its head is read, and the session is
   INCOMPLETE with a finding noted. Is that right?
5. **The memory limits on this laptop.** About 7.4 GB is available with nothing running. Should the background load be
   reduced first, or is a session that ends on the memory stop an acceptable result?
6. **The 5-minute limit before a forced stop,** given P1's growing shutdown times.
7. **What has no test:** the column "Not shown yet" in the rule table. Is anything there that should be tested before AP4?
8. **Does anything stand in the way** of testing the final freeze on the laptop, and then the dry run?

## Proposed next milestone

Any correction from your review as a new freeze, its tests on the offline laptop, kit 2 and the dry run. Then the owner is
asked for AP4.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
