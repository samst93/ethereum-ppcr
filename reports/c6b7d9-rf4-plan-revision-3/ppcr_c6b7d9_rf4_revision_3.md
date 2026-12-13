# C6B7D9 RF4: revision R3 of the plan, for the owner's spare laptop

- **Date:** 2026-12-13.
- **Applies to:**
  - revision R2, `reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md` (SHA-256
    4aa18adc9f204f46bf2c77cb2eccc73518bdf4ba446e6839b1a039a489aec854);
  - ChatGPT's review of R2, `ppcr_c6b7d9_rf4_r2_review.md` in the same folder (SHA-256
    e990d60e018762ed48495fbdefc6b280517db360425c0330fb17a7e06f14345f).
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status:**
  - R3, `ppcr_c6b7d9_rf4_plan_r3.md`, is **not approved** by the owner, and **not started**.
  - It was written at the owner's request ("Write R3"), after the owner offered a spare laptop.
  - The owner has not yet approved the laptop as the environment (AP2), the plan (AP1) or the budget (AP3).
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this revision works.**

- **Nothing published is changed.** The original plan and R1 stay as published. R2 and its review record are
  published unchanged, before or with R3.
- **R3 is a complete plan.** It replaces the original, R1 and R2 for any execution.
- **R3 was made from R2 by a script,** `tool/ppcr_c6b7d9_rf4_make_r3.py`, of exact, asserted replacements.
  - Every passage not listed in section 2 is R2's, unchanged.
  - Run on R2, the script gives R3's exact bytes.

## 1. Why R3

**ChatGPT's clarifications of R2 are written into the plan.** CL-1 to CL-5, from ChatGPT's acceptance of R2, now
stand in R3's own text. The owner can therefore approve one document.

**The plan is adapted to the owner's spare laptop (E1).** R2's section 9 foresaw this, and the earlier P1B plan
ranked a dedicated offline computer first. The laptop, as the owner's read-only check reported it on 2026-12-13:

| Property | Value | What it means |
|---|---|---|
| Windows | 11 Home 64-bit, version 10.0.26100 | The tools and P1's verified Windows release of Nethermind can run there |
| Memory | 15.2 GB | Like this computer's. The memory limits stay as in R2 |
| Processor | AMD Ryzen 5 7535HS, 12 logical processors | Half of this computer's. The speed is unknown until RF4 measures it |
| Storage | A 512 GB Samsung NVMe SSD; C: has 193 GB free of 448 GB | Enough for RF4 with a smaller budget. Probably too small for P2 |
| Python | Not installed | Needs Python 3.15.2, the version the tools were tested with (AP9) |
| A USB stick | 29 GB | Enough to carry every input, including all 550 archives later |

These figures are the owner's report (REPORTED). The setup record will record them again on the laptop (TR10).

## 2. Changes

| Section | Change | Why |
|---|---|---|
| Header, 1, 2 | Revision R3; the laptop; the same containment checks as P1B | E1 |
| 3 | A row for the laptop. Notes that its speed is unknown, and that its SSD is probably too small for P2 | The facts behind the budget |
| 4.1 | Inputs reach the laptop by USB stick, into a folder on its SSD outside OneDrive's folders. Manifests are checked on both sides | E1, IC6 |
| 4.3 | The data folder is on the laptop's SSD. Nethermind arrives as P1's verified zip, extracted and checked on the laptop | E1, AC3 |
| 4.4 | The ceiling: four sessions and 60 hours, instead of five and 40 | Longer, unattended sessions |
| 4.5 | Session 1 targets D1 directly (block 1,048,575). Later targets use a 20-hour rule instead of 6 hours | Longer sessions |
| 5 | Sessions of up to 24 hours: the import stops at 23 h 15 min, and everything is forced at 24 h. The laptop stays offline throughout; phase B checks containment rather than setting it up | E1 |
| 6 | Free space is sampled on the laptop's C: drive. The power source is sampled | E1; SC12 |
| 7 | CL-1 written in. AC3 also checks the extracted client against P1's bundle manifest | ChatGPT's review of R2; E1 |
| 8 | Offline throughout RF4, also between sessions. Files only by USB stick, with manifests | E1, IC2, IC6 |
| 9 | <ul><li>E1: why the laptop, and its setup in order (online first with no RF4 files; then offline; then Nethermind and the inputs).</li><li>P2's storage.</li><li>Transfer-table rows for background load and the storage device.</li><li>A note that P1B's and C5I's figures come from this computer</li></ul> | E1, IC2, ChatGPT's answer 6 on R1 |
| 10 | <ul><li>The budget for the laptop: data folder 120 GB (threshold 110 GB); free space at least 50 GB (stop below 60 GB); mains power; 24-hour sessions; four sessions and 60 hours.</li><li>The reasons.</li><li>CL-4 written in, with the new margins</li></ul> | E1; ChatGPT's review of R2 |
| 11 | SC12: stop after 60 seconds on battery | A laptop |
| 12 | <ul><li>AP1 names R3; AP2 names the laptop.</li><li>New AP8: the laptop's setup, made by the owner.</li><li>New AP9: the Python download</li></ul> | E1 |
| 13 | <ul><li>TR2 adds SC12.</li><li>TR4 uses the 20-hour rule.</li><li>TR7 replaces the laptop's names in records.</li><li>TR8 runs the tests on the laptop before Nethermind or data reach it.</li><li>New TR9: the transfer kits.</li><li>New TR10: the setup record</li></ul> | E1; privacy; IC2 |
| 14 | Geth's times were measured on this computer and serve as a work index. CL-3 is written in | E1; ChatGPT's review of R2 |
| 15 | Records leave by USB stick. Plan versions now run to R3 | E1 |
| 16 | CL-5 written in. The laptop is not an independent environment (DEF-09) | ChatGPT's review of R2 |

## 3. Choices Claude made

These are judgements, fixed before any run, and listed so they can be challenged.

- **The budget's numbers:**
  - 120 GB for the data folder, with a threshold of 110 GB;
  - a free-space floor of 50 GB, stopping below 60 GB;
  - 24-hour sessions;
  - four sessions and 60 hours in all;
  - a stop after 60 seconds on battery.
- **Session 1 runs straight to decision point D1.**
- **Python's embeddable package rather than its installer.** It needs no installation; it is unzipped into RF4's
  folder. Whether the tools run under it is shown by their tests on the laptop (TR8).
- **The setup order.** The tools' tests run on the laptop while it is still online, so the gate's online tests can
  run. Then it goes offline, and only then do Nethermind and the inputs go in.
- **The system-library check.** The system libraries that Nethermind's native files need are listed on this
  computer, and looked for on the laptop by name before it goes offline. Nethermind itself does not reach the laptop
  until it is offline.
- **RF4 on the internal SSD.** P2's storage is to be decided from RF4's disk estimate.

## 4. What R3 does not change

- the range (archives 0 to 234), the ceiling block and decision point D1;
- Nethermind's options, apart from where its data folder is;
- IC1 to IC7, and IC5;
- the acceptance criteria and verdicts, apart from writing in CL-1 and extending AC3;
- the three kinds of numbers, and the structure of the formulas;
- the memory limits, the sampling intervals and the margins (10 GB and 1 GB);
- the query-only run in every session.

## 5. Known gaps

- **The laptop's figures are the owner's report.** The setup record will record them on the laptop.
- **Nethermind's system needs are unknown.** Whether its native files need a system library that the laptop lacks
  is not known until the setup record (TR10). If one is missing, a further approval would be needed while the laptop
  is still online.
- **The laptop's speed and heat are unknown** until RF4 measures them.
- **P2's storage is undecided.**

## 6. Register changes

- **DEF-28:** its note now records R3, for the laptop, as the revision that awaits the owner's approvals. The status
  stays OUTSTANDING (resource planning).
- **The milestone register, evidence index and development status** record R3.

## 7. What this revision does not do

- It runs nothing, downloads nothing, and writes no tool.
- It assumes no approval: not of R3, nor of the laptop, nor of the budget.
- It keeps P2 behind its gate.
