# C6B7D9 pilot P1B: the owner's approval of attempt 2

- **Recorded (UTC):** 2026-12-13T14:49:12Z, after attempt 2 had finished (see "Timing").
- **Given:** in the Claude Code chat, by the repository owner, in answer to the question "Approve revision P1B-2
  and attempt 2 with tool-v3 and runner_config_a2.json?".
- **The owner's words:** "Approved"
- **Earlier approval:** `run/approval/ppcr_c6b7d9_p1b_owner_approval.md` (2026-12-13T01:52:40Z) covered attempt 1
  with tool-v2 and `runner_config.json`. Attempt 1 stopped at the wait and nothing ran. That record is unchanged.

## Timing

- The owner started the runner at 2026-12-13T13:48:53Z (`D:\PPCR_C6B7D9_P1B\runner-a2\runner_record.json`).
- Attempt 2 finished at 14:41:30Z.
- The owner's "Approved" reached Claude only once the computer was back online, after attempt 2 had finished.
  Claude was not running while the computer was offline. This record was therefore written after the run, and
  Claude's own records cannot show when the message was sent.

## What was approved

1. Plan revision P1B-2: the revised containment checks P2, P4 and A1 (section 3), and the transmit-counter
   criterion added to the IC5 verdict rule (section 4). The rest of the IC5 rule is as in revision P1B-1,
   section 3.
2. Attempt 2 under the terms of attempt 1:
   - environment E3: this computer, with the network turned off (Airplane mode) by the owner for the length of
     the sequence, about 55 to 70 minutes; the owner starts the runner;
   - up to 12 runs and 9 query-only follow-ups, each capped at one hour;
   - disk use on D: up to 150 GB in all (60 GB per data folder), with a 5 GB free-space floor.

## The versions approved, and what the run used

Checked when this record was written:

- each file's SHA-256 equals the value below;
- every tool-v3 file still matches its pin (20 of 20);
- the runner record shows that attempt 2's preflight checked this pin file and used this configuration.

| Item | SHA-256 |
|---|---|
| Plan revision P1B-2, ppcr_c6b7d9_p1b_plan_revision_2.md | a20a90917070bd920f424cfe18785dd6105988d1c92bb0ae68ac2119f8c3dfbc |
| tool-v3/SHA256SUMS.txt (the pinned tools) | 3fa93fccc7e62ce016e0d641924aa4ff29290e31831105f6ee2fcb855fa34033 |
| D:\PPCR_C6B7D9_P1B\runner_config_a2.json | 86900289da0e69ce4b322c5035c88b2df142d6b352d28a6f45d46bc9cb85c210 |

## Not approved by this

RF4, P2, any firewall rule or other system setting, any installation or download, any commit or push.
