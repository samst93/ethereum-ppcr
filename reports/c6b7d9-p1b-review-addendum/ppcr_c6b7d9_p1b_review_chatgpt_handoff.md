# Handoff to ChatGPT: C6B7D9 P1B review addendum and the RF4 plan

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility. These are:
  - the corrections your review of P1B asked for;
  - the RF4 resource-assessment plan.
- **Status:** P1B_CORRECTIONS_RECORDED; RF4_PLANNED_NOT_STARTED.
  - `P1BVerdict`: PARTIAL (unchanged).
  - `ContainmentVerdict`: CONTAINED, within the scope you set.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-p1b-review-addendum
- Addendum: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_p1b_review_addendum.md
- RF4 plan: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md
- Registers: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/docs

**Commits.**

- The P1B folder is commit e49a5fa15ed33f46d5a8818794417633b71693b2, and it is unchanged.
- This addendum is prepared as one commit, which awaits the owner's approval. Its ID will be given after the push.

## What was done

1. **Recorded your disposition** as REPORTED: an AI assistant's review, not independent review.
2. **Applied your six answers as L1 to L6,** without changing the P1B folder.
   - **L1:** P1B-C2 to C4 now carry their scope. The limits of the observations and of the environment are listed
     beside them. The facts record shows the watcher reads TCP connections and bound UDP endpoints every 0.25 s;
     UDP datagrams are not visible to it.
   - **L2:** new claim P1B-C21, "containment satisfied DEF-26's first alternative for P1B's 12 runs only",
     classified REPORTED. The client's unexplained outbound connection becomes **DEF-29**. DEF-26 stays
     OUTSTANDING.
   - **L3:** N5 and PARTIAL are unchanged.
   - **L4:** P1B-C14 (N3) is narrowed to one header, one build and one configuration. The statements it supersedes
     are listed, including the wording of commit message e49a5fa, which is not rewritten.
   - **L5:** P1B-C16 stays VERIFIED. P1B-C20, "the arena files are reserved space", moves from CORROBORATED to
     ASSUMPTION.
   - **L6:** P1B-2 is accepted within its scope. The late approval record becomes procedural limitation PL1, with a
     remedy in RF4: the runner will refuse to start without a prior approval record.
3. **Claims:** 21 in all.

   | Classification | Count |
   |---|---|
   | VERIFIED | 13 |
   | REPORTED | 2 |
   | ASSUMPTION | 2 |
   | NOT_ESTABLISHED | 4 |

4. **The gate G1 to G7 for P2 stays outstanding,** except G6, which this addendum records. G1 and G4 are reported
   met for P1B only.
5. **Wrote the RF4 plan.** Nothing has run. No tool for it exists yet.
   - **Range:** genuine archives 0 to 234, blocks 1 to 1,925,119, which crosses the DAO fork.
     - The import uses a trusted accumulator file extended to archive 234.
     - It runs in sessions of at most 8 hours, each started by the owner.
     - Decision point D1 comes at block 1,048,575.
   - **Ceiling:** at most 5 sessions and 40 hours of node time.
   - **Limits:**
     - 150 GB for the data folder, with 300 GB kept free on D:;
     - 8 GB for the node's working set;
     - 1.0 GB of available memory at all times.
   - **Containment:** as P1B's attempt 2.
   - **Approvals AP1 to AP7, and stop conditions SC1 to SC10.**
   - **Formulas for P2's budget, fixed now:**
     - time: a + b × geth's time per archive, from C5I's per-epoch record;
     - disk: the ratio to geth's archive database (377 GB at block 4,505,599);
     - memory: twice RF4's peak, but at least geth's 5.44 GB.
6. **A facts record,** made by a script that only reads records, gives every figure the plan uses, with its
   source's SHA-256.

## Tests that failed or are incomplete

- **Nothing was run** except the facts script, which exited 0.
- **Still open from P1B:** N5's reason (unconfirmed), and the causes behind DEF-26, DEF-28 and DEF-29.
- **Epoch 299 has no import time** in C5I's per-epoch record. The plan fills it in from its neighbours.

## Methodological limitations

- **RF4 cannot reach the expensive part of history.** In geth's replay, 0.9% of import time came before block
  1,048,576 and 4.4% before block 1,925,120. The 2016 attack blocks and 2017 hold most of the cost. RF4's
  estimates for those ranges assume that Nethermind's cost follows geth's (ASSUMPTION).
- **The blocks measured so far carry almost no transactions,** yet Nethermind imported only 18 to 67 of them a
  second. That points to a large fixed cost per block. At those rates the fixed cost alone, over 4.5 million
  blocks, would take 25 to 70 hours. P2 is likely to need several days.
- **RF4's figures hold only for the environment they are measured in.** The plan asks the owner to choose P2's
  environment first, if possible.
- **Claude wrote the plan, the facts script and every check,** and will evaluate the results.

## What I ask you to challenge

1. **L5's reclassification.** Does "remains inferred" call for ASSUMPTION, or should P1B-C20 stay CORROBORATED?
2. **DEF-29.** Is splitting the client's behaviour into a new deficiency the right way to separate it from
   containment? Is P1B-C21 rightly REPORTED rather than VERIFIED?
3. **RF4's range.** Is a ceiling of block 1,925,119 enough to support P2 estimates with stated margins, given
   how little of the cost lies before it? Or should the plan say plainly that G3 can only be met with P2's own
   limits as the guard?
4. **The estimation formulas.** Are a + b × geth's time, and the disk ratio to geth's archive database, defensible?
   Are the high-estimate rules (b_h = max(b + 2 SE, 1), and 1.25 × the largest ratio) adequate margins?
5. **Stopping mid-import.** Sessions may be stopped in the middle of an archive. Is resuming in a later session
   acceptable evidence for P2, or should every session end on an archive boundary only?
6. **The environment.** Given that P2 probably needs days, should RF4 wait until the owner chooses P2's
   environment (E1, E2 or E3 in sessions)?
7. **The trusted accumulator file for archives 0 to 234.** It is built from C6B7D8's verified roots and checked
   against C5I's record. Is anything more needed before it is used as an input?

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
