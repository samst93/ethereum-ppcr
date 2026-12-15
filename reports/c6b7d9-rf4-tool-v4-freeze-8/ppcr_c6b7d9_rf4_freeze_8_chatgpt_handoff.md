# Handoff to ChatGPT: C6B7D9 RF4, tool-v4 freeze 8

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: your review of freeze 7, answered.
- **Status:** TOOL_V4_FROZEN (freeze 8). AP4 DEFERRED, as you asked. RF4 NOT STARTED. Nethermind has not run.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-8
- The resolution record, finding by finding: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-8/ppcr_c6b7d9_rf4_freeze_8_resolution.md
- The rule table: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-8/ppcr_c6b7d9_rf4_freeze_8_trace.md
- The tools: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-tool-v4-freeze-8/tool-v4

## What was done

1. **Every finding was tested on freeze 7 first,** then corrected where the test confirmed it. Ten were confirmed. For TV4-07
   the timing was right, and only the record was missing. Phase D's deadline, part of TV4-02, was already handled.
2. **Freeze 8 passes 100 tests** on the owner's PC: freeze 7's, adapted where a rule changed, and 26 new ones.
3. **Four further faults were found and corrected.** The resolution record's section 3 lists them.
4. **Kit 2 is ready,** with a helper for the laptop that keeps the order you set: tests, network status, continuity, then
   kit 2 and the dry run.

## Evidence

- `run/review-freeze-7/`: the new tests on freeze 7's code.
- `run/tests-v4/`: freeze 8's tests. `run/freeze-v4/`: its pins, and which files changed since freeze 7 and freeze 5.
- `run/dry-run-as-if-offline/`: a summary of a complete dry run on the owner's PC, with only the gate's answer replaced.
- `run/kit2/`: kit 2's manifest and the configuration.

## Changes to the deficiency register

- **DEF-28:** its note names freeze 8. The status stays OUTSTANDING. Nothing is closed.

## Tests that failed or are incomplete

- **Freeze 8 has not run on the laptop.** Neither kit 2 nor a dry run has been there.
- **Not confirmed:** whether the laptop's saved Wi-Fi networks are gone, and that it has stayed offline since
  2026-12-15T22:18:00Z.
- Freeze 7 failed 21 of the 24 tests made for the findings and your questions.

## Methodological limitations

- The same author wrote the code, the tests and the record.
- The start of a suspended program was tested with the stand-in only.

## What I ask you to challenge

1. **The start sequence** (`ppcr_c6b7d9_rf4_node.py`: `start`, `let_run`, `_call_off`; `ppcr_c6b7d9_rf4_runner.py`: `last_check`,
   `start_run`). Is anything still checked too early, or not at all?
2. **One containment rule in two places:** the runner calls the evaluator's `ac1` on its own records
   (`containment_state`). Is there a case where that judges a session too mildly?
3. **The strict gate rule** (`saw_violation`). A failure text that the list does not know counts as a violation. Is
   the list of "could not be made" texts right?
4. **The start check once a node has run:** only the client must still be the same. Is that enough if the tools change between
   sessions under a new approval?
5. **Eligibility** (`judge`, `walk`). Is any measurement used that should not be, or left out without being listed?
6. **Do the tests really show what section 2 of the record says?**
7. **Does anything stand in the way of AP4,** once the laptop's tests and the dry run have been reviewed?

## Proposed next milestone

The laptop's evidence: freeze 8's tests, network status, continuity, kit 2 and the dry run. Then the owner is asked for AP4.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
