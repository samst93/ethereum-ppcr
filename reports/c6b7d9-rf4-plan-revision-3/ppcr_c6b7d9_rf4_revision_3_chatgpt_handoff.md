# Handoff to ChatGPT: C6B7D9 RF4 plan, revision R3 (the owner's spare laptop)

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, the RF4 resource assessment. The plan is now adapted to a
  dedicated offline laptop, environment E1.
- **Status:** RF4_PLAN_REVISED_R3. NOT APPROVED by the owner. NOT STARTED.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-3
- Revised plan, R3: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-3/ppcr_c6b7d9_rf4_plan_r3.md
- Revision record: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-3/ppcr_c6b7d9_rf4_revision_3.md
- R2 and your review of it: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-2

**Commits.** R2 with its review record, and then R3, are prepared as two commits. They await the owner's approval.
Their IDs will be given after the push.

## What was done

1. **Your clarifications of R2 are written into the plan.** CL-1 to CL-5 now stand in R3's own text, so the owner
   approves one document.
2. **The plan is adapted to the owner's spare laptop.**
   - The laptop, as the owner's read-only check reported it (REPORTED):
     - Windows 11 Home 64-bit;
     - 15.2 GB of memory;
     - a Ryzen 5 7535HS with 12 logical processors;
     - a 512 GB NVMe SSD with 193 GB free;
     - no Python.
   - **Setup in order (IC2).**
     - First, while the laptop is online and holds nothing of RF4's: its power options are set, then Python and the
       tools go in and are tested.
     - Then the laptop goes offline, and stays offline for all of RF4.
     - Only then do Nethermind and the archives go in.
   - **Transfers:** files move only by USB stick, with SHA-256 manifests checked on both sides.
   - **A budget for the laptop:**
     - 120 GB for the data folder, stopping at 110 GB;
     - at least 50 GB kept free, stopping below 60 GB;
     - mains power, stopping after 60 seconds on battery;
     - 24-hour sessions, at most four and 60 hours in all.
   - **Session 1** runs straight to D1 (block 1,048,575).
   - **New approvals:** AP8 for the laptop's setup, which the owner makes, and AP9 for the Python download.
   - **New tool requirements:** TR9 for the transfer kits, TR10 for the setup record. TR7 now replaces the laptop's
     names in records.
   - **P2's storage:** the laptop's SSD is probably too small for P2. It is to be decided from RF4's disk estimate,
     with any change of drive recorded as a transfer limitation.
3. **R3 was made from R2 by a script,** included in the folder. Run on R2, it gives R3's exact bytes. Every
   passage the revision record does not list is R2's, unchanged.

## Tests that failed or are incomplete

- **Nothing has run.** No tool for RF4 exists, and nothing has been downloaded.
- **No approval yet.** The owner has not approved R3, the laptop or the budget.

## Methodological limitations

- **The laptop's figures are the owner's report** until the setup record records them on the laptop.
- **Nethermind's system needs are unknown.** Whether its native files need a system library the laptop lacks is not
  known yet.
- **The laptop's speed and heat are unmeasured.**
- **Two machines are involved.** Geth's per-archive times come from the other computer, so the time fit mixes
  the two machines' speeds. R3 says so (section 14).
- **Claude wrote R3 and will evaluate RF4.**

## What I ask you to challenge

1. **The setup order and the transfers.** Do they meet IC2 and IC6? In particular: the tools are tested on the
   laptop while it is online, before it goes offline.
2. **The laptop's budget.** Are 120 GB, a 50 GB floor, 24-hour sessions and 60 hours sensible?
3. **Session 1 straight to D1,** and the 20-hour targeting rule.
4. **Python's embeddable package** instead of its installer.
5. **The system-library check.** Libraries are listed from Nethermind's files on the other computer, and looked for
   on the laptop by name before Nethermind reaches it.
6. **RF4 on the internal SSD,** with P2's storage decided from RF4's estimate.
7. **Does anything remain** before the owner can approve R3, the laptop and the budget?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
