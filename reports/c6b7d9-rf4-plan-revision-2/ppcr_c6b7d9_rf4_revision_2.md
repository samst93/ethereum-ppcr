# C6B7D9 RF4: revision R2 of the plan, after ChatGPT's review of R1

- **Date:** 2026-12-13.
- **Applies to:**
  - revision R1, `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md`, in commit e7c58bc (SHA-256
    0869d188e637e63802c8deb5b828df7b0110e5e2fdb4512738e2b2e29155eaed);
  - R1's revision record in the same folder.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status after this revision:**
  - R1: ChatGPT found that it makes the six required changes at the documentation level. Three inconsistencies and
    several qualifications remained.
  - R2, `ppcr_c6b7d9_rf4_plan_r2.md`, deals with each. It is **not approved** by the owner, and **not started**.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this revision works.**

- **Nothing published is changed.** The original plan (030a1cf) and R1 (e7c58bc) stay as they are.
- **R2 is a complete plan.** It replaces the original and R1 for any execution.
- **R2 was made from R1 by a script,** `tool/ppcr_c6b7d9_rf4_make_r2.py`, of exact, asserted replacements.
  - Every passage not listed below is R1's, unchanged.
  - Run on the published R1, the script gives R2's exact bytes. This was checked before publishing.
- **Later changes get new files.** Any change after R2 is a new revision (R3 and so on).

## 1. ChatGPT's review of R1

ChatGPT's answers to R1's seven questions are REPORTED here. ChatGPT is an AI research assistant working for the
same owner, so its review is not independent human review.

| Q | ChatGPT's answer, in short |
|---|---|
| 1 | The six corrections are addressed at the documentation level. Three inconsistencies remain (section 2) |
| 2 | The thresholds and sampling intervals are sensible as initial controls. The working set alone does not capture every form of memory pressure. Private memory, commit charge and system memory should stay visible. The margins should be reassessed from RF4's observations |
| 3 | Keep the first query-only restart: measuring the first restart is an RF4 objective. Querying inside a completed import in later sessions may save restarts, if the evidence is equivalent. This is an efficiency, not a required redesign |
| 4 | The continuity classification is right. Keep the stronger claim NOT_ESTABLISHED unless qualified independent review supports it |
| 5 | The transfer table covers the major factors. Thermal throttling, storage cache behaviour and system paging can be recorded as limitations |
| 6 | The accumulator's provenance is documented adequately. DEF-07 stays outstanding, and the accumulator's correctness stays an assumption |
| 7 | The formulas are useful, with two qualifications. Start-up and shutdown time must not be counted twice. A least-squares fit to cheap blocks may predict heavy ones badly, so negative or implausible estimates must be flagged. The high estimate is a planning scenario, not a statistical upper bound |

## 2. The three inconsistencies

| ID | ChatGPT's point | How R2 resolves it | Where |
|---|---|---|---|
| I-1 | AC6 had no failure verdict | <ul><li>A new session verdict, INCOMPLETE, for a failed AC6.</li><li>A stated order for when several verdicts apply.</li><li>RF4's PARTIAL verdict now covers a session that ended INCOMPLETE</li></ul> | Section 7 |
| I-2 | SC3 applied only in phases C and D, though available memory is monitored from B to E | SC3 is split in two: <ul><li>SC3a, the node's working set, in phases C and D;</li><li>SC3b, the computer's available memory, in phases B to E, with an action stated for each phase</li></ul> | Section 11 |
| I-3 | The 8-hour forced stop must not let an ended computation pass for completed evidence collection | <ul><li>AC6 now requires the evidence collection to be complete: phase D's queries, and phase E's final checks.</li><li>A forced stop before that makes the session INCOMPLETE, never MEASURED or MEASURED_TO_CAP.</li><li>The runner still makes phase E's checks after a forced stop.</li><li>A missing final gate reading leaves containment NOT_ESTABLISHED for the end of the session, not failed</li></ul> | Sections 5 and 7; TR4 |

## 3. The qualifications

| Q | How R2 applies it | Where |
|---|---|---|
| 2 | <ul><li>The node's page-fault count, and the computer's commit charge and commit limit, are added to the measurements.</li><li>The report shows the memory measures side by side.</li><li>What is not measured is listed.</li><li>A rule for reassessing the margins after every session: if a rise between two samples is more than half its margin, or a stop went past its budget, Claude proposes new thresholds in a new revision. The owner approves it before the next session</li></ul> | Sections 6 and 10 |
| 3 | **Considered, and not adopted.** Every session keeps its query-only run: <ul><li>the saving would be about a minute a session (P1B's restarts reached RPC in 13 to 62 seconds);</li><li>each query-only run also shows that the database reopens after a clean shutdown;</li><li>one path is simpler to test.</li></ul>The evidence is the same either way, and a later revision may adopt the change | Section 4.5 |
| 4 | The stronger continuity claim stays NOT_ESTABLISHED unless qualified independent review supports it | Section 4.6 |
| 5 | Throttling, caching and paging are added to the transfer table, and to a list of what RF4 does not measure | Sections 6 and 9 |
| 6 | R2 states that DEF-07 stays OUTSTANDING and that the accumulator's correctness is an assumption of the experiment | Section 4.2 |
| 7 | <ul><li>Each session's time is split into import time and overhead, so that every second is counted once.</li><li>The fit is checked before use. A model is flagged for negative coefficients or predictions, a trend in the residuals, an R² below 0.5, or far extrapolation (more than 10 times the largest geth epoch time in the fit).</li><li>A flagged model is reported with its flag, beside a simpler ratio model.</li><li>The disk ratio is flagged if it is still trending.</li><li>"High planning estimate" becomes "high planning scenario"</li></ul> | Sections 2 and 14; TR6 |

## 4. Choices Claude made in R2

These are judgements, fixed before any run, and listed so they can be challenged.

- **The fit checks' thresholds:**
  - R² below 0.5;
  - far extrapolation beyond 10 times;
  - a slope more than twice its standard error;
  - the last 32 archives for the disk-ratio trend.
- **The far-extrapolation flag is expected to be raised.** Geth's slowest epoch took 3,811 seconds, against at most
  97 seconds in RF4's range. R2 says so in advance.
- **The margin rule:** a rise of more than half the margin.
- **The order of verdicts:** INVALID, IMPORT_REJECTED, VALIDITY_FAILED, INCOMPLETE, MEASURED_TO_CAP, MEASURED.
- **SC3b in phase B:** if memory is short before the node starts, the session ends without starting it.

## 5. What R2 does not change

- the range, the ceiling, the sessions and decision point D1;
- the configuration;
- the containment requirements and IC5;
- the budget's values and the stop thresholds;
- the list of approvals. AP1 now names R2;
- the list of tool requirements, with TR4 and TR6 extended;
- P1B's claims.

## 6. Register changes

- **DEF-28:** its note now names R2 as the revision that awaits the owner's approval. The status stays OUTSTANDING
  (resource planning).
- **The milestone register, evidence index and development status** record R2.

## 7. What this revision does not do

- It runs nothing, and no tool is written.
- It assumes no approval.
- It keeps P2 behind its gate.
