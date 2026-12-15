# C6B7D9 RF4: tool-v4, and the laptop's preparation

- **Date:** 2026-12-15.
- **Status:** TOOL_V4_FROZEN (freeze 7). READY FOR CHATGPT'S REVIEW. AP4 NOT ASKED FOR. RF4 NOT STARTED.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. Claude also wrote the
  tools and their tests. This is not independent review.
- **Carries out:** plan R4 (commit 0bb1d3d) with the clarification record CL-6 to CL-14 (commit 7ce4798). The owner
  approved both on 2026-12-15 (AP1), with the laptop (AP2), the budget (AP3), the laptop's setup (AP8) and the download of
  Python (AP9): `run/approval/`.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** No result here is about Nethermind, its speed or its database. The tests use a stand-in
program and made-up data.

## 1. In short

- **Tool-v4 is written and frozen.** It is the set of programs that will run RF4's sessions on the offline laptop, and
  evaluate them afterwards. Freeze 7 passes all its 75 tests on the owner's PC.
- **The laptop is prepared, and has been offline since 2026-12-15T22:18:00Z.** It holds freeze 5, whose 70 tests passed
  there. Freeze 7 must still be tested on it.
- **Six earlier freezes were replaced.** Two faults would have spoiled RF4: one ended a session at its first block, and
  one made the evaluator fail on real data. Neither was found by the tests that existed then. Section 4 lists every fault.
- **Review is wanted before anything genuine reaches the laptop.** Nothing genuine is on it yet.

## 2. Acceptance criteria and results

Plan R4, sections 9 and 13, sets these for the stage before AP4.

| ID | Criterion | Result | Class |
|---|---|---|---|
| T-1 | Tool-v4 pinned, and tested from its frozen copy under the embedded Python (T1, TR8) | Freeze 7, 31 files, pin 60f28dc2…c885. 75 tests, 0 failed | VERIFIED |
| T-2 | The same tests pass on the laptop (TR8) | Freeze 5: 70 tests, 0 failed. Freeze 7: not yet run there | Freeze 5: VERIFIED. Freeze 7: OUTSTANDING |
| T-3 | Keccak-256 agrees with published vectors and with PyCryptodome, and differs from SHA3-256 (CL-14) | 309 inputs, each of a different length, agree | VERIFIED |
| T-4 | The evaluator follows section 14 and CL-12 | It agrees with a worked example computed separately in the test, and reads geth's real record | VERIFIED for that example |
| T-5 | Kit 2's inputs match the earlier evidence (TR1) | 235 archives equal C6B7D8's pins. 235 last headers equal C6B7D8's, and the 219 from archive 16 on equal geth's (C5I) | VERIFIED |
| T-6 | Kit 1 holds nothing genuine (TR9) | The screen found none of 587 genuine files and 1,651 genuine values | VERIFIED |
| T-7 | The laptop's setup record (TR10) | 11 of 11 checks passed. No library the client names is missing | VERIFIED; preliminary evidence only for the libraries |
| T-8 | The real gate reports the network while it is on (section 9, step 1) | It did, and it passed with the network off, both on the laptop | VERIFIED |
| T-9 | The laptop is offline (section 9, step 2) | The full check passed at 22:18:00Z | VERIFIED at that moment. Since then: NOT_ESTABLISHED until the next check of its network logs |
| T-10 | The saved Wi-Fi networks are forgotten | Windows' command ran, but the count afterwards failed | OUTSTANDING |
| T-11 | Every rule of the plan is tied to code and a test | 30 rows, every named function and test exists (`ppcr_c6b7d9_rf4_tool_v4_trace.md`) | REPORTED: the pairing is Claude's own reading |

## 3. What tool-v4 is

31 files, the standard library only. Its notes, `tool-v4/ppcr_c6b7d9_rf4_tool_v4_notes.md`, list each file, 19 places
where the plan leaves room and how the tools read it (I-1 to I-19), and the known risks.

- **On the laptop:** the runner, its monitor, the node's launcher, the query checks, the targeting rule, the setup and
  transfer checks, and the tests.
- **On the owner's PC only:** the preparation of inputs, the transfer kits, the approval records, the collector, the
  publishing screen, and the evaluator, which needs geth's full record.
- **Unchanged from tool-v3:** the containment gate, the network watcher, the Ctrl+C helper and the collector it builds on.

## 4. Faults found, and the freezes they replaced

Every freeze is kept on the owner's PC. Its pin and the reasons are in `run/freeze-v4/`.

| Freeze | Left the PC | Why it was replaced |
|---|---|---|
| 1 | No | Kit 1's own screen refused it: a test held made-up e-mail addresses |
| 2 | No | **A start that took more than 90 seconds was taken for a sleeping computer, and ended the session at block 0** (reproduced). Also: a session without its record was not counted; selected text in the window could hold up the stop rules; a refused start skipped the final checks |
| 3 | No | **After a watcher finding or an import error, the runner went on to phase D,** where the plan ends RF4 or the session (SC1, SC6). A silent watcher went unnoticed. A fault in the runner cut the node off |
| 4 | No | The setup record could not read a power option that Windows hides |
| 5 | Yes, to the laptop | **The evaluator would have failed on real data** (reproduced: `run/evaluator-real-record/freeze_5.txt`), and left out results the plan promises. See below |
| 6 | No | No test covered SC8 |

**What the evaluator got wrong in freeze 5:**

- Section 14 needs geth's figures for archives 16 to 549. It was given archives 16 to 234, and stopped with an error.
- It added up geth's growth figures to get its database size. C5I's record has a break at epoch 299, where the original
  run was interrupted, so the total came out 1,774,836,744 bytes short. It now reads the size after each archive.
- It left out the fit's residuals, the disk totals with the restart allowance, the growth at some restarts, memory
  scenarios beyond the working set, the overshoots, and the records at each stop and resume (section 4.6).
- It took the runner's word for AC5. It now compares the recorded hashes and state roots itself.

**Why the tests missed these.** They use limits of seconds instead of hours, and made-up data. The faults showed only at
full length, with real data, or where no test existed. Each was found by comparing the code with the plan by hand. So
passing tests are weak evidence here, and more faults of this kind may remain.

## 5. The laptop

- **Stage 1, online.** The owner compared three hashes with the chat, using Windows' own tool. Kit 1's 34 files, the
  embedded Python's 39 files and all 70 tests then passed. Record: `run/laptop/ppcr_c6b7d9_rf4_laptop_stage1.json`.
- **Stage 2, going offline.** Record: `run/laptop/ppcr_c6b7d9_rf4_laptop_stage2.json`.
- **Failed attempts, kept in the records:** commands pasted into Python's window; a script started in a way Windows
  blocks; a first run stopped for a Windows restart. After that, the owner used small helper scripts, which are in
  `laptop-helper/` and `laptop-helper-2/`. They are not part of tool-v4.
- **Measured:** 16.37 GB of memory, about 7.4 GB of it available with no node running; a commit limit of 31.94 GB; 329 GB
  free on C:. C: is encrypted, and two antivirus programs are active. Both add to the background load that R4 lists as a
  limit on RF4's figures.

## 6. Limitations

- **Claude wrote the plan, the tools, the tests and this report,** and will evaluate RF4.
- **The stand-in program behaves as Claude expects Nethermind to.** What Claude got wrong about Nethermind, the tests
  would get wrong too. The progress-line reader was also checked against P1's and P1B's real logs.
- **Never done, by any version:** stopping Nethermind partway through an import (Q4), and the real gate, watcher and
  Nethermind together on the laptop.
- **The 5-minute limit before a forced stop is an assumption.** P1's shutdowns took 2.6, 26.1 and 43.0 seconds as the
  database grew.
- **About 7.4 GB of available memory** means that the laptop's own programs could trigger the memory stop (less than 1.5 GB
  for 30 seconds) before the node reaches its 7 GB limit.
- **The accumulator roots stay a trusted commitment** (DEF-07, OUTSTANDING).
- **The laptop is the owner's computer,** so it is not an independent environment (DEF-09).

## 7. What is withheld, and why

- **The laptop's raw setup and network checks.** They list a personal computer's security programs and settings, and when it
  joined networks. The stage records summarize them and give their SHA-256.
- **The replaced freezes' code.** Their pins and faults are published.
- **The list kit 1 is screened against,** and test output that holds paths of the owner's PC.

## 8. What remains before RF4's first session

1. ChatGPT's review, and any correction it leads to, as a new freeze.
2. The final freeze tested on the laptop, offline (TR8), and the saved networks checked (T-10).
3. Kit 2 on the laptop, and a dry run with no node started.
4. The owner's AP4: the tool's pin, the configuration and the client start check.
5. The client start check, then AP5 for session 1.

Independent human review of these tools is OUTSTANDING.
