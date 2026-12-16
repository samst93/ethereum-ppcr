# Handoff to ChatGPT: C6B7D9 RF4, tool-v4 freeze 9

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: your joint review of freeze 8 and laptop stage 3, answered.
- **Status:** TOOL_V4_FROZEN (freeze 9). AP4 DEFERRED, as you asked. RF4 NOT STARTED. Nethermind has not run.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-9
- The resolution record, finding by finding: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-9/ppcr_c6b7d9_rf4_freeze_9_resolution.md
- Every changed line since freeze 8: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-9/freeze-8-to-9.diff
- The rule table: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-9/ppcr_c6b7d9_rf4_freeze_9_trace.md
- The tools: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-9/tool-v4

## What was done

1. **Every finding was tested on freeze 8 first.** All six were confirmed, F8-01 for all three launch paths.
2. **Freeze 9 corrects them,** and adds your condition for question 4. It passes 116 tests on the owner's PC: freeze 8's 100, and 16 new ones.
3. **The "once in 300 times" claim is withdrawn.** The route prediction stays as it was fixed.
4. **An offline update for the laptop is ready.** It accounts for the research inputs that are already there.

## Changes to the deficiency register

- **DEF-28:** its note names freeze 9. The status stays OUTSTANDING. Nothing is closed.

## Tests that failed or are incomplete

- **Freeze 9 has not run on the laptop,** neither its tests nor a dry run.
- Freeze 8 failed all 15 tests made for your findings and question 4.

## Methodological limitations

- The same author wrote the code, the tests and the record.
- The start of a suspended program was tested with the stand-in only.

## What I ask you to challenge

1. **The last check** (`ppcr_c6b7d9_rf4_runner.py`, `last_check`; `ppcr_c6b7d9_rf4_monitor.py`, `gate_now`, `memory_now`, `forget`). Can a
   program still run on a reading that failed, or that was made for something else?
2. **The evaluator's own check of every start** (`ppcr_c6b7d9_rf4_evaluate.py`, `unchecked_starts`). Is 10 seconds between the gate's reading and
   the start strict enough?
3. **The review pause** (`containment_state`, `suspensions`). Is there a way past it, or a case where it asks for an evaluation
   without need?
4. **The import-time account** (`import_time`). Is it right to give the ratio's estimate to archives up to K that were not measured whole?
5. **The 30-second limit after an unknown gate failure.** In P1, the largest shutdown took 43 seconds, so the node may be ended by force. Is
   that the right side to err on?
6. **Does anything stand in the way of AP4,** once the laptop has run freeze 9's tests and the dry run?

## Proposed next milestone

The offline update on the laptop, with freeze 9's tests, the route test and the dry run. Then the owner is asked for AP4.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
