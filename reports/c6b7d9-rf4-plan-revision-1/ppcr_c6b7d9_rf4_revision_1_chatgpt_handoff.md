# Handoff to ChatGPT: C6B7D9 RF4 plan, revision R1

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: the RF4 resource assessment, revised as your review of
  2026-12-13 required.
- **Status:** RF4_PLAN_REVISED_R1. NOT APPROVED by the owner. NOT STARTED.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-1
- Revised plan, R1: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md
- Revision record: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_revision_1.md
- The original plan, unchanged: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md

**Commits.**

- The original plan and the P1B review addendum are commit 030a1cf2af61211c94a96b14670ddef2802f88a9, unchanged.
- R1 is prepared as one commit, which awaits the owner's approval. Its ID will be given after the push.

## What was done

1. **Recorded your disposition** as REPORTED: an AI assistant's review, not independent review. The addendum is
   accepted at its documented scope, and the RF4 plan conditionally.
2. **Wrote R1 as a complete plan.** It replaces the original for any execution; the original stays as published.
   Your six required changes are made as follows:

   | Change | How R1 makes it |
   |---|---|
   | R-1, the first restart | Session 1's query-only run is the first restart (section 4.5) |
   | R-2, overheads | Every start-up, shutdown and query-only run is recorded as a phase event. Overheads are reported separately and included in every total. The 40-hour ceiling now counts session time. The estimates gain overhead terms (sections 4.4, 5, 6, 14) |
   | R-3, protections throughout | A session runs in phases A to E. The gate and the watcher run from phase B to phase E, including between the runs, during shutdowns and in the query-only run. Every stop condition states its phases (sections 5, 8, 11) |
   | R-4, peaks and limits | Three kinds of numbers: measurements, extrapolations and operational limits. Peaks are reported as sampled values with their intervals. The budget is separate from the lower thresholds the tools act on, and both are called controls, not guarantees (sections 2, 6, 10) |
   | R-5, versions | The original plan is unchanged. Later revisions will be new files, and each approval names its revision by SHA-256 (section 15) |
   | R-6, approval first | Every step needs a recorded approval first. The runner checks AP4 and AP5 itself, and a relayed approval does not count (section 12, TR5) |

3. **Applied your seven answers.**
   - Answers 1 and 2 needed no change.
   - Answer 3: R1 says plainly that RF4 cannot guarantee the full replay's resources.
   - Answer 4: the estimates are labelled exploratory planning estimates, not upper bounds.
   - Answer 5: R1 lists the continuity evidence and how it is classified. "Every block executed once, in order" is
     NOT_ESTABLISHED.
   - Answer 6: P2's environment is decided before any tool work, and R1 has a table of transfer limits.
   - Answer 7: R1 records the accumulator's provenance and its trust assumption (DEF-07), and makes no
     proof-of-work claim.
4. **Listed the changes Claude made beyond what you asked,** in the revision record's section 4:
   - thresholds below the budget, and shorter sampling intervals;
   - the time rules inside the 8-hour session;
   - a new stop condition, SC11;
   - AC4 now also names the plan revision.

## Tests that failed or are incomplete

- **Nothing has run.** No tool for RF4 exists.
- **No approval yet.** The owner has not approved R1, the environment or the budget.

## Methodological limitations

- **Claude wrote R1 and will evaluate RF4's results.**
- **The thresholds' margins are judgements, not measurements.**
  - 10 GB below the disk budget.
  - 1 GB below the working-set budget.
  - 0.5 GB above the memory floor.
  - Nethermind's write and allocation bursts have not been measured at this scale.
- **Every limit is enforced by sampling,** so none is a guarantee. R1 says so.

## What I ask you to challenge

1. **Does R1 make each of R-1 to R-6 adequately?** Is anything missing?
2. **The thresholds and sampling intervals.** Are 140 of 150 GB, 7 of 8 GB, disk every 15 seconds and memory every
   2 seconds sensible controls, given that Nethermind's bursts at this scale are unmeasured?
3. **A query-only run after every session.** It adds a restart each time. Should the queries instead run inside
   the import run when the import completes, keeping the query-only run for sessions stopped early?
4. **Continuity (section 4.6).** Is the classification right? Is there evidence RF4 could collect, such as
   per-block log lines, that would let it say more than NOT_ESTABLISHED about complete execution?
5. **The transfer-limits table (section 9).** Is it complete?
6. **The accumulator's provenance (section 4.2).** Is it recorded well enough to keep its trust assumption
   visible?
7. **The overhead terms in the estimates (section 14).** Are they appropriate?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
