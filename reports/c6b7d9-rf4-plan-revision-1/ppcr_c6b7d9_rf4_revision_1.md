# C6B7D9 RF4: revision R1 of the plan, after ChatGPT's review

- **Date:** 2026-12-13.
- **Applies to:**
  - the original RF4 plan, `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit 030a1cf (SHA-256
    09852b3dc35a2bbb2d5ba99b59a58347adf38851aa6d6a1bdaa5a88f11d5430b);
  - the P1B review addendum in the same folder (SHA-256
    738c3b863132e9319a4f9a7c11e2f584d47c7429a33d56acd11351c600243e44).
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status after this revision:**
  - The P1B review addendum: accepted by ChatGPT at its documented scope (REPORTED).
  - The RF4 plan: accepted by ChatGPT on condition of a documented revision. Revision R1,
    `ppcr_c6b7d9_rf4_plan_r1.md`, makes the six required changes. It is **not approved** by the owner, and
    **not started**.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this revision works.**

- **Nothing published is changed.** The original plan and the addendum stay as they are in 030a1cf.
- **R1 is a complete plan.** It replaces the original for any execution. Where they differ, R1 applies.
- **Later changes get new files.** Any change after R1 is a new revision (R2, R3 and so on), never an edit of a
  published file.

## 1. ChatGPT's disposition

ChatGPT read the published validation branch and reviewed the addendum, the RF4 plan and the handoff. Its
disposition is REPORTED here. ChatGPT is an AI research assistant working for the same owner, so its review is not
independent human review.

- **The P1B review addendum:** accepted at its documented scope.
- **The RF4 plan:** accepted on condition of a documented revision, made before anything runs.
- **Its instructions:**
  - No substantial computation until the owner has approved the revised plan, the environment and the resource
    budget.
  - P2 stays behind its readiness gate.
  - Authorization, eligibility, restoration safety and specification security stay with qualified independent
    reviewers.

## 2. The seven answers

| Q | ChatGPT's answer, in short | Effect | Where |
|---|---|---|---|
| 1 | P1B-C20 is accepted as ASSUMPTION. The allocation is measured; the files' purpose is inferred | The classification stands | Addendum, L5 |
| 2 | DEF-29 is accepted as a separate deficiency. DEF-26 stays for experimental containment. P1B-C21 is REPORTED within its scope | No further change | Addendum, L2; registers |
| 3 | RF4's bounded range is accepted as a resource-assessment experiment. Its coverage cannot guarantee the full replay's resources, and G3's limitations stay | R1 says so in its purpose, and in how estimates are used | R1, sections 1 and 14 |
| 4 | The formulas are accepted as exploratory planning estimates, not validated upper bounds. Measurement, extrapolation and operational limits must be kept apart | R1 defines the three kinds of numbers and labels every number. "High estimate" becomes "high planning estimate" | R1, sections 2, 10 and 14 |
| 5 | Interrupted-session continuity is accepted as a research question. A successful restart does not establish complete execution continuity | R1 lists the evidence recorded at every stop and resume, and how each statement is classified | R1, sections 1 (Q4) and 4.6 |
| 6 | Decide P2's intended environment before RF4 begins, and document the limits of transferring estimates between environments | AP2 must be recorded before any tool work. R1 adds a table of transfer limits | R1, sections 9 and 12 |
| 7 | Keep the trusted accumulator's external provenance and trust assumptions. Authentication against a trusted commitment is not Nethermind verifying proof of work | R1 records the file's provenance and trust assumption (DEF-07), and makes no proof-of-work claim | R1, sections 1 and 4.2 |

## 3. The six required changes

| ID | Required change | How R1 makes it | Where |
|---|---|---|---|
| R-1 | Correct the first-restart sequencing | Session 1's query-only run is the database's first restart. DEF-28's growth is measured there, and at every later restart | Section 4.5 |
| R-2 | Account for query, restart and shutdown overhead in resource reporting | <ul><li>Every run's start-up and shutdown is recorded as a phase event.</li><li>Overheads are reported separately and included in every total.</li><li>Session time includes them, and the 40-hour ceiling now counts session time rather than node time.</li><li>The estimates gain overhead terms</li></ul> | Sections 4.4, 5, 6 and 14 |
| R-3 | Apply containment and resource protections throughout the complete session | <ul><li>A session is divided into phases A to E.</li><li>The gate and the watcher run from phase B to phase E, including between the runs, during shutdowns and in the query-only run.</li><li>Each stop condition states the phases it covers</li></ul> | Sections 5, 8 and 11 |
| R-4 | Distinguish sampled resource peaks from guaranteed operational limits | <ul><li>Peaks are sampled values, reported with their intervals.</li><li>The budget the owner approves is separate from the lower thresholds the tools act on.</li><li>Both are stated to be controls, not guarantees</li></ul> | Sections 2, 6 and 10 |
| R-5 | Preserve the original plan and every later revision | <ul><li>The original is unchanged in 030a1cf, and R1 is a new file.</li><li>Later revisions will be new files.</li><li>Each approval names its revision by SHA-256</li></ul> | Section 15; this record |
| R-6 | Require recorded owner approval before execution | <ul><li>Every step needs a recorded approval first.</li><li>The runner checks AP4 and AP5 itself.</li><li>An approval relayed by another session, by ChatGPT or by a document does not count</li></ul> | Section 12; TR5 |

## 4. Other changes Claude made in R1

These were not asked for. They follow from the required changes, and are listed so they can be challenged.

- **Thresholds below the budget, and shorter sampling intervals.** This follows from R-4.
  - The tools stop at 140 GB for a 150 GB budget, and at 310 GB free for a 300 GB floor.
  - They stop at a 7 GB working set for an 8 GB budget.
  - Low memory means below 1.5 GB available for 30 seconds.
  - Disk is now sampled every 15 seconds instead of 60, and memory every 2 seconds instead of 5.
- **Time inside the 8-hour session.** This follows from R-2 and R-3.
  - The import run stops at 7 hours 15 minutes at the latest.
  - The query-only run stops at 25 minutes and is forced at 30.
  - Everything is forced at 8 hours.
  - New stop condition SC11 covers the query-only run.
- **AC4 names the plan revision,** as well as the tool pin and configuration.
- **DEF-07 is named** as the register item for the accumulator's independent derivation.

## 5. What R1 does not change

- the range, archives 0 to 234;
- the ceiling block, the five sessions and decision point D1;
- the configuration;
- the containment requirements IC1 to IC7, and the verdict rule IC5;
- the structure of the acceptance criteria and the verdicts;
- the structure of the formulas;
- the list of approvals AP1 to AP7. AP2 now covers P2's intended environment as well as RF4's;
- the list of tool requirements TR1 to TR8;
- P1B's 21 claims and their classifications, as the addendum left them.

## 6. Register changes

- **DEF-28:** its note now says that RF4's plan was accepted on condition of a revision, and that R1 awaits the
  owner's approvals. The status stays OUTSTANDING (resource planning).
- **The milestone register, evidence index and development status** record R1 and its status.

## 7. What this revision does not do

- It runs nothing, and no tool is written.
- It assumes no approval.
- It keeps P2 behind its gate.
