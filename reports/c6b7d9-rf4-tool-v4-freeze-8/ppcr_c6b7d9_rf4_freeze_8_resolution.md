# C6B7D9 RF4: ChatGPT's review of tool-v4 freeze 7, and freeze 8

- **Date:** 2026-12-15.
- **Status:** TOOL_V4_FROZEN (freeze 8). READY FOR CHATGPT'S REVIEW. AP4 DEFERRED. RF4 NOT STARTED.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. Claude also wrote the
  tools and their tests. This is not independent review.
- **The review:** ChatGPT, 2026-12-15, of commit b1bb458. Its disposition: "FREEZE 8 REQUIRED BEFORE AP4". It was a static
  source review, and is advisory. It is not an approval, and not independent human review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** The tests use a stand-in program and made-up data.

## 1. In short

- **All eleven findings were looked into, and ten were confirmed.** TV4-07's timing was already right; what was missing was
  the record of the first failed reading. One part of TV4-02, phase D's deadline, was already handled.
- **Each was tested on freeze 7 before anything was changed.** 24 regression tests that look at behaviour ran on freeze 7's
  code, and 21 failed. The three that passed are phase D's deadline and the two tests of a full day's volume of records. The
  results are in `run/review-freeze-7/`.
- **Freeze 8 passes its 100 tests** on the owner's PC. It has not run on the laptop yet.
- **Four more things were found on the way,** and are in section 3.

## 2. The findings, one by one

"Freeze 7" says what its code did in the test. "Freeze 8" says what changed, and which tests cover it.

| Finding | Freeze 7 | Freeze 8 | Tests |
|---|---|---|---|
| **TV4-01** The start check as a condition | CONFIRMED. Session 1 started without one | `start_check_problem`: until a node has run, the last start check must have passed both probes, with the same plan, clarifications, tools, client and configuration, whole containment evidence and an unchanged record (its SHA-256 is in the ledger). After that, only the client must be the same | `TV4-01 start check first`: none, failed, another configuration, record changed, good |
| **TV4-02** Between admission and launch | CONFIRMED for containment, the watcher, Ctrl+C and power, for both runs and the probes: the program started. NOT CONFIRMED for phase D's deadline: `phase_c_and_d` checked it again before the start | The program is created suspended and put in its job object. `last_check` then reads the gate and the power source again, and checks the watcher, memory, disk figures, Ctrl+C and the deadline, with the monitor's lock held. Only then is it resumed. The actual start time is recorded. If power or memory changed, it goes back to waiting | `TV4-02 gate`, `watcher`, `owner`, `power`, `query`, `probe`, `deadline` |
| **TV4-03** Phase E's failures | CONFIRMED. After a failed final gate check, or a changed counter seen only there, session 2 started | The runner now judges its own records with the evaluator's rule for AC1, so the ledger, the runner and the evaluator use one rule. The evaluation also reports whether the laptop's ledger agrees | `TV4-03 final gate`, `final counters`, `final unmade` |
| **TV4-04** Retries of the gate | CONFIRMED. An interface seen up once was cleared by the next reading, as P1B's rule allowed | An observed violation is a containment failure at once, and nothing clears it. Only a reading that could not be made is tried again. If that fails too, it is missing evidence (CL-1) | `gate_failures`, nine sequences |
| **TV4-05** SC8 | CONFIRMED. An import stopped by time, whose head was then read beyond its target, was MEASURED_TO_CAP | Progress lines, JSON-RPC after the import and the query-only run are all compared with the target. Any overshoot is a finding and makes the session INCOMPLETE. Stop conditions that came second now count too | `TV4-05 query overshoot`, `overshoot_after_a_stop`, `passes target` |
| **TV4-06** Interrupted sessions | CONFIRMED. After a crash between the two records, the surviving import's times and sizes were used | Each session is marked eligible or not, with the reason. Abrupt endings, runner faults and INVALID sessions are never used. The arena files on the disk are counted separately, from the events if no record survived | `TV4-06 crash`, `interrupted_sessions` |
| **TV4-07** Missing disk readings | TIMING RIGHT, RECORD MISSING. 45 seconds after the last good sample is 30 seconds after the first failed one, as CL-8 asks: the test stopped 1.49 s after the first failure, where 1.5 s stood for 30. The first failure was not recorded | The limit runs from the first failed scheduled reading, which is recorded | `missing_disk` |
| **TV4-08** The node's own memory | CONFIRMED. Nothing stopped a node whose memory could not be read | The node's readings have their own limit of 30 seconds (SC3a), judged afresh for each node | `node_memory_missing`, `TV4-08 node unreadable` |
| **TV4-09** No time fit | CONFIRMED. One session was assumed | No number of sessions, and no total that needs one. What does not depend on it is given, with the formula of the missing term. An unmeasured g is treated as before (CL-12) | `no_time_fit` |
| **TV4-10** The first block | CONFIRMED. An approval could move it although the head was known | If the head is known, only the next block is accepted. If it is not, the approval must also name Claude's written evaluation of that session, by SHA-256 | `TV4-10 first block`, `closed window` |
| **TV4-11** The job object | CONFIRMED. The run went on without it | It is now a failed start. The suspended program is ended, and its exit confirmed. If it cannot be ended, nothing more starts | `TV4-11 job object` |

## 3. The eight answers, and what else was found

1. **Runner:** see TV4-01 to TV4-04, TV4-08, TV4-10 and TV4-11.
2. **Evaluator:** archives whose two ends give no time above zero are left out and listed (freeze 7 used them). An archive
   imported in parts over several sessions is not timed. Both have tests (`odd_durations_and_partial_imports`).
3. **Interpretations:** I-3, I-9, I-11, I-12, I-15, I-16, I-17 and I-19 are revised or completed, and I-20 to I-22 are new.
   - Four things are now recorded apart: containmentFailed, watcherFinding, containmentEvidenceComplete and
     executionSuspended.
   - A long pause is no longer called sleep unless Windows logged one. Otherwise its cause is NOT_ESTABLISHED.
   - An abrupt session's hours are labelled as an observed estimate.
4. **SC8:** see TV4-05. Passing D1 this way does not replace AP6, and has a test.
5. **Memory:** each run records what was in use before any node. The owner is asked to close ordinary programs. Antivirus and
   encryption stay on.
6. **Shutdown:** five minutes is kept for now. Freeze 7 did not apply shorter limits during a fault of the runner itself
   (CONFIRMED by a test); freeze 8 does (`fault deadline`).
7. **Tests:** every finding has one. A day's volume of readings goes through the monitor (43,200 of the gate) and through
   the evaluator (177,701 lines) at full speed. Freeze 7 passed both.
8. **Next milestone:** as you proposed. See section 5.

**Found by Claude on the way:**

- If the final gate check could not be made, its missing counters would have been compared as zeros and taken for a
  transmission. Missing evidence would have become a containment failure, against CL-1. Corrected (`TV4-03 final unmade`).
- A Ctrl+C pressed while phase D was waiting to start could be lost. Corrected.
- When a real watcher had run in a test and died, the evaluator did not judge its record. Corrected.
- Two threads could write to the same record file at once. A lock now prevents it.

## 4. Evidence

| What | Result | Class |
|---|---|---|
| Freeze 8, 32 files, pin 6fecbf3f…3cad, from its frozen copy under the embedded Python, on the owner's PC | 100 tests, 0 failed: parts 22, kit 11, runner 53, evaluate 14 | VERIFIED |
| The new tests on freeze 7's code | Results as in section 2 | VERIFIED |
| Freeze 8 on the laptop | Not yet run | OUTSTANDING |
| A complete dry run in real mode on the owner's PC, with only the gate's answer replaced as if it were offline | Finished. 271 input files checked twice, 243 watcher readings with no finding, whole containment evidence | VERIFIED for that PC; it does not show the laptop is offline |
| The same without the replacement | Refused, because that PC is online | VERIFIED |
| Kit 2's configuration and manifest | 246 files. Archives 0 to 234 checked again against C6B7D8's pins | VERIFIED |
| Every rule of the plan tied to code and a test | 30 rows; every named function and test exists (`ppcr_c6b7d9_rf4_freeze_8_trace.md`) | REPORTED: Claude's own reading |

## 5. Next, under the approvals already given

1. On the offline laptop: freeze 8's tests; the saved Wi-Fi networks counted; the gate's full check; Windows' network logs since
   2026-12-15T22:18:00Z.
2. Only if all of that passes: kit 2, and the dry run. Nethermind is unpacked, and not started.
3. The evidence from 1 and 2 goes to ChatGPT. Then the owner is asked for AP4.

One helper script does 1 and 2 in that order, and stops before kit 2 if anything fails (`laptop-helper-3/`).

## 6. Limitations

- **The same author wrote the code, the tests and this record.** The tests show that the faults you named are gone in these
  cases. They do not show that no others remain.
- **A short interval is left** between the last check and the program's first instruction. A containment failure in it is
  handled like any other during a run.
- **The program is created suspended, and then resumed.** This was tested with the stand-in only. How Nethermind and the
  laptop's antivirus programs take it will show in the client start check.
- **The laptop's limits are unchanged,** and so are R4, the clarifications and the budget.

## 7. What stays open

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. Independent human review of these tools is OUTSTANDING.
This record grants no approval.
