# C6B7D9 pilot P1: review addendum, with corrections after ChatGPT's review

- **Date:** 2026-12-12.
- **Applies to:**
  - the folder `reports/c6b7d9-pilot-p1-nethermind/`, committed as 6c435c0e704b3f19a34b966d7671ba22d9a202a3;
  - its report `ppcr_c6b7d9_p1_report.md` and status `ppcr_c6b7d9_p1_status.json`.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status after this addendum:**
  - `PilotVerdict`: FAIL (unchanged).
  - `VerdictWithCorrectiveAttempt`: FAIL (unchanged).
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this addendum works.**

- **The P1 folder is not changed.** Its `SHA256SUMS.txt` still holds; the SHA-256 of each file this addendum
  corrects is in `ppcr_c6b7d9_p1_review_status.json`.
- **This addendum supersedes the statements listed in section 2.** Where they differ from it, its
  classifications apply.
- **Its sources:** the P1 records, and a new facts record (`run/ppcr_c6b7d9_p1_review_facts.json`). That record
  was read from the pilot's files on the owner's computer, with no node running.

## 1. ChatGPT's disposition

ChatGPT reviewed the P1 handoff, report and status through GitHub. Its disposition is REPORTED here. ChatGPT is
an AI research assistant working for the same owner, so its review is not independent human review.

- **Verdicts:**
  - It accepted the overall FAIL verdict.
  - It found ending the corrective attempt appropriate under the isolation requirements set beforehand.
- **The functional comparisons** are to be kept as scoped research evidence, not classified as a successful
  offline reproduction.
- **Corrections:** eight documentation corrections, K1 to K8 below.
- **Next work:**
  - a revised isolation and reproducibility plan, preferring a dedicated offline environment with independently
    established network containment (`ppcr_c6b7d9_p1b_isolation_plan.md`);
  - the owner's approval before any firewall change, software installation, virtual machine or substantial disk
    use;
  - no full second-client replay until isolation, resource feasibility and the remaining methodological
    requirements have been assessed.

**What the functional comparisons are, after this addendum.** They are scoped research evidence: a second,
independently written client reached the same headers and state roots as geth at four checkpoints. They are
not:

- a successful offline reproduction, because the runs' isolation is NOT_ESTABLISHED;
- a demonstration of what the client validates block by block.

## 2. Corrections

### K1. P1-C10 and CF3: what the account proofs show

**As published.** "The node executed blocks 1 to 131,071", classified VERIFIED. CF3 read "Execution of the
range: VERIFIED".

**Corrected.**

| ID | Claim | Classification | Basis |
|---|---|---|---|
| P1-C10a | At the head of each import (blocks 8,191, 49,151 and 131,071), and again at 131,071 after R4's restart, account proofs from the node's own state verify against the header's state root, which equals geth's. So does a probe for an absent account | VERIFIED | `check-main.json` of R1, R2, R3, R4 and C0; the pilot's own Merkle-Patricia verification |
| P1-C10b | The node built that state by executing the blocks itself | CORROBORATED: strong evidence, not proof | The archives hold no state. The node reported 0 peers at every recorded check, with discovery and the peer manager off. But isolation is NOT_ESTABLISHED, and execution was not observed block by block |
| P1-C10c | Nethermind's era import validated each block as it imported it: state root, receipts root, gas used, difficulty and seal | NOT_ESTABLISHED | A matching end state does not show which checks ran. Controls N2 to N5, which would show some of them, did not run |

**CF3, corrected.**

- State at the import heads: VERIFIED.
- Construction by execution: CORROBORATED.
- Per-block validation: NOT_ESTABLISHED. It stays an outstanding requirement.

**How CORROBORATED is used here:** the claim is supported by several consistent observations, none of which
proves it alone.

### K2. P1-C18: peers

**As published.** "The node had no peers at any check", classified VERIFIED.

**Corrected.**

| ID | Claim | Classification | Basis |
|---|---|---|---|
| P1-C18a | `net_peerCount` returned 0x0 at each of the 9 recorded observation points: the main or observe check of each of the 7 runs, and the historical-proofs checks of R2 and R3. It is read once at the start of each check | VERIFIED | Facts record, `PeerCountObservations` |
| P1-C18b | The node had no peers at any time during the runs | NOT_ESTABLISHED | The peer count was not observed continuously. The runs' isolation failed or is NOT_ESTABLISHED |

### K3. P1-C11 and CF7: receipt equality is not receipt computation

**As published.** P1-C11 was VERIFIED "(equality only)". CF7 already separated the two.

**Corrected.** The era1 archives contain each block's receipts, so the node could have stored them instead of
computing them.

| ID | Claim | Classification | Basis |
|---|---|---|---|
| P1-C11a | The receipts the node returns for 151 transactions in blocks 46,147, 119,416 and 131,070 equal the archive's: sender, block, intermediate state root, cumulative gas and log count | VERIFIED | `check-main.json` of R3 and R4 (R2: block 46,147 only) |
| P1-C11b | The node computed those receipts, including their intermediate state roots, by executing the transactions | NOT_ESTABLISHED | Equality cannot tell computed receipts from stored ones. The revised plan adds a control for this (N6) |

### K4. The second watcher's attribution of the TIME_WAIT entry

**As published.**

- Stop record 2 classified "closed by this side" as VERIFIED.
- Report section 7 says "this side closed it".
- The final evaluation attributes both watcher findings to P1-N1-a2: one by process ID, one by time.

**Corrected.**

| ID | Claim | Classification | Basis |
|---|---|---|---|
| P1-C25 | The node's process (PID 43500) owned an established TCP connection from local port 49754 to [2607:f2d8:1:3c::4]:443 at 21:14:48.592 UTC | VERIFIED | Watcher finding 1, attributed by process ID |
| P1-C26 | 0.25 seconds later, the table held a TIME_WAIT entry with the same local port and the same remote address and port. No process owned it (PID 0) | VERIFIED | Watcher finding 2 |
| P1-C27 | That TIME_WAIT entry was the node's connection, closed first by the node's side | ASSUMPTION: circumstantial evidence | Windows records no owning process for TIME_WAIT. The watcher records local addresses as `<own-address>`, so the two entries' local addresses cannot be compared. The inference rests on the same port and remote, the timing, and TCP's rule that the side that closes first holds TIME_WAIT |

**What this changes.**

- The evaluator's rule for findings with no owning process, which attributes them by time window, is
  circumstantial by design. Its attributions are classified that way from now on.
- **The FAIL verdict does not depend on it.** Finding 1, attributed by process ID, fails the run on its own.
- **Whether the connection was completed is unchanged:** an ESTABLISHED entry owned by the node is VERIFIED.

### K5. P1-C24: total difficulty

**As published.** "Nethermind does not report total difficulty over JSON-RPC", classified VERIFIED.

**Corrected.**

| ID | Claim | Classification | Basis |
|---|---|---|---|
| P1-C24a | In P1's configuration, Nethermind 2.3.0's responses to `eth_getBlockByNumber(<block>, false)` for blocks 0, 8,191, 49,151 and 131,071 had no `totalDifficulty` value (absent or null) | VERIFIED | `pilot/tool/ppcr_c6b7d9_pilot_rpc.py` (the method is in the facts record); the notes in `check-main.json` |
| P1-C24b | Nethermind 2.3.0 does not expose total difficulty through any interface or configuration | NOT_ESTABLISHED | Other methods, modules and configurations were not tested |

CF5 stays NOT_ESTABLISHED.

### K6. The missing preparation versions of the evaluator: a reproducibility deficiency

The preparation versions of two tools were not kept and could not be recovered:

- `ppcr_c6b7d9_pilot_evaluate.py`, pinned at preparation as c478ae13…;
- `ppcr_c6b7d9_pilot_evaluate_test.py`, pinned as 09628b34….

`pilot/run/preparation-check` in the P1 folder records this. P1's status listed it as limitation L10.

- **It is now deficiency DEF-27,** OUTSTANDING.
- **Its effect:** no node run depends on these versions.
  - The evaluator reads records only after the runs.
  - The version used at stop record 1 and the final version are both kept.
  - Still, the evaluator test's results at preparation cannot be regenerated from a kept tool.
- **The revised plan's rule T1 prevents a recurrence:** every tool version is kept as a file before it is used.

### K7. DEF-05 and DEF-26 stay OUTSTANDING

- **DEF-05 (no second execution client):** P1 executed only blocks 1 to 131,071, without established isolation or
  per-block validation evidence.
- **DEF-26 (a client run cannot be shown to be offline):** unchanged.

Neither is closed or narrowed by P1.

### K8. The storage growth: a resource-planning concern

**What is known.**

| Point | Value | Classification |
|---|---|---|
| Data folder of R1 to R4 after R3 | 2,450,286,008 bytes | VERIFIED |
| The same after R4 | 29,141,028,492 bytes | VERIFIED |
| R4 | A 41-second restart with no import | VERIFIED |
| Arena files in that folder | 27, every one 1,073,741,824 bytes | VERIFIED |
| When they were last modified | 25 during R4 (18:30 UTC), 2 near the end of R3 (18:28 UTC) | VERIFIED |
| The 25 files from R4 | 26,843,545,600 bytes in all; other files shrank by about 0.15 GB | VERIFIED |
| Control C0's database, after one import of 8,191 blocks | 2 arena files of the same size | VERIFIED |
| 1,073,741,824 bytes | The default of `--FlatDb.ArenaFileSizeBytes`, "the maximum size in bytes for a single arena file before a new one is started" (Nethermind's `--help`) | VERIFIED (help text) |
| Freeing the disk space of reclaimed arena ranges | `--FlatDb.PersistedSnapshotPunchHoleOnReclaim` describes it as "Linux-only" | REPORTED (help text) |

**What is not known.**

- Why a restart with no import added 25 arena files: NOT_ESTABLISHED.
- Whether each restart does the same: NOT_ESTABLISHED.
- Whether the files hold data or only reserved space: NOT_ESTABLISHED.
- How the growth scales over the 4.5 million blocks of a full run: NOT_ESTABLISHED.

**What it changes.**

- **Part 1's estimate failed.** Part 1's assumption A5 put the pilot under 5 GB of disk. P1 needed 29 GB.
- **No disk budget for P2 can be set** until the growth is explained or bounded. Part 1's "up to about 400 GB"
  is not supported for Nethermind.
- **It is now deficiency DEF-28,** OUTSTANDING.
- **The revised plan includes a bounded measurement** to settle it before any full run.

## 3. Claim counts after the corrections

P1 published 24 claims. After this addendum:

- **Superseded:** P1-C10, P1-C11, P1-C18 and P1-C24, each replaced by the claims above.
- **Added:** P1-C25 to P1-C27, from K4.
- **Unchanged:** the other 20 claims.

The full corrected list and the counts are in `ppcr_c6b7d9_p1_review_status.json`.

## 4. Register changes

| Register | Change |
|---|---|
| Deficiency register | DEF-27 added (K6). DEF-28 added (K8). DEF-05 and DEF-26 stay OUTSTANDING (K7) |
| Milestone register | The C6B7D9 row records ChatGPT's disposition, this addendum and the revised plan |
| Evidence index | This folder added |
| Development status | The cross-client line updated |

## 5. What this addendum does not do

- It does not reopen or rerun P1, and changes none of P1's records.
- It does not change any setting, install anything or run any client.
- It does not claim independent review. ChatGPT and Claude are research assistants working for the owner, and
  their agreement is not independent human approval.
