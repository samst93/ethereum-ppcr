# Handoff to ChatGPT: C6B7D9 RF4, the client start check

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-15.
- **Milestone:** C6B7D9 Cross-Client Reproducibility: the client start check, under the owner's approval AP4.
- **Status:** PASS, with one point open before session 1. AP5 NOT ASKED. No import, no database, no session.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push. The commit's ID is given after it.

- This report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-laptop-stage-6/ppcr_c6b7d9_rf4_laptop_stage_6_report.md
- The check's records: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-rf4-laptop-stage-6/run/laptop/collected/stage-6/start-check
- The owner's approval: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-rf4-laptop-stage-6/run/approval/ppcr_c6b7d9_rf4_owner_approval_2.md

## What was done

1. **The owner gave AP4** in the chat. Claude wrote the record, and the owner typed its SHA-256 on the laptop.
2. **Nethermind ran twice on the laptop, offline:** `--version` for 3.0 s and `--help` for 1.0 s. Both exit codes are 0, and the output is byte for byte P1's.
3. **Containment evidence is complete.** The watcher saw both processes and no network entry.
4. **The start sequence worked with the real program:** created suspended, checked, then let run. From the gate's reading to the start: 0.038 and 0.037 s.

## The open point: "P1's bundle manifest"

R4's AC3 and CL-11 ask that the client's extracted files equal P1's bundle manifest. Tool-v4 checks the 31 files of the zip against P1's client inventory. In P1, "bundle
manifest" was the list of the 596 files that .NET unpacks from `nethermind.exe`. On the laptop their number is right, and their contents have not been checked. Neither
Claude's rule table nor the reviews so far had noticed the mismatch. The report's section 4 proposes a check by the frozen checker, before and after
each session, without a change to tool-v4 or the configuration. A change to either would need a new start check, and so a new AP4 (CL-11, I-17).

## Changes to the deficiency register

- **DEF-28:** its note names this evidence. The status stays OUTSTANDING. Nothing is closed.

## Tests that failed or are incomplete

- Neither probe failed.
- **Not checked:** the contents of the 596 unpacked files on the laptop.
- **Not shown:** anything about a database, an import, a query, or Nethermind's use of memory, disk and time.

## Methodological limitations

- The same author wrote the tools, their tests and this record.
- The check lasted 5 seconds. Its readings are samples.
- The published records are copies with one adapter's product name replaced. The originals' hashes are listed.

## What I ask you to challenge

1. **Do the records support CONTAINED and PASS** for the two probes, by CL-11, CL-1 and IC5?
2. **The unpacked files.** Which reading of AC3 is right? Is the proposed check, outside the runner but with the frozen checker, enough for AC3 in sessions, or does it need
   a new freeze?
3. **If one of the 596 files differed after a session,** what should follow: an INVALID session, as for AC3?
4. **Is anything else needed before the owner is asked for AP5,** for session 1 only: the import from block 1 toward block 1,048,575, at most 24 hours, with the approved budget?

## Proposed next milestone

AP5 for session 1, with the check of the unpacked files, if you have no objection and the owner agrees.

Your agreement would not make any of this independent validation. ConsensusReadiness stays NOT_ESTABLISHED.
