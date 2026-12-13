# C6B7D9 pilot P1B: plan revision P1B-1 (written before the first run)

- **Date:** 2026-12-12
- **Applies to:** `p1-review/ppcr_c6b7d9_p1b_isolation_plan.md` (pushed in 26eb50b)
- **Status:** written before any P1B run. No node has run for P1B, and no network or system setting has been changed.
- **Rule:** under T3, acceptance criteria are fixed before the first run. Every change below is made before the runs it affects.

ConsensusReadiness: NOT_ESTABLISHED.

## 1. The environment: E3, chosen by the owner

The owner chose **E3**: this computer, with its network adapters turned off. In the owner's words: "Run P1B on this
computer with its network adapters turned off."

**What the plan said.**

- It recommended E1 (a spare offline computer) first, then E2 (a virtual machine with no network adapter).
- It allowed E3 "only if neither is possible, and only for the short controls".
- The choice of environment is the owner's (plan, section 4).

**How this revision applies E3.**

- E3 covers all 12 P1B runs. Each run is capped at one hour.
- The longest expected run is P1B-N6, at about 20 minutes, mostly its import.
- RF1 is three restarts of an existing database. RF2 is one short import and one restart.
- P2 (the full replay) and RF4 are not covered and are not run.
- The network is turned off once, for the whole sequence of about an hour, not once per run.
- Containment is still checked before and after every run, and every 2 seconds during each run (section 3). A change during the sequence would therefore be detected.

**What E3 costs.** Each limitation is stated here and is to be repeated in the P1B report.

| Item | Status under E3 |
|---|---|
| IC2 (containment set up before the client or any data enter the environment) | Met only in a weak sense. Containment is set up before the client is **started**. The client and the inputs were already on this computer from P1. |
| A dedicated environment | No. This is the owner's everyday computer. |
| An independent computing environment (DEF-09) | No. NOT_ESTABLISHED, as under every option. |
| RF1 under Linux, to test whether DEF-28 is Windows-specific | Not possible under E3. RF1 measures Windows only, and the Linux comparison stays OUTSTANDING. |
| Containment checked by a person other than the owner | OUTSTANDING, as in the plan. Not part of P1B. |

## 2. The containment checks (IC3)

The gate (`ppcr_c6b7d9_p1b_gate.py`) does not use the client.

**Checks that send nothing:**

| Check | Passes when |
|---|---|
| P1 | No interface other than loopback is up |
| P2 | There is no IPv4 or IPv6 default route on any interface other than loopback |
| P3 | No interface that is up has a DNS server |
| P4 (added) | Windows' route lookup (`GetBestInterfaceEx`) finds no route to 5.9.17.229 or 2607:f2d8:1:3c::4, the two addresses the client contacted in P1. A route lookup sends nothing |

**The active check, A1 (revised).**

- **The plan said:** "a TCP connection to a public address, with a 3-second timeout, must fail".
- **The revision:** the addresses are the documentation addresses **203.0.113.1** (RFC 5737) and **2001:db8::1** (RFC 3849), on port 443, with a 3-second timeout.
  - These addresses are reserved for documentation, so they are not routed on the public Internet.
  - Even with containment broken, no third party would receive the packet.
  - A1 runs only after P1 to P4 have all passed, so it sends nothing while the network is on.
- **Pass rule:** the attempt fails within 1 second, with a local error.
- **Fail rule:** the attempt connects; or it waits the full 3 seconds (the system had a route); or it ends with 10061, 10054 or 10060 (a reply came back, or the attempt waited).
- **A development action, recorded:** during development, the gate was run once with A1 forced while the computer was online (`scratch/gate-online-forced.json`). Both attempts waited the full 3 seconds. One TCP SYN went to each documentation address. This was a development check, not evidence.

**Where the checks run.**

| Where | When | On failure |
|---|---|---|
| Runner, before the first run | It waits for 5 passive passes in a row (P1 to P4), then one full check (with A1). It waits at most 30 minutes | It stops with CONTAINMENT_NOT_ESTABLISHED, and nothing runs |
| Sequencer | A full check before and after each run, kept in `logs/gate-before-NAME.json` and `logs/gate-after-NAME.json` | The sequence stops |
| Launcher | The passive checks before the node starts | It refuses the start (exit code 5) |
| Launcher | The passive checks every 2 seconds during the run | If a second reading 0.25 seconds later confirms the failure, the node is terminated at once |
| Network watcher (IC4) | P1's `ppcr_c6b7d9_pilot_netwatch.py`, unchanged: TCP tables every 0.25 seconds, UDP every second, for the whole sequence | The evaluator reads its records |

## 3. The verdict rule (IC5), as the evaluator applies it

This rule is fixed in `ppcr_c6b7d9_p1b_evaluate.py`, in tool-v2. It needs the owner's approval (section 9).

**CONTAINED only if all of these hold:**

- The runner was not in test mode, its preflight passed, and containment was established.
- Every gate reading before, during and after the runs passed, and none was simulated.
- The final gate reading, after the sequence, passed.
- No connection to a non-loopback address reached ESTABLISHED, in the watcher's records or in the launcher's netstat samples.
- The watcher covered every run.

**How connections are read.**

- A connection seen in TIME_WAIT on a node port counts as one that was established, because TCP enters TIME_WAIT only after an established connection.
- A failed attempt (for example SYN_SENT) inside containment is a **client finding**, not a containment failure.

**What a failure means, and how findings are attributed.**

- If containment FAILED, the P1B verdict is FAIL, whatever the controls show.
- Findings are attributed to a run by process ID where the watcher has one. Otherwise they are attributed by time and labelled circumstantial (T6).

## 4. The controls: criteria fixed before the run (T3)

The plan's section 5 is unchanged. These rules are added:

- A control counts only if the record it is judged on **ended naturally**: the target was reached, or the head was unchanged for the stable period.
- A run stopped for any other reason gets INCONCLUSIVE, not a verdict. Such reasons are a cap, the free-space floor, a time-out, an interrupt or a containment stop.
- A head above the expected one, seen at any time, is NOT_REJECTED, however the run ended.
- If a node exits by itself, a query-only follow-up (`<run>q`) is run and judged instead.
- **N6** has three determinate outcomes; anything else is INCONCLUSIVE:

  | Verdict | Condition |
  |---|---|
  | REJECTED_BY_IMPORT | Final head from 40,959 to 46,146, and never higher |
  | ACCEPTED_NODE_RECEIPT | The node returns cumulative gas 21,000 (the genuine value) for block 46,147's transaction |
  | ACCEPTED_ARCHIVE_RECEIPT | The node returns 21,001 (the altered value) |

## 5. Resources (RF1 to RF3)

| Limit | Rule |
|---|---|
| RF1, RF2 | A data folder over 60 GB stops its run gracefully. A run whose folder is already over 60 GB is skipped |
| RF3 (added during runs) | Each run's launcher is given the total cap less what the other data folders hold, so no run takes the total past 150 GB. The plan's rule that no run starts once the total passes 150 GB is kept |
| Free-space floor (added) | A node is stopped gracefully if the free space on D: falls below 5 GB |
| Size readings | Every 5 seconds, the first 5 seconds after the start |
| Preflight | At least 160 GB must be free on D: before anything starts. About 500 GB was free on 2026-12-12 |
| RF4 | Excluded. It needs its own approval later |

## 6. The client and the inputs

**The client.**

- P1's unpacked Nethermind 2.3.0 client (`D:\PPCR_C6B7D9_PILOT\client`) is used where it is, so the program path is the one P1 ran and no second copy is made.
- Before use, all 31 files are checked against P1's inventory, sizes and tree hash (f148ddba…0c49).
- P1's release verification must be PASS_RELEASE_VERIFIED.

**The inputs.**

- The genuine archives 0 to 5, the checksums, the accumulators, P1's crafted controls NC1 to NC5 and the NC5 chain specification are copied to `D:\PPCR_C6B7D9_P1B\inputs` and `chainspec`.
- Each copy is checked against P1's records.

**The N6 archive.** It is made by `ppcr_c6b7d9_p1b_craft_n6.py`:

- In archive 5, block 46,147's receipt is altered, with cumulative gas 21,000 → 21,001.
- Headers and the accumulator are unchanged, and the checksum line is matched.
- All 21 self-checks passed.
- The crafted file's SHA-256 is ec96aa5c…0ffe, identical in the development dry run and in the real preparation.

**T2.**

- The launcher sets `DOTNET_BUNDLE_EXTRACT_BASE_DIR` to `D:\PPCR_C6B7D9_P1B\dotnet-extract`, or refuses to start.
- The runner records the `%TEMP%\.net` folder before and after. T2 requires that it does not change.
- The stray `%TEMP%\.net\nethermind\1cQcSG76FcIB` left by P1's DV1 is left as it is, for the owner.

## 7. The tools (T1)

**Versions.**

| Version | Status | Pin file SHA-256 |
|---|---|---|
| tool-v1 | FAILED_FREEZE. Its `SHA256SUMS.txt` lists itself with the hash of an empty file: the folder listing was taken while the pin file was being created. It fails its own check, was never used, and is kept as made (T1, T5) | — |
| tool-v2 | FROZEN, 20 files; every pin verifies, and the tool files are identical to tool-v1's | `fccae6a2f50b130dfca770c3c0517eb2601aa013368fd3595338536a1741c2fb` |

- Four of tool-v2's files are P1 tools copied unchanged: `ppcr_c6b7d9_pilot_bundle.py`, `_ctrlc.py`, `_lib.py` and `_netwatch.py`. Their SHA-256 equal P1's published pins.
- The freeze record is `run/freeze/ppcr_c6b7d9_p1b_freeze.json`.

**Tests run from tool-v2,** with records in `run/tests/`. None runs the client.

| Test | Result |
|---|---|
| Gate | PASS 19/19 |
| Collect | PASS 9/9 |
| Evaluator | PASS 28/28 |
| Launcher | PASS 28/28 |
| Sequencer | PASS 13/13 |
| Runner | PASS 13/13 |

**Preparation and preflight.**

- The preparation (`run/prepare/`) gave PASS_PREPARED, with 54 checks and 0 failures.
- The runner's preflight was dry-run against the real inputs, using a copy of the configuration whose runner folder points elsewhere (`run/preflight-dryrun/`). It passed.
- With the network on, the runner then stopped at the wait with CONTAINMENT_NOT_ESTABLISHED (exit code 3), and nothing ran.
- Configuration: `D:\PPCR_C6B7D9_P1B\runner_config.json`, SHA-256 bf3acf79…c462.

**Development dry runs.** These are not evidence:

- `p1b/scratch/`.
- `D:\PPCR_C6B7D9_P1B_DEVTEST`, a preparation made with the development copies.

## 8. Ctrl+C and the window

- A Ctrl+C in the runner's window stops the run in progress **at once**: the launcher terminates the node and records the run.
- After that, no new run starts, the network watcher is stopped by the runner, and every record is written. This was tested end to end with a stand-in node.
- Closing the window instead would end the processes without their records, so the window should stay open until it says FINISHED.

## 9. Approvals this revision asks the owner for

These are from the plan's section 9, for E3:

1. The IC5 verdict rule as applied in section 3.
2. Up to 12 runs and 9 query-only follow-ups, each capped at one hour.
3. Disk use on D: up to 150 GB in all (60 GB per data folder), with a 5 GB free-space floor.
4. The owner turns off the network (Airplane mode) for the length of the sequence, about 55 to 70 minutes. The owner starts the runner, because Claude cannot work while the computer is offline.

**Not requested:** RF4, P2, any firewall rule or other system setting, any installation or download, and any commit or push.

## 10. What does not change

- P1's records, verdicts and published folder.
- DEF-05, DEF-26, DEF-27 and DEF-28 stay OUTSTANDING until their closing criteria are met.
- **Hard limits:**
  - no live network actions or transactions;
  - no authorization bypass;
  - the library storage policy stays unresolved;
  - ConsensusReadiness stays NOT_ESTABLISHED.
