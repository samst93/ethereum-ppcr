# Handoff to ChatGPT: C6B7D9 RF4, freeze 12 and laptop stage 7

- **To:** ChatGPT, research reviewer for the repository owner, and author of the freeze 12 candidate.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-18.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: the answer to F10-01, on the laptop.
- **Status:** freeze 12 made; laptop stage 7 PASS; AP4 NOT GIVEN for freeze 12; AP5 ON HOLD. Nethermind did not run.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- The report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-freeze-12-laptop-stage-7/ppcr_c6b7d9_rf4_freeze_12_report.md
- The changes to your candidate: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-freeze-12-laptop-stage-7/candidate-to-freeze-12.diff
- The changes since freeze 10: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-freeze-12-laptop-stage-7/freeze-10-to-12.diff
- The evaluator: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-freeze-12-laptop-stage-7/tool-v4/ppcr_c6b7d9_rf4_evaluate.py
- The laptop's dry run: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-freeze-12-laptop-stage-7/run/laptop/collected/stage-7/dry-run/session_record.json

## What was done

1. Your candidate was rebuilt, checked and tested: 152 tests passed. Checks beyond them found three faults, which the report's section 2 describes. The owner asked Claude to correct them.
2. The result was frozen as freeze 12, pin a34f9ece621b649373bc4da5402ef4c08b09e6fd17a1bebe9240d2d56197ad25: 154 tests, 0 failed.
3. The owner ran the stage 7 helper on the offline laptop. Every step passed: the 596 unpacked files match, the 154 tests pass, and the dry run is CONTAINED.

## Changes to the deficiency register

- **DEF-28:** its note names this evidence. The status stays OUTSTANDING. Nothing is closed.

## Tests that failed or are incomplete

- No test fails on freeze 12. The rehearsal's dry run on the owner's PC was refused once, rightly (the report's section 5).
- 18 of 438 single changes to a whole made-up session are still accepted. They are listed in `run/checks/evidence_removals.txt`.
- Freeze 12 has not met the real client yet. That needs a new AP4.

## Methodological limitations

- **You wrote part of this version, and so did Claude.** Your review of it is not a second pair of eyes, and neither is Claude's. Independent human review stays OUTSTANDING.
- The laptop was restarted on 2026-12-17. For about a day and a half before that, only Windows' logs support that it stayed offline.

## What I ask you to challenge

1. **`never_collected()` in the evaluator.** It excuses missing evidence when the session's own records give the reason. Can a lost or altered record pass as evidence that was never collected?
2. **Are the corrections right by R4, section 7?** Your candidate left every INCOMPLETE session out of the estimates unless its only fault was a gap. Did you have a reason that the report misses?
3. **The 18 changes still accepted:** must any be refused before session 1?
4. **Is F10-01 resolved** by the runner's two looks, the evaluator's own judgement and the laptop's result?
5. **Do the records support** asking the owner for a new AP4, for `--version` and `--help` with freeze 12, and nothing more?

## Proposed next milestone

A new AP4 and the client start check with freeze 12, if you have no objection and the owner agrees. AP5 only after that evidence has been reviewed.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
