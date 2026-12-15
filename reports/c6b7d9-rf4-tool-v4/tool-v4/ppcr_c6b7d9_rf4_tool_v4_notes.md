# C6B7D9 RF4: tool-v4 notes

Tool-v4 carries out plan R4 (SHA-256 7b6298a6…40c7) with the clarification record (SHA-256 d17b623f…0ebf). It was
written by Claude, the project's AI assistant, for the repository owner. Its tests use a stand-in node and made-up data
only. They are not evidence about Nethermind.

## Files

| File | What it does | Plan |
|---|---|---|
| `ppcr_c6b7d9_rf4_runner.py` | The command for a session, the dry run and the client start check | TR3, TR4, TR5; CL-6, CL-7, CL-10, CL-11 |
| `ppcr_c6b7d9_rf4_monitor.py` | The readings of a session, and the stop conditions they raise | TR2; CL-8 |
| `ppcr_c6b7d9_rf4_node.py` | One run of the node: start, log, stop, record | TR2 |
| `ppcr_c6b7d9_rf4_query.py` | The checks of the query-only run (AC5) | TR3 |
| `ppcr_c6b7d9_rf4_target.py` | The targeting rule | TR4; CL-9 |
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
- **I-3. Gate readings (IC5, CL-1).** As in P1B, a failed reading is read again 0.25 seconds later, and only a passing second
  reading clears it. The evaluator reports how many there were. While a node runs, 30 seconds without a gate reading stop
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
- **I-9. Missing disk readings** are noticed after 45 seconds: the 30 of CL-8 and one 15-second sampling interval.
- **I-10. Rounding.** Differences below one part in a billion of the data count as rounding error in the fit's checks.
- **I-11. Sleep (SC9).** A pause of more than 90 seconds in the gate's 2-second loop means that the computer slept. Shorter
  pauses show as gaps in the gate's readings.
- **I-12. A session that ends without its record,** after a closed window, a power cut or a crash, counts as one of the four.
  Its hours run from phase B to its last written file. Its verdict is INCOMPLETE, or INVALID if containment had failed, or
  NOT_RUN if no import had started. Nothing it measured is used. The next session needs an approval that names its first
  block, after Claude's written evaluation.
- **I-13. A node that Windows refuses to start** is not a node run, and leaves nothing behind. For an import, the session is
  NOT_RUN. For phase D, it is INCOMPLETE. In the client start check, the probe fails.
- **I-14. Going on after a suspension for a reconnection** (R4, section 8). The approval names Claude's written evaluation by
  its SHA-256, and the time up to which it covers the network logs. The runner reads the logs from that time on.
- **I-15. A watcher finding ends RF4** (SC1), whether the connection succeeded or not: the runner refuses every later
  session. By IC5's own rule, only a connection that was made is a containment failure. An attempt that failed is a
  finding about the client, and leaves the session INCOMPLETE. Going on after one would need a new decision by the owner.
- **I-16. A fault in the runner itself** stops the node gracefully, and the final checks are still made. The session is
  INCOMPLETE, and nothing it measured is used.
- **I-17. The client start check's approval** is used up when the first probe is about to start (CL-11). A start check that is
  refused before that can be repeated with the same record.
- **I-18. More in the setup record than TR10 lists:** whether Windows waits to restart, the state of Smart App Control, the
  antivirus programs, the encryption of C: and the regional format. Phase A records the first two again. No rule of R4
  uses any of them.
- **I-19. The estimates (R4, section 14).** A restart's growth is measured over an import run's start-up, and over the whole of
  a query-only run. "The same is done", for private bytes, commit and the computer's commit charge, means the same formula.
  The figure for continuing RF4's database uses the same number of sessions as a new one. The ratio model takes the measured
  import time up to archive K, then geth's remaining time at the measured ratio.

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
