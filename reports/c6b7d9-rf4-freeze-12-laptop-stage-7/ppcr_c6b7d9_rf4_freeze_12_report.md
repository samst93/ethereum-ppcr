# C6B7D9 RF4: tool-v4 freeze 12, and its dry run on the offline laptop (stage 7)

- **Date:** 2026-12-18. On the laptop from 16:21:37Z to 16:29:50Z.
- **Status:** TOOL_V4_FROZEN (freeze 12). LAPTOP STAGE 7 PASS. READY FOR REVIEW. AP5 ON HOLD. A new AP4 is needed, and has not been given.
- **Who wrote what:** Claude (Anthropic) wrote freezes 1 to 11 and the unfinished evaluator after it. ChatGPT wrote the freeze 12 candidate from that, without being able
  to run it. Claude tested and corrected it, froze it, and wrote this record. Neither assistant is an independent reviewer of freeze 12.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind did not run.** The tests use a stand-in program and made-up data. The client's files on the laptop were only read.

## 1. Why there is a freeze 12

ChatGPT's review of commit 9a5bbb9 (2026-12-15) accepted the client start check within its scope and put AP5 on hold with one blocking finding, **F10-01**: the 596 files
that .NET unpacks from `nethermind.exe` must be checked by the runner before and after a run, and by the evaluator for AC3. It was a static review and is advisory.

- **F10-01 was confirmed on freeze 10:** 11 new tests ran on its code, and all 11 failed (`run/review-freeze-10/`).
- **Freeze 11** (pin 9642c51b…7ef9) answered it, but never left the owner's PC. It refused the empty `keystore/` folder that the client's own zip holds, and its evaluator still accepted
  sessions with other evidence missing.
- **Freeze 12** keeps freeze 11's answer, allows that one folder only while it is empty, and requires the evidence an accepted session rests on (notes I-22, I-24, I-25).

## 2. What Claude corrected in ChatGPT's candidate

The candidate passed its 152 tests. Checks beyond them found three faults:

1. **The laptop helper** stopped whenever `netsh` ended with a code other than 0. This laptop gives code 1 when no network is saved. The helper now accepts that only with `<None>` under "User profiles".
2. **Sessions vanished from the estimates.** Only sessions with whole records reached them, so arena files added by another session, and budgets it had reached, were lost. In a made-up case the size ratio came out
   as 1.2208 instead of 1.2000. Every session that can be read now counts, and any other is named.
3. **INCOMPLETE sessions were not used,** although plan R4, section 7, keeps their measurements. They count again when the session's own records say why evidence was not collected. Evidence that is missing without a reason, or that another record
   contradicts, still rules the session out.

The first came with the candidate. So did the second for the estimates; for the margins, Claude's unfinished draft already left out
sessions with an unreadable record, and the candidate widened that. Of the third, Claude's draft already left out the battery and
disk endings, and the candidate added the forced stop. Reviewing the corrections, Claude also changed:

- a phase D that ran and did not finish is treated as in point 3;
- growth at a restart that was not measured now raises a flag, instead of counting as zero without a word;
- section 4.6's continuity and CL-9's recomputed targets say "not established" or "not made" where records are not whole, instead of leaving the pair out.

`candidate-to-freeze-12.diff` shows every change to ChatGPT's files, and `freeze-10-to-12.diff` every change since the published freeze 10.

## 3. Results

| What | Result | Class |
|---|---|---|
| Freeze 12, 34 files, pin a34f9ece…ad25: its tests on the owner's PC | 154 tests, 0 failed: parts 26, kit 11, runner 89, evaluate 28 | VERIFIED |
| The same tests on the laptop | 154 tests, 0 failed | VERIFIED |
| The 596 unpacked files on the laptop (F10-01) | All match pilot P1's bundle list, also when the laptop's own listing was judged again on the PC | VERIFIED |
| The offline update on the laptop | 282 files checked before, 284 after. The one file not on the lists is the runner's own ledger. Freeze 10 is kept there | VERIFIED |
| The dry run on the laptop | FINISHED. CONTAINED when judged again on the PC; 6 and 32 gate readings; watcher: 242 readings, longest pause 0.25 s, no finding; no program started | VERIFIED |
| The laptop offline at 16:22:17Z | The full check passed | VERIFIED |
| No connection since 2026-12-15T22:18:00Z | See section 4 | CORROBORATED |
| The three earlier dry runs and the start check, as they stand on the laptop | Byte for byte the copies collected in stages 3 to 6 | VERIFIED |
| Every rule of the plan tied to code and a test | 32 rows | REPORTED: Claude's own reading |

## 4. The laptop was restarted once

It was last started at 2026-12-17T14:11:56Z. A restart resets the network adapters' counters.

- **Since that start:** the Wi-Fi adapter's counters show nothing sent.
- **From the last reading on 2026-12-16 (about 02:41Z) to the restart:** only Windows' two network logs speak. They show no connection.

So "offline since 2026-12-15T22:18:00Z" is CORROBORATED, not VERIFIED.

## 5. What did not go as planned

- **In the rehearsal on the owner's PC the helper's dry run was refused.** The practice configuration named an offline time that was older than that PC's last connection, so the refusal was right. With a new
  time, the dry run alone FINISHED and was CONTAINED. The helper's first uninterrupted run with its dry run passing was the one on the laptop.
- **Evidence removals.** From one whole made-up session, 438 single changes were tried, with the records' list written again each time (`run/checks/evidence_removals.txt`).
  - **18 were still accepted as a whole session:** adapters' names; an adapter without traffic missing from the final reading, or one of its counters; the "seen" time of an archive end; the head after the
    import, empty (plausible after a capped stop); and 60 seconds cut from the memory, disk or progress series, which R4 allows up to 5 minutes.
  - **4 more left an INCOMPLETE session whose measurements are used,** as R4 asks: cuts in the gate, memory and disk series. An archive that spans a gap of more than 5 minutes is left out.

## 6. Limitations

- Claude and ChatGPT wrote the tools, their tests and the reviews so far. **Independent human review is OUTSTANDING.**
- The unpacked files are looked at before and after a run, not during it.
- An import that never writes a progress line is treated as missing evidence, so its memory readings are not used.
- The helper understands the answers of an English Windows only. In another language it stops.
- The published records are copies with a network adapter's product name replaced. In `run/review-freeze-10/` the owner's home folder is replaced. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage7.json` gives every original's SHA-256, so the dry run's own
  `RECORDS_MANIFEST.json` matches the originals.

## 7. Next

1. Review of freeze 12 and this evidence.
2. The owner is asked for a new AP4: the client start check again, with freeze 12. The first AP4 is used up.
3. After that evidence is reviewed, the owner is asked for AP5, for session 1 only.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 stay open. The plan, the limits, the configuration and kit 2 are unchanged. This record grants no approval.
