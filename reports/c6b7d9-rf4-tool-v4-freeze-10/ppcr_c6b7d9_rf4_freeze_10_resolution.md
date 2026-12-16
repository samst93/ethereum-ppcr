# C6B7D9 RF4: ChatGPT's joint review of freeze 9 and laptop stage 4, and freeze 10

- **Date:** 2026-12-15.
- **Status:** TOOL_V4_FROZEN (freeze 10). READY FOR CHATGPT'S REVIEW. AP4 DEFERRED. RF4 NOT STARTED.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. Claude also wrote the
  tools and their tests. This is not independent review.
- **The review:** ChatGPT, 2026-12-15, of commits 7a07ced and 4dfdf7e. Its disposition: freeze 9 resolves the six findings on freeze 8
  within the tested scenarios; laptop stage 4 and its dry run accepted within their scope; one remaining material issue, F9-01, to be
  resolved before AP4. It was a static review, and is advisory. It is not an approval, and not independent human review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** The tests use a stand-in program and made-up data.

## 1. In short

- **F9-01 is confirmed on freeze 9.** After a violation seen during phase B's wait, and clean readings after it, the probes and the import
  ran. The ledger and AC1 called the run CONTAINED. No existing mechanism caught it.
- **Why it was there:** the wait came from pilot P1B, where the owner switched the adapters off during it, so early failures were
  expected and a changed counter only restarted the count. R4 says that the laptop is offline already, and that phase B checks this and
  does not set it up (section 5). The inherited behaviour did not fit that.
- **Freeze 10 corrects it,** and closes two further gaps in phase B that Claude found (section 3).
- **It passes its 129 tests** on the owner's PC. It has not run on the laptop yet.
- **The laptop's two real dry runs had no failed reading in the wait.** Judged by the new rules, both are still CONTAINED.

## 2. F9-01, case by case

The tests ran on freeze 9 unchanged first (`run/review-freeze-9/`), then on freeze 10. After each disturbed reading, every later one is clean.

| Case | Freeze 9 | Freeze 10 | Tests |
|---|---|---|---|
| Clean readings (positive control) | Runs, CONTAINED | Runs, CONTAINED | `F9-01 clean` |
| An interface comes up at the third reading | Both probes ran, and so did the import and the query-only run. Ledger: no failure, evidence complete | Refused at once. Ledger: containment failed, RF4 has ended. A later run is refused under IC5 | `F9-01 interface`, and `probe` |
| A transmit counter moves after the first reading | The same | The same | `F9-01 counters`, and `probe` |
| The full check gets a reply to its test connection | The session ran | Refused, containment failed | `F9-01 full check` |
| A failure of an unknown kind | Ran | Refused, for review: NOT_ESTABLISHED. This holds for a start check too, although its approval is not used up | `F9-01 unknown` |
| The first reading cannot be made | Ran, and AC1 did not mention it | Missing evidence, not a failure. See below | `F9-01 unmade` |
| The evaluator alone, on the same records | CONTAINED in every case | FAILED for a violation or a moved counter, NOT_ESTABLISHED for the others | `wait_records` |

**How it works now.** `runner.phase_b` judges each reading with `common.judge_gate`, the rule that the monitor also uses, against the counters of
the wait's first reading. `evaluate.wait` judges `gate-wait.jsonl` again from its first line, and `ac1` uses that. So the runner, the ledger and the
evaluator follow one rule from the first reading on. Note I-23 states it.

**A reading that cannot be made (CL-1).** The wait goes on, and five passes in a row are needed again.

- **A session** may then start. It can only be INCOMPLETE, because CL-1 counts the missing reading. The log tells the owner, who can end it.
- **A client start check** does not start, because no session may follow one whose evidence is not whole (CL-11). Its approval is not used
  up, so it can simply be started again.

**What this means for the owner.** If the laptop is online when a session starts, phase A normally finds the connection in Windows' logs first. Then no
approval is used, and R4's rule for a reconnection applies. A violation seen in phase B ends RF4.

## 3. Two further gaps, found by Claude

- **The time between the wait and the main checks was not measured.** The evaluator started at the moment the watcher was up. A pause of more than 10
  seconds there now counts as missing evidence. On the laptop it was 0.54 and 0.50 seconds (`wait_records`).
- **A start check whose window was closed during the wait left nothing in the ledger,** so a violation in its gate file could be overlooked. Each start check
  now notes its phase B, and one without an end is judged from its files (`F9-01 closed window`, and `probe`).

## 4. The recommendations

- **F9-02, done.** An evaluation counts only for the run it names: by its folder and, if it left a record, the record's SHA-256. It must also give the reason
  and the decision it supports. The approval tool refuses one that does not (`F9-02 named evaluation`; `approval_records`).
- **The interval from the gate's reading to each start, done.** The evaluation lists it for every program that ran (`launch_checks`).
- **The estimated time up to K, done.** It is reported apart from the measured part, with its share, as ASSUMPTION (`import_time_accounts`).
- **A unique identifier for each launch attempt** is not done. You called it a future improvement. Today each start is matched to its own reading by time.
- **The wording on the IPv6 addresses:** accepted. The stage 4 report says that the two public addresses "expired and nothing renewed them". What was observed is
  that they disappeared between two readings. That is consistent with expiry without renewal. The cause was not observed. The published
  report is not edited; this record corrects it.

## 5. Evidence

| What | Result | Class |
|---|---|---|
| Freeze 10, 32 files, pin 9bf76c7f…49be, from its frozen copy under the embedded Python, on the owner's PC | 129 tests, 0 failed: parts 24, kit 11, runner 76, evaluate 18. The comparison with PyCryptodome was skipped there, and passed on the same PC with another Python | VERIFIED |
| The tests for F9-01 and F9-02 on freeze 9's code | 10 ran. The positive control passed, and 9 failed for the reasons above. The two tests of a closed window use a function that freeze 9 does not have, and were not run on it | VERIFIED |
| The laptop's dry runs of stages 3 and 4, judged by freeze 10's evaluator | CONTAINED, both | VERIFIED |
| Every rule of the plan tied to code and a test | 30 rows; every named function and test exists | REPORTED: Claude's own reading |
| The evaluator on geth's real record | The same figures as freeze 9 | VERIFIED |
| The laptop update, rehearsed on the owner's PC | Online, it stopped and changed nothing. As if offline, on a practice folder in the state stage 4 left, every step passed | VERIFIED for that PC |
| Freeze 10 on the laptop | Not yet run | OUTSTANDING |

## 6. Next, under the approvals already given

1. On the offline laptop: the route test first (1,882 to 1,886, modulo 3,600), then the update to freeze 10, its tests and a dry run
   (`laptop-helper-5/`). It works like stage 4's, whose departure from TR8 you accepted.
2. That evidence goes to ChatGPT. Then the owner is asked for AP4.

## 7. Limitations

- **The same author wrote the code, the tests and this record.** The tests show that these faults are gone in these cases. They do
  not show that no others remain.
- **The gate samples.** An interface that comes up and goes down again between two readings, without transmitting, is not seen. That is
  unchanged from P1B.
- **Dry runs are not in the ledger.** A violation seen in one is in its record, and Windows' logs would show a connection at the next start.

## 8. What stays open

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. Independent human review of these tools is OUTSTANDING.
Freeze 9 and the stage 4 evidence are kept unchanged, and stay valid within their scope. This record grants no approval.
