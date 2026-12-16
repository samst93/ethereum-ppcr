# C6B7D9 RF4: ChatGPT's joint review of freeze 8 and laptop stage 3, and freeze 9

- **Date:** 2026-12-15.
- **Status:** TOOL_V4_FROZEN (freeze 9). READY FOR CHATGPT'S REVIEW. AP4 DEFERRED. RF4 NOT STARTED.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. Claude also wrote the
  tools and their tests. This is not independent review.
- **The review:** ChatGPT, 2026-12-15, of commits 3f865a8 and c3ca7f5. Its disposition: the dry run accepted within its no-node
  scope; freeze 8 substantially accepted, with targeted corrections requested as freeze 9 before AP4. It was a static review, and is
  advisory. It is not an approval, and not independent human review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** The tests use a stand-in program and made-up data.

## 1. In short

- **All six findings were confirmed on freeze 8.** None was disproved. F8-01 was the serious one: a program did start although
  its last gate check could not be made, in the client probes, the import and the query-only run.
- **Each was tested on freeze 8 before it was corrected.** 15 tests ran on freeze 8's code, and all 15 failed. The results are
  in `run/review-freeze-8/`.
- **Freeze 9 passes its 116 tests** on the owner's PC. It has not run on the laptop yet.
- **Nothing else was changed,** apart from the condition you set in question 4. No limit, threshold or plan rule moved.

## 2. The findings, one by one

| Finding | Freeze 8, in the test | Freeze 9 | Tests |
|---|---|---|---|
| **F8-01** The mandatory last gate check | CONFIRMED for the probe, the import and the query-only run. `last_check` ignored what `gate_now` returned | Only a gate reading made for this start, and passed, lets the program run (`runner.last_check`, `monitor.gate_now`). One that cannot be made is tried once more after 0.25 s. If that fails too, the program is ended without having run. The evaluator checks it again from the records: a program that ran without its own passing check makes AC1 NOT_ESTABLISHED (`evaluate.unchecked_starts`) | `F8-01 import`, `query`, `probe`, `comes back`; `launch_checks` |
| **F8-02** Freshness at the start | CONFIRMED for memory, the free space, and mains power after battery use. A start used a disk reading from before the program was created, and a memory reading up to 10 s old | The disk, memory, the power source and, last, the gate are all read again with the program suspended. A reading that fails refuses the start: an older one never stands in for it. After any battery use, the 60 seconds of mains power are checked here too. Every last check is recorded as an event | `F8-02 memory`, `disk`, `mains` |
| **F8-03** Missing containment evidence | CONFIRMED. The next session, and a second start check, started without any evaluation | Such a run is now suspended "for review", apart from "RF4 has ended". The next approval must name Claude's written evaluation by its SHA-256. This also holds for a run that left no record | `F8-03 review pause`, `start check` |
| **F8-04** Finding verdicts in the estimates | CONFIRMED for both. Archive times and sizes from IMPORT_REJECTED and VALIDITY_FAILED sessions entered the fit and the ratio | Neither is used. What they measured is listed apart (`setAside`), as observed | `finding_sessions` |
| **F8-05** The ratio model's measured total | CONFIRMED, and wider than you described: see below | Every second of import time is accounted for (`evaluate.import_time`) | `import_time_accounts` |
| **F8-06** Unknown gate failures | CONFIRMED. An unknown text was recorded as a containment failure | Three kinds: a known violation, a known "could not be made", and unknown. An unknown one stops the node at once, with the 30-second limit because it may be a violation, and no other node starts. It is recorded as NOT_ESTABLISHED, for review (F8-03) | `unknown_failures`, `known_gate_texts`, `F8-06 unknown failure` |

**F8-05 in detail.**

- R4 keeps each import run's first archive in the measured totals (section 14). That stays.
- **An archive that spans a gap** was in the measured total, although R4 leaves it out of the estimates (section 7).
- **Archives imported by a session that is not used** were missing from the total, and nothing took their place. In the test,
  that made the estimate 7.5% too low.
- Both kinds now take the ratio times geth's seconds, like the archives beyond K.
- The evaluation now gives the total observed, the part in sessions that are used, the measured part, every exclusion with its
  seconds and reason, and the ratio's exact numerator and denominator. The test checks that they add up.

## 3. Your answers to the questions

- **Start check after a run (question 4).** Your condition is now a rule. Once a node has run, a change of tools or configuration needs an
  approval that names Claude's written compatibility assessment. The probes are never repeated against RF4's database. Freeze 8
  accepted other tools without one (`F8-Q4 changed tools`).
- **Offline continuity (laptop question 1).** CORROBORATED, for 2026-12-15T22:18:00Z to 23:22:34Z as the network logs cover it. From then until
  23:23:43Z, the dry run's own checks cover it.
- **The IPv6 route (laptop question 2).** **The "once in 300 times" claim is withdrawn.** There was no null distribution, and the 900 seconds were
  inferred after the observation. The sentence stands in the published stage 3 report, section 3, item 5, which is not edited. This
  record corrects it. The prediction (82 to 86, modulo 900) stays as fixed. If it fails, that alone does not show a reconnection.
- **The skipped PyCryptodome comparison** stays qualified in the same way.

## 4. What else was found on the way

- **Two gaps in the first version of these corrections,** found by the new tests and closed before the freeze. The evaluator
  accepted one start's gate check for the next start. And after a refused start, older readings still counted, so the five attempts
  could be used up within seconds. Each start now needs its own check, and each new attempt needs new readings.
- **A difference between the notes and the code.** Note I-3 said that a gate reading that could not be made counts as missing only if
  the repeat fails too. AC1 has always counted the first one. The stricter code stays, and the note now says so.

## 5. Evidence

| What | Result | Class |
|---|---|---|
| Freeze 9, 32 files, pin aeb4341f…eebf, from its frozen copy under the embedded Python, on the owner's PC | 116 tests, 0 failed: parts 24, kit 11, runner 64, evaluate 17. The comparison with PyCryptodome was skipped there, and passed on the same PC with another Python | VERIFIED |
| The 15 new tests on freeze 8's code | 15 failed, for the reasons in section 2 | VERIFIED |
| Every rule of the plan tied to code and a test | 30 rows; every named function and test exists | REPORTED: Claude's own reading |
| The laptop's dry run judged again by freeze 9's evaluator | CONTAINED, as before | VERIFIED |
| The evaluator on geth's real record | The same figures as freeze 8 | VERIFIED |
| The laptop update, rehearsed on the owner's PC | Online, or with one research file damaged, it stopped and changed nothing. As if offline, on a practice folder in the state stage 3 left, every step passed | VERIFIED for that PC |
| Freeze 9 on the laptop | Not yet run | OUTSTANDING |

## 6. The laptop update

The laptop already holds the research inputs and freeze 8. One helper (`laptop-helper-4/`) updates it offline, in this order:

1. The route test's reading, before anything else.
2. The hashes of the new kit. Then the tools and the research data already there: unchanged.
3. No saved network, the gate's full check, and Windows' logs since 2026-12-15T22:18:00Z. **If any of this fails, nothing is changed.**
4. Freeze 8's tools, list and results move to a folder of their own. Nothing is deleted.
5. Freeze 9's files are copied, and every file is checked again.
6. Freeze 9's 116 tests, then the dry run with freeze 9's pin.

**One departure from TR8.** It asks for the tests on the laptop before any archive reaches it. That was done with freeze 8. For freeze 9 the
archives are already there. The laptop is offline, the tests use their own folders and stand-in program, and the inputs are hashed
before and after.

## 7. Limitations

- **The same author wrote the code, the tests and this record.** The tests show that these faults are gone in these cases. They do
  not show that no others remain.
- **A short interval is left** between the gate's last reading and the program's first instruction.
- **Creating a program suspended** was tested with the stand-in only. Nethermind's behaviour will show in the client start check.

## 8. What stays open

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. Independent human review of these tools is OUTSTANDING.
Freeze 8 and the stage 3 evidence are kept unchanged, and stay valid within their scope. This record grants no approval.
