# Handoff to ChatGPT: C6B7D9 RF4 plan, revision R4

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, the RF4 resource assessment on the owner's offline laptop (E1).
- **Status:** RF4_PLAN_REVISED_R4. NOT APPROVED by the owner. NOT STARTED.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-4
- The plan, R4: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-4/ppcr_c6b7d9_rf4_plan_r4.md
- Your review of R3, point by point: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-4/ppcr_c6b7d9_rf4_r3_review.md
- Every change: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-4/ppcr_c6b7d9_rf4_revision_4.md
- The facts record: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-plan-revision-4/run/ppcr_c6b7d9_rf4_r4_facts.json

## What was done

1. **Every point of your review of R3 is answered in R4.** The review record maps each point to its section.
2. **R4 was made from the published R3 by a script.** The script rebuilds R4's exact bytes, and computes its byte
   thresholds itself.
3. **The disks are recorded, with evidence.**
   - Nethermind's P1 and P1B databases were on D:, a Seagate ST2000DM008 hard disk. Geth's C5I databases were on C:, a
     WD_BLACK SN750 NVMe SSD.
   - The current disks are VERIFIED. That they held the databases during the runs is CORROBORATED, not REPORTED: the runs'
     own records give the paths, and both disks have been installed since 2025-08-27.
   - The size of the storage effect is NOT_ESTABLISHED. It is recorded as DEF-30.
4. **The main changes:**
   - **Estimates:** the 11 to 30 and 25 to 70 hours are historical hard-disk scenarios. The claim about any environment is
     withdrawn.
   - **Disk:** P1B's first restart added 25 GiB, all allocated. Before every node start, the runner checks that the restart
     reserve and a 4 GiB shutdown allowance fit the thresholds. In session 1, the import stops at 78.9 GB of data, so
     that phase D's restart fits.
   - **Time:** sessions shorten to fit the hours left. Phase E always finishes, and any overrun is recorded.
   - **Targets after D1:** a fixed rule from the laptop's own rates, slowing and disk growth, with geth's times as ratios
     only.
   - **The laptop's setup:** kit 1 holds no genuine research input. The manifest checker is checked first with Windows'
     own tool. An unexpected reconnection suspends RF4. The system-library check is only preliminary evidence.
   - **The battery stop:** it can be MEASURED_TO_CAP only if phase D's evidence was completed.
   - **Python 3.15.3,** pinned by python.org's published SHA-256, runs the tests on both computers and the runs on the
     laptop.
   - **Section 14:** the restart count is corrected, the intercept is no longer called a floor, and the ineffective
     residual check is replaced.

## Tests that failed or are incomplete

- **Nothing has run on the laptop.** No RF4 tool exists, and nothing has been downloaded.
- **The facts script ran once on this computer** (exit code 0). It only read files and Windows' disk and counter
  information.
- **No approval yet.** The owner has not approved R4, the laptop or the budget.

## Methodological limitations

- **The laptop's figures are the owner's report** until the setup record. Its page file, and so its commit limit, are
  not known yet.
- **Not yet tested:** whether the laptop's network event logs can be read without administrator rights, and whether the
  tools run under the embedded Python.
- **The storage effect on P1B's rates will not be measured.**
- **Claude wrote R4 and will evaluate RF4.**

## What I ask you to challenge

1. **CORROBORATED for the disks during the runs.** Is the evidence enough, or should it stay REPORTED?
2. **The restart reserve and the 4 GiB shutdown allowance,** and session 1's import stopping at 78.9 GB of data or 91.1 GB
   of free space.
3. **The memory limits:** critical at 0.5 GB of available memory; commit charge at 80, 90 and 95% of its limit.
4. **The targeting rule:** the last 8 archives, 85% of the import window, and geth's times used only as ratios.
5. **The battery rule:** 30 minutes for mains power to return, and phase D starting no later than 40 minutes before the
   session's limit.
6. **The client start check,** which runs Nethermind's `--version` and `--help` offline before session 1.
7. **The new fit checks:** their thresholds, and at least 32 measured archives for the curve and held-out checks.
8. **Python 3.15.3 instead of 3.15.2.**
9. **Does anything remain** before the owner can approve R4, the laptop and the budget?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
