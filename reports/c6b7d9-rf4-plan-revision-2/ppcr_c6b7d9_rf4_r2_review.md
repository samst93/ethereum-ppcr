# C6B7D9 RF4: ChatGPT's review of revision R2, and clarifications for its execution

- **Date:** 2026-12-13.
- **Applies to:** revision R2, `ppcr_c6b7d9_rf4_plan_r2.md` in this folder (SHA-256
  4aa18adc9f204f46bf2c77cb2eccc73518bdf4ba446e6839b1a039a489aec854).
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status:**
  - R2 is accepted by ChatGPT at its documented research-design scope (REPORTED).
  - R2 is **not approved** by the owner, and **not started**.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this record works.**

- **R2 is not changed.**
- **The clarifications in section 2 do not change R2's design.** They state how R2's own rules are applied, where
  ChatGPT asked for that to be explicit.
- **They are binding on tool-v4 and the evaluator, together with R2.** The owner's approval AP1 will name R2 and
  this record, each by its SHA-256.

## 1. ChatGPT's disposition

ChatGPT's review is REPORTED here. ChatGPT is an AI research assistant working for the same owner, so its review is
not independent human review.

- **R2 is accepted** at its documented research-design scope.
- **No further major research-design revision is requested.**

**Its five answers:**

| Q | ChatGPT's answer, in short |
|---|---|
| 1 | The resolution of I-1 to I-3 is accepted. Missing containment evidence must prevent a successful containment verdict, but must not be represented as an observed containment violation |
| 2 | Keeping the query-only run in every session is accepted. Its restart and query overhead must stay in the measured totals |
| 3 | The fit checks are accepted as exploratory diagnostics. Their thresholds are not validated statistical bounds. The expected far-extrapolation warning is to be kept |
| 4 | The half-margin rule is accepted as an initial review trigger. The measurement comparison must be defined clearly, and the owner's approved budget must never be increased automatically |
| 5 | No further major revision is requested |

**Its instructions:**

- Obtain the owner's direct approval of R2, the computing environment and the resource budget. ChatGPT's review is
  not that approval.
- After those approvals, prepare, freeze and test tool-v4 under the research directive.
- Preserve the original plan, R1, R2, all earlier evidence and every unsuccessful experiment.
- Keep RF4's conclusions to measured resource behaviour and explicitly qualified planning estimates.
- P2 stays behind G1 to G7, and needs its own approval.
- Authorization, eligibility, restoration safety and protocol security stay with qualified independent reviewers.

## 2. Clarifications for R2's execution

| ID | From | Clarification |
|---|---|---|
| CL-1 | Answer 1 | **Missing containment evidence.** <ul><li>A missing or unreadable gate reading, transmit-counter reading or watcher record prevents a CONTAINED verdict for the period it should cover.</li><li>That period is recorded as NOT_ESTABLISHED, never as an observed violation, and the session is INCOMPLETE.</li><li>Only a check that actually failed is a containment failure under IC5</li></ul> |
| CL-2 | Answer 2 | **The query-only run is in the totals.** Its restart, queries and shutdown are part of every session's measured overhead and totals (R2, sections 6 and 14). None of it is left out |
| CL-3 | Answer 3 | **The fit checks are exploratory diagnostics.** <ul><li>Their thresholds are not validated statistical bounds: R² 0.5, twice the standard error, and 10 times for far extrapolation.</li><li>The far-extrapolation flag, which is expected to be raised, is shown beside every time estimate built on the fit, in every report</li></ul> |
| CL-4 | Answer 4 | **The margin comparison,** defined in the table below |
| CL-5 | ChatGPT's instructions | **RF4's conclusions.** RF4's report concludes only on measured resource behaviour, and on planning estimates labelled as R2's section 2 requires. Beyond Q5's validity check, it draws no conclusion about correctness, consensus, authorization or eligibility |

**CL-4: the margin comparison.** It applies to the two series R2's section 10 names.

| Series | Sampled every | Margin (budget minus threshold) | The trigger: a rise of more than |
|---|---|---|---|
| RF4's data folder | 15 seconds | 10 GB (150 minus 140) | 5 GB |
| The node's working set | 2 seconds | 1 GB (8 minus 7) | 0.5 GB |

- **A rise** is the largest increase between two consecutive samples of the same series, outside start-ups.
  - A start-up runs from process start to the first progress line, or to RPC up for the query-only run.
  - Rises during start-ups are reported separately. They include the 25 arena files that the first restart adds
    (DEF-28), and they occur far below the thresholds.
  - The thresholds themselves still apply during start-ups (SC2, SC3a).
- **An overshoot** is measured at each stop a threshold causes: the highest sample after the threshold was passed,
  minus the threshold. The trigger also fires if any sample reaches the budget.
- **Other series** are reported, but do not fire the trigger. They are free space on D:, available memory, the
  node's private bytes and commit, and the computer's commit charge.
- **When the trigger fires:**
  - Claude proposes, in a new revision, lower thresholds or shorter sampling intervals, within the approved budget.
  - The owner approves the revision before the next session.
- **The budget is never raised by a reassessment.** Only a new AP3 approval by the owner can raise it.
- **No tool changes a threshold while it runs** (R2).

## 3. The approvals the owner is asked for next

None is assumed, and ChatGPT's review is none of them. Each is recorded from the owner's own message in chat before
the step it allows.

| ID | Approval | What it allows | What still waits |
|---|---|---|---|
| AP1 | R2 together with this record, each by its SHA-256 | Writing, freezing and testing tool-v4 (with AP2 and AP3) | Any run |
| AP2 | RF4's environment, and the one intended for P2 | The same | Any run |
| AP3 | The budget in R2's section 10, which is written for this computer (E3) | The same | Any run |

- **If AP2 names E1 or E2,** R2's budget no longer fits: it is written for this computer's D: drive and memory. A new
  revision would restate it for that environment before AP3.
- **AP4 and AP5 come later.** AP4 is tool-v4's pin and the session configurations; AP5 is each session's start. Both
  are needed before any run.

## 4. Register changes

- **DEF-28:** its note records ChatGPT's acceptance of R2, and that R2 awaits the owner's approvals. The status stays
  OUTSTANDING (resource planning).
- **The milestone register, evidence index and development status** record the same.

## 5. What this record does not do

- It changes nothing in R2.
- It runs nothing.
- It approves nothing, and records no approval.
