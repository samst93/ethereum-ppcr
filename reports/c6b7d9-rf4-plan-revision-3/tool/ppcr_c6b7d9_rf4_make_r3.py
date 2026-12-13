"""Make RF4 plan revision R3 (the owner's spare laptop, E1) from R2 by exact, asserted replacements.

Usage: python -I ppcr_c6b7d9_rf4_make_r3.py <R2 file> <R3 file>
"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, "rb").read().decode("utf-8")


def rep(old, new):
    global s
    n = s.count(old)
    assert n == 1, ("expected exactly one match", n, old[:90])
    s = s.replace(old, new)


# Header.
rep("""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R2

- **Date:** 2026-12-13.
- **Status:** REVISED (R2). NOT APPROVED. NOT STARTED.
  - R2 replaces the original plan and revision R1 for any execution.
  - Both stay as published:
    - the original plan, `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit 030a1cf, SHA-256
      09852b3d…430b;
    - R1, `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md`, in commit e7c58bc, SHA-256 0869d188…eaed.
  - Nothing in R2 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.""",
"""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R3

- **Date:** 2026-12-13.
- **Status:** REVISED (R3), written for the owner's spare laptop (environment E1). NOT APPROVED. NOT STARTED.
  - R3 replaces the original plan, R1 and R2 for any execution. All three stay as they are:
    - the original plan, `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit 030a1cf, SHA-256
      09852b3d…430b;
    - R1, `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md`, in commit e7c58bc, SHA-256 0869d188…eaed;
    - R2, `reports/c6b7d9-rf4-plan-revision-2/ppcr_c6b7d9_rf4_plan_r2.md`, SHA-256 4aa18adc…c854, with ChatGPT's
      review of it in `ppcr_c6b7d9_rf4_r2_review.md` in the same folder.
  - Nothing in R3 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.""")
rep("""- **Why R2 exists:** ChatGPT found that R1 makes the six required changes at the documentation level. It pointed out
  three remaining inconsistencies and several qualifications (2026-12-13).
  - `ppcr_c6b7d9_rf4_revision_2.md` lists each, and where R2 deals with it.
  - R1's own changes are listed in `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_revision_1.md`.""",
"""- **Why R3 exists:**
  - ChatGPT accepted R2 at its research-design scope, with five clarifications, CL-1 to CL-5. R3 writes them into
    the plan itself.
  - R2 was written for this computer (E3). The owner has a spare laptop, and asked for the plan to be revised to run
    there (E1), as R2's section 9 foresaw. The owner has not yet approved the laptop as RF4's environment (AP2).
  - `ppcr_c6b7d9_rf4_revision_3.md` lists every change, and where R3 makes it.""")

# Section 1.
rep("""RF4 measures Nethermind 2.3.0's era import over a bounded range, inside the same
containment as P1B.""",
"""RF4 measures Nethermind 2.3.0's era import over a bounded range, on a dedicated
offline laptop, with the same containment checks as P1B.""")

# Section 2.
rep("R2 keeps three kinds of numbers apart", "R3 keeps three kinds of numbers apart")

# Section 3.
rep("| This computer | 15.7 GiB of memory, 24 logical processors. 3.2 GB of memory was available at the time of reading, in normal use. D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |",
    "| This computer, where P1B and C5I ran | 15.7 GiB of memory, 24 logical processors. 3.2 GB of memory was available at the time of reading, in normal use. D: has 1.14 TB free of 2.0 TB | VERIFIED (2026-12-13) |\n"
    "| The spare laptop (E1) | Windows 11 Home 64-bit, version 10.0.26100. 15.2 GB of memory. AMD Ryzen 5 7535HS, 12 logical processors. A 512 GB Samsung NVMe SSD, its C: drive with 193 GB free of 448 GB. No Python. Its network adapters are not yet recorded; the setup record will list them (TR10) | REPORTED (the owner's read-only check on the laptop, 2026-12-13) |")
rep("""- **Blocks 1 to 1,925,119:** 11 to 30 hours of import at the rates seen so far (18 to 50 blocks a second). Heavier
  blocks may be slower.""",
"""- **Blocks 1 to 1,925,119:** 11 to 30 hours of import at the rates seen so far on this computer (18 to 50 blocks a
  second). Heavier blocks may be slower. The laptop has half as many logical processors; its rate is unknown until
  RF4 measures it.""")
rep("""  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.""",
"""  the heavier blocks of 2016 and 2017. P2 is therefore likely to take several days of computation, in any
  environment.
- **P2's disk:** the laptop's internal SSD is probably too small for P2, if Nethermind's database comes anywhere near
  geth's 377 GB (section 9).""")

# Section 4.1.
rep("""Genuine era1 archives 0 to 234 (blocks 0 to 1,925,119), copied from the 550 that C6B7D8 verified to a new folder,
`D:\\PPCR_C6B7D9_RF4`. Every copy is checked against C6B7D8's pins (IC6).""",
"""Genuine era1 archives 0 to 234 (blocks 0 to 1,925,119), copied from the 550 that C6B7D8 verified, by USB stick, to
a new folder on the laptop's internal SSD, `C:\\PPCR_C6B7D9_RF4`. That folder lies outside any folder OneDrive
synchronizes. Every copy is checked against C6B7D8's pins on this computer before it leaves, and on the laptop after
it arrives (IC6).""")

# Section 4.3.
rep("""- the default arena file size, as in C0 and P1.""",
"""- the default arena file size, as in C0 and P1;
- the data folder on the laptop's internal SSD (section 4.1);
- Nethermind itself: P1's verified Windows release, carried over as P1's verified zip, extracted on the laptop, and
  checked there against P1's bundle manifest (AC3).""")

# Section 4.4.
rep("""- five sessions;
- 40 hours of session time.""",
"""- four sessions;
- 60 hours of session time.""")

# Section 4.5.
rep("save a restart. R2 keeps the query-only run in every session:",
    "save a restart. The plan keeps the query-only run in every session, which ChatGPT accepted in its review of R2:")
rep("""- Session 1's target is block 524,287.
- Each later target is the last block of an archive. It is chosen so that the import should finish within 6
  hours, at the rate the previous session measured.""",
"""- Session 1's target is block 1,048,575, decision point D1.
- Each later target is the last block of an archive. It is chosen so that the import should finish within 20
  hours, at the rate the previous session measured.""")

# Section 5.
rep("<li>No node runs, and the network may still be on</li>", "<li>No node runs</li>")
rep("| B. Containment wait | The gate establishes containment, as in P1B-2. The watcher starts as soon as it holds |",
    "| B. Containment wait | The gate confirms the containment the laptop's setup established (section 9), as in P1B-2. The watcher starts as soon as it holds |")
rep("""- The session's time limit is 8 hours, from the start of phase B to FINISHED.
- The import run is stopped at 7 hours 15 minutes into the session at the latest. That leaves 45 minutes for its
  shutdown, the query-only run and the final checks.
- At 8 hours, any node still running is force-stopped.""",
"""- The session's time limit is 24 hours, from the start of phase B to FINISHED.
- The import run is stopped at 23 hours 15 minutes into the session at the latest. That leaves 45 minutes for its
  shutdown, the query-only run and the final checks.
- At 24 hours, any node still running is force-stopped.""")
rep("**The network.** The owner keeps the network off from phase B until the runner prints FINISHED.",
    "**The network.** The laptop stays offline for the whole of RF4, from its setup (section 9) until the last records\nare out. Phase B checks this; it does not set it up.")

# Section 6.
rep("| Free space on D: | Every 15 s | B to E |",
    "| Free space on the laptop's C: drive | Every 15 s | B to E |\n| The laptop's power source, mains or battery | Every 15 s | B to E |")

# Section 7.
rep("""- If the final gate reading is missing, containment for the end of the session is NOT_ESTABLISHED, and the session
  is INCOMPLETE. It is not a containment failure unless a check actually failed.""",
"""- **Missing containment evidence (CL-1).** A missing or unreadable gate reading, transmit-counter reading or
  watcher record prevents a CONTAINED verdict for the period it should cover. That period is NOT_ESTABLISHED, never
  an observed violation, and the session is INCOMPLETE. Only a check that actually failed is a containment failure
  under IC5.""")
rep("The client executable's SHA-256 equals P1's (e0ebb5a5…323a). The .NET extract folder is set as in P1B (T2) |",
    "The client executable's SHA-256 equals P1's (e0ebb5a5…323a), and every extracted client file equals P1's bundle manifest. The .NET extract folder is set as in P1B (T2) |")

# Section 8.
rep("""**The computer stays offline from phase B until FINISHED.**

- Turning the network on before FINISHED is a containment failure under IC5.
- To go online early, the owner first stops the session (Ctrl+C), and waits for FINISHED.""",
"""**The laptop stays offline throughout RF4.**

- It goes offline before Nethermind or any archive reaches it, and stays offline between sessions (section 9).
- Turning a network adapter on during a session is a containment failure under IC5.
- Going online between sessions is not part of the plan. If it happens, it is recorded, and Claude reports it before
  the next session.
- Files reach and leave the laptop only by USB stick, each time with a SHA-256 manifest checked on both sides (IC6).""")

# Section 9.
rep("""**P2's intended environment is decided first.** It is approval AP2, recorded before RF4 begins.

- RF4 should run in the environment chosen for P2.
- E3, this computer with every network adapter off, is feasible for RF4 now:
  - it needs no installation or download;
  - its procedure and tools were tested in P1B;
  - each session takes the computer offline for up to 8 hours, for example overnight.
- For P2, E3 would mean days offline, or a long series of sessions (section 3).
- E1 (a spare computer) and E2 (a Linux virtual machine) remain possible. E2 needs a hypervisor installed and three
  downloads, each approved first (P1B plan, section 4).""",
"""**R3 is written for E1: the owner's spare laptop,** dedicated to RF4 and offline throughout. P2 is intended to run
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
- Buying a drive is the owner's decision.""")
rep("| Background load | E3 is the owner's everyday computer, with other programs and antivirus scanning |",
    "| Background load | The laptop runs only RF4, but Windows' own services and antivirus scanning still run. On this computer (E3), other programs would run too |")
rep("| The session structure | The number of restarts and their overheads depend on the session length P2 uses |",
    "| The session structure | The number of restarts and their overheads depend on the session length P2 uses |\n| The storage device | An external USB drive for P2 may be faster or slower than the internal NVMe SSD RF4 measures, and is connected differently |")
rep("Even in the same environment, P2's later blocks lie outside RF4's range (section 1).",
    """Even in the same environment, P2's later blocks lie outside RF4's range (section 1).

P1B's measurements and C5I's geth times come from this computer, not the laptop. RF4 uses them only as context, and
geth's times as an index of each archive's work (section 14).""")

# Section 10.
rep("""| RF4's data folder on D: | 150 GB | 140 GB | 15 s |
| Free space on D: | Never below 300 GB | Stop below 310 GB | 15 s |""",
"""| RF4's data folder on the laptop's C: drive | 120 GB | 110 GB | 15 s |
| Free space on the laptop's C: drive | Never below 50 GB | Stop below 60 GB | 15 s |""")
rep("""| Session time, which is the owner's offline window | 8 hours | <ul><li>Import stopped at 7 h 15 min.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Everything forced at 8 h</li></ul> | 1 s |
| RF4 in all | 5 sessions, 40 hours of session time | The runner refuses a sixth session, or a session that could pass 40 hours | At each start |""",
"""| Power | Mains power throughout | Stop after 60 s on battery | 15 s |
| Session time | 24 hours | <ul><li>Import stopped at 23 h 15 min.</li><li>Query-only run stopped at 25 min, forced at 30.</li><li>Everything forced at 24 h</li></ul> | 1 s |
| RF4 in all | 4 sessions, 60 hours of session time | The runner refuses a fifth session, or a session that could pass 60 hours | At each start |""")
rep("| Inputs on D: | 2.36 GB (archives 0 to 234) and the accumulator file | | |",
    "| Inputs on the laptop | About 3 GB: archives 0 to 234 (2.36 GB), the accumulator file, Nethermind, Python and the tools | | |")
rep("""- Geth's archive database at block 1,925,119 was 27.6 GB. The 150 GB budget leaves room for a larger Nethermind
  database, 1 GiB arena allocation, and the 25 GiB that the first restart adds.
- 8 GB is half of physical memory. P1B's sampled peak was 1.37 GB; geth's, up to block 1,925,119, was 1.79 GB.""",
"""- **Disk.** The laptop's C: drive had 193 GB free when the owner checked it.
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
  database. Stopping early avoids that.""")
rep("""**The margins are reassessed from RF4's own observations.** After each session, the evaluation reports:

- the largest rise between two consecutive samples, for the data folder and for the node's working set;
- how far each stop went past its threshold, if one was reached.

If a rise is more than half of its margin, or a stop went past its budget, Claude proposes new thresholds in a new
revision. It needs the owner's approval before the next session. No tool changes a threshold while it runs.""",
"""**The margins are reassessed from RF4's own observations (CL-4).** The comparison applies to two series:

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
- **No tool changes a threshold while it runs.**""")

# Section 11.
rep("| SC11 | **The query-only run reaches 25 minutes** | Graceful stop; forced at 30 | D |",
    "| SC11 | **The query-only run reaches 25 minutes** | Graceful stop; forced at 30 | D |\n| SC12 | **Power:** the laptop has run on battery for 60 seconds | Graceful stop | B to E |")

# Section 12.
rep("| AP1 | **This revision, R2,** by its SHA-256 | Any tool-v4 work |",
    "| AP1 | **This revision, R3,** by its SHA-256 | Any tool-v4 work |")
rep("| AP2 | **P2's intended environment, and RF4's environment** (section 9) | Any tool-v4 work |",
    "| AP2 | **The spare laptop as RF4's environment (E1), and as the one intended for P2** (section 9) | Any tool-v4 work |")
rep("""| AP7 | **RF4's database afterwards.** It is kept by default, until P2's plan decides whether P2 may continue from it | Any deletion |

**In E3** there are no downloads, installations, purchases or settings changes. The owner turns the network off and
on.""",
"""| AP7 | **RF4's database afterwards.** It is kept by default, until P2's plan decides whether P2 may continue from it | Any deletion |
| AP8 | **The laptop's setup:** its power options, carrying files by USB stick, and taking it offline (section 9). The owner makes these changes | Kit 1 going in |
| AP9 | **Downloading Python 3.15.2's embeddable package for Windows** from python.org. Its exact file name, address and size are named when the approval is asked | The download |

**In E1** the only download is Python (AP9), and nothing is installed: the embeddable package is unzipped into RF4's
folder. The owner changes the laptop's power options and takes it offline. Nothing is bought.""")

# Section 13.
rep("<li>adds the thresholds in section 10 and stop conditions SC2 to SC5, SC8, SC9 and SC11, in every phase where they apply;</li>",
    "<li>adds the thresholds in section 10 and stop conditions SC2 to SC5, SC8, SC9, SC11 and SC12, in every phase where they apply;</li>")
rep("<li>sets each session's continuation from the previous head, and the 6-hour targeting rule;</li>",
    "<li>sets each session's continuation from the previous head, and the 20-hour targeting rule;</li>")
rep("| TR7 | **Collection:** tool-v3's collect tool, unchanged. Records leave with personal data replaced (T4) |",
    "| TR7 | **Collection:** <ul><li>tool-v3's collect tool, extended to replace the laptop's home folder, user name and computer name, given to it as parameters, as well as this computer's;</li><li>the staging screen refuses the laptop's names too.</li></ul>Records leave with personal data replaced (T4) |")
rep("| TR8 | **Tests:** for every change, run offline, and a runner dry run on the real inputs with no node started |",
    """| TR8 | **Tests:** <ul><li>for every change, run on this computer and again on the laptop with the laptop's Python, before Nethermind or any archive reaches the laptop;</li><li>once the laptop is offline and the inputs are in, a runner dry run on them, with no node started</li></ul> |
| TR9 | **The transfer kits:** <ul><li>kit 1 (Python, tool-v4, its tests), kit 2 (Nethermind, the inputs, the configurations) and each session's records;</li><li>each has a SHA-256 manifest, checked by a small checker on the receiving side as well as the sending side</li></ul> |
| TR10 | **The laptop's setup record:** <ul><li>Windows' version, the network adapters and their state, the power options and the free space;</li><li>whether the system libraries that Nethermind's native files import are present. The list is made from the client's files on this computer, so the client itself need not reach the laptop before it is offline</li></ul> |""")

# Section 14.
rep("""- **t_G(e):** geth's import seconds for archive e, from C5I's record.
  - Epoch 299 takes the mean of epochs 298 and 300.""",
"""- **t_G(e):** geth's import seconds for archive e, from C5I's record.
  - It was measured on this computer, not the laptop. It serves as an index of each archive's work, so the fit's a
    and b include the speed difference between the two machines. That holds as long as P2 runs on the laptop.
  - Epoch 299 takes the mean of epochs 298 and 300.""")
rep("""**The fit is checked before it is used.** A least-squares fit to light blocks may predict heavy ones badly. The
evaluator flags the model if any of these hold, and reports the flag beside every estimate built on it:""",
"""**The fit is checked before it is used.** A least-squares fit to light blocks may predict heavy ones badly. These
checks are exploratory diagnostics. Their thresholds are not validated statistical bounds (CL-3). The evaluator
flags the model if any of these hold, and reports the flag beside every estimate built on it:""")
rep("""  block 1,925,120. So this flag is expected to be raised.""",
"""  block 1,925,120. So this flag is expected to be raised. It is shown beside every time estimate built on the fit,
  in every report.""")

# Section 15.
rep("They stay on D: and leave through the collect tool, with personal data replaced (T4).",
    "They stay on the laptop. They leave by USB stick, with a SHA-256 manifest checked on both sides, and are collected\non this computer, with personal data replaced (T4).")
rep("""- The original plan (030a1cf), R1 (e7c58bc) and R2 stay as published.
- Any further change is a new revision file (R3 and so on), never an edit of a published one.""",
"""- The original plan (030a1cf), R1 (e7c58bc), R2 and R3 stay as published.
- Any further change is a new revision file (R4 and so on), never an edit of a published one.""")

# Section 16.
rep("""- **Nothing reaches the network.** No live network change and no transaction.""",
"""- **RF4's conclusions (CL-5).** RF4's report concludes only on measured resource behaviour, and on planning
  estimates labelled as section 2 requires. Beyond Q5's validity check, it draws no conclusion about correctness,
  consensus, authorization or eligibility.
- **Independence.** The laptop is still the owner's computer, so it is not an independent computing environment
  (DEF-09).
- **Nothing reaches the network.** No live network change and no transaction.""")

for gone in ("R2 keeps", "This revision, R2", "8 hours", "40 hours", "6-hour", "five sessions", "D:\\\\PPCR", "Inputs on D:"):
    assert gone not in s, gone
with open(dst, "x", encoding="utf-8", newline="\n") as f:
    f.write(s)
print("R3 written:", dst, len(s.encode("utf-8")), "bytes")
