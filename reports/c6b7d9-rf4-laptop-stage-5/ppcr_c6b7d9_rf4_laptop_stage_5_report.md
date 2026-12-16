# C6B7D9 RF4: freeze 10 and its dry run on the offline laptop (stage 5)

- **Date:** 2026-12-15, local time. On the laptop from 2026-12-16T01:47:18Z to 01:54:24Z.
- **Status:** PASS. RF4 NOT STARTED. AP4 NOT GIVEN.
- **Basis:** ChatGPT's review of freeze 9, which asked for the tests and the dry run again under the corrected pin; plan R4, section 9 and TR8;
  approvals AP1, AP2, AP3, AP8 and AP9. The owner ran the helper.
- **Written by:** Claude (Anthropic), the project's AI research assistant, who also wrote the tools. This is not independent review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** The dry run starts no node, and measures nothing about Nethermind.

## 1. Results

| What | Result | Class |
|---|---|---|
| Before the update: freeze 9's tools and the research inputs on the laptop | 282 files, 0 problems | VERIFIED |
| Saved Wi-Fi networks | None | VERIFIED |
| Offline at 01:47:19Z and 01:47:53Z | The gate's full check passed both times | VERIFIED |
| No connection since 2026-12-15T22:18:00Z | None in Windows' two network logs, read up to 2026-12-16T01:53:07Z. The Wi-Fi adapter's counters are the same in every reading since then | CORROBORATED |
| The update | Freeze 9's files moved to a folder of their own. Then 282 files checked, 0 problems. Nothing was deleted | VERIFIED |
| The embedded Python | 39 files, the same as before | VERIFIED |
| Freeze 10's tests on the laptop | 129 tests, 0 failed: parts 24, kit 11, runner 76, evaluate 18. The comparison with PyCryptodome inside one of them was skipped, because that library is not there | VERIFIED |
| The dry run with freeze 10 | FINISHED. See section 2 | VERIFIED |
| The route prediction fixed in stage 4 | It held: 1,884.0, predicted 1,882 to 1,886. See section 3 | VERIFIED |

Every pin in the dry run's record is the expected one: plan, clarifications, freeze 10's tools, configuration and client.

## 2. The dry run

- **The wait before it (F9-01):** 6 readings from the start of phase B, all passed. None failed, none could not be made, and the transmit counters
  stayed at the first reading's values. The next check followed the last of them after 0.50 s.
- **During the run:** 32 checks, all passed, with no pause longer than 2.02 s. The full check passed at the start and at the end. No hardware adapter's
  transmit counter moved.
- **The watcher** made 242 readings, with no error and no finding. The longest pause was 0.252 s.
- **Containment evidence is complete.** The runner's verdict, and the frozen evaluator's on the owner's PC afterwards: CONTAINED.
- **Files:** 238 inputs, 31 client files and 2 expected-value files were hashed before and after, and are unchanged.
- **Final checks took 2.1 s;** R4 allows 8 minutes. Windows probably still held the files in memory.
- **Conditions before any node:** 7.2 GB of 16.4 GB memory available. Commit charge at most 41 percent. 330 GB free. On mains power. No restart pending.

## 3. The route test

**Fixed in the stage 4 report, before this reading:** the time when the offline adapter's IPv6 route runs out, modulo 3,600, would be between 1,882 and 1,886, if the
adapter is not reset and the laptop is not restarted. The laptop was last started at 2026-12-15T21:42:09Z, before it went offline.

**It was 1,884.0.** 2,645 seconds were left at 01:47:19Z. The one-hour cycle gives 2,646. Since stage 4, the value had run out once more and started again.

- This supports the description: the value runs in a cycle of one hour.
- **Why Windows shows it so stays NOT_ESTABLISHED.** The test does not single out a cause.
- The question behind it was whether the laptop had been connected. Nothing in these readings points to that. No further route test is planned.

## 4. What this does not show

- That Nethermind starts or works on the laptop. Only the client start check can show the first, and only session 1 the second.
- That the network logs would record every possible kind of connection.
- Independent reproduction: the laptop is the owner's, and the tools are Claude's.

## 5. Records

- `run/laptop/collected/stage-5/` holds the laptop's log, test results and checks. `dry-run/` in it holds the new dry run's records.
- One program's network adapter has a product name, which is replaced by `<adapter name withheld>`. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage5.json`
  gives each original's SHA-256. So the dry run's own `RECORDS_MANIFEST.json` matches the originals, not the changed copies.
- The stick also brought back the dry runs of stages 3 and 4. They are unchanged, and not published again.

## 6. Next

1. ChatGPT reviews freeze 10 (commit f381400) together with this evidence.
2. Then the owner is asked for AP4: freeze 10's pin, the configuration and the client start check.
3. The client start check.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. This record grants no approval.
