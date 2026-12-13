# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0

- **Date:** 2026-12-13.
- **Status:** PLANNED, NOT STARTED.
  - Nothing in this plan runs until the owner approves its resource budget (section 10).
  - No tool for it has been written yet.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Basis:**
  - the P1B plan, which defined RF4 and the gate condition G3 (`reports/c6b7d9-p1-review-addendum/`, 26eb50b);
  - P1B's results (e49a5fa);
  - ChatGPT's review of P1B, 2026-12-13, applied in `ppcr_c6b7d9_p1b_review_addendum.md`.
- **Facts used here:** all are in `run/ppcr_c6b7d9_p1b_review_facts.json` unless another source is named.
- ConsensusReadiness: NOT_ESTABLISHED.

## 1. Purpose

Before a full second-client replay (P2) can be proposed, gate condition G3 needs estimates of disk, memory and
time, with stated margins. RF4 measures Nethermind 2.3.0's era import over a bounded range, inside the same
containment as P1B, and turns the measurements into those estimates by formulas fixed now (section 12).

**RF4 answers five questions:**

| ID | Question |
|---|---|
| Q1 | How long does each 8,192-block archive take, and how does that change as blocks carry more transactions? |
| Q2 | How fast does the data folder grow, and in what ratio to geth's archive database at the same heights? |
| Q3 | How much memory does the node use (working set and commit) as the state grows? |
| Q4 | Can an import be stopped and resumed in a later session, and what does the database's first restart add at this size (DEF-28)? |
| Q5 | Does the database stay valid: do the block hash and state root at each archive end equal the archive's and geth's? |

**RF4 does not:**

- replay to block 4,501,968 (that is P2);
- make comparison or consensus claims beyond Q5's validity check;
- say anything about the client's own network behaviour (DEF-26, DEF-29).

## 2. What is already known

| Fact | Value | Classification |
|---|---|---|
| Nethermind's era import rate on archives 0 to 4 (P1B, `mainnet_archive`) | 49.0 blocks/s for archive 0 without trusted accumulators (C0). With them (N6), 48.8, 17.8, 52.5, 18.0 and 20.2 for archives 0 to 4. With 64 MiB arena files, 66.6 for archive 0 (RF2) | VERIFIED (node logs, one progress line a second) |
| The same, over blocks 1 to 131,071 (P1) | 47.9, 45.3 and 32.1 blocks/s | REPORTED (P1 records) |
| What those blocks contain | Almost no transactions (the node logged blocks of 0 txs). The per-block cost seen so far is mostly fixed overhead, not execution | VERIFIED for archives 0 to 4 |
| Nethermind's memory in P1B | Peak working set 0.59 to 1.37 GB; peak commit 1.48 to 2.33 GB | VERIFIED |
| DEF-28 | The first restart adds 25 arena files of the configured size (1 GiB by default); later restarts add none | VERIFIED (P1B-C16) |
| Geth's import of blocks 131,072 to 4,505,599 (C5I, this computer) | 42.47 hours in all (epoch 299 has no import figures). 0.9% of the time came before block 1,048,576 and 4.4% before block 1,925,120. The slowest epochs were 330, 329 and 296 (3,811, 2,884 and 2,779 seconds) | REPORTED (C5I's per-epoch record, SHA-256 4066e483…ddb6, summed by the facts script) |
| Geth's archive database at the same heights | 2.79 GB at block 524,287; 8.58 GB at 1,048,575; 27.59 GB at 1,925,119; 377.03 GB at 4,505,599 | REPORTED (same record) |
| Geth's peak working set | 1.79 GB up to block 1,925,119; 5.44 GB at most (epoch 296) | REPORTED (same record) |
| Transactions and gas before block 1,925,120 | 9.4% of the transactions and 7.8% of the gas of epochs 16 to 549 | REPORTED (same record) |
| The archives RF4 would use | Archives 0 to 234, 2,355,120,474 bytes, from the 550 C6B7D8 verified | VERIFIED (pin list SHA-256 7c05bb08…d34b) |
| This computer | 15.7 GiB of memory (3.2 GB available at the time of reading, in normal use), 24 logical processors. D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |

**What follows from them.** These are estimates, classified ASSUMPTION.

- **Blocks 1 to 1,925,119:** at the rates seen so far (18 to 50 blocks a second), 11 to 30 hours of node time.
  Heavier blocks may be slower.
- **P2 as a whole:** the fixed per-block cost alone would come to 25 to 70 hours over 4.5 million blocks, before
  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.

## 3. Scope

**Inputs.** Genuine era1 archives 0 to 234 (blocks 0 to 1,925,119), copied from the 550 verified by C6B7D8 to a
new folder, `D:\PPCR_C6B7D9_RF4`.

**Trusted accumulators.**

- A trusted accumulator file covers archives 0 to 234.
  - P1B's file covers archives 0 to 15 only, so a longer one is made from C6B7D8's verified per-archive
    accumulator roots.
  - Each root is checked against C6B7D8's value and, from archive 16, against C5I's record (TR1).
- The file is used because N3 showed that an import without it accepted a header with an invalid proof of work.

**Configuration.** As P1B-C0, with these differences:

- the trusted accumulator file, as in N2 and N6;
- `--Era.From` and `--Era.To` set for each session;
- the default arena file size, as in C0 and P1.

**The ceiling.** RF4 stops at whichever comes first:

- block 1,925,119;
- five sessions;
- 40 hours of node time.

RF4's range crosses the DAO fork (block 1,920,000). Q5's check will record whether the import passes it correctly.
That is an observation for planning P2, not P2's comparison (CF10).

**Sessions.**

- **The owner starts each session.**
- **Targets are chosen to finish well inside the cap.** Each session's target is the last block of an archive. It
  is chosen so that the session should finish within 6 hours, at the rate the previous session measured.
  - Session 1's target is block 524,287.
  - The 8-hour cap is a stop condition, not the plan.
- **Continuity.** Each session continues from the previous session's head, with `--Era.From` set to the head + 1.
- **The first restart.** Session 2 starts by restarting the existing database, which is its first restart. That
  is where DEF-28's restart growth is measured at a larger size.
- **Query runs.** After each import run, a query-only run with no import reads:
  - the head;
  - the block hash and state root at every archive end up to the head.
- **Decision point D1.** Once block 1,048,575 is reached, RF4 pauses:
  - Claude evaluates the sessions so far and reports.
  - The owner decides whether to continue toward block 1,925,119 (AP6).

## 4. Measurements

| What | How often | Source |
|---|---|---|
| Import progress | Every progress line (one a second in P1B) | The node's log: "Era import N / M" lines, with their times |
| Head, and the block hash and state root at each archive end | At the end of each session | The query-only run, over RPC on 127.0.0.1 |
| The data folder: bytes, bytes on disk, and the arena files' number and sizes | Every 60 s | The file system |
| Free space on D: | Every 60 s | The file system |
| The node's working set, private bytes and commit | Every 5 s | Windows' process counters |
| The computer's available physical memory | Every 5 s | Windows (GlobalMemoryStatusEx) |
| The node's CPU time | Every 60 s | Windows' process counters |
| Containment | As in P1B (section 6) | Gate and watcher |
| Sleep and resume events | Each session | Windows' event log, as in P1B |

## 5. Acceptance criteria

These are fixed before the first session, as rule T3 requires.

**For each session:**

| ID | Criterion |
|---|---|
| AC1 | **Containment:** CONTAINED under IC5, as in P1B (section 6) |
| AC2 | **Inputs:** every archive's SHA-256 equals C6B7D8's pin, before and after the session. The accumulator file's SHA-256 equals its recorded value |
| AC3 | **Tools and client:** tool-v4's pins check at the start (T1). The client executable's SHA-256 equals P1's (e0ebb5a5…323a). The .NET extract folder is set as in P1B (T2) |
| AC4 | **Approval:** the runner finds the owner's approval record for this session, naming the same tool pin and configuration (TR5) |
| AC5 | **Validity:** at every archive end up to the head, the node's block hash and state root equal the archive's header. From archive 16 on, they also equal C5I's (geth's) values |
| AC6 | **Completeness:** no gap longer than 5 minutes in the progress lines or the resource samples, except across a recorded sleep (which ends the session, SC9) |

**Session verdicts:**

| Verdict | Meaning |
|---|---|
| MEASURED | Reached its target, and AC1 to AC6 hold |
| MEASURED_TO_CAP | Stopped by a limit (SC2 to SC5) or by the owner before its target. AC1 to AC6 hold up to the stop |
| IMPORT_REJECTED | The node rejected a genuine archive. This is a finding: RF4 pauses for evaluation |
| VALIDITY_FAILED | AC5 failed. This is a finding: RF4 pauses |
| INVALID | AC1, AC2, AC3 or AC4 failed. If AC1 failed, RF4 ends under IC5 |
| NOT_RUN | |

**RF4's verdict:**

| Verdict | Meaning |
|---|---|
| MEASURED | The ceiling block was reached, and every session is MEASURED or MEASURED_TO_CAP |
| PARTIAL | At least session 1 was measured, but RF4 stopped before the ceiling: at D1, or at the session or time limit |
| FINDING | A session ended IMPORT_REJECTED or VALIDITY_FAILED |
| FAILED_CONTAINMENT | AC1 failed |
| NOT_RUN | |

## 6. Containment requirements

**The rules are as in P1B's attempt 2, unchanged:**

- **Requirements:** IC1 to IC7.
- **The gate:** tool-v3's checks P1 to P4, the A1 canary, and the hardware adapters' transmit counters.
  - Before each session, the gate establishes containment anew.
  - While the node runs, it checks every 2 seconds.
  - At the end, it makes a final check.
- **The watcher:** it reads the TCP and UDP tables every 0.25 seconds beside each session.
- **The verdict rule IC5 is unchanged.** Any failed check, any change in a transmit counter, or any non-loopback
  connection means containment failed. The node is stopped at once.

**The computer stays offline for the whole session.**

- Turning the network on during a session is a containment failure under IC5.
- To go online, the owner first stops the session (Ctrl+C), and waits until the runner says it has finished.

**What a CONTAINED verdict covers.** As ChatGPT's review requires:

- it covers only the sessions run and the interfaces monitored;
- it does not show that the client's behaviour is corrected or explained (DEF-29);
- the limits listed in the addendum's L1 apply unchanged. In short: readings are samples; transmit counters cover
  only the hardware adapters; an attempt that fails inside the computer is invisible.

## 7. The environment

**E3 is recommended for RF4.**

- E3 is this computer, with every network adapter off for the length of each session.
- It needs no installation or download, and its procedure and tools were tested in P1B.
- Each session takes the computer offline for up to 8 hours, for example overnight.

**E1 (a spare computer) and E2 (a Linux virtual machine) remain possible.**

- E2 needs a hypervisor installed and three downloads, each approved first (P1B plan, section 4).

**The owner should choose P2's intended environment before RF4 runs, if possible.**

- RF4's figures hold for the environment they are measured in.
- Section 2 suggests that P2 would take several days. In E3, that means the computer offline for days, or a long
  series of sessions.
- If P2 is to run in E1 or E2, RF4 should run there instead.

## 8. Limits

| Resource | Limit (a stop condition) | Basis |
|---|---|---|
| RF4's data folder on D: | 150 GB | Geth's archive database at block 1,925,119 is 27.6 GB. The limit leaves room for a larger Nethermind database, 1 GiB arena allocation, and the 25 GiB that the first restart adds |
| Free space on D: | Never below 300 GB | D: has 1.14 TB free |
| Inputs on D: | 2.36 GB (archives 0 to 234) and the accumulator file | Copies with SHA-256 manifests (IC6) |
| The node's working set | 8 GB | Half of physical memory. P1B's peak was 1.37 GB; geth's up to block 1,925,119 was 1.79 GB |
| Available physical memory | Never below 1.0 GB for 60 seconds | Protects the computer from heavy paging. The owner should close other programs before a session |
| Time, per session | 8 hours of node time. The owner may set less | The offline window |
| Time, for RF4 | 5 sessions and 40 hours of node time | The ceiling |
| Start-up | 30 minutes to the first progress line | P1B's start-ups took seconds to minutes |
| Progress | No new progress line for 30 minutes means a stall | |

## 9. Stop conditions

A graceful stop sends Ctrl+C to the node and forces it after 5 minutes, as in P1B.

| ID | Condition | Action |
|---|---|---|
| SC1 | **Containment:** any failed gate check, any transmit-counter change, or any watcher finding | Stop the node at once: Ctrl+C, forced after 30 seconds. RF4 ends under IC5 |
| SC2 | **Disk:** the data folder passes 150 GB, or free space on D: falls below 300 GB | Graceful stop |
| SC3 | **Memory:** the working set passes 8 GB, or available memory stays below 1.0 GB for 60 seconds | Graceful stop |
| SC4 | **Time:** the session reaches 8 hours, or RF4 reaches 40 hours | Graceful stop |
| SC5 | **Stall:** no first progress line within 30 minutes, or no new one for 30 minutes | Graceful stop |
| SC6 | **The client exits** or reports an import error | Record it. The session ends; RF4 pauses for evaluation |
| SC7 | **Validity:** any AC5 mismatch | RF4 pauses for evaluation |
| SC8 | **The head passes the session's target** (`--Era.To` not honoured) | Graceful stop. Recorded as a finding |
| SC9 | **The computer sleeps or hibernates** | The session ends on resume. The node is stopped before the network may be turned on |
| SC10 | **The owner stops the session** (Ctrl+C in the runner's window) | Graceful stop. Recorded as the owner's stop |

**If a stop damages the database.** Whether an import stopped in mid-archive can resume is part of Q4. If the
database is damaged:

- RF4 records it as a finding;
- RF4 continues only from a new database, under a written revision the owner approves.

## 10. Approvals

None is requested by this document. Each is the owner's decision.

| ID | Approval |
|---|---|
| AP1 | **This plan:** its scope, ceiling, acceptance criteria, limits and stop conditions |
| AP2 | **The environment** for RF4 and, if possible, the one intended for P2 (section 7) |
| AP3 | **The resource budget:** up to 150 GB on D:, keeping 300 GB free. Sessions of up to 8 hours with the computer offline (in E3). Up to 5 sessions and 40 hours of node time. The memory limits in section 8 |
| AP4 | **Tool-v4,** once it is written, frozen and tested. The approval names its pin and the session configurations |
| AP5 | **Each session's start.** The owner runs the prepared command, which is given only after the approval record exists (TR5) |
| AP6 | **Continuing past D1,** from block 1,048,575 toward 1,925,119 |
| AP7 | **RF4's database afterwards.** It is kept by default, until P2's plan decides whether P2 may continue from it. Deleting it needs the owner's approval |

In E3 there are no downloads, installations, purchases or settings changes. The owner turns the network off and on.

## 11. Tools: tool-v4

Nothing is written before AP1 to AP3. Rules T1 to T7 apply as in P1B: each version is pinned before use, never
overwritten, and tested from its frozen copy.

| ID | Change from tool-v3 |
|---|---|
| TR1 | **A preparation step:** <ul><li>copies archives 0 to 234 and checks each against C6B7D8's pins;</li><li>builds the accumulator file for archives 0 to 234 from C6B7D8's verified roots, and checks each root against C5I's record from archive 16;</li><li>writes the expected archive-end block hashes and state roots, from the archives' headers and from C5I's record, which must agree;</li><li>writes the session specifications</li></ul> |
| TR2 | **The launcher:** <ul><li>adds the resource series in section 4 and reads the progress lines;</li><li>adds stop conditions SC2 to SC5, SC8 and SC9;</li><li>keeps the gate every 2 seconds, the keep-awake request and the power-event record</li></ul> |
| TR3 | **The query-only run after each session:** the head, and the archive-end checks (AC5) |
| TR4 | **The runner:** <ul><li>session order, and continuation from the previous head;</li><li>the 6-hour targeting rule (section 3);</li><li>the session limit and the ceiling;</li><li>the hold at D1</li></ul> |
| TR5 | **The approval check (PL1):** the runner refuses to start without an approval record whose SHA-256 is given on its command line, and which names the runner's own tool pin and configuration |
| TR6 | **The evaluator:** AC1 to AC6, the verdicts, and the formulas in section 12, fixed before session 1 |
| TR7 | **Collection:** tool-v3's collect tool, unchanged. Records leave with personal data replaced (T4) |
| TR8 | **Tests:** for every change, run offline, and a runner dry run on the real inputs with no node started |

## 12. From measurements to P2's budget

These formulas are fixed now, as rule T3 requires.

- **The measured inputs are VERIFIED.**
- **The estimates are ASSUMPTION,** because they extrapolate. In particular, they assume that Nethermind's cost
  follows geth's in ranges RF4 does not reach, such as the 2016 attack blocks.
- **P2's plan must still have hard limits and stop conditions.** An estimate that proves too low then stops P2
  safely.

**Notation.** e is an archive, 0 to 549. K is the last archive RF4 completes.

- t_N(e): Nethermind's seconds for archive e, from its progress lines. Each import run's first archive is left
  out of the fits, because it includes start-up.
- t_G(e): geth's import seconds for archive e, from C5I's record.
  - Epoch 299 takes the mean of epochs 298 and 300.
  - Archives 0 to 15 take epoch 16's value.
- d_N(e): Nethermind's data folder, in bytes on disk, after archive e. It is net of the 25 arena files the first
  restart adds, which are counted separately in O below.
- d_G(e): geth's database bytes after archive e, from C5I's record.

**Time.**

1. Fit t_N(e) = a + b × t_G(e) by least squares, over the measured archives from 16 to K.
2. Central estimate: T_c is the sum, over all 550 archives, of a + b × t_G(e).
3. High estimate: T_h is the same sum with b_h in place of b, where b_h = max(b + 2 × SE(b), 1).
4. Report the floor 550 × a, the fit's residuals, and how much of geth's time lies beyond K.

**Disk.**

1. Ratio: r(e) = d_N(e) ÷ d_G(e), for archives from 63 to K. Geth's database is at least 2.79 GB from there on.
2. Central estimate: D_c = r(K) × d_G(549) + O.
   - O = 26 arena files: the 25 the first restart adds, and 1 for allocation granularity.
3. High estimate: D_h = 1.25 × max over e of r(e) × d_G(549) + O.

**Memory.**

1. M_c is the highest working set RF4 saw.
2. High estimate: M_h = max(2 × M_c, 5.44 GB), where 5.44 GB is geth's peak.
3. The commit charge is treated the same way.

**What the estimates mean for P2.**

- In E3, P2 would need about T_h ÷ 6 hours sessions.
- The report states each estimate with its formula, its inputs, and what it cannot capture.

## 13. Records and outputs

**Each session leaves:**

- its runner, gate and watcher records;
- the launch records, query records and resource series.

They stay on D: and leave through the collect tool, with personal data replaced (T4).

**RF4 ends with a package like P1B's:**

- a report;
- a status file with claims classified;
- a SHA-256 manifest;
- the evaluation;
- the budget estimates;
- a handoff to ChatGPT;
- register updates.

Every failed or stopped session is kept (T5).

## 14. What RF4 does not change

- **P2 stays behind the gate.** It may be proposed only when G1 to G7 hold (the addendum, section 4).
- **The client's behaviour stays open.** DEF-26 and DEF-29 stay open whatever RF4's containment shows.
- **Status.** IndependentThirdPartyReproduction stays NOT_ESTABLISHED, and ConsensusReadiness stays
  NOT_ESTABLISHED.
- **Nothing reaches the network.** No live network change and no transaction.
