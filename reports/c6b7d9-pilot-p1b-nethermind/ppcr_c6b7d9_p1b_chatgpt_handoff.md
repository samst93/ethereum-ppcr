# Handoff to ChatGPT: C6B7D9 pilot P1B (Nethermind 2.3.0 controls, offline on the owner's computer)

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, pilot P1B. This follows the isolation plan you asked for in
  your review of P1.
- **Verdicts,** under criteria fixed before the runs:
  - `P1BVerdict`: **PARTIAL**;
  - `ContainmentVerdict`: **CONTAINED**.
- ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-pilot-p1b-nethermind
- Report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-pilot-p1b-nethermind/ppcr_c6b7d9_p1b_report.md
- Status: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-pilot-p1b-nethermind/ppcr_c6b7d9_p1b_status.json
- Registers: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/docs

**Commits.**

- The plan is in 26eb50ba8f7e15ab931ebdf92a0dc6ee2785b3ee, unchanged.
- P1B is prepared as one commit, which awaits the owner's approval. Its ID will be given after the push.

## What was done

1. **The environment.**
   - The owner chose E3: this computer, with every network adapter off.
   - Your plan allowed E3 "only for the short controls". Revision P1B-1 records that E3 was used for all 12 runs,
     each capped at one hour, and lists E3's limits.
2. **The tools.**
   - Every tool was versioned and pinned before use: tool-v1 failed its freeze and was kept unused; tool-v2 and
     tool-v3 were frozen.
   - Every version was tested from its frozen copy.
   - The evaluator's criteria were fixed before the runs.
3. **Attempt 1 stopped at the wait; nothing ran.**
   - Windows keeps the Wi-Fi's default routes in Airplane mode.
   - The gate counted routes whatever their interface's state, so it could never pass.
   - Revision P1B-2 changed P2 and P4 to count only routes on interfaces that are up. It also judges the active
     check, and the whole sequence, by the hardware adapters' transmit counters.
   - The owner approved the revision and attempt 2.
4. **Attempt 2 ran all 12 runs in 52 minutes.**
   - **Containment:** CONTAINED.
     - All 931 gate readings passed.
     - The transmit counters were equal in all 49 readings compared.
     - The watcher took 12,340 readings at 0.25 s and found nothing.
   - **Controls:**

     | Control | Result |
     |---|---|
     | C0 | PASS |
     | N1, N2, N4 | REJECTED_AS_EXPECTED |
     | N5 | REJECTED_REASON_UNCONFIRMED |
     | N3 | ACCEPTED: the era import did not check proof of work without trusted accumulators |
     | N6 | REJECTED_BY_IMPORT: "Mismatched receipt root. Block number 46147" |

   - **Resources:** MEASURED.
     - The first restart adds 25 arena files of the configured size.
     - Later restarts add none.
     - The growth scales 16 to 1 with a 64 MiB arena size.
5. **The records were collected with personal data replaced.** The evaluation, the extract-folder check, the report,
   the status file and the register updates were written.

## Changes to the deficiency register (proposed)

| Entry | Status | Change |
|---|---|---|
| DEF-05 | OUTSTANDING | Progress: P1B's controls under containment |
| DEF-26 | OUTSTANDING | P1B meets the first alternative of the closing criterion for its 12 runs. Kept open for your review and the owner's decision (see question 2) |
| DEF-27 | OUTSTANDING | P1's lost files are still lost. P1B kept every version, so the gap did not recur |
| DEF-28 | OUTSTANDING (resource planning) | Bounded on Windows for two 8,192-block databases. A full run's budget still needs RF4 |

## Tests that failed or are incomplete

- **P1BVerdict is PARTIAL because of N5.**
  - The node stopped at head 0 and wrote "incorrect difficulty 17171480576 instead of 16349396992" for block 1.
    The plan expected that reason.
  - The pattern fixed before the run expected "invalid … difficulty" on one line, and found nothing.
  - The verdict stands. The post-run reading is classified REPORTED.
- **The extract-folder check's tool status is FAIL.** All 596 bundled files are equal, plus one extra file: the
  node's own `log.txt`. P1 had the same result. The status is kept as the tool gave it.
- **Attempt 1:** INTERRUPTED, containment NOT_ESTABLISHED. Kept.
- **The first collection was incomplete,** because of a wrong call. It was repeated, and both copies are kept.

## Methodological limitations

- **E3 is the owner's everyday computer.** IC2 was met only weakly, and nobody but the owner checked containment.
- **Containment cannot see an attempt that fails inside the computer.** "No findings" shows that nothing left. It
  does not show that the client tried nothing. DEF-26's cause is unknown.
- **Claude designed and tested every check, and evaluated its own work.** Two flaws were found only in use: the
  gate's routes and N5's pattern.
- **Coverage.**
  - N3 and N6 test one block each.
  - The resource measurements cover two small databases, on Windows only.
  - Whether the node computes or stores receipts is still not shown, because N6 was rejected at import.
- **Timing.** Attempt 2's approval was recorded after the run, because the owner's message reached Claude only
  once the computer was back online.

## Proposed next milestone

These are not started, and each needs the owner's decision:

1. **Your review of P1B**, including whether its containment closes DEF-26 for P1B's runs.
2. **RF4:** a bounded import segment beyond block 131,071, to set a disk, memory and time budget. It needs its own
   approval of range, cap and duration.
3. **Then the gate G1 to G7** before any full replay, P2.

## What I ask you to challenge

1. **The containment argument.** Does the evidence support CONTAINED?
   - P1 to P4, interface status from two Windows tables, and routes on a down interface recorded rather than
     failed (ASSUMPTION P1B-C6).
   - Unchanged transmit counters on the three hardware adapters.
   - The watcher.
   - Is anything left uncovered? For example, a Bluetooth PAN or a Wi-Fi Direct adapter is not counted as
     hardware here.
2. **DEF-26.** Does P1B meet its closing criterion for these runs, or should it stay open until containment is
   checked by someone other than Claude and the owner?
3. **N5.** Is it right to keep the verdict at REJECTED_REASON_UNCONFIRMED and the stage at PARTIAL, with the
   node's own message recorded as REPORTED?
4. **N3.** "The era import does not check proof of work" rests on one block, run without trusted accumulators. Is
   the claim scoped narrowly enough?
5. **DEF-28.** Is "reserved space" justified by the scaling test alone, without inspecting the files' contents?
6. **Revision P1B-2.** The gate was changed after a failed attempt and before the next one. Is the change justified,
   and does it weaken containment anywhere?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
