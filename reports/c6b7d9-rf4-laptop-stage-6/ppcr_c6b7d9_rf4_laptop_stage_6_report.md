# C6B7D9 RF4: the client start check on the offline laptop (stage 6)

- **Date:** 2026-12-15, local time. On the laptop from 2026-12-16T02:36:15Z to 02:41:20Z.
- **Status:** PASS. One point is open before session 1 (section 4). RF4's sessions NOT STARTED. AP5 NOT ASKED.
- **Basis:** the owner's approval AP4, given 2026-12-16T02:05:08Z (`run/approval/ppcr_c6b7d9_rf4_owner_approval_2.md`); plan R4, section 9, step 5;
  CL-11. The owner ran the helper, and typed the approval record's SHA-256.
- **Before it:** ChatGPT's review of freeze 10 and laptop stage 5 (commits f381400 and 18c45ab), 2026-12-15. It accepted both, found F9-01 and F9-02
  resolved, asked for no further freeze before AP4, and recommended asking the owner for AP4. It was static and advisory, and not an approval.
- **Written by:** Claude (Anthropic), the project's AI research assistant, who also wrote the tools. This is not independent review.
- IndependentThirdPartyReproduction: NOT_ESTABLISHED.
- ConsensusReadiness: NOT_ESTABLISHED.

**Nethermind started on the laptop for the first time, twice:** `--version`, then `--help`. Nothing was imported, and there is no database.

## 1. Results

| What | Result | Class |
|---|---|---|
| `nethermind.exe --version` | Exit code 0 after 3.0 s. 2.3.0+8b187c8c, .NET 11.0.0, Windows x64 | VERIFIED |
| `nethermind.exe --help` | Exit code 0 after 1.0 s | VERIFIED |
| Their output | Byte for byte the same as pilot P1's on the owner's PC: 167 and 188,952 bytes. Nothing on the error output | VERIFIED |
| Containment | CONTAINED, by the runner, and by the frozen evaluator on the owner's PC afterwards. See section 2 | VERIFIED |
| New files in the probes' own folders | None | VERIFIED |
| RF4's database folder | Not there before or after | VERIFIED |
| Inputs, client files and expected values | 238, 31 and 2 files, hashed before and after: unchanged | VERIFIED |
| The program's unpacked files | 596 files in RF4's own .NET folder, the number in P1's bundle manifest. Their contents were not checked | VERIFIED for the number; OUTSTANDING for the contents (section 4) |
| The approval | AP4's record was used once, for these two probes. The ledger holds its SHA-256, and that of the check's record | VERIFIED |
| No connection since 2026-12-15T22:18:00Z | None in Windows' two network logs, read up to 2026-12-16T02:41:04Z. The Wi-Fi adapter's counters are the same in every reading since then | CORROBORATED |

Every pin in the record is the approved one: plan, clarifications, freeze 10's tools, configuration and client.

## 2. Containment, and the start sequence with the real program

- **The wait:** 6 readings, all passed. The transmit counters stayed at the first reading's values.
- **During the check:** 6 gate readings, all passed, with no pause longer than 2.0 s. The full check passed at the start and at the end.
- **The watcher** made 21 readings in 5.3 s, with no error. It saw both processes and no network entry at all, not even on the loopback interface.
- **The last check before each start** (F8-01, F8-02) ran for the first time with the real program. Each program was created suspended, checked, and only then
  let run:

| | `--version` | `--help` |
|---|---|---|
| From the gate's reading to the start | 0.038 s | 0.037 s |
| From the program's creation, suspended, to the start | 0.237 s | 0.259 s |
| Memory available at that moment | 7.41 GB | 7.26 GB |
| Commit charge | 40.6% | 40.6% |

So suspending Nethermind, putting it in the job object and letting it run worked on the laptop, both times. That had been tested with the stand-in only.

## 3. What this shows, and what it does not

- **It shows** that these two commands started and finished on the laptop, offline (CL-11). Windows, the laptop's libraries and its antivirus programs did not
  stop them.
- **It does not show** that Nethermind can open a database, import a block or answer a query there, or anything about its speed, memory or disk use.
- **The readings are samples.** The limits of P1B's review addendum (L1) apply.
- **The comparison with P1** is between two computers of the same owner. It is not independent reproduction.

## 4. One point open before session 1: the program's unpacked files

`nethermind.exe` is a single file. At its first start, .NET unpacks 596 files from it into RF4's own folder, and the program runs from those. Later starts use them
again.

- **R4 says** that "every extracted client file equals P1's bundle manifest" (AC3), and CL-11 names that manifest too.
- **Tool-v4 checks** the 31 files of the client's zip against P1's client inventory, `nethermind.exe` included. In P1, though, "bundle manifest" was the name of the
  list of the 596 unpacked files. P1 and P1B compared those as well.
- **So the plan's words and the tools do not clearly match.** Claude found this while checking why the laptop has 596 files, and the owner's PC 597. (The extra
  one is a log that Nethermind wrote there in a later run.)
- **What it means for this check:** little. The executable's SHA-256 is right, and it had just unpacked the files itself. But nothing yet shows that they are unchanged
  when session 1 uses them.

**Proposed, without a change to tool-v4 or the configuration:** the helper for session 1 compares the 596 files with P1's bundle manifest, using the frozen checker, before the
runner starts and again after it ends. If one differs, nothing starts. The list is ready in the checker's form
(`run/bundle/ppcr_c6b7d9_rf4_bundle_files.json`). On the owner's PC it found P1's 596 files right, and only the log extra.

## 5. Records

- `run/laptop/collected/stage-6/` holds the laptop's log, its checks, the ledger and, in `start-check/`, the check's records.
- `probe-help/stdout.txt` is not published again: it equals P1's, `reports/c6b7d9-pilot-p1-nethermind/pilot/run/nodes-final/probes/help/stdout.txt`.
- One program's network adapter has a product name, which is replaced by `<adapter name withheld>`. `run/laptop/ppcr_c6b7d9_rf4_laptop_stage6.json` gives each
  original's SHA-256. So the check's own `RECORDS_MANIFEST.json` matches the originals, not the changed copies.
- **The helper** was rehearsed on the owner's PC in seven cases, with tool-v4's stand-in in Nethermind's place (`run/kit1/ppcr_c6b7d9_rf4_laptop_helper_6.json`).

## 6. Next

1. ChatGPT reviews this evidence and section 4.
2. Then the owner is asked for AP5, for session 1 only: the import from block 1 toward decision point D1, block 1,048,575, for at most 24 hours.
3. ChatGPT's recommendation for sessions is adopted: if a check in the wait cannot be made and no import has begun, the owner will be advised to end the
   attempt, instead of spending hours on a session that can only be INCOMPLETE.

DEF-05, DEF-07, DEF-09, DEF-26, DEF-28, DEF-29 and DEF-30 are unchanged. This record grants no approval.
