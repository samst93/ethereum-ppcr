# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R1

- **Date:** 2026-12-13.
- **Status:** REVISED (R1). NOT APPROVED. NOT STARTED.
  - R1 replaces the original plan for any execution.
  - The original plan stays as published: `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit
    030a1cf, SHA-256 09852b3d…430b.
  - Nothing in R1 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Why R1 exists:** ChatGPT accepted the original plan on condition of a documented revision (2026-12-13).
  `ppcr_c6b7d9_rf4_revision_1.md` lists each required change and where R1 makes it.
- **Sources of the facts:** the facts record of the P1B review addendum,
  `reports/c6b7d9-p1b-review-addendum/run/ppcr_c6b7d9_p1b_review_facts.json`, unless another source is named.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

## 1. Purpose

Before a full second-client replay (P2) can be proposed, gate condition G3 needs estimates of disk, memory and
time, with stated margins. RF4 measures Nethermind 2.3.0's era import over a bounded range, inside the same
containment as P1B. It then turns the measurements into exploratory planning estimates, by formulas fixed now
(section 14).

**What RF4 can and cannot give G3.**

- RF4 is a resource-assessment experiment over a bounded range. Its coverage cannot guarantee the resources a full
  replay needs. Most of the cost lies in blocks it does not reach (section 3).
- It can give:
  - measurements for the range it covers;
  - planning estimates for the rest, which are not upper bounds.
- G3's limitations therefore stand. P2's own plan must carry operational limits and stop conditions of its own.

**RF4 answers five questions:**

| ID | Question |
|---|---|
| Q1 | How long does each 8,192-block archive take, and how does that change as blocks carry more transactions? |
| Q2 | How fast does the data folder grow, and in what ratio to geth's archive database at the same heights? |
| Q3 | How much memory does the node use (working set and commit) as the state grows? |
| Q4 | Can an import stopped in one session be resumed in a later one, and what does each restart add (DEF-28)? This is a research question: a successful restart does not by itself establish complete execution continuity (section 4.6) |
| Q5 | Does the database stay valid? Are the block hash and state root at each archive end equal to the archive's and geth's? |

**RF4 does not:**

- replay to block 4,501,968 (that is P2);
- make comparison or consensus claims beyond Q5's validity check;
- verify proof of work (section 4.2);
- say anything about the client's own network behaviour (DEF-26, DEF-29).

## 2. Three kinds of numbers

R1 keeps three kinds of numbers apart, and labels every number in its records and report with its kind.

| Kind | What it is | Classification |
|---|---|---|
| **Measurement** | A value RF4's tools sampled. A "peak" is the highest sample at the stated interval. The true peak between samples may be higher, so every peak is reported with its interval | VERIFIED, within the sampling |
| **Extrapolation** | A planning estimate for ranges or runs RF4 does not cover, made by the formulas in section 14 | ASSUMPTION: exploratory, and not a validated upper bound |
| **Operational limit** | The budget the owner approves, and the lower thresholds at which the tools stop a session (section 10) | A control. It is neither a prediction nor a guarantee |

## 3. What is already known

| Fact | Value | Classification |
|---|---|---|
| Nethermind's era import rate on archives 0 to 4 (P1B, `mainnet_archive`) | Archive 0 without trusted accumulators (C0): 49.0 blocks/s. Archives 0 to 4 with them (N6): 48.8, 17.8, 52.5, 18.0 and 20.2. Archive 0 with 64 MiB arena files (RF2): 66.6 | VERIFIED (node logs, one progress line a second) |
| The same, over blocks 1 to 131,071 (P1) | 47.9, 45.3 and 32.1 blocks/s | REPORTED (P1 records) |
| What those blocks contain | Almost no transactions: the node logged blocks of 0 txs. The per-block cost seen so far is mostly fixed overhead, not execution | VERIFIED for archives 0 to 4 |
| Nethermind's memory in P1B | Peak working set 0.59 to 1.37 GB; peak commit 1.48 to 2.33 GB. These are sampled peaks | VERIFIED |
| DEF-28 | The first restart adds 25 arena files of the configured size (1 GiB by default). Later restarts add none | VERIFIED (P1B-C16) |
| Geth's import of blocks 131,072 to 4,505,599 (C5I, this computer) | 42.47 hours in all; epoch 299 has no import figures. 0.9% of the time came before block 1,048,576, and 4.4% before block 1,925,120. The slowest epochs were 330, 329 and 296, at 3,811, 2,884 and 2,779 seconds | REPORTED (C5I's per-epoch record, SHA-256 4066e483…ddb6, summed by the facts script) |
| Geth's archive database at the same heights | 2.79 GB at block 524,287; 8.58 GB at 1,048,575; 27.59 GB at 1,925,119; 377.03 GB at 4,505,599 | REPORTED (same record) |
| Geth's peak working set | 1.79 GB up to block 1,925,119; 5.44 GB at most, in epoch 296 | REPORTED (same record) |
| Transactions and gas before block 1,925,120 | 9.4% of the transactions, and 7.8% of the gas, of epochs 16 to 549 | REPORTED (same record) |
| The archives RF4 would use | Archives 0 to 234, 2,355,120,474 bytes, from the 550 that C6B7D8 verified | VERIFIED (pin list SHA-256 7c05bb08…d34b) |
| This computer | 15.7 GiB of memory, 24 logical processors. 3.2 GB of memory was available at the time of reading, in normal use. D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |

**What follows from them.** These are extrapolations, classified ASSUMPTION.

- **Blocks 1 to 1,925,119:** 11 to 30 hours of import at the rates seen so far (18 to 50 blocks a second). Heavier
  blocks may be slower.
- **P2 as a whole:** the fixed per-block cost alone would come to 25 to 70 hours over 4.5 million blocks, before
  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.

## 4. Scope

### 4.1 Inputs

Genuine era1 archives 0 to 234 (blocks 0 to 1,925,119), copied from the 550 that C6B7D8 verified to a new folder,
`D:\PPCR_C6B7D9_RF4`. Every copy is checked against C6B7D8's pins (IC6).

### 4.2 The trusted accumulator file: provenance and trust assumptions

**What it is.** A list of per-archive accumulator roots, in the format of Nethermind's
`--Era.TrustedAccumulatorFile`: one root and file name per line. P1B's file covers archives 0 to 15 only. RF4
needs one for archives 0 to 234.

**Where the roots come from.**

- C6B7D8 checked each archive's accumulator root against the Portal pre-merge accumulator. Its report references
  that accumulator by repository, commit, git blob ID and SHA-256.
- That accumulator is an external, trusted commitment. This project has not derived it independently
  (DEF-07). That it is correct is an ASSUMPTION, and it stays one.

**How R1's file is made (TR1).**

- It is built from C6B7D8's verified roots for archives 0 to 234.
- Each root is checked against C6B7D8's record.
- From archive 16 on, each root is also checked against the root C5I computed from the same archive. That second
  check shows consistency with the archives, not authenticity.
- The preparation record keeps:
  - the file's SHA-256;
  - the SHA-256 of each source record;
  - the method used.
- AC2 checks the file before and after every session.

**What using it shows, and what it does not.**

- With the file, the import checks each archive's headers against the committed roots. N2 showed that it rejects
  an altered archive. That authenticates the headers against a trusted commitment.
- It is not Nethermind verifying proof of work.
  - N3 showed that an import without the file accepted a header whose proof of work is invalid.
  - Whether the import checks proof of work when the file is given is untested.
- RF4 makes no proof-of-work claim.

### 4.3 Configuration

As P1B-C0, with these differences:

- the trusted accumulator file (section 4.2), as in N2 and N6;
- `--Era.From` and `--Era.To` set for each import run;
- the default arena file size, as in C0 and P1.

### 4.4 The ceiling

RF4 stops at whichever comes first:

- block 1,925,119;
- five sessions;
- 40 hours of session time. Session time runs from the containment wait to FINISHED, and so includes every
  overhead (section 5).

RF4's range crosses the DAO fork (block 1,920,000). Q5's check will record whether the import passes it correctly.
That is an observation for planning P2, not P2's comparison (CF10).

### 4.5 Sessions and restarts

**Each session has two node runs, in this order:**

1. **The import run.** It imports from `--Era.From` (block 1, or the previous head + 1) toward the session's target.
2. **The query-only run.** It restarts the node on the same database with no import options, reads the head and the
   archive-end checks (AC5), and stops.

**The restarts follow from that order:**

- Session 1's import run creates the database.
- **Session 1's query-only run is the database's first restart.** DEF-28's restart growth is measured there, as RF1a
  measured it after C0.
- Session 2's import run is the second restart. Every later run is a further restart.
- The growth at every restart is measured and reported (section 6).

**Targets.**

- Session 1's target is block 524,287.
- Each later target is the last block of an archive. It is chosen so that the import should finish within 6
  hours, at the rate the previous session measured.
- The session's time limit is an operational limit, not the plan (section 10).

**Decision point D1.** Once block 1,048,575 is reached, RF4 pauses.

- Claude evaluates the sessions so far and reports.
- The owner decides whether to continue toward block 1,925,119 (AP6).

### 4.6 Continuity across sessions

Q4 is a research question. RF4 records what it can observe at every stop and resume:

- the last progress line before the stop, and the node's last log lines;
- the head the query-only run reads;
- the block the next import run starts from, and its first progress line;
- the block hash and state root at every archive end before and after the resume (AC5).

**How these are classified:**

| Statement | Classification |
|---|---|
| The import resumed from the head + 1 | VERIFIED, if the next import run's first progress line or the node's own message shows it |
| The state after resuming equals geth's at the following archive ends | VERIFIED, if AC5 holds there |
| Every block between was executed exactly once, in order | NOT_ESTABLISHED. Neither a successful restart nor equal state roots at archive ends establish it |

**A damaged database.** If a stop leaves the database unusable:

- RF4 records it as a finding (SC6);
- RF4 continues only from a new database, under a new revision the owner approves.

## 5. A session, from start to finish

Containment and the resource limits cover the whole session, not only the import.

| Phase | What happens | Containment | Resource limits |
|---|---|---|---|
| A. Start checks | <ul><li>The runner checks the approval record (TR5).</li><li>It checks the tool pins, the inputs and the client.</li><li>No node runs, and the network may still be on</li></ul> | None needed | The free-space floor |
| B. Containment wait | The gate establishes containment, as in P1B-2. The watcher starts as soon as it holds | Gate | Disk and memory sampling starts |
| C. Import run | Start-up, import, then shutdown: graceful, forced after 5 minutes | Gate every 2 s; watcher every 0.25 s | Every threshold in section 10 |
| D. Query-only run | Restart (start-up), the queries, then shutdown | The same | Every threshold, and its own 30-minute limit |
| E. Final checks | <ul><li>A final gate reading.</li><li>The watcher stops.</li><li>The inputs are checked again.</li><li>The runner prints FINISHED</li></ul> | Gate | Disk sampling |

**Time.**

- The session's time limit is 8 hours, from the start of phase B to FINISHED.
- The import run is stopped at 7 hours 15 minutes into the session at the latest. That leaves 45 minutes for its
  shutdown, the query-only run and the final checks.
- At 8 hours, anything still running is force-stopped.

**The network.** The owner keeps the network off from phase B until the runner prints FINISHED.

## 6. Measurements

| What | How often | Phases |
|---|---|---|
| Import progress: the node's "Era import N / M" lines and their times | Every line (one a second in P1B) | C |
| The data folder: bytes, bytes on disk, and the arena files' number and sizes | Every 15 s | B to E |
| Free space on D: | Every 15 s | B to E |
| The node's working set, private bytes and commit | Every 2 s, including start-up and shutdown | C, D |
| The computer's available physical memory | Every 2 s | B to E |
| The node's CPU time | Every 60 s | C, D |
| Phase events: for each run, process start, first progress line, RPC up, stop signal and exit | Each event | All |
| The head, and the block hash and state root at each archive end | Once | D |
| Containment | Gate every 2 s; watcher every 0.25 s | B to E |
| Sleep and resume events, from Windows' event log | Once, at the end | The whole session |

**Overheads are reported separately and included in every total.** For each session:

- the containment wait;
- each run's start-up, from process start to its first progress line or to RPC up;
- each run's shutdown, from the stop signal to exit;
- the query-only run as a whole;
- the disk and memory added in each of these.

Section 14 uses them in P2's estimates.

## 7. Acceptance criteria

These are fixed before the first session, as rule T3 requires.

**For each session:**

| ID | Criterion |
|---|---|
| AC1 | **Containment:** CONTAINED under IC5, for the whole session (phases B to E) |
| AC2 | **Inputs:** every archive's SHA-256 equals C6B7D8's pin, in phases A and E. The accumulator file's SHA-256 equals its recorded value, and its provenance record is present (section 4.2) |
| AC3 | **Tools and client:** tool-v4's pins check in phase A (T1). The client executable's SHA-256 equals P1's (e0ebb5a5…323a). The .NET extract folder is set as in P1B (T2) |
| AC4 | **Approval:** in phase A, before anything else, the runner finds the owner's approval record for this session, naming the same plan revision, tool pin and configuration (TR5) |
| AC5 | **Validity:** at every archive end up to the head, the node's block hash and state root equal the archive's header. From archive 16 on, they also equal C5I's (geth's) values |
| AC6 | **Completeness:** <ul><li>no gap longer than 5 minutes in the progress lines or in any resource series, in any phase;</li><li>every phase event recorded;</li><li>sleep and resume events recorded</li></ul> |

**Session verdicts:**

| Verdict | Meaning |
|---|---|
| MEASURED | Reached its target, and AC1 to AC6 hold |
| MEASURED_TO_CAP | Stopped before its target by a limit (SC2 to SC5, SC11) or by the owner. AC1 to AC6 hold up to the stop |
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

## 8. Containment requirements

**The rules are those of P1B's attempt 2, applied to the whole session, phases B to E.** That includes:

- the shutdowns;
- the query-only run;
- the time between the two runs.

**What the rules are:**

- **Requirements:** IC1 to IC7.
- **The gate:** tool-v3's checks P1 to P4, the A1 canary, and the hardware adapters' transmit counters.
  - It establishes containment in phase B.
  - It checks every 2 seconds until phase E, between the runs as well.
  - It makes a final check in phase E.
- **The watcher:** it reads the TCP and UDP tables every 0.25 seconds, from phase B until the last node has exited.
- **The verdict rule IC5 is unchanged.** Any failed check, any change in a transmit counter, or any non-loopback
  connection means containment failed, and the node is stopped at once.

**The computer stays offline from phase B until FINISHED.**

- Turning the network on before FINISHED is a containment failure under IC5.
- To go online early, the owner first stops the session (Ctrl+C), and waits for FINISHED.

**What a CONTAINED verdict covers:**

- only the sessions run and the interfaces monitored;
- it does not show that the client's behaviour is corrected or explained (DEF-29);
- the limits in the P1B review addendum's L1 apply unchanged. In short: readings are samples; transmit counters
  cover only the hardware adapters; an attempt that fails inside the computer is invisible.

## 9. The environment

**P2's intended environment is decided first.** It is approval AP2, recorded before RF4 begins.

- RF4 should run in the environment chosen for P2.
- E3, this computer with every network adapter off, is feasible for RF4 now:
  - it needs no installation or download;
  - its procedure and tools were tested in P1B;
  - each session takes the computer offline for up to 8 hours, for example overnight.
- For P2, E3 would mean days offline, or a long series of sessions (section 3).
- E1 (a spare computer) and E2 (a Linux virtual machine) remain possible. E2 needs a hypervisor installed and three
  downloads, each approved first (P1B plan, section 4).

**Limits of transferring estimates between environments.** If RF4 runs in a different environment from P2, its
estimates carry one more ASSUMPTION: that they transfer. These are the ways they may not:

| Difference | Why it matters |
|---|---|
| The operating system | Nethermind's help describes freeing arena space as Linux-only (DEF-28). File systems differ (NTFS or ext4), and so does memory accounting (working set or resident set) |
| The hardware | Processor speed and cores, disk type and speed, and memory size all change time and memory use |
| Virtualization (E2) | The virtual machine's overhead, its memory allowance and its virtual disk's speed |
| Background load | E3 is the owner's everyday computer, with other programs and antivirus scanning |
| The client build | windows-x64 and linux-x64 are different binaries. A linux-x64 build would need its own verification |
| The session structure | The number of restarts and their overheads depend on the session length P2 uses |

Even in the same environment, P2's later blocks lie outside RF4's range (section 1).

## 10. Budget and operational limits

**Two kinds of numbers here:**

- **The budget** is the most RF4 may use. The owner approves it (AP3).
- **The thresholds** are the values the tools act on. They sit below the budget by the margin that sampling and
  shutdown can add.

| Resource | Budget (AP3) | Stop threshold | Checked every |
|---|---|---|---|
| RF4's data folder on D: | 150 GB | 140 GB | 15 s |
| Free space on D: | Never below 300 GB | Stop below 310 GB | 15 s |
| The node's working set | 8 GB | 7 GB | 2 s |
| Available physical memory | Keep at least 1.0 GB | Stop if below 1.5 GB for 30 s | 2 s |
| Session time, which is the owner's offline window | 8 hours | <ul><li>Import stopped at 7 h 15 min.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Everything forced at 8 h</li></ul> | 1 s |
| RF4 in all | 5 sessions, 40 hours of session time | The runner refuses a sixth session, or a session that could pass 40 hours | At each start |
| Start-up of a run | 30 minutes | No first progress line (import run) or no RPC (query-only run) by then | 15 s |
| Import progress | | No new progress line for 30 minutes | 15 s |
| Inputs on D: | 2.36 GB (archives 0 to 234) and the accumulator file | | |

**Why these numbers:**

- Geth's archive database at block 1,925,119 was 27.6 GB. The 150 GB budget leaves room for a larger Nethermind
  database, 1 GiB arena allocation, and the 25 GiB that the first restart adds.
- 8 GB is half of physical memory. P1B's sampled peak was 1.37 GB; geth's, up to block 1,925,119, was 1.79 GB.

**These are controls, not guarantees.**

- A burst of writes or memory use between two samples could pass a threshold before the tools act.
- Shutdown itself writes to disk.
- Other programs share the computer's memory, so the available-memory floor cannot be guaranteed.
- The forced stops and the free-space floor are the last protections. If any budget is exceeded, the report says
  so, with the sampled values.

## 11. Stop conditions

A graceful stop sends Ctrl+C to the node and forces it after 5 minutes, as in P1B.

| ID | Condition | Action | Phases |
|---|---|---|---|
| SC1 | **Containment:** any failed gate check, any transmit-counter change, or any watcher finding | Stop the node at once: Ctrl+C, forced after 30 seconds. RF4 ends under IC5 | B to E |
| SC2 | **Disk:** a disk threshold in section 10 is passed | Graceful stop | B to E |
| SC3 | **Memory:** a memory threshold in section 10 is passed | Graceful stop | C, D |
| SC4 | **Time:** a time threshold in section 10 is reached | As section 10 states | B to E |
| SC5 | **Stall:** no first progress line or RPC within 30 minutes, or no new progress line for 30 minutes | Graceful stop | C, D |
| SC6 | **The client exits** or reports an import error | Record it. The session ends; RF4 pauses for evaluation | C, D |
| SC7 | **Validity:** any AC5 mismatch | RF4 pauses for evaluation | D |
| SC8 | **The head passes the run's target** (`--Era.To` not honoured) | Graceful stop. Recorded as a finding | C |
| SC9 | **The computer sleeps or hibernates** | The session ends on resume. The node is stopped before the network may be turned on | B to E |
| SC10 | **The owner stops the session** (Ctrl+C in the runner's window) | Graceful stop. Recorded as the owner's stop | B to E |
| SC11 | **The query-only run reaches 25 minutes** | Graceful stop; forced at 30 | D |

## 12. Approvals, recorded before execution

**The rule.** No step that runs anything starts until its approval is recorded.

**An approval record:**

- is written by Claude from the owner's own message in chat, before the step;
- holds the owner's words, the date and time, and what is approved;
- names everything it approves by its SHA-256: the plan revision, the tool pin, the configurations, and the
  budget's values;
- for AP4 and AP5, is checked by the runner itself (TR5). Without one, the runner refuses to start.

An approval relayed by another session, by ChatGPT or by a document is not an approval. This applies the lesson
of P1B's procedural limitation PL1.

| ID | Approval | Needed before |
|---|---|---|
| AP1 | **This revision, R1,** by its SHA-256 | Any tool-v4 work |
| AP2 | **P2's intended environment, and RF4's environment** (section 9) | Any tool-v4 work |
| AP3 | **The budget in section 10** | Any tool-v4 work |
| AP4 | **Tool-v4's pin and the session configurations,** once it is written, frozen and tested | Session 1 |
| AP5 | **Each session's start.** The owner runs the command, which is given only after the record exists | That session |
| AP6 | **Continuing past D1,** from block 1,048,575 toward 1,925,119 | The first session after D1 |
| AP7 | **RF4's database afterwards.** It is kept by default, until P2's plan decides whether P2 may continue from it | Any deletion |

**In E3** there are no downloads, installations, purchases or settings changes. The owner turns the network off and
on.

## 13. Tools: tool-v4

Nothing is written before AP1 to AP3 are recorded. Rules T1 to T7 apply as in P1B: each version is pinned before
use, never overwritten, and tested from its frozen copy.

| ID | Change from tool-v3 |
|---|---|
| TR1 | **A preparation step:** <ul><li>copies archives 0 to 234 and checks each against C6B7D8's pins;</li><li>builds the accumulator file and its provenance record (section 4.2);</li><li>writes the expected archive-end block hashes and state roots, from the archives' headers and from C5I's record, which must agree;</li><li>writes the session specifications</li></ul> |
| TR2 | **The launcher:** <ul><li>adds the measurements and phase events in section 6, at the intervals stated;</li><li>adds the thresholds in section 10 and stop conditions SC2 to SC5, SC8, SC9 and SC11, in every phase where they apply;</li><li>keeps the gate every 2 seconds, the keep-awake request and the power-event record</li></ul> |
| TR3 | **The query-only run,** as part of the session (phase D), with containment and limits |
| TR4 | **The runner:** <ul><li>runs phases A to E, with the gate between the runs;</li><li>applies the time rules in section 5;</li><li>sets each session's continuation from the previous head, and the 6-hour targeting rule;</li><li>enforces the session limit and the ceiling;</li><li>holds at D1</li></ul> |
| TR5 | **The approval check:** <ul><li>the runner refuses to start without an approval record whose SHA-256 is given on its command line;</li><li>the record must name this plan revision, the runner's own tool pin and the configuration</li></ul> |
| TR6 | **The evaluator:** <ul><li>AC1 to AC6 and the verdicts;</li><li>overheads per phase;</li><li>the formulas in section 14;</li><li>the three kinds of numbers, labelled as section 2 requires.</li></ul>It is fixed before session 1 |
| TR7 | **Collection:** tool-v3's collect tool, unchanged. Records leave with personal data replaced (T4) |
| TR8 | **Tests:** for every change, run offline, and a runner dry run on the real inputs with no node started |

## 14. From measurements to P2's planning estimates

These formulas are fixed now, as rule T3 requires.

- **The measured inputs are VERIFIED,** within their sampling.
- **The estimates are exploratory planning estimates, classified ASSUMPTION.** They are not validated upper bounds.
  In particular, they assume that Nethermind's cost follows geth's in ranges RF4 does not reach, such as the 2016
  attack blocks.
- **P2's plan sets its own operational limits and stop conditions,** because these estimates are not bounds.

**Notation.** e is an archive, 0 to 549. K is the last archive RF4 completes.

- **t_N(e):** Nethermind's import seconds for archive e, from its progress lines. Each import run's first archive is
  left out of the fits, because it includes start-up.
- **t_G(e):** geth's import seconds for archive e, from C5I's record.
  - Epoch 299 takes the mean of epochs 298 and 300.
  - Archives 0 to 15 take epoch 16's value.
- **d_N(e):** Nethermind's data folder, in bytes on disk, after archive e. It is net of the arena files restarts add,
  which are counted in O below.
- **d_G(e):** geth's database bytes after archive e, from C5I's record.
- **v:** the measured overhead of one session (section 6). It is the containment wait, every start-up and shutdown,
  and the query-only run. v_max is the largest seen.

**Time.**

1. Fit t_N(e) = a + b × t_G(e) by least squares, over the measured archives from 16 to K.
2. Import, central: T_import,c is the sum, over all 550 archives, of a + b × t_G(e).
3. Import, high planning estimate: T_import,h is the same sum with b_h in place of b, where b_h = max(b + 2 × SE(b),
   1).
4. Sessions: S = T_import ÷ w, rounded up, where w is the import window per session that P2's plan would use.
5. In all:
   - T_c = T_import,c + S_c × v (the mean v);
   - T_h = T_import,h + S_h × v_max.
6. Also reported: the floor 550 × a, the fit's residuals, and how much of geth's time lies beyond K.

**Disk.**

1. Ratio: r(e) = d_N(e) ÷ d_G(e), for archives from 63 to K. From there on, geth's database is at least 2.79 GB.
2. O is the restart allowance: 25 arena files for the first restart, 1 for allocation granularity, plus the measured
   growth per later restart times S.
3. Central: D_c = r(K) × d_G(549) + O.
4. High planning estimate: D_h = 1.25 × the largest r(e) × d_G(549) + O.

**Memory.**

1. M_c is the highest sampled working set in any phase of any session.
2. High planning estimate: M_h = max(2 × M_c, 5.44 GB), where 5.44 GB is geth's peak.
3. The commit charge is treated the same way.

**How each estimate is reported:**

- its inputs, which are measurements;
- its formula;
- the environment its inputs were measured in, and section 9's transfer limits where they apply;
- what it cannot capture.

## 15. Records, outputs and plan versions

**Each session leaves:**

- its runner, gate and watcher records;
- the launch and query records;
- the resource series and phase events.

They stay on D: and leave through the collect tool, with personal data replaced (T4).

**RF4 ends with a package like P1B's:**

- a report;
- a status file with claims classified;
- a SHA-256 manifest;
- the evaluation;
- the planning estimates, labelled as section 2 requires;
- a handoff to ChatGPT;
- register updates.

Every failed or stopped session is kept (T5).

**Plan versions are kept.**

- The original plan (030a1cf) and R1 stay as published.
- Any further change is a new revision file (R2, R3 and so on), never an edit of a published one.
- Each approval names the revision it approves, by SHA-256.

## 16. What RF4 does not change

- **P2 stays behind the gate.** It may be proposed only when G1 to G7 hold (P1B review addendum, section 4).
- **The client's behaviour stays open.** DEF-26 and DEF-29 stay open whatever RF4's containment shows.
- **Questions for qualified independent reviewers.** Authorization, eligibility, restoration safety and the
  specification's security stay with them. RF4 addresses none of these.
- **Status.** IndependentThirdPartyReproduction stays NOT_ESTABLISHED, and ConsensusReadiness stays
  NOT_ESTABLISHED.
- **Nothing reaches the network.** No live network change and no transaction.
