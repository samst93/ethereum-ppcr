"""Make RF4 plan revision R4 (ChatGPT's review of R3, and the disks behind the earlier figures) from R3 by exact,
asserted replacements.

Usage: python -I ppcr_c6b7d9_rf4_make_r4.py <R3 file> <R4 file>
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, "rb").read().decode("utf-8")


def rep(old, new):
    global s
    n = s.count(old)
    assert n == 1, ("expected exactly one match", n, old[:90])
    s = s.replace(old, new)


# The figures R4 states, recomputed here so that the text cannot drift from them.
GB, GIB = 10 ** 9, 1 << 30
FOLDER_STOP, FREE_STOP = 110 * GB, 60 * GB
FIRST_RESTART, LATER_RESTART, SHUTDOWN = 25 * GIB, GIB, 4 * GIB
assert FIRST_RESTART == 26_843_545_600 and SHUTDOWN == 4_294_967_296
S1_FOLDER = FOLDER_STOP - FIRST_RESTART - SHUTDOWN
S1_FREE = FREE_STOP + FIRST_RESTART + SHUTDOWN
LATER_FOLDER = FOLDER_STOP - LATER_RESTART - SHUTDOWN
LATER_FREE = FREE_STOP + LATER_RESTART + SHUTDOWN
assert (S1_FOLDER, S1_FREE, LATER_FOLDER, LATER_FREE) == (78_861_487_104, 91_138_512_896, 104_631_290_880, 65_368_709_120)
assert round(193 * GIB / GB) == 207 and round(448 * GIB / GB) == 481 and round(15.2 * GIB / GB, 1) == 16.3
assert round(193 * GIB / GB - 120 - 3) == 84 and round(3811 / 97, 1) == 39.3 and round(0.85 * 23.25, 2) == 19.76
B = "{:,}".format

# Header.
rep("""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R3

- **Date:** 2026-12-13.
- **Status:** REVISED (R3), written for the owner's spare laptop (environment E1). NOT APPROVED. NOT STARTED.
  - R3 replaces the original plan, R1 and R2 for any execution. All three stay as they are:""",
"""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R4

- **Date:** 2026-12-15.
- **Status:** REVISED (R4), written for the owner's spare laptop (environment E1). NOT APPROVED. NOT STARTED.
  - R4 replaces the original plan, R1, R2 and R3 for any execution. All four stay as they are:""")
rep("""    - R2, `reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md`, SHA-256 4aa18adc…c854, with ChatGPT's
      review of it in `ppcr_c6b7d9_rf4_r2_review.md` in the same folder.
  - Nothing in R3 runs until the owner's approvals are recorded (section 12).""",
"""    - R2, `reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md`, in commit 922b777, SHA-256 4aa18adc…c854,
      with ChatGPT's review of it in `ppcr_c6b7d9_rf4_r2_review.md` in the same folder;
    - R3, `reports/c6b7d9-rf4-plan-revision-3/ppcr_c6b7d9_rf4_plan_r3.md`, in commit f4b8042, SHA-256 c89c903d…b984.
  - Nothing in R4 runs until the owner's approvals are recorded (section 12).""")
rep("""- **Why R3 exists:**
  - ChatGPT accepted R2 at its research-design scope, with five clarifications, CL-1 to CL-5. R3 writes them into
    the plan itself.
  - R2 was written for this computer (E3). The owner has a spare laptop, and asked for the plan to be revised to run
    there (E1), as R2's section 9 foresaw. The owner has not yet approved the laptop as RF4's environment (AP2).
  - `ppcr_c6b7d9_rf4_revision_3.md` lists every change, and where R3 makes it.""",
"""- **Why R4 exists:**
  - ChatGPT reviewed R3 on 2026-12-15. It accepted R3's design, the dedicated offline laptop, the query-only run in
    every session, decision point D1 and the laptop's internal SSD. It asked for a targeted revision before the owner
    approves anything.
  - A fact that the published plans left out: the earlier Nethermind databases were on a hard disk, and geth's on an
    NVMe SSD (section 3).
  - `ppcr_c6b7d9_rf4_revision_4.md` lists every change, and where R4 makes it. ChatGPT's review is recorded in
    `ppcr_c6b7d9_rf4_r3_review.md`.
  - The owner has not yet approved the laptop as RF4's environment (AP2).""")
rep("""  `reports/c6b7d9-p1b-review-addendum/run/ppcr_c6b7d9_p1b_review_facts.json`, unless another source is named.""",
"""  `reports/c6b7d9-p1b-review-addendum/run/ppcr_c6b7d9_p1b_review_facts.json`, unless another source is named. The
  facts about the disks are in R4's own facts record, `run/ppcr_c6b7d9_rf4_r4_facts.json`.""")

# Section 2.
rep("R3 keeps three kinds of numbers apart", "R4 keeps three kinds of numbers apart")
rep("""| **Operational limit** | The budget the owner approves, and the lower thresholds at which the tools stop a session (section 10) | A control. It is neither a prediction nor a guarantee |""",
"""| **Operational limit** | The budget the owner approves, and the lower thresholds at which the tools stop a session (section 10) | A control. It is neither a prediction nor a guarantee |

**Units.** GB means 1,000,000,000 bytes, and GiB 1,073,741,824 bytes. Budgets and thresholds are in GB, and section 10
gives each in bytes. R3 gave the laptop's memory and disk space in GB. The owner's check had computed them in GiB, and
R4 corrects them (section 3).""")

# Section 3.
rep("| Nethermind's era import rate on archives 0 to 4 (P1B, `mainnet_archive`) |",
    "| Nethermind's era import rate on archives 0 to 4 (P1B, `mainnet_archive`), its database on a hard disk |")
rep("| The same, over blocks 1 to 131,071 (P1) |", "| The same, over blocks 1 to 131,071 (P1), also on a hard disk |")
rep("| What those blocks contain | Almost no transactions: the node logged blocks of 0 txs. The per-block cost seen so far is mostly fixed overhead, not execution | VERIFIED for archives 0 to 4 |",
    "| What those blocks contain, and what the rates show | Almost no transactions: the node logged blocks of 0 txs. The rates are early-block import costs. How much of that is computation, and how much is waiting for the disk, was not measured | Contents: VERIFIED for archives 0 to 4. The split: NOT_ESTABLISHED |")
rep("| Geth's import of blocks 131,072 to 4,505,599 (C5I, this computer) |",
    "| Geth's import of blocks 131,072 to 4,505,599 (C5I, this computer), its database on an NVMe SSD |")
rep("""D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |
""",
"""D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |
| The disks behind the figures above | <ul><li>P1 and P1B kept Nethermind's databases on this computer's D:, a Seagate ST2000DM008 hard disk.</li><li>C5I kept geth's on its C:, a WD_BLACK SN750 NVMe SSD</li></ul> | <ul><li>The disks as they are now: VERIFIED (2026-12-15).</li><li>That these disks held the databases during the runs: CORROBORATED, by the paths in the runs' own records and by both disks' install dates, 2025-08-27. No mapping was recorded at the time</li></ul> |
""")
rep("15.2 GB of memory. AMD Ryzen 5 7535HS, 12 logical processors. A 512 GB Samsung NVMe SSD, its C: drive with 193 GB free of 448 GB. No Python.",
    "15.2 GiB of memory. AMD Ryzen 5 7535HS, 12 logical processors. A 512 GB Samsung NVMe SSD, its C: drive with 193 GiB free of 448 GiB (about 207 GB of 481 GB), rounded to whole GiB. No Python.")
rep("""**What follows from them.** These are extrapolations, classified ASSUMPTION.

- **Blocks 1 to 1,925,119:** 11 to 30 hours of import at the rates seen so far on this computer (18 to 50 blocks a
  second). Heavier blocks may be slower. The laptop has half as many logical processors; its rate is unknown until
  RF4 measures it.
- **P2 as a whole:** the fixed per-block cost alone would come to 25 to 70 hours over 4.5 million blocks, before
  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.""",
"""**What follows from them.** These are historical scenarios from a hard disk, exploratory and classified ASSUMPTION.
None of them is a forecast for the laptop.

- **The storage confounder.** Nethermind's rates above come from a hard disk, and geth's times from an NVMe SSD. RF4
  will run on the laptop's NVMe SSD. The kind of disk is a material confounder for import times. Its effect here is
  NOT_ESTABLISHED, and R4 assumes no speed-up from it (DEF-30).
- **Blocks 1 to 1,925,119:** at those rates (18 to 50 blocks a second), 11 to 30 hours of import on this computer's
  hard disk. Heavier blocks may be slower. The laptop has half as many logical processors and another kind of disk.
  Its rate is unknown until RF4 measures it.
- **P2 as a whole:** at those rates, the early-block import cost alone would come to 25 to 70 hours over 4.5 million
  blocks, before the heavier blocks of 2016 and 2017. What it would be on the laptop is unknown until RF4 measures it.""")

# Section 4.4.
rep("""- 60 hours of session time. Session time runs from the containment wait to FINISHED, and so includes every
  overhead (section 5).""",
"""- 60 hours of session time. Session time runs from the containment wait to FINISHED, and so includes every
  overhead (section 5). A session is shortened to fit the hours left, and none starts with less than 2 hours left.""")

# Section 4.5.
rep("""- The growth at every restart is measured and reported (section 6).""",
"""- The growth at every restart is measured and reported (section 6).
- **Counting restarts.** Over S sessions of two runs each, a new database is restarted 2 × S − 1 times: once as its
  first restart, which adds the 25 arena files (DEF-28), and 2 × S − 2 times after that. If a later plan continues an
  existing database, each of its 2 × S runs restarts it, and those are counted separately (section 14).""")
rep("The plan keeps the query-only run in every session, which ChatGPT accepted in its review of R2:",
    "The plan keeps the query-only run in every session, which ChatGPT accepted in its reviews of R2 and R3:")
rep("""- Session 1's target is block 1,048,575, decision point D1.
- Each later target is the last block of an archive. It is chosen so that the import should finish within 20
  hours, at the rate the previous session measured.""",
"""- Session 1's target is block 1,048,575, decision point D1. Until D1 is reached, every session's target is D1.
- After D1, once the owner has approved going on (AP6), each target is the last block of an archive, set by the
  targeting rule below.""")
rep("""- The owner decides whether to continue toward block 1,925,119 (AP6).""",
"""- The owner decides whether to continue toward block 1,925,119 (AP6).

**The targeting rule,** for sessions after D1. It is fixed now, so the same records always give the same target.

- The runner applies it, and records its inputs and the result. The evaluator computes it again.
- Its inputs are the previous session's measurements on the laptop. Geth's C5I record is used only as ratios, to show
  where the blocks get heavier. No rate from this computer is used.

1. **Base time.** Take the archives the previous session completed, leaving out its first, which may include warm-up.
   The base time is the larger of two mean times per archive: over the last 8, and over all of them.
2. **Slowing.** Divide the mean of the last 8 by the mean of the 8 before them. The slowing factor is that, or 1 if
   it is less than 1 or there are fewer than 16 such archives.
3. **Heavier blocks.** For each coming archive, divide geth's C5I seconds for it by geth's mean seconds for those last
   8 archives.
4. **Projected time** of a coming archive: the base time × the larger of the slowing factor and its heavier-blocks
   factor.
5. **Projected growth** of a coming archive: the same steps, with the growth of the data folder's allocated bytes in
   place of seconds, and geth's database growth per archive in place of geth's seconds.
6. **The target** is the furthest archive end for which both hold:
   - the projected time is at most 85% of the session's import window, its time limit less 45 minutes (section 5). In a
     24-hour session, that is 19 hours 45 minutes, about R3's 20 hours;
   - the data folder and free space measured at the session's start, with the projected growth and phase D's reserve,
     stay within the disk thresholds (section 10).
7. If no further archive fits, the session does not start. If the previous session completed fewer than 2 archives
   after its first, the rule cannot be applied, and another session needs a new plan revision.""")

# Section 5.
rep("<li>The runner checks the approval record (TR5).</li><li>It checks the tool pins, the inputs and the client.</li>",
    "<li>The runner checks the approval record (TR5).</li><li>It checks the tool pins, the inputs and the client.</li><li>It reads the laptop's network event logs for connections (section 8).</li><li>It checks that the laptop is on mains power.</li>")
rep("| C. Import run | Start-up, import, then shutdown: graceful, forced after 5 minutes |",
    "| C. Import run | The admission checks (section 10). Then start-up, import, then shutdown: graceful, forced after 5 minutes |")
rep("| D. Query-only run | Restart (start-up), the queries, then shutdown |",
    "| D. Query-only run | The power check (SC12) and the admission checks (section 10). Then restart (start-up), the queries, then shutdown |")
rep("""- The session's time limit is 24 hours, from the start of phase B to FINISHED.
- The import run is stopped at 23 hours 15 minutes into the session at the latest. That leaves 45 minutes for its
  shutdown, the query-only run and the final checks.
- At 24 hours, any node still running is force-stopped. The runner then still makes the final checks of phase E.""",
"""- The session's time limit, L, runs from the start of phase B to FINISHED. It is 24 hours, or the rest of RF4's 60
  hours if that is less. No session starts with less than 2 hours left.
- The import run is stopped at L less 45 minutes at the latest: at 23 hours 15 minutes in a 24-hour session. The 45
  minutes are for its shutdown (at most 5 minutes), the query-only run (at most 30) and phase E (10). The dry run
  times phase E's checks (TR8). If they take more than 8 minutes, a new revision makes the reserve larger first.
- At L, any node still running is force-stopped.
- Phase E always runs to its end, even past L. No node runs in it. Time past L, or past RF4's 60 hours, is an overrun:
  it is recorded, reported, and counted in RF4's hours.""")

# Section 6.
rep("""| The node's CPU time | Every 60 s | C, D |""",
"""| The node's CPU time | Every 60 s | C, D |
| The bytes and operations the node reads and writes | Every 15 s | C, D |
| The disk that holds the data folder: average time per read and per write, queue length, and bytes read and written a second | Every 15 s | B to E |
| The computer's processor use | Every 15 s | B to E |
| Connections in Windows' network event logs, since the last session or since the laptop went offline | Once | A |""")
rep("""- the computer's lowest available memory and highest commit charge.

**Not measured.**""",
"""- the computer's lowest available memory and highest commit charge.

**Disk and processor readings help tell computation from waiting for the disk** (section 3's confounder).

- They come from Windows' own performance and process counters. They need no installation and no administrator rights,
  as checked on this computer on 2026-12-15.
- They are observational. No stop condition uses them.

**Not measured.**""")

# Section 7.
rep("The .NET extract folder is set as in P1B (T2) |",
    "The .NET extract folder is set as in P1B (T2). The embedded Python's files equal the manifest recorded when it was unpacked (section 9) |")
rep("| MEASURED_TO_CAP | Stopped before its target by a limit (SC2 to SC5, SC11) or by the owner. AC1 to AC6 hold up to the stop |",
    "| MEASURED_TO_CAP | Stopped before its target by a limit (SC2 to SC5, SC11, SC12) or by the owner. AC1 to AC6 hold up to the stop. A battery stop (SC12) qualifies only if phase D's evidence was completed |")
rep("or evidence collection not completed, for example after a forced stop. The measurements are kept and labelled.",
    "or evidence collection not completed, for example after a forced stop, a refused phase-D start (section 10), or a battery stop when mains power did not return in time. The measurements are kept and labelled.")

# Section 8.
rep("""- Going online between sessions is not part of the plan. If it happens, it is recorded, and Claude reports it before
  the next session.""",
"""- **An unexpected reconnection suspends RF4,** even between sessions. No node starts until Claude has evaluated the
  event in a written record, and the owner has approved going on.
  - In phase A, the runner reads Windows' wireless and network-profile event logs for connections since the last
    session, or since the laptop went offline.
  - If a log cannot be read, the laptop's state in that period is NOT_ESTABLISHED, and RF4 is suspended in the same way.""")
rep("""- Files reach and leave the laptop only by USB stick, each time with a SHA-256 manifest checked on both sides (IC6).""",
"""- Files reach and leave the laptop only by USB stick, each time with a SHA-256 manifest checked on both sides (IC6).
- The node key, the keystore and the JWT secret stay on the laptop, and are never copied out (IC7).""")

# Section 9.
rep("""**R3 is written for E1: the owner's spare laptop,** dedicated to RF4 and offline throughout. P2 is intended to run
on the same laptop, so that RF4's figures apply to it. Both are approval AP2, recorded before RF4 begins.""",
"""**R4 is written for E1: the owner's spare laptop,** dedicated to RF4 and offline throughout. P2 is intended to run
on the same laptop. RF4's figures carry over to P2 only as far as P2's storage and other conditions match (below).
Both are approval AP2, recorded before RF4 begins.""")
rep("""**The laptop's setup, in this order:**""",
"""**Kit 1 holds only approved preparation tooling:** the embeddable Python (AP9), the manifest checker, tool-v4 with its
tests, and made-up test data. Until containment is confirmed in step 2, nothing genuine reaches the laptop: no
Nethermind file, archive, accumulator root, expected value, database or other research input. A screen on this
computer refuses kit 1 if it holds any (TR9).

**The laptop's setup, in this order:**""")
rep("""   - Kit 1 goes in by USB stick: Python (AP9), tool-v4 with its tests, and the manifest checker (TR9). Its manifest is
     checked on the laptop.
   - Tool-v4's tests run on the laptop with its Python, including the gate's tests that need the network on (TR8).
   - The setup record is made (TR10): Windows' version, the network adapters, the power options, the free space, and
     whether the system libraries Nethermind's native files need are present.""",
"""   - Kit 1 goes in by USB stick.
   - **The manifest checker is checked first, without itself.** With Windows' own `Get-FileHash`, the owner compares
     three files with SHA-256 values Claude gives in chat, not on the stick: the Python package, the checker, and kit
     1's manifest. The Python package must also match the value python.org publishes (AP9).
   - The checker then checks the rest of kit 1 against its manifest.
   - Tool-v4's tests run on the laptop with the embedded Python, including the gate's tests that need the network on
     (TR8). They never start Nethermind. Where a test needs a node, it starts tool-v4's own stand-in program.
   - The setup record is made (TR10): Windows' version, the network adapters, the power options, the page file and the
     commit limit, the exact free space, the system-library check, and the connections in the network event logs.""")
rep("""   - The gate's full check confirms containment, and its result is recorded.""",
"""   - The gate's full check confirms containment, and its result is recorded. The check for reconnections covers the
     time from then on (section 8).""")
rep("""5. **Session 1,** after AP4 and AP5.

Between sessions,""",
"""5. **A client start check,** after AP4. Nethermind is started with `--version`, then with `--help`, as in P1's
   probes, under the gate and the watcher. It imports nothing and opens no database. This shows whether the program
   and its bundled .NET start on the laptop. If it fails, RF4 pauses.
6. **Session 1,** after AP4 and AP5.

**The system-library check is preliminary evidence (TR10).**

- On this computer, it lists the libraries that Nethermind's native files name in their import tables, and the
  libraries those need in turn. On the laptop, it looks up each one by name, and records its version and whether it is
  a 64-bit file.
- A library that is present may still be the wrong version. Libraries loaded while the program runs, including some
  that .NET loads, do not appear in import tables, and the check does not see them.
- The check never shows that the client works on the laptop. Only the client start check and session 1 can give
  evidence of that.
- If a library is missing, RF4 stops there. That does not allow reconnecting, downloading, installing or running
  anything outside this procedure.

**Python** is the Windows x64 embeddable package, unzipped and not installed (AP9).

- **Version 3.15.3.** ChatGPT asked for the version to be reviewed. This computer runs Python 3.15.2, which 3.15.3
  superseded on 2026-12-08, with security and bug fixes. One fix matters to the tools: a thread join with a time limit
  could, in a rare race, wait forever (gh-161712). On Windows, Python's time-limited program calls use such joins, and
  tool-v3's launcher makes one every 4 seconds.
- **The same package on both computers.** It is unzipped on this computer too, and tool-v4's tests run under it on
  both. This computer's installed Python is not changed.
- **Pinned.** AP9 names the file, its address, its size and the SHA-256 that python.org publishes. After unpacking, the
  SHA-256 of every file in it is recorded, with the contents of its import-path file (`python315._pth`). AC3 checks
  them in every session.
- **The standard library only.** The package has no third-party modules. Tool-v3's launcher and RPC tool load
  PyCryptodome for Keccak-256, so tool-v4 needs its own (TR11).

Between sessions,""")
rep("""**P2's storage.** The laptop's internal SSD had 193 GB free. That is probably too small for P2, if Nethermind's
database comes anywhere near geth's 377 GB.

- Recommended: run RF4 on the internal SSD, and decide P2's storage from RF4's disk estimate.
- If P2 then uses an external drive, the change is a transfer limitation, recorded in P2's plan.
- Buying a drive is the owner's decision.""",
"""**P2's storage is not chosen yet.**

- RF4 first measures how Nethermind's database uses the disk: its growth in allocated bytes, its arena files, its
  growth at restarts and during shutdown, and its ratio to geth's database.
- The laptop's internal SSD had 193 GiB free (about 207 GB). That is probably too small for P2, if Nethermind's
  database comes anywhere near geth's 377 GB.
- The owner's external USB hard disk is not used for RF4's database.
- If P2 uses a different storage device from RF4, P2's plan states that as a transfer limitation, and makes a new
  performance assessment. Times measured on the laptop's SSD do not carry over to a hard disk.
- No purchase is recommended at this stage.""")
rep("| The storage device | An external USB drive for P2 may be faster or slower than the internal NVMe SSD RF4 measures, and is connected differently |",
    "| The storage device | A different drive for P2 may be much slower or faster than the internal NVMe SSD RF4 measures, above all if it is a hard disk, and may be connected differently |")
rep("""P1B's measurements and C5I's geth times come from this computer, not the laptop. RF4 uses them only as context, and
geth's times as an index of each archive's work (section 14).""",
"""P1B's measurements and C5I's geth times come from this computer, not the laptop, and from two kinds of disk (section
3). RF4 uses them only as context, and geth's times as an index of each archive's work (sections 4.5 and 14).""")

# Section 10.
rep("""| RF4's data folder on the laptop's C: drive | 120 GB | 110 GB | 15 s |
| Free space on the laptop's C: drive | Never below 50 GB | Stop below 60 GB | 15 s |
| The node's working set | 8 GB | 7 GB | 2 s |
| Available physical memory | Keep at least 1.0 GB | Stop if below 1.5 GB for 30 s | 2 s |
| Power | Mains power throughout | Stop after 60 s on battery | 15 s |
| Session time | 24 hours | <ul><li>Import stopped at 23 h 15 min.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Everything forced at 24 h</li></ul> | 1 s |
| RF4 in all | 4 sessions, 60 hours of session time | The runner refuses a fifth session, or a session that could pass 60 hours | At each start |""",
"""| RF4's data folder on the laptop's C: drive, in allocated bytes | 120 GB (120,000,000,000 bytes) | 110 GB (110,000,000,000 bytes), and the phase-D reserve (below) | 15 s |
| Free space on the laptop's C: drive | Never below 50 GB (50,000,000,000 bytes) | Stop below 60 GB (60,000,000,000 bytes), and the phase-D reserve (below) | 15 s |
| The node's working set | 8 GB (8,000,000,000 bytes) | 7 GB (7,000,000,000 bytes) | 2 s |
| Available physical memory | Keep at least 1.0 GB (1,000,000,000 bytes) | <ul><li>Stop if below 1.5 GB (1,500,000,000 bytes) for 30 s.</li><li>Critical: below 0.5 GB (500,000,000 bytes) at two samples in a row</li></ul> | 2 s |
| The computer's commit charge, as a share of its commit limit | | <ul><li>No node starts above 80%.</li><li>Stop if above 90% for 30 s.</li><li>Critical: above 95% at two samples in a row</li></ul> | 2 s |
| Power | Mains power throughout | Stop after 60 s on battery | 15 s |
| Session time, L (section 5) | 24 hours, or the rest of RF4's 60 hours if less | <ul><li>Import stopped 45 min before L: at 23 h 15 min in a 24-hour session.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Every node forced at L</li></ul> | 1 s |
| RF4 in all | 4 sessions, 60 hours of session time | The runner refuses a fifth session, and one with less than 2 hours left | At each start |""")
rep("""**Why these numbers:**

- **Disk.** The laptop's C: drive had 193 GB free when the owner checked it.
  - 120 GB for RF4's data, plus about 3 GB of inputs, leaves about 70 GB free.""",
f"""**Space is measured, not assumed.** The setup record, and phase A of every session, record the exact free bytes on
C: and the data folder's allocated bytes.

**The first restart needs room of its own.**

- In P1B, the first restart of a new database added 25 arena files of 1 GiB, {B(FIRST_RESTART)} bytes, all of them
  allocated on the disk (R4's facts record).
- That is more than the 10 GB between the thresholds and the budget. So room for it is reserved before it happens. It
  is never assumed to be small.

**Before every node start, the admission checks.** The runner measures A, the data folder's allocated bytes, and F,
the free bytes on C:. It adds two amounts:

- **R, the restart reserve:**
  - 0 for the run that creates the database;
  - {B(FIRST_RESTART)} bytes for the database's first restart;
  - {B(LATER_RESTART)} bytes, one arena file, for every later restart. In P1B, later restarts added no arena file.
- **H, the shutdown allowance:** {B(SHUTDOWN)} bytes (4 GiB), for growth between samples and during shutdown. This is
  Claude's choice, not a measurement.

The node starts only if all of these hold:

- A + R + H is at most {B(FOLDER_STOP)} bytes;
- F − R − H is at least {B(FREE_STOP)} bytes;
- at the last sample, at least 1.5 GB of physical memory was available, and the commit charge was at most 80% of its
  limit.

**During an import run, phase D's room is kept free.** At every disk sample, the runner makes the same check for the
query-only run that comes next. If that check would fail, the import stops gracefully (SC2). So the import stops at
these points, below the table's thresholds:

| Import run | Data folder passes | Free space falls below |
|---|---|---|
| In session 1, whose phase D is the first restart | {B(S1_FOLDER)} bytes | {B(S1_FREE)} bytes |
| In later sessions | {B(LATER_FOLDER)} bytes | {B(LATER_FREE)} bytes |

**A refused start changes nothing on the disk.** The database and the records stay as they are. If phase D's start is
refused, its evidence cannot be collected: AC6 fails, and the session is INCOMPLETE. If an import run's start is
refused, the session is NOT_RUN. Nothing of RF4's is deleted to make room (AP7), and no budget is raised.

**Why these numbers:**

- **Disk.** The laptop's C: drive had 193 GiB (about 207 GB) free when the owner checked it.
  - 120 GB for RF4's data, plus about 3 GB of inputs, leaves about 84 GB free.""")
rep("8 GB is about half of the laptop's 15.2 GB.", "8 GB is about half of the laptop's 15.2 GiB (16.3 GB).")
rep("""- **Time.** 24-hour sessions suit an unattended laptop. 60 hours covers the 11 to 30 hours expected at this
  computer's rates, with room for a slower laptop.""",
"""- **Commit.** Windows' commit limit is the memory plus the page file. The laptop's page file is not yet known (TR10),
  so these limits are shares, not bytes.
- **Time.** 24-hour sessions suit an unattended laptop. The 60 hours are a limit, not a forecast: the laptop's rate is
  unknown. If they run out first, RF4 ends short of the ceiling (PARTIAL).""")
rep("""  - Rises during start-ups are reported separately. They include the 25 arena files that the first restart adds
    (DEF-28), and they occur far below the thresholds.""",
"""  - Rises during start-ups are reported separately. They include the 25 arena files that the first restart adds
    (DEF-28), which the admission checks reserve room for.""")
rep("""  minus the threshold. The trigger also fires if any sample reaches the budget.""",
"""  minus the threshold. The trigger also fires if any sample reaches the budget.
- **The shutdown allowance, H,** is reassessed the same way. The trigger fires if the data folder grows by more than
  half of H between the last sample before a stop and the end of the shutdown.""")

# Section 11.
rep("| SC2 | **Disk:** a disk threshold in section 10 is passed | Graceful stop | B to E |",
    "| SC2 | **Disk:** a disk threshold in section 10 is passed, or, during an import run, phase D's room would no longer fit | Graceful stop | B to E |")
rep("| SC3b | **The computer's memory:** available physical memory below 1.5 GB for 30 s | In phase B, the node is not started and the session ends. In C and D, graceful stop. In E, recorded | B to E |",
    """| SC3b | **The computer's memory:** for 30 s, available physical memory below 1.5 GB, or commit charge above 90% of its limit | In phase B, the node is not started and the session ends. In C and D, graceful stop. In E, recorded | B to E |
| SC3c | **Critical memory pressure:** at two samples in a row, available physical memory below 0.5 GB, or commit charge above 95% of its limit | In phase B, the node is not started and the session ends. In C and D, graceful stop, forced after 60 seconds. In E, recorded | B to E |""")
rep("| SC12 | **Power:** the laptop has run on battery for 60 seconds | Graceful stop | B to E |",
    "| SC12 | **Power:** the laptop has run on battery for 60 seconds | <ul><li>Graceful stop of any node.</li><li>No node starts on battery. The next one starts only after mains power has been back for 60 seconds, and its admission checks pass.</li><li>If mains power is not back within 30 minutes, or by 40 minutes before L, no further node starts in the session. The runner still makes phase E's checks.</li><li>The session is MEASURED_TO_CAP only if phase D's evidence was completed. Otherwise it is INCOMPLETE</li></ul> | B to E |")

# Section 12.
rep("| AP1 | **This revision, R3,** by its SHA-256 | Any tool-v4 work |",
    "| AP1 | **This revision, R4,** by its SHA-256 | Any tool-v4 work |")
rep("| AP4 | **Tool-v4's pin and the session configurations,** once it is written, frozen and tested | Session 1 |",
    "| AP4 | **Tool-v4's pin, the session configurations and the client start check** (section 9), once tool-v4 is written, frozen and tested on both computers | The client start check, and session 1 |")
rep("| AP8 | **The laptop's setup:** its power options, carrying files by USB stick, and taking it offline (section 9). The owner makes these changes | Kit 1 going in |",
    "| AP8 | **The laptop's setup:** its power options, carrying files by USB stick, checking kit 1 with Windows' own `Get-FileHash`, and taking the laptop offline (section 9). The owner makes these changes | Kit 1 going in |")
rep("| AP9 | **Downloading Python 3.15.2's embeddable package for Windows** from python.org. Its exact file name, address and size are named when the approval is asked | The download |",
    "| AP9 | **Downloading Python 3.15.3's embeddable package for 64-bit Windows** from python.org: <ul><li>`python-3.15.3-embed-amd64.zip`, at https://www.python.org/ftp/python/3.15.3/python-3.15.3-embed-amd64.zip;</li><li>13,724,207 bytes;</li><li>SHA-256 7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50, as python.org's release page gives it (read 2026-12-15).</li></ul>Any other version needs its own approval | The download |")
rep("""**In E1** the only download is Python (AP9), and nothing is installed: the embeddable package is unzipped into RF4's
folder.""",
"""**In E1** the only download is Python (AP9), and nothing is installed: the embeddable package is unzipped into RF4's
folder on the laptop, and into a folder of its own on this computer for the tests.""")

# Section 13.
rep("<li>writes the session specifications</li></ul> |",
    "<li>writes the session specifications;</li><li>puts all of this in kit 2, and none of it in kit 1</li></ul> |")
rep("<li>adds the thresholds in section 10 and stop conditions SC2 to SC5, SC8, SC9, SC11 and SC12, in every phase where they apply;</li>",
    "<li>adds the thresholds in section 10 and stop conditions SC2 to SC5 (SC3c included), SC8, SC9, SC11 and SC12, in every phase where they apply;</li><li>makes the admission checks before every node start, and keeps phase D's room free during an import run (section 10);</li>")
rep("| TR3 | **The query-only run,** as part of the session (phase D), with containment and limits |",
    "| TR3 | **The query-only run,** as part of the session (phase D), with containment and limits, after the power and admission checks |")
rep("<li>applies the time rules in section 5;</li>",
    "<li>applies the time rules in section 5, including shortened sessions and overruns;</li><li>reads the network event logs in phase A, and suspends RF4 after a reconnection (section 8);</li>")
rep("<li>sets each session's continuation from the previous head, and the 20-hour targeting rule;</li>",
    "<li>sets each session's continuation from the previous head, and its target by the targeting rule (section 4.5);</li>")
rep("<li>the formulas in section 14, with the checks on the fit and their flags;</li>",
    "<li>the formulas in section 14, with the checks on the fit and their flags;</li><li>each session's target, computed again from its records (section 4.5);</li>")
rep("<li>for every change, run on this computer and again on the laptop with the laptop's Python, before Nethermind or any archive reaches the laptop;</li><li>once the laptop is offline and the inputs are in, a runner dry run on them, with no node started</li></ul> |",
    "<li>for every change, run on this computer and again on the laptop, both with the same embedded Python (section 9), before Nethermind or any archive reaches the laptop;</li><li>tests on the laptop while it is online never start Nethermind. A test that needs a node starts tool-v4's stand-in program;</li><li>the check for reconnections, tested on the laptop while it is online, must find its real connections;</li><li>once the laptop is offline and the inputs are in, a runner dry run on them, with no node started. It also times phase E's checks</li></ul> |")
rep("<li>kit 1 (Python, tool-v4, its tests), kit 2 (Nethermind, the inputs, the configurations) and each session's records;</li><li>each has a SHA-256 manifest, checked by a small checker on the receiving side as well as the sending side</li></ul> |",
    "<li>kit 1 (Python, the checker, tool-v4, its tests and made-up test data), kit 2 (Nethermind, the inputs, the configurations) and each session's records;</li><li>each has a SHA-256 manifest, checked by a small checker on the receiving side as well as the sending side. On the laptop, the checker is itself checked first with `Get-FileHash` (section 9);</li><li>a screen on this computer refuses kit 1 if it holds a file from kit 2, or any accumulator root, expected block hash or expected state root</li></ul> |")
rep("<li>Windows' version, the network adapters and their state, the power options and the free space;</li><li>whether the system libraries that Nethermind's native files import are present. The list is made from the client's files on this computer, so the client itself need not reach the laptop before it is offline</li></ul> |",
    "<li>Windows' version, the network adapters and their state, the power options, the page file and the commit limit, and the exact free bytes;</li><li>the connections in the network event logs;</li><li>the system-library check (section 9), recorded as preliminary evidence. Its list is made from the client's files on this computer, so the client itself need not reach the laptop before it is offline</li></ul> |\n| TR11 | **Code that runs under the embedded Python:** <ul><li>the files that run on the laptop use only Python's standard library;</li><li>their Keccak-256 is tool-v4's own code, tested on this computer against PyCryptodome's and against published test vectors;</li><li>the embedded Python's file manifest and import-path file are recorded when it is unpacked, on each computer</li></ul> |")

# Section 14.
rep("""  - It was measured on this computer, not the laptop. It serves as an index of each archive's work, so the fit's a
    and b include the speed difference between the two machines. That holds as long as P2 runs on the laptop.""",
"""  - It was measured on this computer, not the laptop. It serves as an index of each archive's work, so the fit's a
    and b include the differences between the two machines, their disks and the two clients. That holds as long as P2
    runs on the laptop and its internal SSD.""")
rep("""6. Also reported: the floor 550 × a, the fit's residuals, and how much of geth's time lies beyond K.""",
"""6. Also reported: the fitted intercept's part of the total, 550 × a, the fit's residuals, and how much of geth's time
   lies beyond K. The intercept a is a product of the fit. It is not an established floor on computation.""")
rep("""- a straight line fitted to the residuals, against t_G(e) or against e, has a slope more than twice its standard
  error;""",
"""- **residuals by height:** a straight line fitted to the residuals, against the archive number e, has a slope more than
  twice its standard error. R3 also fitted one against t_G(e). With an intercept in the fit, least squares makes that
  slope exactly zero, so that check could never raise a flag. It is dropped;
- **a curve:** with a t_G(e)² term added to the fit, that term's coefficient is more than twice its standard error from
  zero;
- **a later stretch held out:** the fit is made again without the last quarter of the measured archives from 16 to K,
  and at least 8 of them. It then predicts those. The flag is raised if their measured total differs from the predicted
  total by more than 20%, or if the mean of each archive's absolute error, as a share of its measured time, is more
  than 25%;
- **the simpler model disagrees:** the ratio model below and the fit give central estimates that differ by more than a
  factor of 1.5;""")
rep("""  factor is reported. In geth's record, the slowest epoch took 3,811 seconds, against at most 97 seconds before
  block 1,925,120. So this flag is expected to be raised.""",
"""  factor is reported. In geth's record, the slowest epoch took 3,811 seconds, against at most 97 seconds before
  block 1,925,120, a factor of about 39.3. So this flag is expected to be raised.""")
rep("""**A flagged model is never accepted silently.**""",
"""If RF4 measures fewer than 32 archives from 16 on, the curve and held-out checks are not made, and the fit is flagged
as untested.

**A flagged model is never accepted silently.**""")
rep("""2. O is the restart allowance: 25 arena files for the first restart, 1 for allocation granularity, plus the measured
   growth per later restart times S.""",
"""2. O is the restart allowance, for P2's S sessions, if each has two node runs as RF4's do. g is the largest growth
   measured at a later restart.
   - For a new database: 25 arena files for the first restart, 1 more for allocation granularity, and (2 × S − 2) × g.
   - If P2 continues an existing database: 1 arena file for allocation granularity, and 2 × S × g.""")

# Section 15.
rep("""- The original plan (030a1cf), R1 (e7c58bc), R2 and R3 stay as published.
- Any further change is a new revision file (R4 and so on), never an edit of a published one.""",
"""- The original plan (030a1cf), R1 (e7c58bc), R2 (922b777), R3 (f4b8042) and R4 stay as published.
- Any further change is a new revision file (R5 and so on), never an edit of a published one.""")

# Section 16.
rep("""- **Nothing reaches the network.** No live network change and no transaction.""",
"""- **The storage confounder stays open (DEF-30).** Every estimate rests on RF4's measurements from the laptop's SSD, not
  on P1B's rates. RF4 does not measure how much the hard disk slowed P1B.
- **Nothing reaches the network.** No live network change and no transaction.""")

for gone in ("R3 keeps", "R3 is written", "This revision, R3", "Nothing in R3", "in any\n  environment", "fixed overhead",
             "the floor 550", "far below the thresholds", "193 GB", "448 GB", "15.2 GB", "3.15.2's", "against t_G(e) or",
             "times S.", "20-hour targeting", "could pass 60 hours", "Buying a drive", "leaves about 70 GB"):
    assert gone not in s, gone
with open(dst, "x", encoding="utf-8", newline="\n") as f:
    f.write(s)
print("R4 written:", dst, len(s.encode("utf-8")), "bytes")
