# C6B7D9 pilot P1B: plan revision P1B-2 (after attempt 1 stopped at the wait, before attempt 2)

- **Date:** 2026-12-13
- **Applies to:** `p1-review/ppcr_c6b7d9_p1b_isolation_plan.md` (pushed in 26eb50b), as revised by P1B-1 (`ppcr_c6b7d9_p1b_plan_revision_1.md`, SHA-256 f4eba487…257a, unchanged).
- **Status:**
  - No node has run for P1B.
  - Attempt 1 stopped while waiting for containment, and nothing ran (section 1).
  - Claude has changed no network or system setting.
- **Rule (T3):** every change below is made before attempt 2, the first attempt it affects.

ConsensusReadiness: NOT_ESTABLISHED.

## 1. Attempt 1, as recorded

The owner started the runner with tool-v2 and `D:\PPCR_C6B7D9_P1B\runner_config.json` (SHA-256 bf3acf79…c462), as approved at 2026-12-13T01:52:40Z.

| Item | Record |
|---|---|
| Runner started | 2026-12-13T13:11:47Z |
| Preflight | Passed |
| Gate readings while waiting | 62, every 2 s, from 13:11:51Z to 13:13:53Z. None passed |
| Failing in every reading | **P2:** IPv4 and IPv6 default routes on interface 9, the Wi-Fi.<br>**P4:** Windows' route lookup found a route to both outside addresses |
| Passing from the first reading | **P1:** no interface other than loopback was up.<br>**P3:** no interface that was up had a DNS server |
| End | 13:13:53Z. The owner pressed Ctrl+C because the screen kept repeating the same message. Status INTERRUPTED: "operator interrupt (Ctrl+C) outside a run" |
| What ran | Nothing. No node, network watcher, data folder or logs folder was started or made |
| Records | `D:\PPCR_C6B7D9_P1B\runner\`, holding `runner_log.txt`, `gate-wait.jsonl` and `runner_record.json`. Kept as they are (T5) |
| Containment verdict | **NOT_ESTABLISHED.** Containment was never established, and IC5's FAILED applies only once it has been |
| Control results | None |

**The second start.**

- The runner was started again and refused, with Windows error 183: "Cannot create a file when that file already exists".
- The runner makes its run folder only if the folder does not exist yet, so attempt 1's records were protected.
- The refusal appeared as a Python traceback instead of a plain message. Section 5 fixes this.
- The traceback was seen only in the owner's window. It is REPORTED by the owner; no file records it.

## 2. Why the gate never passed

**What the records establish.**

- VERIFIED: in every reading, no interface other than loopback was reported up, yet default routes on interface 9 remained.
- NOT_ESTABLISHED: whether Windows listed interface 9 as down or did not list it at all. tool-v2 logged only the failures, not the full readings.

**Why the routes stayed (CORROBORATED).** Windows keeps the Wi-Fi's default routes in its route table while Airplane mode is on. A reading taken online on 2026-12-13 shows that the IPv4 default route on interface 9 is marked immortal: it does not expire when the adapter loses its link.

**The flaw.**

- tool-v2's P2 failed on any default route, whatever the state of its interface.
- Its P4 failed whenever the route lookup found a route, whatever the interface.
- So in Airplane mode the gate could never pass. The runner would have waited 30 minutes and then stopped with CONTAINMENT_NOT_ESTABLISHED.
- The flaw is in the gate's design, not in the owner's setup.

**Why the tests did not find it.** The tests run with the network on, because Claude cannot work while this computer is offline. The tools had therefore never observed Airplane mode before attempt 1.

**A second risk, found while fixing this.** With such routes present, Windows may hold a connection attempt for the whole 3-second timeout instead of failing at once, without sending anything. tool-v2's A1 counted any attempt lasting 1 second or more as a failure, so it could also have blocked.

## 3. The revised containment checks (tool-v3)

| Check | tool-v2 | tool-v3 |
|---|---|---|
| P1 | No interface other than loopback is up | Unchanged |
| P2 | No default route on any interface other than loopback | No default route on an interface that is up, or on an interface found in neither the adapter list nor Windows' full interface table (GetIfTable2). Any other default route is recorded with its interface's status |
| P3 | No DNS server on an interface that is up | Unchanged |
| P4 | Windows' route lookup finds no route to 5.9.17.229 or 2607:f2d8:1:3c::4 | The route lookup does not return an interface that is up, or one found in neither list. A route through any other interface is recorded with its status |
| A1 (active) | Passes only if the attempt fails within 1 second with a local error. 10060 (timed out) fails | Fails if the attempt connects, if a reply comes back (10061, 10054), or if any hardware interface's transmit counters change across the two attempts or cannot be read. A time-out or a local error, with nothing transmitted, passes |
| Transmit counters (new) | Not read | Read in every gate reading, a read-only call that sends nothing: bytes, unicast packets and non-unicast packets sent, for every interface Windows flags as hardware. On this computer these are Wi-Fi, Ethernet and Ethernet 2 |

**Why these rules.**

- Only an interface whose status is up passes packets (RFC 2863). P1 has always rested on that rule. P2 and P4 now apply the same rule to the interface a route uses.
- A route on loopback cannot carry traffic out of the computer, so it is recorded, not failed.
- A route on an interface that appears in neither list fails, because its state cannot be read.
- The transmit counters measure directly whether anything left the computer through a hardware interface. They do not depend on how Windows keeps its routes.
- A1 now asks whether anything was transmitted, which is what containment is about, instead of how fast the attempt failed.

**Validation online** (from the gate test, tool-v3):

- The counter fields are read at the offsets of the Windows SDK's `MIB_IF_ROW2` layout.
- The hardware interfaces read are exactly the adapters that `Get-NetAdapter -Physical` lists.
- The Wi-Fi's transmit counters, read just before and just after `Get-NetAdapterStatistics`, bracket the values Windows reports.
- The default routes' interface, metric and lifetime agree with `Get-NetRoute`.
- The route table holds as many routes as `Get-NetRoute` counts.
- Online, the gate still fails P1 to P4, as it must.

## 4. The verdict rule (IC5): the added criterion

Containment is CONTAINED only if every criterion of revision P1B-1, section 3, holds, and also:

- The **full check that established containment** recorded the transmit counters of every hardware interface.
- **Every later gate reading recorded them too**, and they are **equal** to that first record. The later readings are:
  - the sequencer's readings before and after each run;
  - the launcher's readings before the start and after the stop;
  - the runner's final reading.
- **Any difference fails containment.** An increase means something was sent. A decrease, such as a counter reset, could hide a transmission, so it counts too.
- Receive counters are recorded but not judged.

**Before containment is established,** the runner now requires the counters to stay unchanged across the 5 passing readings and the full check. A change restarts the count, and the console says so.

This rule is fixed in `ppcr_c6b7d9_p1b_evaluate.py` in tool-v3, and needs the owner's approval (section 9).

## 5. The runner's waiting screen and the existing-folder refusal

**The waiting screen.**

- Every reading is now written in full to `gate-wait.jsonl`: interface statuses, routes with their interfaces' statuses, route lookups and counters. tool-v2 wrote only the failures.
- Every 10 seconds the window shows the time waited and what is not yet off, for example:<br>`[1:20 of 30:00] Still waiting for the network to be off. Not yet off: P1 interface up: Wi-Fi`
- When the checks first pass, it says so: "The checks pass: the network looks off. Confirming: 5 readings 2 s apart, then the active check ...".
- When containment is established, it says how long the wait took.

**The existing-folder refusal.** If the configuration's run folder already exists, the runner now refuses at once:

- the window shows a plain message, with no traceback;
- the exit code is 7;
- nothing is started, and no file is touched.

## 6. Limits of this revision

**Not observed with the network off.** Claude cannot run while the computer is offline, so tool-v3's readings of interface status, route lookups and counters in Airplane mode have not been seen. The possible outcomes are these:

| If, in Airplane mode | Then |
|---|---|
| Windows reports the Wi-Fi as up, or a route lookup returns an interface found in neither list | The gate does not pass. After 30 minutes the runner stops with CONTAINMENT_NOT_ESTABLISHED, and nothing runs |
| A hardware interface's counters change without anything being transmitted, because of the driver | During the wait, containment is not established. During the runs, the evaluator reports containment FAILED. That verdict stands: it is investigated, not explained away |

**The counters' coverage.**

- They cover only interfaces flagged as hardware.
- Here, Bluetooth Network Connection 2 is flagged as a software interface. So are the Wi-Fi Direct virtual adapters.
- Transmission through such an interface would not be counted. The interface would have to be up to transmit, which P1 checks every 2 seconds during each run, and the network watcher records connections.

**ASSUMPTION.** "Only an interface that is up passes packets" is an assumption that P1 already made. The counters are now the check on it.

**Independence.** The gate was designed, built and tested by the same AI assistant. It is not an independent implementation, and no person other than the owner has checked containment (OUTSTANDING, as in the plan).

## 7. Tools and tests (tool-v3)

**Versions.**

| Version | Status | Pin file SHA-256 |
|---|---|---|
| tool-v1 | FAILED_FREEZE, unchanged | — |
| tool-v2 | FROZEN. Used for attempt 1. Kept as it is | `fccae6a2f50b130dfca770c3c0517eb2601aa013368fd3595338536a1741c2fb` |
| tool-v3 | FROZEN, 20 files. Every pin verifies; the files are read-only; the pin file was written outside the folder first and does not list itself | `3fa93fccc7e62ce016e0d641924aa4ff29290e31831105f6ee2fcb855fa34033` |

**What changed.**

- From tool-v2 to tool-v3, only these six files changed: the gate, the evaluator, the runner and their three tests.
- The other 14 files are identical to tool-v2's. They include the launcher, sequencer, collector and preparation.
- The four P1 tools still equal P1's published pins.
- The freeze record is `run/freeze-v3/ppcr_c6b7d9_p1b_freeze_v3.json`.

**Tests run from tool-v3,** with records in `run/tests-v3/`. None runs the client.

| Test | Result | What it covers for this revision |
|---|---|---|
| Gate | PASS 45/45 | Default routes and route lookups on an interface that is down pass. On an interface that is up, or in neither list, they fail. The full-table fallback. A1's new rule: a time-out with nothing transmitted passes; a transmission, uncompared counters, a connection or a reply fails. The counter comparison. Online checks of the layouts against `Get-NetRoute`, `Get-NetAdapter -Physical` and `Get-NetAdapterStatistics` |
| Collect | PASS 9/9 | Unchanged tool |
| Evaluator | PASS 32/32 | Four new scenarios. Containment FAILED for a transmission after containment, for a launcher reading without counters, and for a start without counters. A change in receive counters alone does not fail it |
| Launcher | PASS 28/28 | Unchanged tool, run with the new gate |
| Sequencer | PASS 13/13 | Unchanged tool, run with the new gate |
| Runner | PASS 16/16 | Full readings in `gate-wait.jsonl`, the waiting messages, and the existing-folder refusal: exit 7, with no file touched |

All six exited with code 0, with nothing on stderr.

**Preflight dry run.**

tool-v3's runner was run against the real inputs, using a copy of `runner_config_a2.json` whose run folder points to `run/preflight-dryrun-v3/runner`.

- **The preflight passed:** 20 tools match their pins; 12 specs were checked; the specs, inputs, client and expected-values manifests were checked.
- **The wait:** with the network on, the window showed the elapsed time every 10 seconds. After its 15-second limit, the runner stopped with CONTAINMENT_NOT_ESTABLISHED (exit code 3), and nothing ran.
- **Its waiting log** holds the full readings and no address.
- **On D:,** the dry run created nothing in `D:\PPCR_C6B7D9_P1B`.

## 8. Attempt 2

**The configuration.**

- `D:\PPCR_C6B7D9_P1B\runner_config_a2.json`, SHA-256 86900289da0e69ce4b322c5035c88b2df142d6b352d28a6f45d46bc9cb85c210.
- It is byte for byte `runner_config.json` except for one value: the run folder is `D:\PPCR_C6B7D9_P1B\runner-a2`.
- Attempt 1's folder is not touched.
- The specs, inputs, client, manifests, data folders and caps are the ones prepared and approved for attempt 1. Attempt 1 made no data or logs folder.

**The command,** run by the owner in a PowerShell window:

```
& "<home>\AppData\Local\Python\pythoncore-3.15-64\python.exe" -I "<home>\ai-agent\PPCR_C6B7D9\p1b\tool-v3\ppcr_c6b7d9_p1b_runner.py" --config "D:\PPCR_C6B7D9_P1B\runner_config_a2.json" --tool-sums 3fa93fccc7e62ce016e0d641924aa4ff29290e31831105f6ee2fcb855fa34033
```

**After the runs,** the evaluation reads `D:\PPCR_C6B7D9_P1B\runner-a2`. Attempt 1's record is reported alongside it, as an attempt that stopped at the wait.

## 9. Approvals this revision asks the owner for

The owner's approval of 2026-12-13T01:52:40Z named tool-v2 and `runner_config.json`. Attempt 2 uses tool-v3 and `runner_config_a2.json`, and the verdict rule gains a criterion. A new approval is therefore needed for:

1. **The revised checks and verdict rule:** P2, P4 and A1 as in section 3, and the transmit-counter criterion as in section 4.
2. **Attempt 2, under the same terms as attempt 1:**
   - environment E3;
   - up to 12 runs and 9 query-only follow-ups, each capped at one hour;
   - up to 150 GB on D: (60 GB per data folder), with a 5 GB free-space floor;
   - the owner starts the runner and turns on Airplane mode for the sequence, about 55 to 70 minutes.

**Not requested:** RF4, P2, any firewall rule or other system setting, any installation or download, and any commit or push.

## 10. What does not change

- The controls' criteria (revision P1B-1, section 4).
- The resource rules (section 5 of that revision).
- The client, the inputs and the N6 archive.
- P1's records and verdicts, and attempt 1's records.
- DEF-05, DEF-26, DEF-27 and DEF-28 stay OUTSTANDING.
- **Hard limits:**
  - no live network actions or transactions;
  - no authorization bypass;
  - the library storage policy stays unresolved;
  - ConsensusReadiness stays NOT_ESTABLISHED.
