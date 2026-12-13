# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R3

- **Date:** 2026-12-13.
- **Status:** REVISED (R3), written for the owner's spare laptop (environment E1). NOT APPROVED. NOT STARTED.
  - R3 replaces the original plan, R1 and R2 for any execution. All three stay as they are:
    - the original plan, `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit 030a1cf, SHA-256
      09852b3d…430b;
    - R1, `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md`, in commit e7c58bc, SHA-256 0869d188…eaed;
    - R2, `reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md`, SHA-256 4aa18adc…c854, with ChatGPT's
      review of it in `ppcr_c6b7d9_rf4_r2_review.md` in the same folder.
  - Nothing in R3 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Why R3 exists:**
  - ChatGPT accepted R2 at its research-design scope, with five clarifications, CL-1 to CL-5. R3 writes them into
    the plan itself.
  - R2 was written for this computer (E3). The owner has a spare laptop, and asked for the plan to be revised to run
    there (E1), as R2's section 9 foresaw. The owner has not yet approved the laptop as RF4's environment (AP2).
  - `ppcr_c6b7d9_rf4_revision_3.md` lists every change, and where R3 makes it.
- **Sources of the facts:** the facts record of the P1B review addendum,
  `reports/c6b7d9-p1b-review-addendum/run/ppcr_c6b7d9_p1b_review_facts.json`, unless another source is named.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

## 1. Purpose

Before a full second-client replay (P2) can be proposed, gate condition G3 needs estimates of disk, memory and
time, with stated margins. RF4 measures Nethermind 2.3.0's era import over a bounded range, on a dedicated
offline laptop, with the same containment checks as P1B. It then turns the measurements into exploratory planning estimates, by formulas fixed now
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

R3 keeps three kinds of numbers apart, and labels every number in its records and report with its kind.

| Kind | What it is | Classification |
|---|---|---|
| **Measurement** | A value RF4's tools sampled. A "peak" is the highest sample at the stated interval. The true peak between samples may be higher, so every peak is reported with its interval | VERIFIED, within the sampling |
| **Extrapolation** | A planning estimate, or a high planning scenario, for ranges or runs RF4 does not cover, made by the formulas in section 14 | ASSUMPTION: exploratory. Neither a validated nor a statistical upper bound |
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
| This computer, where P1B and C5I ran | 15.7 GiB of memory, 24 logical processors. 3.2 GB of memory was available at the time of reading, in normal use. D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |
| The spare laptop (E1) | Windows 11 Home 64-bit, version 10.0.26100. 15.2 GB of memory. AMD Ryzen 5 7535HS, 12 logical processors. A 512 GB Samsung NVMe SSD, its C: drive with 193 GB free of 448 GB. No Python. Its network adapters are not yet recorded; the setup record will list them (TR10) | REPORTED (the owner's read-only check on the laptop, 2026-12-13) |

**What follows from them.** These are extrapolations, classified ASSUMPTION.

- **Blocks 1 to 1,925,119:** 11 to 30 hours of import at the rates seen so far on this computer (18 to 50 blocks a
  second). Heavier blocks may be slower. The laptop has half as many logical processors; its rate is unknown until
  RF4 measures it.
- **P2 as a whole:** the fixed per-block cost alone would come to 25 to 70 hours over 4.5 million blocks, before
  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.
- **P2's disk:** the laptop's internal SSD is probably too small for P2, if Nethermind's database comes anywhere near
  geth's 377 GB (section 9).

## 4. Scope

### 4.1 Inputs

Genuine era1 archives 0 to 234 (blocks 0 to 1,925,119), copied from the 550 that C6B7D8 verified, by USB stick, to
a new folder on the laptop's internal SSD, `C:\PPCR_C6B7D9_RF4`. That folder lies outside any folder OneDrive
synchronizes. Every copy is checked against C6B7D8's pins on this computer before it leaves, and on the laptop after
it arrives (IC6).

### 4.2 The trusted accumulator file: provenance and trust assumptions

**What it is.** A list of per-archive accumulator roots, in the format of Nethermind's
`--Era.TrustedAccumulatorFile`: one root and file name per line. P1B's file covers archives 0 to 15 only. RF4
needs one for archives 0 to 234.

**Where the roots come from.**

- C6B7D8 checked each archive's accumulator root against the Portal pre-merge accumulator. Its report references
  that accumulator by repository, commit, git blob ID and SHA-256.
- That accumulator is an external, trusted commitment. This project has not derived it independently
  (DEF-07). That it is correct is an ASSUMPTION of the experiment, and it stays one. DEF-07 stays OUTSTANDING.

**How the file is made (TR1).**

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
- the default arena file size, as in C0 and P1;
- the data folder on the laptop's internal SSD (section 4.1);
- Nethermind itself: P1's verified Windows release, carried over as P1's verified zip, extracted on the laptop, and
  checked there against P1's bundle manifest (AC3).

### 4.4 The ceiling

RF4 stops at whichever comes first:

- block 1,925,119;
- four sessions;
- 60 hours of session time. Session time runs from the containment wait to FINISHED, and so includes every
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

**Why every session keeps its query-only run.** ChatGPT suggested, as an efficiency, that sessions after the first
could query the node inside a completed import run and save a restart. The plan keeps the query-only run in every session, which ChatGPT accepted in its review of R2:

- the saving would be about a minute a session: P1B's restarts reached RPC in 13 to 62 seconds;
- each query-only run also shows that the database reopens after a clean shutdown, before the next session depends
  on it;
- one path is simpler to test than two.

The evidence collected is the same either way. A later revision may adopt the change if RF4's session times show
that it matters.

**Targets.**

- Session 1's target is block 1,048,575, decision point D1.
- Each later target is the last block of an archive. It is chosen so that the import should finish within 20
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
| Every block between was executed exactly once, in order | NOT_ESTABLISHED. Neither a successful restart nor equal state roots at archive ends establish it. It stays NOT_ESTABLISHED unless qualified independent review supports a stronger claim |

**A damaged database.** If a stop leaves the database unusable:

- RF4 records it as a finding (SC6);
- RF4 continues only from a new database, under a new revision the owner approves.

## 5. A session, from start to finish

Containment and the resource limits cover the whole session, not only the import.

| Phase | What happens | Containment | Resource limits |
|---|---|---|---|
| A. Start checks | <ul><li>The runner checks the approval record (TR5).</li><li>It checks the tool pins, the inputs and the client.</li><li>No node runs</li></ul> | None needed | The free-space floor |
| B. Containment wait | The gate confirms the containment the laptop's setup established (section 9), as in P1B-2. The watcher starts as soon as it holds | Gate | Disk and memory sampling starts |
| C. Import run | Start-up, import, then shutdown: graceful, forced after 5 minutes | Gate every 2 s; watcher every 0.25 s | Every threshold in section 10 |
| D. Query-only run | Restart (start-up), the queries, then shutdown | The same | Every threshold, and its own 30-minute limit |
| E. Final checks | <ul><li>A final gate reading.</li><li>The watcher stops.</li><li>The inputs are checked again.</li><li>The runner prints FINISHED</li></ul> | Gate | Disk sampling |

**Time.**

- The session's time limit is 24 hours, from the start of phase B to FINISHED.
- The import run is stopped at 23 hours 15 minutes into the session at the latest. That leaves 45 minutes for its
  shutdown, the query-only run and the final checks.
- At 24 hours, any node still running is force-stopped. The runner then still makes the final checks of phase E.

**Ending the computation is not completing the session.**

- A session's evidence is complete only when phase D's queries (the head and every AC5 check) and phase E's final
  gate reading and input checks are done (AC6).
- A forced stop ends the computation. If it comes before the evidence is complete, the session is INCOMPLETE. It is
  never MEASURED or MEASURED_TO_CAP (section 7).

**The network.** The laptop stays offline for the whole of RF4, from its setup (section 9) until the last records
are out. Phase B checks this; it does not set it up.

## 6. Measurements

| What | How often | Phases |
|---|---|---|
| Import progress: the node's "Era import N / M" lines and their times | Every line (one a second in P1B) | C |
| The data folder: bytes, bytes on disk, and the arena files' number and sizes | Every 15 s | B to E |
| Free space on the laptop's C: drive | Every 15 s | B to E |
| The laptop's power source, mains or battery | Every 15 s | B to E |
| The node's working set, private bytes, commit and page-fault count | Every 2 s, including start-up and shutdown | C, D |
| The computer's available physical memory, and its commit charge and commit limit | Every 2 s | B to E |
| The node's CPU time | Every 60 s | C, D |
| Phase events: for each run, process start, first progress line, RPC up, stop signal and exit | Each event | All |
| The head, and the block hash and state root at each archive end | Once | D |
| Containment | Gate every 2 s; watcher every 0.25 s | B to E |
| Sleep and resume events, from Windows' event log | Once, at the end | The whole session |

**Memory pressure is reported in full.** The working set alone does not show every form of memory pressure. The
report gives, side by side:

- the sampled peaks of the node's working set, private bytes and commit;
- the computer's lowest available memory and highest commit charge.

**Not measured.**

- Paging to disk, processor throttling and the state of the storage caches are not measured.
- The page-fault count includes faults served from memory, so it shows paging only indirectly.
- These are limitations of every RF4 figure (section 9).

**Overheads are reported separately and included in every total.** For each session:

- the containment wait;
- each run's start-up, from process start to its first progress line or to RPC up;
- each run's shutdown, from the stop signal to exit;
- the query-only run as a whole;
- the disk and memory added in each of these.

Section 14 uses them in P2's estimates, and counts each second once.

## 7. Acceptance criteria

These are fixed before the first session, as rule T3 requires.

**For each session:**

| ID | Criterion |
|---|---|
| AC1 | **Containment:** CONTAINED under IC5, for the whole session (phases B to E) |
| AC2 | **Inputs:** every archive's SHA-256 equals C6B7D8's pin, in phases A and E. The accumulator file's SHA-256 equals its recorded value, and its provenance record is present (section 4.2) |
| AC3 | **Tools and client:** tool-v4's pins check in phase A (T1). The client executable's SHA-256 equals P1's (e0ebb5a5…323a), and every extracted client file equals P1's bundle manifest. The .NET extract folder is set as in P1B (T2) |
| AC4 | **Approval:** in phase A, before anything else, the runner finds the owner's approval record for this session, naming the same plan revision, tool pin and configuration (TR5) |
| AC5 | **Validity:** at every archive end up to the head, the node's block hash and state root equal the archive's header. From archive 16 on, they also equal C5I's (geth's) values |
| AC6 | **Completeness:** <ul><li>no gap longer than 5 minutes in the progress lines or in any resource series, in any phase;</li><li>every phase event recorded;</li><li>sleep and resume events recorded;</li><li>the evidence collection completed: phase D's queries (the head and every AC5 check), and phase E's final gate reading and input checks</li></ul> |

**Session verdicts:**

| Verdict | Meaning |
|---|---|
| MEASURED | Reached its target, and AC1 to AC6 hold |
| MEASURED_TO_CAP | Stopped before its target by a limit (SC2 to SC5, SC11) or by the owner. AC1 to AC6 hold up to the stop |
| IMPORT_REJECTED | The node rejected a genuine archive. This is a finding: RF4 pauses for evaluation |
| VALIDITY_FAILED | AC5 failed. This is a finding: RF4 pauses |
| INCOMPLETE | AC6 failed: a gap in the records, a missing phase event, or evidence collection not completed, for example after a forced stop. The measurements are kept and labelled. Archives or intervals that span a gap are left out of the estimates, and the report lists them |
| INVALID | AC1, AC2, AC3 or AC4 failed. If AC1 failed, RF4 ends under IC5 |
| NOT_RUN | |

**The verdict depends on the evidence collected, not on how the computation ended.**

- When more than one verdict applies, the first in this order is given: INVALID, IMPORT_REJECTED, VALIDITY_FAILED,
  INCOMPLETE, MEASURED_TO_CAP, MEASURED.
- **Missing containment evidence (CL-1).** A missing or unreadable gate reading, transmit-counter reading or
  watcher record prevents a CONTAINED verdict for the period it should cover. That period is NOT_ESTABLISHED, never
  an observed violation, and the session is INCOMPLETE. Only a check that actually failed is a containment failure
  under IC5.

**RF4's verdict:**

| Verdict | Meaning |
|---|---|
| MEASURED | The ceiling block was reached, and every session is MEASURED or MEASURED_TO_CAP |
| PARTIAL | At least session 1 was MEASURED or MEASURED_TO_CAP, but RF4 stopped before the ceiling, at D1 or at the session or time limit, or a session ended INCOMPLETE |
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

**The laptop stays offline throughout RF4.**

- It goes offline before Nethermind or any archive reaches it, and stays offline between sessions (section 9).
- Turning a network adapter on during a session is a containment failure under IC5.
- Going online between sessions is not part of the plan. If it happens, it is recorded, and Claude reports it before
  the next session.
- Files reach and leave the laptop only by USB stick, each time with a SHA-256 manifest checked on both sides (IC6).

**What a CONTAINED verdict covers:**

- only the sessions run and the interfaces monitored;
- it does not show that the client's behaviour is corrected or explained (DEF-29);
- the limits in the P1B review addendum's L1 apply unchanged. In short: readings are samples; transmit counters
  cover only the hardware adapters; an attempt that fails inside the computer is invisible.

## 9. The environment

**R3 is written for E1: the owner's spare laptop,** dedicated to RF4 and offline throughout. P2 is intended to run
on the same laptop, so that RF4's figures apply to it. Both are approval AP2, recorded before RF4 begins.

**Why the laptop.**

- It can run unattended for days, so P2 does not take the owner's everyday computer offline.
- It can go offline before Nethermind or any data reach it. That meets IC2 fully, which E3 could not.
- It is still the owner's computer, so it is not an independent computing environment (DEF-09). It is separate from
  the computer the geth runs used.

**The laptop's setup, in this order:**

1. **Online, with nothing of RF4's on it yet:**
   - The owner sets the laptop's power options: never sleep while plugged in, and do nothing when the lid is closed
     while plugged in. These are the owner's own settings changes (AP8).
   - Kit 1 goes in by USB stick: Python (AP9), tool-v4 with its tests, and the manifest checker (TR9). Its manifest is
     checked on the laptop.
   - Tool-v4's tests run on the laptop with its Python, including the gate's tests that need the network on (TR8).
   - The setup record is made (TR10): Windows' version, the network adapters, the power options, the free space, and
     whether the system libraries Nethermind's native files need are present.
   - The results come back by USB stick, and Claude checks them on this computer.
2. **The laptop goes offline,** and stays offline for the whole of RF4:
   - Wi-Fi off, with its saved networks forgotten; Bluetooth off; airplane mode on; no network cable.
   - The gate's full check confirms containment, and its result is recorded.
3. **Offline, kit 2 goes in by USB stick:** Nethermind (P1's verified zip, extracted on the laptop), archives 0 to
   234, the accumulator file, the expected values and the session configurations. Its manifest is checked on the
   laptop.
4. **A runner dry run** on the real inputs, with no node started (TR8). Its records come back by USB stick for
   Claude to check.
5. **Session 1,** after AP4 and AP5.

Between sessions, records leave by USB stick. Nothing else enters except the files of an approved revision, each
with a manifest. After RF4, the laptop stays offline if P2 may follow on it. Otherwise, the owner may reconnect it
once the final records are out.

**P2's storage.** The laptop's internal SSD had 193 GB free. That is probably too small for P2, if Nethermind's
database comes anywhere near geth's 377 GB.

- Recommended: run RF4 on the internal SSD, and decide P2's storage from RF4's disk estimate.
- If P2 then uses an external drive, the change is a transfer limitation, recorded in P2's plan.
- Buying a drive is the owner's decision.

**Limits of transferring estimates between environments.** If RF4 runs in a different environment from P2, its
estimates carry one more ASSUMPTION: that they transfer. These are the ways they may not:

| Difference | Why it matters |
|---|---|
| The operating system | Nethermind's help describes freeing arena space as Linux-only (DEF-28). File systems differ (NTFS or ext4), and so does memory accounting (working set or resident set) |
| The hardware | Processor speed and cores, disk type and speed, and memory size all change time and memory use |
| Virtualization (E2) | The virtual machine's overhead, its memory allowance and its virtual disk's speed |
| Background load | The laptop runs only RF4, but Windows' own services and antivirus scanning still run. On this computer (E3), other programs would run too |
| The client build | windows-x64 and linux-x64 are different binaries. A linux-x64 build would need its own verification |
| Throttling, caching and paging | A hot processor may slow down. Disk and Windows caches change speed between runs. Paging slows a computer that is short of memory. RF4 does not measure throttling or cache state, and sees paging only indirectly (section 6). These vary between sessions even in one environment |
| The session structure | The number of restarts and their overheads depend on the session length P2 uses |
| The storage device | An external USB drive for P2 may be faster or slower than the internal NVMe SSD RF4 measures, and is connected differently |

Even in the same environment, P2's later blocks lie outside RF4's range (section 1).

P1B's measurements and C5I's geth times come from this computer, not the laptop. RF4 uses them only as context, and
geth's times as an index of each archive's work (section 14).

## 10. Budget and operational limits

**Two kinds of numbers here:**

- **The budget** is the most RF4 may use. The owner approves it (AP3).
- **The thresholds** are the values the tools act on. They sit below the budget by the margin that sampling and
  shutdown can add.

| Resource | Budget (AP3) | Stop threshold | Checked every |
|---|---|---|---|
| RF4's data folder on the laptop's C: drive | 120 GB | 110 GB | 15 s |
| Free space on the laptop's C: drive | Never below 50 GB | Stop below 60 GB | 15 s |
| The node's working set | 8 GB | 7 GB | 2 s |
| Available physical memory | Keep at least 1.0 GB | Stop if below 1.5 GB for 30 s | 2 s |
| Power | Mains power throughout | Stop after 60 s on battery | 15 s |
| Session time | 24 hours | <ul><li>Import stopped at 23 h 15 min.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Everything forced at 24 h</li></ul> | 1 s |
| RF4 in all | 4 sessions, 60 hours of session time | The runner refuses a fifth session, or a session that could pass 60 hours | At each start |
| Start-up of a run | 30 minutes | No first progress line (import run) or no RPC (query-only run) by then | 15 s |
| Import progress | | No new progress line for 30 minutes | 15 s |
| Inputs on the laptop | About 3 GB: archives 0 to 234 (2.36 GB), the accumulator file, Nethermind, Python and the tools | | |

**Why these numbers:**

- **Disk.** The laptop's C: drive had 193 GB free when the owner checked it.
  - 120 GB for RF4's data, plus about 3 GB of inputs, leaves about 70 GB free.
  - The floor keeps at least 50 GB for Windows itself.
- **Room for the database.** Geth's archive database at block 1,925,119 was 27.6 GB. The 120 GB budget leaves room
  for a larger Nethermind database, 1 GiB arena allocation, and the 25 GiB that the first restart adds. If it runs
  out, RF4 stops MEASURED_TO_CAP, short of the ceiling.
- **Memory.** 8 GB is about half of the laptop's 15.2 GB. P1B's sampled peak was 1.37 GB; geth's, up to block
  1,925,119, was 1.79 GB.
- **Time.** 24-hour sessions suit an unattended laptop. 60 hours covers the 11 to 30 hours expected at this
  computer's rates, with room for a slower laptop.
- **Power.** A laptop that loses mains power runs on its battery until it shuts down, which could damage the
  database. Stopping early avoids that.

**These are controls, not guarantees.**

- A burst of writes or memory use between two samples could pass a threshold before the tools act.
- Shutdown itself writes to disk.
- Other programs share the computer's memory, so the available-memory floor cannot be guaranteed.
- The forced stops and the free-space floor are the last protections. If any budget is exceeded, the report says
  so, with the sampled values.

**The margins are reassessed from RF4's own observations (CL-4).** The comparison applies to two series:

| Series | Sampled every | Margin (budget minus threshold) | The trigger: a rise of more than |
|---|---|---|---|
| RF4's data folder | 15 seconds | 10 GB (120 minus 110) | 5 GB |
| The node's working set | 2 seconds | 1 GB (8 minus 7) | 0.5 GB |

- **A rise** is the largest increase between two consecutive samples of the same series, outside start-ups.
  - A start-up runs from process start to the first progress line, or to RPC up for the query-only run.
  - Rises during start-ups are reported separately. They include the 25 arena files that the first restart adds
    (DEF-28), and they occur far below the thresholds.
  - The thresholds themselves still apply during start-ups (SC2, SC3a).
- **An overshoot** is measured at each stop a threshold causes: the highest sample after the threshold was passed,
  minus the threshold. The trigger also fires if any sample reaches the budget.
- **Other series** are reported, but do not fire the trigger. They are free space, available memory, the node's
  private bytes and commit, and the laptop's commit charge.
- **When the trigger fires:**
  - Claude proposes, in a new revision, lower thresholds or shorter sampling intervals, within the approved budget.
  - The owner approves the revision before the next session.
- **The budget is never raised by a reassessment.** Only a new AP3 approval by the owner can raise it.
- **No tool changes a threshold while it runs.**

## 11. Stop conditions

A graceful stop sends Ctrl+C to the node and forces it after 5 minutes, as in P1B.

| ID | Condition | Action | Phases |
|---|---|---|---|
| SC1 | **Containment:** any failed gate check, any transmit-counter change, or any watcher finding | Stop the node at once: Ctrl+C, forced after 30 seconds. RF4 ends under IC5 | B to E |
| SC2 | **Disk:** a disk threshold in section 10 is passed | Graceful stop | B to E |
| SC3a | **The node's memory:** its working set passes 7 GB | Graceful stop | C, D |
| SC3b | **The computer's memory:** available physical memory below 1.5 GB for 30 s | In phase B, the node is not started and the session ends. In C and D, graceful stop. In E, recorded | B to E |
| SC4 | **Time:** a time threshold in section 10 is reached | As section 10 states | B to E |
| SC5 | **Stall:** no first progress line or RPC within 30 minutes, or no new progress line for 30 minutes | Graceful stop | C, D |
| SC6 | **The client exits** or reports an import error | Record it. The session ends; RF4 pauses for evaluation | C, D |
| SC7 | **Validity:** any AC5 mismatch | RF4 pauses for evaluation | D |
| SC8 | **The head passes the run's target** (`--Era.To` not honoured) | Graceful stop. Recorded as a finding | C |
| SC9 | **The computer sleeps or hibernates** | The session ends on resume. The node is stopped before the network may be turned on | B to E |
| SC10 | **The owner stops the session** (Ctrl+C in the runner's window) | Graceful stop. Recorded as the owner's stop | B to E |
| SC11 | **The query-only run reaches 25 minutes** | Graceful stop; forced at 30 | D |
| SC12 | **Power:** the laptop has run on battery for 60 seconds | Graceful stop | B to E |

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
| AP1 | **This revision, R3,** by its SHA-256 | Any tool-v4 work |
| AP2 | **The spare laptop as RF4's environment (E1), and as the one intended for P2** (section 9) | Any tool-v4 work |
| AP3 | **The budget in section 10** | Any tool-v4 work |
| AP4 | **Tool-v4's pin and the session configurations,** once it is written, frozen and tested | Session 1 |
| AP5 | **Each session's start.** The owner runs the command, which is given only after the record exists | That session |
| AP6 | **Continuing past D1,** from block 1,048,575 toward 1,925,119 | The first session after D1 |
| AP7 | **RF4's database afterwards.** It is kept by default, until P2's plan decides whether P2 may continue from it | Any deletion |
| AP8 | **The laptop's setup:** its power options, carrying files by USB stick, and taking it offline (section 9). The owner makes these changes | Kit 1 going in |
| AP9 | **Downloading Python 3.15.2's embeddable package for Windows** from python.org. Its exact file name, address and size are named when the approval is asked | The download |

**In E1** the only download is Python (AP9), and nothing is installed: the embeddable package is unzipped into RF4's
folder. The owner changes the laptop's power options and takes it offline. Nothing is bought.

## 13. Tools: tool-v4

Nothing is written before AP1 to AP3 are recorded. Rules T1 to T7 apply as in P1B: each version is pinned before
use, never overwritten, and tested from its frozen copy.

| ID | Change from tool-v3 |
|---|---|
| TR1 | **A preparation step:** <ul><li>copies archives 0 to 234 and checks each against C6B7D8's pins;</li><li>builds the accumulator file and its provenance record (section 4.2);</li><li>writes the expected archive-end block hashes and state roots, from the archives' headers and from C5I's record, which must agree;</li><li>writes the session specifications</li></ul> |
| TR2 | **The launcher:** <ul><li>adds the measurements and phase events in section 6, at the intervals stated;</li><li>adds the thresholds in section 10 and stop conditions SC2 to SC5, SC8, SC9, SC11 and SC12, in every phase where they apply;</li><li>keeps the gate every 2 seconds, the keep-awake request and the power-event record</li></ul> |
| TR3 | **The query-only run,** as part of the session (phase D), with containment and limits |
| TR4 | **The runner:** <ul><li>runs phases A to E, with the gate between the runs;</li><li>applies the time rules in section 5;</li><li>makes phase E's final checks even after a forced stop of the node;</li><li>sets each session's continuation from the previous head, and the 20-hour targeting rule;</li><li>enforces the session limit and the ceiling;</li><li>holds at D1</li></ul> |
| TR5 | **The approval check:** <ul><li>the runner refuses to start without an approval record whose SHA-256 is given on its command line;</li><li>the record must name this plan revision, the runner's own tool pin and the configuration</li></ul> |
| TR6 | **The evaluator:** <ul><li>AC1 to AC6 and the verdicts, including INCOMPLETE and the order of verdicts;</li><li>overheads per phase, counting each second once;</li><li>the formulas in section 14, with the checks on the fit and their flags;</li><li>the three kinds of numbers, labelled as section 2 requires;</li><li>the margin reassessment in section 10.</li></ul>It is fixed before session 1 |
| TR7 | **Collection:** <ul><li>tool-v3's collect tool, extended to replace the laptop's home folder, user name and computer name, given to it as parameters, as well as this computer's;</li><li>the staging screen refuses the laptop's names too.</li></ul>Records leave with personal data replaced (T4) |
| TR8 | **Tests:** <ul><li>for every change, run on this computer and again on the laptop with the laptop's Python, before Nethermind or any archive reaches the laptop;</li><li>once the laptop is offline and the inputs are in, a runner dry run on them, with no node started</li></ul> |
| TR9 | **The transfer kits:** <ul><li>kit 1 (Python, tool-v4, its tests), kit 2 (Nethermind, the inputs, the configurations) and each session's records;</li><li>each has a SHA-256 manifest, checked by a small checker on the receiving side as well as the sending side</li></ul> |
| TR10 | **The laptop's setup record:** <ul><li>Windows' version, the network adapters and their state, the power options and the free space;</li><li>whether the system libraries that Nethermind's native files import are present. The list is made from the client's files on this computer, so the client itself need not reach the laptop before it is offline</li></ul> |

## 14. From measurements to P2's planning estimates

These formulas are fixed now, as rule T3 requires.

- **The measured inputs are VERIFIED,** within their sampling.
- **The estimates are exploratory planning estimates, classified ASSUMPTION.** They are not validated upper bounds.
  In particular, they assume that Nethermind's cost follows geth's in ranges RF4 does not reach, such as the 2016
  attack blocks.
- **The high figures are planning scenarios,** not statistical upper bounds.
- **P2's plan sets its own operational limits and stop conditions,** because these estimates are not bounds.

**Notation.** e is an archive, 0 to 549. K is the last archive RF4 completes.

- **t_N(e):** Nethermind's import seconds for archive e, from its progress lines. Each import run's first archive is
  left out of the fits, because it may include warm-up. It stays in the measured totals.
- **t_G(e):** geth's import seconds for archive e, from C5I's record.
  - It was measured on this computer, not the laptop. It serves as an index of each archive's work, so the fit's a
    and b include the speed difference between the two machines. That holds as long as P2 runs on the laptop.
  - Epoch 299 takes the mean of epochs 298 and 300.
  - Archives 0 to 15 take epoch 16's value.
- **d_N(e):** Nethermind's data folder, in bytes on disk, after archive e. It is net of the arena files restarts add,
  which are counted in O below.
- **d_G(e):** geth's database bytes after archive e, from C5I's record.

**Every second of a session is counted once.** The phase events (section 6) divide each session's time into two
parts that do not overlap:

- **Import time:** from each import run's first progress line to its last.
- **Overhead:** everything else from the start of phase B to FINISHED. It includes:
  - the containment wait;
  - the import run's start-up and shutdown;
  - the whole query-only run, with its own start-up and shutdown;
  - the final checks.
- **v** is one session's overhead, defined this way. v_max is the largest seen. No start-up or shutdown is counted
  both in v and in a separate term.

**Time.**

1. Fit t_N(e) = a + b × t_G(e) by least squares, over the measured archives from 16 to K.
2. Import, central: T_import,c is the sum, over all 550 archives, of a + b × t_G(e).
3. Import, high planning scenario: T_import,h is the same sum with b_h in place of b, where b_h = max(b + 2 × SE(b),
   1).
4. Sessions: S = T_import ÷ w, rounded up, where w is the import window per session that P2's plan would use.
5. In all:
   - T_c = T_import,c + S_c × v (the mean v);
   - T_h = T_import,h + S_h × v_max.
6. Also reported: the floor 550 × a, the fit's residuals, and how much of geth's time lies beyond K.

**The fit is checked before it is used.** A least-squares fit to light blocks may predict heavy ones badly. These
checks are exploratory diagnostics. Their thresholds are not validated statistical bounds (CL-3). The evaluator
flags the model if any of these hold, and reports the flag beside every estimate built on it:

- a or b is negative, or any predicted t_N(e) is zero or negative;
- a straight line fitted to the residuals, against t_G(e) or against e, has a slope more than twice its standard
  error;
- the fit explains little of the variation (R² below 0.5);
- the largest t_G(e) beyond K is more than 10 times the largest within the fit. This is far extrapolation, and the
  factor is reported. In geth's record, the slowest epoch took 3,811 seconds, against at most 97 seconds before
  block 1,925,120. So this flag is expected to be raised. It is shown beside every time estimate built on the fit,
  in every report.

**A flagged model is never accepted silently.**

- Its estimates are reported with the flag, never as if they were reliable.
- Beside them, the evaluator reports a simpler model: the ratio of t_N to t_G over the measured range, applied to
  geth's remaining time.

**Disk.**

1. Ratio: r(e) = d_N(e) ÷ d_G(e), for archives from 63 to K. From there on, geth's database is at least 2.79 GB.
2. O is the restart allowance: 25 arena files for the first restart, 1 for allocation granularity, plus the measured
   growth per later restart times S.
3. Central: D_c = r(K) × d_G(549) + O.
4. High planning scenario: D_h = 1.25 × the largest r(e) × d_G(549) + O.
5. The evaluator flags the ratio if a straight line fitted to r(e) over the last 32 measured archives has a slope more
   than twice its standard error.

**Memory.**

1. M_c is the highest sampled working set in any phase of any session.
2. High planning scenario: M_h = max(2 × M_c, 5.44 GB), where 5.44 GB is geth's peak.
3. The same is done for the node's private bytes and commit, and for the computer's commit charge. They are reported
   beside the working set (section 6).

**How each estimate is reported:**

- its inputs, which are measurements;
- its formula, and any flag;
- the environment its inputs were measured in, and section 9's transfer limits where they apply;
- what it cannot capture.

## 15. Records, outputs and plan versions

**Each session leaves:**

- its runner, gate and watcher records;
- the launch and query records;
- the resource series and phase events.

They stay on the laptop. They leave by USB stick, with a SHA-256 manifest checked on both sides, and are collected
on this computer, with personal data replaced (T4).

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

- The original plan (030a1cf), R1 (e7c58bc), R2 and R3 stay as published.
- Any further change is a new revision file (R4 and so on), never an edit of a published one.
- Each approval names the revision it approves, by SHA-256.

## 16. What RF4 does not change

- **P2 stays behind the gate.** It may be proposed only when G1 to G7 hold (P1B review addendum, section 4).
- **The client's behaviour stays open.** DEF-26 and DEF-29 stay open whatever RF4's containment shows.
- **Questions for qualified independent reviewers.** Authorization, eligibility, restoration safety and the
  specification's security stay with them. RF4 addresses none of these.
- **Status.** IndependentThirdPartyReproduction stays NOT_ESTABLISHED, and ConsensusReadiness stays
  NOT_ESTABLISHED.
- **RF4's conclusions (CL-5).** RF4's report concludes only on measured resource behaviour, and on planning
  estimates labelled as section 2 requires. Beyond Q5's validity check, it draws no conclusion about correctness,
  consensus, authorization or eligibility.
- **Independence.** The laptop is still the owner's computer, so it is not an independent computing environment
  (DEF-09).
- **Nothing reaches the network.** No live network change and no transaction.
