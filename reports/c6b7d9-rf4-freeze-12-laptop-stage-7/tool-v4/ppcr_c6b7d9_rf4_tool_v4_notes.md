# C6B7D9 RF4: tool-v4 notes

Tool-v4 carries out plan R4 (SHA-256 7b6298a6…40c7) with the clarification record (SHA-256 d17b623f…0ebf). It was
written by Claude, the project's AI assistant, for the repository owner. Freeze 12 also holds work by ChatGPT, which wrote its first candidate; Claude tested and corrected it. Its tests use a stand-in node and made-up data
only. They are not evidence about Nethermind.

## Files

| File | What it does | Plan |
|---|---|---|
| `ppcr_c6b7d9_rf4_runner.py` | The command for a session, the dry run and the client start check | TR3, TR4, TR5; CL-6, CL-7, CL-10, CL-11 |
| `ppcr_c6b7d9_rf4_monitor.py` | The readings of a session, and the stop conditions they raise | TR2; CL-8 |
| `ppcr_c6b7d9_rf4_node.py` | One run of the node: start, log, stop, record | TR2 |
| `ppcr_c6b7d9_rf4_query.py` | The checks of the query-only run (AC5) | TR3 |
| `ppcr_c6b7d9_rf4_target.py` | The targeting rule | TR4; CL-9 |
| `ppcr_c6b7d9_rf4_bundle.py`, `..._bundle_files.json` | The look at the client's 596 unpacked files, and the fixed list of them (AC3) | TR3, TR6; CL-11 |
| `ppcr_c6b7d9_rf4_evaluate.py` | AC1 to AC6, the verdicts, the estimates and the margins | TR6; CL-12, CL-13 |
| `ppcr_c6b7d9_rf4_sysread.py`, `..._netevents.py` | Windows readings; the reconnection check | TR2, TR4 |
| `ppcr_c6b7d9_rf4_common.py`, `..._lib.py`, `..._keccak.py` | R4's numbers; shared code; Keccak-256 | TR11; CL-14 |
| `ppcr_c6b7d9_rf4_prepare.py`, `..._kit.py`, `..._check.py` | Kit 2's inputs; the kits, the kit-1 screen and the configuration; the checker | TR1, TR9 |
| `ppcr_c6b7d9_rf4_setup.py`, `..._pe.py`, `..._python_record.py` | The laptop's setup record, the system-library check, the embedded Python's record | TR10, TR11 |
| `ppcr_c6b7d9_rf4_approval.py` | Approval records in the form the runner checks, written from the owner's own words | TR5; CL-6 |
| `ppcr_c6b7d9_rf4_collect.py`, `..._stage.py` | Records copied with personal data replaced, the laptop's names included; the screen every published file passes | TR7 |
| `ppcr_c6b7d9_rf4_testkit.py`, `..._dummy_node.py`, `..._parts_test.py`, `..._runner_test.py`, `..._evaluate_test.py`, `..._kit_test.py` | Tests, with a made-up chain and a stand-in node | TR8 |
| `ppcr_c6b7d9_p1b_gate.py`, `ppcr_c6b7d9_pilot_netwatch.py`, `ppcr_c6b7d9_pilot_ctrlc.py`, `ppcr_c6b7d9_p1b_collect.py` | Tool-v3's gate, network watcher, Ctrl+C helper and collector, unchanged | TR2, TR7 |

## Where R4 or the clarifications leave room, and how tool-v4 reads them

- **I-1. Slowing of growth.** The data folder grows by whole 1 GiB arena files, so the 8 archives before the last 8 may show
  no growth at all. The slowing factor is then 1, and the record says so. Elsewhere, a missing or zero denominator makes a
  projection undefined, as CL-9 says.
- **I-2. Progress (SC5).** Only a higher block count is progress. A repeated line is not.
- **I-3. Gate readings (IC5, CL-1).** A violation the gate saw is a containment failure at once: an interface up, a route or a
  DNS server on it, a changed transmit counter, a reply. Nothing clears it. This is stricter than P1B, where a passing second
  reading did. A reading that could not be made is missing evidence, not a failure. It is tried again 0.25 seconds later, so
  that a session can go on, but AC1 still counts the first one as missing (CL-1). Phase E's final check is also tried twice, and
  counts if the second one passes. A failure whose text is neither a known violation nor a known "could not be made" proves
  nothing: the node is stopped at once with containment's 30-second limit, because it may be a violation, no other node
  starts, and the evidence is NOT_ESTABLISHED until it is explained. While a node runs, 30 seconds without a gate reading stop
  it gracefully. In AC1, a pause of more than 10 seconds between readings is missing evidence. The same goes for the
  network watcher: if it is silent for 30 seconds or ends, the node is stopped gracefully, and no other node starts.
- **I-4. After the import's last block,** the node gets up to 5 minutes to answer JSON-RPC once, so that its head is read,
  before it is stopped.
- **I-5. Ctrl+C** once stops the import, and phase D still runs. Twice ends the session.
- **I-6. Starting a node.** A disk limit refuses a start at once. Low memory may take up to 5 minutes to pass, and mains
  power up to 30.
- **I-7. After SC6,** an import error or a node that exits by itself, the session ends without phase D. The database stays as
  it was, for evaluation. A node that exits by itself makes the session INCOMPLETE, because R4's table names no other
  verdict for it.
- **I-8. A stop before the first archive end** leaves AC5 nothing to check. The session's notes say so.
- **I-9. Missing readings (CL-8).** The disk's 30 seconds run from the first scheduled reading that failed, which is recorded. If
  not even a failure comes back, they run from when the next reading was due. So a stop comes at most 45 seconds after the
  last good reading. The node's own memory is judged the same way, apart from the computer's, and afresh for each node.
- **I-10. Rounding.** Differences below one part in a billion of the data count as rounding error in the fit's checks.
- **I-11. Sleep (SC9).** A pause of more than 90 seconds in the gate's 2-second loop is treated as a sleeping computer, and ends
  the session. It is evidence of a pause, not proof of sleep. The evaluator calls it sleep only if Windows logged a sleep or a
  resume at that time; otherwise the cause is NOT_ESTABLISHED. Shorter pauses show as gaps in the gate's readings.
- **I-12. A session that ends without its record,** after a closed window, a power cut or a crash, counts as one of the four.
  Its hours run from phase B to its last written file, an observed estimate that may be a little short. Its verdict is INCOMPLETE, or INVALID if containment had failed, or
  NOT_RUN if no import had started. Nothing it measured is used. The next session needs an approval that names its first
  block and Claude's written evaluation, by its SHA-256. If the head is known, the first block is always the one after it.
- **I-13. A node that Windows refuses to start** is not a node run, and leaves nothing behind. For an import, the session is
  NOT_RUN. For phase D, it is INCOMPLETE. In the client start check, the probe fails.
- **I-14. Going on after a suspension for a reconnection** (R4, section 8). The approval names Claude's written evaluation by
  its SHA-256, and the time up to which it covers the network logs. The runner reads the logs from that time on.
- **I-15. A watcher finding ends RF4** (SC1), whether the connection succeeded or not: the runner refuses every later
  session. Four things are recorded apart: containmentFailed (a violation or a connection that was made), watcherFinding (an
  attempt is a finding about the client, and leaves the session INCOMPLETE), containmentEvidenceComplete, and
  executionSuspended, with its reason. "RF4 has ended" follows a failure or a finding. "Review" follows missing evidence: the
  next session or start check needs an approval that names Claude's written evaluation of that very run: its folder, its record's
  SHA-256 if it left one, the reason and the decision it supports (F9-02). It holds once a run
  has used up its approval, even if no program started, and also after a run that left no record. A start check refused before
  that needs none, unless the gate reported a failure that is not explained. The runner takes them from the evaluator's own rule for AC1, so the two
  cannot disagree. Going on after a finding would need a new decision by the owner.
- **I-16. A fault in the runner itself** stops the node gracefully, and the final checks are still made. Shorter limits for a
  forced stop, such as containment's 30 seconds, still apply meanwhile. The session is
  INCOMPLETE, and nothing it measured is used.
- **I-17. The client start check's approval** is used up when the first probe is about to start (CL-11). A start check that is
  refused before that can be repeated with the same record. Until a node has run, every session needs a start check that
  passed both probes, with the same plan, tools, client and configuration, whole containment evidence, the client's unpacked files
  shown whole after it (I-24), and an unchanged record. After that, the probes are not repeated against RF4's database. The client must still be the same. If the tools or the
  configuration changed, the approval must name Claude's written assessment of whether the check still holds.
- **I-18. More in the setup record than TR10 lists:** whether Windows waits to restart, the state of Smart App Control, the
  antivirus programs, the encryption of C: and the regional format. Phase A records the first two again. No rule of R4
  uses any of them.
- **I-19. The estimates (R4, section 14).** A restart's growth is measured over an import run's start-up, and over the whole of
  a query-only run. "The same is done", for private bytes, commit and the computer's commit charge, means the same formula.
  The figure for continuing RF4's database uses the same number of sessions as a new one. The ratio model adds three parts: the
  import time up to archive K that counts as measured; the ratio times geth's seconds for the archives up to K that it leaves
  out; and the ratio times geth's seconds beyond K. Each import run's first archive stays in the measured part, as R4 says. A
  stretch that spans a gap, and a session that is not used, do not. The evaluation lists every second of import time: observed,
  counted as measured, left out and why, and the exact sums behind the ratio.
- **I-20. A last check before every start.** The program is created suspended and put in the job object that ends it with the
  runner. Only then are the disk, memory, the power source and, last, the gate read again. Every one of them must be read now and
  be good: an earlier reading never stands in for one that fails. The gate must have passed; one that could not be made is tried
  once more after 0.25 seconds. After any battery use, mains power must have been back for 60 seconds. The watcher, Ctrl+C and
  the deadline are checked as well. Otherwise the program is ended without having run. A disk limit, or a disk that cannot be
  read, refuses the start. For the gate, memory and power, the runner goes back to waiting, needs new good readings, and makes
  every check again, at most five times; a probe of the client start check fails instead. Each last check is recorded as an
  event. In AC1, a program that ran without a passing gate check of its own, at most 10 seconds before, makes the evidence
  incomplete. What is left is the moment between the gate's reading and the program's first instruction.
- **I-21. A head past the target (SC8),** whether the progress lines, JSON-RPC or the query-only run shows it, is a finding, and
  makes the session INCOMPLETE unless a verdict that comes first applies.
- **I-22. Which measurements are used.** None from a session whose records are missing without a reason or contradict each other (I-25). An INCOMPLETE session's measurements are
  used (R4, section 7), also when evidence was never collected and its own record says why: phase D that did not run or did not finish, a node that exited by itself, a final gate
  check that could not be made (`notCollected`). None from a session that is INVALID, that ended without its record, or that the runner's
  own fault ended. None from one whose AC2 or AC3 is not established (I-24). None, either, from one that is IMPORT_REJECTED or VALIDITY_FAILED: what those measured is listed apart, and
  using it would need a methodological evaluation first. None from an archive that spans a gap, or whose two ends give no time above zero. The arena files such a
  session's restarts added still count as part of every later size, so every session that can be read goes into the estimates and the margins; one that cannot is named there, and so is a restart whose growth was not measured. What was seen at each stop and resume (R4, section 4.6) and each target computed again (CL-9) need whole records on both sides: otherwise the entry says not established, or not made. A session in which no program ran is passed over. Without a time fit, totals that need a number of sessions
  are not given.

- **I-23. Phase B's wait (R4, sections 5 and 8; IC5).** The laptop must be offline before a session: phase B checks that, and does
  not set it up. So the wait is part of containment from its first gate reading on:
  - a violation, or a transmit counter that differs from the first reading's, is a containment failure. Nothing starts, nothing
    clears it, and RF4 ends. P1B let the count start again, because there the owner switched the adapters off during the wait;
  - a failure that is not explained refuses the run, for review;
  - a reading that could not be made is missing evidence (CL-1). The wait goes on, and five passes in a row are needed again. A
    session may then start, but can only be INCOMPLETE, and its log says so. A client start check does not start, because a
    session may follow only one with whole evidence. Its approval is not used up, and it can be started again;
  - AC1 reads the wait's own record, and counts a pause of more than 10 seconds between the wait and the checks that follow it.
  A laptop that was online is normally caught earlier, in phase A, by Windows' network logs. Then no approval is used up, and
  R4's rule for a reconnection applies (I-14).

- **I-24. The client's own files (AC3; CL-11; F10-01).** At its first start, .NET unpacks 596 files from `nethermind.exe` into RF4's own
  folder, and the program runs from them. "P1's bundle manifest" is the list of those files. It is a file of tool-v4, with its
  SHA-256 fixed in the code, and it names the executable and the folder it belongs to. The 31 files of the zip are a separate list, and
  are checked as well. These rules were fixed before session 1:
  - **When:** in phase A and again in phase E, of every session, client start check and dry run, after a forced stop too. What was
    found is kept, file by file, and the evaluator judges it again.
  - **Before a session,** every one of the 596 files must be there and right, and nothing else. Otherwise it is refused, and its approval
    stays unused. Only before the client start check or a dry run may there be none at all.
  - **In the zip folder** the only extra directory allowed is an empty top-level `keystore/`. Count immediate entries without recording their names or reading their contents (IC7). A nonzero count, a link or a failure to count means NOT_ESTABLISHED. Never recurse there.
  - **In the extracted bundle the one addition allowed** is `log.txt` directly in the program's folder: Nethermind's own startup log, which it wrote in every run of P1 and
    P1B. It is recorded with its size and SHA-256. Nothing else ever appeared there.
  - **A file that was changed or is missing** after a session makes AC3 fail: the session is INVALID, and nothing it measured is used.
  - **Anything else unexpected** (a file, a folder, a link, also in the folder of the zip's files), a folder that cannot be listed, a file that
    cannot be read, no look at all, or records that contradict each other do not prove a change. AC3 is then not established: the
    session is INCOMPLETE, and, unlike other INCOMPLETE sessions, nothing it measured is used, because it is not shown what ran. The same
    holds for AC2 if a check of the inputs is missing.
  - **In both cases** the ledger says so, and the next session or start check waits for an approval that names Claude's written
    evaluation of that run. The database and all records are kept. Nothing is repaired, deleted, unpacked again or retried.
  - **A client start check** passes only if its files are whole afterwards.

## Known risks

- **The 5-minute forced stop.** In P1, Nethermind took 2.6, 26.1 and 43.0 seconds to shut down as its database grew. RF4
  records every shutdown. If one comes near 5 minutes, the limit needs a plan revision before the next session.
- **Stopping partway through an import** was never done in P1 or P1B. Session 1 is the first time (Q4).
- **The Visual C++ runtime.** Nethermind's database library needs `msvcp140.dll`, `vcruntime140.dll` and
  `vcruntime140_1.dll`, which come from a Microsoft package that not every Windows has. The setup record checks for them.
  If one is missing, RF4 stops there until a new approval (R4, section 9).
- **Smart App Control.** `nethermind.exe` and its native libraries, such as `rocksdb.dll`, carry no signature. If this feature
  of Windows 11 is on, Windows may block them, above all offline, where it cannot ask Microsoft's service about them. It is
  off on the owner's PC, so P1 and P1B show nothing about it. The setup record reads its state on the laptop. If it is not
  off, RF4 stops there until the owner has decided what to do.
- **The real gate with the real watcher and Nethermind together** runs first in the dry run and the client start check on
  the laptop.

## How to run the tests

From the tool folder's parent, with the embedded Python, so that both computers run the same files:

    python\python.exe -I tool-v4\ppcr_c6b7d9_rf4_parts_test.py --out results\parts_test.json
    python\python.exe -I tool-v4\ppcr_c6b7d9_rf4_kit_test.py --out results\kit_test.json
    python\python.exe -I tool-v4\ppcr_c6b7d9_rf4_runner_test.py --out results\runner_test.json
    python\python.exe -I tool-v4\ppcr_c6b7d9_rf4_evaluate_test.py --out results\evaluate_test.json

Where PyCryptodome is installed, `ppcr_c6b7d9_rf4_parts_test.py` also compares Keccak-256 with it.

- **I-25. Evidence required for acceptance (TR6, IC6).** A session can be MEASURED or MEASURED_TO_CAP only on the recorded evidence.
  Compare the two run records with the session summary and query results. Recompute every import archive crossing from the first
  progress sample at or above its end. Require an answer for every archive due at the queried head. Check both program listings
  and the exact file sizes and hashes in RECORDS_MANIFEST.json. Require start and end watcher lines, the gate wait, initial counters,
  gate, memory, disk, power, progress, containment and final events, and the import and query events required in judge().
  Preserve established failures in verdict order. Leave unreadable evidence unestablished and continue with other sessions.
  Strict test mode exercises the real evidence requirements with a synthetic client. It confers no production approval.
  A test manifest is saved by relative name beside each test listing. It is never a production reference.

  Field inventory from the evaluator follows. A trailing ! also disallows null. Other fields must exist even when null.
  Expand the phase A inventory over inputs, client, expected and python, and phase E over inputs, client and expected.
  Both programFiles observations require the recomputed report including status, counts, differences, missing and unexpected files,
  errors, log metadata, executable, reasons and the phase-specific listing reference.

```python
NEEDED = """Status! Mode! TestMode Folder! LimitSeconds! Limits! Identity.plan! Identity.clarifications! Identity.tools! Identity.configuration! Identity.client! Approval.approval!
    Approval.sha256! Approval.session! Phases.A.startEpoch! Phases.B.startEpoch! Phases.C.startEpoch! Phases.D.startEpoch! Phases.E.startEpoch! PhaseA.networkEvents.status! PhaseA.power.mains!
    Containment.established! Containment.base! Containment.readingsNotMade! Breach GateFailureUnexplained WatcherFinding Paused Conditions! BudgetBreaches! OwnerStops! Time.sessionSeconds!
    PhaseE.gate.passed! PhaseE.gate.failures! PhaseE.gate.hardwareCounters! PhaseE.countersChanged! PhaseE.powerEvents.events! PhaseE.seconds!
    Import.stop.ids! Import.stop.also! Import.stop.requested! Import.firstBlock! Import.target! Import.lastBlock! Import.importDone Import.importError Import.exitCode! Import.stop Import.forced Import.problems! Import.headAfterImport
    Query.head! Query.archiveEnds! Query.status! Query.complete! Query.failures! Query.exitCode! Query.stop Query.stop.ids! Query.stop.requested! Query.forced""".split()
NEEDED_REAL = ["PhaseA.tools.sha256!", "Watcher.started!", "Watcher.status!", "Watcher.readings!", "Watcher.errors!", "Watcher.maxGap!"] \
    + ["PhaseA.%s.%s!" % (k, x) for k in ("inputs", "client", "expected", "python") for x in ("files", "problems", "sha256")] \
    + ["PhaseE.%s.%s!" % (k, x) for k in ("inputs", "client", "expected") for x in ("files", "problems", "unchanged")] \
    + ["Phase%s.programFiles.%s!" % (p, x) for p in "AE" for x in ("status", "executable", "manifestSha256", "listing.file", "listing.sha256")]
NEEDED_RUN = {"import": """firstBlock! target! startEpoch! exitEpoch! exitCode! firstProgress! lastProgress! lastBlock! importDone importError archiveEnds! stop forced problems! bundleExtractDir!""".split(),
              "query": "startEpoch! exitEpoch! exitCode! stop forced problems! bundleExtractDir! rpcUpSeconds!".split()}
NEEDED_QUERY = "head! status! complete! failures! archiveEnds!".split()
```
