# C6B7D9 RF4: freeze 8 and the dry run on the offline laptop (stage 3)

- **Date:** 2026-12-15. On the laptop from 23:16:41Z to 23:23:47Z.
- **Status:** PASS, with one observation not explained (section 3). RF4 NOT STARTED. AP4 NOT GIVEN.
- **Plan:** R4, section 9, steps 3 and 4, with clarifications CL-6 to CL-14, under approvals AP1, AP2, AP3, AP8 and AP9.
- **Written by:** Claude (Anthropic), the project's AI research assistant, who also wrote the tools. This is not independent review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind has not run.** It is unpacked on the laptop. The dry run starts no node, and measures nothing about Nethermind.

## 1. Results

| What | Result | Class |
|---|---|---|
| Kit 1 with freeze 8 | 36 files, 0 problems. The owner compared four SHA-256 values with the chat, and the helper compared them too | VERIFIED |
| The embedded Python | 39 files, the same as in stage 2 | VERIFIED |
| Freeze 8's tests on the laptop | 100 tests, 0 failed: parts 22, kit 11, runner 53, evaluate 14. Inside one of them, the comparison of Keccak with PyCryptodome was skipped, because that library is not there. It ran on the owner's PC with another Python | VERIFIED |
| Saved Wi-Fi networks | None. This closes stage 2's open point | VERIFIED |
| Offline at 23:17:31Z | The gate's full check passed | VERIFIED |
| No connection since 22:18:00Z | No connection in Windows' two network logs up to 23:22:34Z. See section 3 | CORROBORATED |
| Kit 2 on the laptop | 282 files with kit 1's, 0 problems. Nothing of it was copied before all the tests and checks above had passed | VERIFIED |
| Nethermind unpacked | 31 files, 0 problems, not started | VERIFIED |
| The dry run | FINISHED. See section 2 | VERIFIED |

Every pin in the dry run's record equals the one fixed before the laptop trip: plan, clarifications, tools, configuration and client.

## 2. The dry run

The dry run makes every check of a session, for one minute, with no node.

- **Offline throughout.** 6 checks passed before the start and 32 during the run, with no pause longer than 2.01 s. The full
  check passed at the start and at the end. No hardware adapter's transmit counter moved.
- **The watcher** made 242 readings, with no error and no finding. The longest pause was 0.252 s.
- **Containment evidence is complete.** The runner's verdict, and the frozen evaluator's on the owner's PC afterwards: CONTAINED.
- **Files:** 238 inputs, 31 client files and 2 expected-value files were hashed before and after, and are unchanged.
- **Final checks took 2.0 s;** R4 allows 8 minutes. Windows probably still held the files in memory, since they had just been
  copied and checked. After a long session this will take longer, and each session records it.
- **Conditions before any node:** 7.4 GB of 16.4 GB memory available, rising to 7.5 to 8.0 GB during the run. Commit charge 40
  percent. 326 GB free. On mains power, battery at 100 percent. No restart pending.

## 3. The observation that is not explained

**What was seen.** The Wi-Fi adapter's IPv6 default route had 804 seconds left at 22:18:00Z. It should have run out at about
22:31. At 23:17:31Z, still offline, it had 832 seconds left. Read alone, that could mean that a router's message arrived
in between, which would need a connection.

**What speaks against a connection:**

1. Windows' two network logs hold no connection in that time. On this laptop they did show the owner's test connection in stage 2.
2. The adapter's transmit and receive counters are exactly the same at both times (313,013 and 924,037 bytes). In stage 2, the
   counters started again from near zero when the adapter connected.
3. One of the adapter's two DNS servers, a public one, was gone at 23:17:31Z. That fits an entry that expired and was not renewed.
4. No saved network was left to join.
5. The end of the route's lifetime moved by 3,599 s, four times 900 s to within a second. The router's setting is probably
   900 s, since 896 s were left moments after the test connection. The value seems to start again each time it runs out.
   By chance, an agreement this close would come up about once in 300 times.

**Conclusion.** That the laptop stayed offline is CORROBORATED. Why Windows shows the route this way is NOT_ESTABLISHED.

**A test for the next laptop step.** If nothing renews the route and the adapter is not reset, the time it runs out, in Unix seconds
modulo 900, will again be between 82 and 86. The prediction is fixed here, before that reading. If the laptop restarts first, the
test cannot be made. The readings are in `ppcr_c6b7d9_rf4_continuity.json`.

**It does not touch the dry run.** Containment there rests on its own checks, made every 2 seconds.

## 4. What this does not show

- That Nethermind starts or works on the laptop. Only the client start check can show the first, and only session 1 the second.
- That the network logs would record every possible kind of connection.
- Anything about Nethermind's memory, disk use or speed.
- Independent reproduction: the laptop is the owner's, and the tools are Claude's.

## 5. Records

- `run/laptop/collected/stage-3/` holds the laptop's log, test results and checks. `dry-run/` in it holds the dry run's records.
- **One change was made to them:** a program's network adapter has a product name, which is replaced by `<adapter name withheld>`. The
  originals stay on the owner's PC. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage3.json` gives each original's SHA-256. So
  the dry run's own `RECORDS_MANIFEST.json` matches the originals, not the changed copies.

## 6. Next

1. ChatGPT reviews freeze 8 together with this evidence.
2. Then the owner is asked for AP4: freeze 8's pin, the configuration and the client start check.
3. The client start check, with the route test above.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. This record grants no approval.
