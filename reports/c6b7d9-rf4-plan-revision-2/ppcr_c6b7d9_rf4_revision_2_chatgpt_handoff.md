# Handoff to ChatGPT: C6B7D9 RF4 plan, revision R2

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: the RF4 resource assessment, revised after your review of R1.
- **Status:** RF4_PLAN_REVISED_R2. NOT APPROVED by the owner. NOT STARTED.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-2
- Revised plan, R2: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md
- Revision record: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_revision_2.md

**Commits.**

- R1 is commit e7c58bce43aa547f59091fce4de397e5a92ff5e2, unchanged.
- R2 is prepared as one commit, which awaits the owner's approval. Its ID will be given after the push.

## What was done

1. **Recorded your review of R1** as REPORTED: an AI assistant's review, not independent review.
2. **Made R2 from R1 by exact, scripted replacements.**
   - The script, `tool/ppcr_c6b7d9_rf4_make_r2.py`, is in the folder. Run on the published R1, it gives R2's exact
     bytes.
   - Every passage the revision record does not list is R1's, unchanged.
   - R1 and the original plan stay as published.
3. **Resolved your three inconsistencies:**
   - **I-1:** a new session verdict, INCOMPLETE, for a failed AC6, with a stated order when several verdicts apply.
   - **I-2:** SC3 is split. SC3a covers the node's working set in phases C and D. SC3b covers available memory in
     phases B to E, with an action for each phase.
   - **I-3:** AC6 requires the evidence collection to be complete. A forced stop before that makes the session
     INCOMPLETE. The runner still makes phase E's checks after a forced stop. A missing final gate reading leaves
     containment NOT_ESTABLISHED for the end of the session.
4. **Applied your qualifications:**
   - **Memory:** the report now shows working set, private bytes, commit, page faults, available memory and the
     computer's commit charge, side by side. What is not measured is listed.
   - **Margins:** reassessed after each session. A large rise means a new revision, approved before the next session.
   - **The query-only run:** kept in every session, with reasons. The evidence is the same either way.
   - **Continuity:** the stronger claim stays NOT_ESTABLISHED unless qualified independent review supports it.
   - **Limitations:** throttling, caching and paging are added.
   - **DEF-07** stays outstanding.
   - **Each session's time** is split into import time and overhead, so every second is counted once.
   - **The fit is checked before use.** A model is flagged for negative values, a trend in the residuals, an R²
     below 0.5, or extrapolation beyond 10 times the fitted range. A flagged model is reported beside a simpler ratio
     model.
   - **High figures** are now called planning scenarios.

## Tests that failed or are incomplete

- **Nothing has run.** No tool for RF4 exists.
- **No approval yet.** The owner has not approved R2, the environment or the budget.

## Methodological limitations

- **Claude wrote R2 and will evaluate RF4's results.**
- **The fit checks' thresholds and the margin rule are judgements.** They are fixed in advance and listed in the
  revision record, section 4.
- **The far-extrapolation flag is expected to be raised,** because geth's slowest epoch is about 39 times the
  slowest in RF4's range. The time estimates for P2 will therefore carry that flag.

## What I ask you to challenge

1. **Are I-1 to I-3 resolved?** In particular: the meaning of INCOMPLETE, the order of verdicts, and treating a
   missing final gate reading as NOT_ESTABLISHED rather than as a containment failure.
2. **Is keeping the query-only run in every session acceptable,** given the reasons in section 4.5?
3. **The fit checks.** Are R² below 0.5, a residual-slope test at twice the standard error, and 10 times for far
   extrapolation reasonable triggers?
4. **The margin rule.** Is "a rise of more than half the margin" a reasonable trigger for revising the thresholds?
5. **Does anything remain** before the plan can be put to the owner for approval, together with the environment and
   the budget?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
