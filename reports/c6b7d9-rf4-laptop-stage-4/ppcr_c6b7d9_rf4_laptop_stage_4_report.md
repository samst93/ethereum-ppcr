# C6B7D9 RF4: freeze 9 and its dry run on the offline laptop (stage 4)

- **Date:** 2026-12-15, local time. On the laptop from 2026-12-16T00:41:27Z to 00:48:58Z.
- **Status:** PASS. RF4 NOT STARTED. AP4 NOT GIVEN.
- **Basis:** ChatGPT's review of 2026-12-15, which asked for freeze 9's tests and a repeated dry run by an offline update; plan R4, section 9
  and TR8; approvals AP1, AP2, AP3, AP8 and AP9. The owner ran the helper.
- **Written by:** Claude (Anthropic), the project's AI research assistant, who also wrote the tools. This is not independent review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** The dry run starts no node, and measures nothing about Nethermind.

## 1. Results

| What | Result | Class |
|---|---|---|
| Before the update: freeze 8's tools and the research inputs on the laptop | 282 files, 0 problems, unchanged since stage 3 | VERIFIED |
| Saved Wi-Fi networks | None | VERIFIED |
| Offline at 00:41:27Z and 00:42:52Z | The gate's full check passed both times | VERIFIED |
| No connection since 2026-12-15T22:18:00Z | None in Windows' two network logs, read up to 2026-12-16T00:47:44Z. See section 3 | CORROBORATED |
| The update | Freeze 8's files moved to a folder of their own. Then 282 files checked, 0 problems. Nothing was deleted | VERIFIED |
| The embedded Python | 39 files, the same as in stages 2 and 3 | VERIFIED |
| Freeze 9's tests on the laptop | 116 tests, 0 failed: parts 24, kit 11, runner 64, evaluate 17. The comparison with PyCryptodome inside one of them was skipped, because that library is not there | VERIFIED |
| The dry run with freeze 9 | FINISHED. See section 2 | VERIFIED |

Every pin in the dry run's record is the expected one: plan, clarifications, freeze 9's tools, configuration and client.

## 2. The dry run

- **Offline throughout.** 6 checks passed before the start and 32 during the run, with no pause longer than 2.02 s. The full check
  passed at the start and at the end. No hardware adapter's transmit counter moved.
- **The watcher** made 242 readings, with no error and no finding. The longest pause was 0.252 s.
- **Containment evidence is complete.** The runner's verdict, and the frozen evaluator's on the owner's PC afterwards: CONTAINED.
- **Files:** 238 inputs, 31 client files and 2 expected-value files were hashed before and after, and are unchanged.
- **Final checks took 2.0 s;** R4 allows 8 minutes. Windows probably still held the files in memory.
- **Conditions before any node:** 7.9 GB of 16.4 GB memory available. Commit charge at most 41 percent. 326 GB free. On mains power. No restart pending.

A dry run starts no program, so it does not use freeze 9's last check before a start. Only the tests with the stand-in cover that.

## 3. The route test: the prediction held, and the explanation behind it was wrong

**The prediction,** fixed in the stage 3 report before this reading: the time when the offline adapter's IPv6 route runs out, in Unix seconds
modulo 900, would again be between 82 and 86. **It was 83.9.**

**But the explanation was wrong.** Stage 3 supposed that the value starts again at 900 seconds each time it runs out. Then it could never
be above 900. It was **2,996 seconds** at 00:41:27Z.

**What fits all the readings** is a cycle of one hour. 3,600 is four times 900, so the test modulo 900 could not tell the two apart. Let T be the
moment the route should have run out, 2026-12-15T22:31:24Z.

| Reading | Seconds left | T minus the time, modulo 3,600 | The same, modulo 900 |
|---|---|---|---|
| 22:18:00Z | 804 | 804 | 804 |
| 23:17:31Z | 832 | 833 | 833 |
| 00:41:27Z | 2,996 | 2,997 | 297 |
| 00:48:53Z | 2,550 | 2,551 | 751 |

- **REFUTED:** that the value starts again at 900 seconds.
- **NOT_ESTABLISHED:** why Windows shows it in a cycle of one hour. The hour was found after the readings, so it is a description, not a result.

**What speaks against a connection,** besides the logs and the absence of saved networks:

1. The adapter's counters are exactly the same in all readings since 22:18:00Z (313,013 bytes out, 924,037 in).
2. Between stages 3 and 4, the adapter's two public IPv6 addresses were gone, as its public DNS server was before. They expired and nothing
   renewed them. A router's message would normally do that.

So "no connection since 22:18:00Z" stays CORROBORATED, with more support than in stage 3.

**The next prediction,** fixed here before the next reading: the time when the route runs out, modulo **3,600**, will be between 1,882 and 1,886, if the adapter is
not reset and the laptop is not restarted. If it fails, that alone does not show a reconnection. The readings are in
`ppcr_c6b7d9_rf4_continuity_2.json`.

## 4. What this does not show

- That Nethermind starts or works on the laptop. Only the client start check can show the first, and only session 1 the second.
- That the network logs would record every possible kind of connection.
- Independent reproduction: the laptop is the owner's, and the tools are Claude's.

## 5. Records

- `run/laptop/collected/stage-4/` holds the laptop's log, test results and checks. `dry-run/` in it holds the new dry run's records.
- One program's network adapter has a product name, which is replaced by `<adapter name withheld>`. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage4.json`
  gives each original's SHA-256. So the dry run's own `RECORDS_MANIFEST.json` matches the originals, not the changed copies.
- The stick also brought back stage 3's dry run from the laptop. It is unchanged, and not published again.

## 6. Next

1. ChatGPT reviews freeze 9 (commit 7a07ced) together with this evidence.
2. Then the owner is asked for AP4: freeze 9's pin, the configuration and the client start check.
3. The client start check, with the new prediction's reading first.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. This record grants no approval.
