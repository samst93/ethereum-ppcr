# C6B7D9 RF4: revision R4 of the plan, after ChatGPT's review of R3

- **Date:** 2026-12-15.
- **Applies to:**
  - revision R3, `reports/c6b7d9-rf4-plan-revision-3/ppcr_c6b7d9_rf4_plan_r3.md`, in commit f4b8042 (SHA-256
    c89c903d872a49a4bd411c95ea933c826288d9fe5f8259fdb6a814ae22d1b984);
  - ChatGPT's review of R3, recorded in `ppcr_c6b7d9_rf4_r3_review.md` in this folder.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status:**
  - R4, `ppcr_c6b7d9_rf4_plan_r4.md`, is **not approved** by the owner, and **not started**.
  - The owner has not yet approved the laptop as the environment (AP2), the plan (AP1) or the budget (AP3).
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this revision works.**

- **Nothing published is changed.** The original plan, R1, R2 and R3 stay as published.
- **R4 is a complete plan.** It replaces all four for any execution.
- **R4 was made from R3 by a script,** `tool/ppcr_c6b7d9_rf4_make_r4.py`, of exact, asserted replacements.
  - Every passage not listed in section 2 is R3's, unchanged.
  - Run on the published R3, the script gives R4's exact bytes. It also computes R4's byte thresholds itself, and
    stops if the text's figures would differ.
- **The facts about the disks** come from a read-only script, `tool/ppcr_c6b7d9_rf4_r4_facts.py`. Its output is
  `run/ppcr_c6b7d9_rf4_r4_facts.json`.

## 1. Why R4

- **ChatGPT's review of R3** (2026-12-15) asked for a targeted revision before the owner approves anything. The review
  record lists each point and where R4 deals with it.
- **The disks behind the earlier figures.** P1 and P1B kept Nethermind's databases on a hard disk, and C5I kept geth's on
  an NVMe SSD. The published plans did not say so.

## 2. Changes

| Section | Change | Why |
|---|---|---|
| Header, 1, 2 | Revision R4. GB and GiB defined. R3's laptop figures corrected from GB to GiB | Challenge 2; the owner's original check |
| 3 | <ul><li>The disks behind the figures, with their classes.</li><li>The storage confounder: size NOT_ESTABLISHED, no speed-up assumed.</li><li>The 11 to 30 hours and 25 to 70 hours are historical hard-disk scenarios, not forecasts for the laptop.</li><li>The claim that P2 takes several days in any environment is withdrawn.</li><li>The rates are early-block import costs; how they split between computation and disk is NOT_ESTABLISHED</li></ul> | New hardware information; sections 3 and 14 |
| 4.4 | A session is shortened to fit the hours left, and none starts with less than 2 | Challenge 2 |
| 4.5 | <ul><li>Counting restarts: 2 × S − 1 for a new database, 2 × S for one that continues.</li><li>The targeting rule, fixed, for sessions after D1</li></ul> | Sections 3 and 14; challenge 3 |
| 5 | <ul><li>Phase A reads the network event logs and checks mains power.</li><li>Phases C and D start only after the admission checks.</li><li>The time limit L, the 45-minute reserve broken down, and overruns recorded</li></ul> | Challenges 1 and 2 |
| 6 | Disk, process and processor readings from Windows' own counters, observational only. Network events read once, in phase A | Sections 3 and 14; challenge 1 |
| 7 | <ul><li>MEASURED_TO_CAP includes SC12, when phase D's evidence was completed.</li><li>INCOMPLETE names refused starts and battery stops.</li><li>AC3 checks the embedded Python</li></ul> | Challenge 7; challenge 4 |
| 8 | An unexpected reconnection suspends RF4. Keys never leave the laptop, stated | Challenge 1 |
| 9 | <ul><li>Kit 1's contents, and a screen against anything genuine.</li><li>The checker verified first with Windows' `Get-FileHash`.</li><li>Online tests never start Nethermind.</li><li>The client start check, offline.</li><li>The system-library check as preliminary evidence.</li><li>Python 3.15.3, the same package on both computers.</li><li>P2's storage after RF4; the external hard disk excluded; no purchase</li></ul> | Challenges 1, 4, 5 and 6 |
| 10 | <ul><li>Exact byte figures.</li><li>Limits on commit charge and critical memory.</li><li>The restart reserve and the admission checks.</li><li>During the import, room kept free for phase D.</li><li>H, the shutdown allowance, reassessed like the margins.</li><li>The reasons corrected</li></ul> | Challenge 2 |
| 11 | <ul><li>SC2 covers phase D's room.</li><li>SC3b covers commit pressure; SC3c is new.</li><li>SC12 says when phase D may start, and which verdict follows</li></ul> | Challenges 2 and 7 |
| 12 | AP1 names R4. AP4 adds the client start check. AP8 adds `Get-FileHash`. AP9 names Python 3.15.3's exact file, address, size and SHA-256 | Challenges 1 and 4 |
| 13 | TR1 to TR4, TR6 and TR8 to TR10 updated; new TR11 for code that runs under the embedded Python | Challenges 1 to 5 |
| 14 | <ul><li>The intercept's part is not a floor.</li><li>The residual check against geth's times is replaced by checks by height, for a curve, on held-out archives, and against the ratio model.</li><li>The restart allowance uses the corrected count, and counts a continued database separately.</li><li>The far-extrapolation factor, 39.3, stated</li></ul> | Sections 3 and 14 |
| 15, 16 | Plan versions run to R4. DEF-30 stays open | Challenge 7 |

## 3. Choices Claude made

These are judgements, fixed before any run, and listed so they can be challenged.

- **The restart reserve:** 25 GiB for the first restart, as measured in P1B; 1 GiB for each later one, though P1B's later
  restarts added no arena file.
- **H, the shutdown allowance:** 4 GiB. It is not measured.
- **Memory:**
  - critical below 0.5 GB of available memory;
  - commit charge: no start above 80%, stop above 90% for 30 seconds, critical above 95%.
- **Time:** at least 2 hours for a session; the 45-minute reserve split 5, 30 and 10 minutes.
- **Battery:** up to 30 minutes for mains power to return.
- **The targeting rule's numbers:** the last 8 archives, 85% of the import window, and geth's times as ratios only.
- **The fit's checks:** 20% and 25% for held-out archives, a factor of 1.5 between the two models, and 32 archives as the
  least for the curve and held-out checks.
- **Python 3.15.3, not 3.15.2.** It is the current release, and the same package is used on both computers. It also fixes
  a thread join with a time limit that could, in a rare race, wait forever. Tool-v3's launcher relies on such joins every
  4 seconds, when it samples the network.
- **The client start check,** before session 1.
- **The disks during the runs:** CORROBORATED.

## 4. What R4 does not change

- the range (archives 0 to 234), the ceiling block and decision point D1;
- Nethermind's options and where its database is, on the laptop's internal SSD;
- the budget's amounts: 120 and 110 GB, 50 and 60 GB, 8 and 7 GB, 24 hours, four sessions and 60 hours;
- IC1 to IC7, IC5's verdict rule, and the gate and watcher;
- AC1, AC2, AC4, AC5 and AC6, and the order of the verdicts;
- the margins (10 GB and 1 GB) and their triggers;
- CL-1 to CL-5, G1 to G7, and every open deficiency.

## 5. Known gaps

- **The laptop's figures are the owner's report** until the setup record. Its page file, and so its commit limit, are not
  known.
- **Whether Windows' network event logs can be read on the laptop** without administrator rights is not tested yet. If
  they cannot, RF4 is suspended, as section 8 says.
- **Nethermind's system needs on the laptop** are known only once it runs there.
- **The embedded Python has not run the tools yet.** Tool-v4's tests show that (TR8).
- **The storage effect** on P1B's rates will not be measured.
- **P2's storage is undecided.**

## 6. Register changes

- **DEF-28:** its note now names R4 as the revision that awaits the owner's approvals, and says that the first
  restart's 25 GiB is reserved before it happens. The status stays OUTSTANDING (resource planning).
- **DEF-30 is new:** the storage confounder. Nethermind's P1 and P1B figures come from a hard disk, and geth's C5I times
  from an NVMe SSD. How much this changes import times is NOT_ESTABLISHED.
- **The milestone register, evidence index and development status** record R4.

## 7. What this revision does not do

- It runs nothing on the laptop, downloads nothing, and writes no tool-v4.
- It assumes no approval: not of R4, nor of the laptop, nor of the budget.
- It keeps P2 behind its gate.
