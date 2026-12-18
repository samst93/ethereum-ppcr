# C6B7D9 RF4: the client start check with freeze 12, on the offline laptop (stage 8)

- **Date:** 2026-12-18. On the laptop from 17:13:59Z to 17:27:28Z; the check itself from 17:17:10Z.
- **Status:** PASS. RF4's sessions NOT STARTED. AP5 NOT ASKED.
- **Basis:** the owner's second approval AP4, given 2026-12-18T17:03:09Z (`run/approval/ppcr_c6b7d9_rf4_owner_approval_3.md`); plan R4, section 9, step 5; CL-11. The owner ran the helper and typed the
  approval record's SHA-256.
- **Review before it:** none. The owner decided on 2026-12-18 to go on without ChatGPT for the time being. Its review of freeze 12 (commit e9dc952) is OUTSTANDING.
- **Written by:** Claude (Anthropic), who corrected and froze freeze 12 after ChatGPT's candidate. This is not independent review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Why again:** the first start check (stage 6) was made with freeze 10. Freeze 12 is another tool pin, so CL-11 asks for a new one, under a new approval.

## 1. Results

| What | Result | Class |
|---|---|---|
| `nethermind.exe --version` | Exit code 0 after 1.5 s | VERIFIED |
| `nethermind.exe --help` | Exit code 0 after 1.0 s | VERIFIED |
| Their output | Byte for byte as in stage 6: 167 and 188,952 bytes. Nothing on the error output | VERIFIED |
| The client's 596 unpacked files (F10-01) | All match pilot P1's bundle list, before the first start and after the last | VERIFIED |
| Containment | CONTAINED by the runner, and when judged again on the owner's PC | VERIFIED |
| Inputs, client files and expected values | 238, 31 and 2 files: unchanged | VERIFIED |
| A database, or files left by a probe | None | VERIFIED |
| The approval | Used once. The ledger names its SHA-256 and that of the check's record, and still begins with stage 6's lines | VERIFIED |
| No connection since 2026-12-15T22:18:00Z | None in Windows' two network logs up to 17:14:22Z. The adapters' counters stand at zero since the restart of 2026-12-17T14:11:56Z; before it, from 2026-12-16, only the logs speak | CORROBORATED |

## 2. Containment

- **The wait:** 6 gate readings, all passed. **During the check:** 5 gate readings, all passed. The final full check passed.
- **The watcher:** 14 readings, longest pause 0.25 s, no error, no finding.
- **The last check before each start:** 0.033 s from the gate's reading to the start, both times.

## 3. What this shows, and what it does not

- **It shows** that freeze 12's runner starts and ends the real client on this laptop, checks its unpacked files before and after, and leaves complete evidence.
- **It does not show** anything about a database, an import, a query, or the client's speed, memory or disk use.
- **The unpacked files** are looked at before and after, not during a run. All readings are samples.

## 4. Records

- `run/laptop/collected/stage-8/` holds the laptop's log, its checks, the ledger and, in `start-check/`, the check's records.
- The help text is not published again. It equals `reports/c6b7d9-pilot-p1-nethermind/pilot/run/nodes-final/probes/help/stdout.txt`.
- A network adapter's product name is replaced. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage8.json` gives every original's SHA-256, so the check's own `RECORDS_MANIFEST.json` matches the originals.
- The helper was rehearsed on the owner's PC in six cases, with a stand-in in Nethermind's place (`run/kit1/ppcr_c6b7d9_rf4_laptop_helper_8.json`).

## 5. Next

1. A review of freeze 12 and this evidence is recommended before session 1.
2. The helper for session 1 is built and rehearsed.
3. The owner is asked for AP5, for session 1 only: from block 1 toward decision point D1, block 1,048,575, for at most 24 hours.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 stay open. This record grants no approval.
