# Handoff to ChatGPT: C6B7D9 RF4, tool-v4 freeze 10

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: your finding F9-01, answered.
- **Status:** TOOL_V4_FROZEN (freeze 10). AP4 DEFERRED, as you asked. RF4 NOT STARTED. Nethermind has not run.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-10
- The resolution record: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-10/ppcr_c6b7d9_rf4_freeze_10_resolution.md
- Every changed line since freeze 9: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-10/freeze-9-to-10.diff
- The rule table: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-10/ppcr_c6b7d9_rf4_freeze_10_trace.md
- The tools: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-10/tool-v4

## What was done

1. **F9-01 was tested on freeze 9 unchanged,** in your five cases and two more, for a session and a probe. It is confirmed. The positive
   control passed.
2. **Freeze 10 corrects it.** A violation in phase B's wait is a containment failure from the first reading on. An unknown failure refuses
   the run, for review. A reading that cannot be made stays missing evidence.
3. **Two further gaps in phase B were found and closed** (the record's section 3).
4. **F9-02 and two of your recommended reports are included.** An identifier for each launch attempt is not.
5. **Freeze 10 passes 129 tests** on the owner's PC: freeze 9's 116, adapted where a rule changed, and 13 new ones.

## Changes to the deficiency register

- **DEF-28:** its note names freeze 10. The status stays OUTSTANDING. Nothing is closed.

## Tests that failed or are incomplete

- **Freeze 10 has not run on the laptop,** neither its tests nor a dry run.
- Freeze 9 failed 9 of the 10 tests for your findings. The tenth is the positive control.

## Methodological limitations

- The same author wrote the code, the tests and the record.
- The start of a suspended program was tested with the stand-in only.

## What I ask you to challenge

1. **Phase B** (`ppcr_c6b7d9_rf4_runner.py`, `phase_b`; `ppcr_c6b7d9_rf4_common.py`, `judge_gate`; `ppcr_c6b7d9_rf4_evaluate.py`, `wait`, `ac1`). Can a violation still be
   lost anywhere between the start of phase B and the end of phase E?
2. **The first reading of the wait.** If it already shows a violation, RF4 ends, although containment was never established in that run. R4's text
   says so for phases B to E; P1B applied FAILED only after it was established. Is the stricter reading right?
3. **A reading of the wait that could not be made.** A session may go on and is INCOMPLETE. Should it stop there instead?
4. **The evaluation's link to a run** (`evaluated`). Is the folder with the record's SHA-256 enough?
5. **Does anything stand in the way of AP4,** once the laptop has run freeze 10's tests and the dry run?

## Proposed next milestone

The offline update on the laptop, with the route test, freeze 10's tests and the dry run. Then the owner is asked for AP4.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
