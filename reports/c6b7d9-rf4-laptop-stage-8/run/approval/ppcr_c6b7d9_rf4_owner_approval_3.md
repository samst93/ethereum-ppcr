# C6B7D9 RF4: the owner's second approval AP4, for freeze 12

- **Recorded (UTC):** 2026-12-18T17:03:46Z, before Nethermind was started with freeze 12.
- **Given (UTC):** 2026-12-18T17:03:09Z, in the Claude Code chat, by the repository owner, in answer to the question "Do you approve AP4: Nethermind's start check on
  the laptop with freeze 12?". The message before it described what is below.
- **The owner's words:** "Yes, I approve AP4"
- **Review before it:** none of freeze 12. The owner decided the same day to go on "without ChatGPT for the time being". ChatGPT's review of commit e9dc952 is OUTSTANDING, and so is
  independent human review. The owner was told this before approving.

## What was approved

**The client start check on the owner's laptop, again (R4, section 9, step 5; CL-11):** `nethermind.exe --version`, then `nethermind.exe --help`, each on its own, for at most 5 minutes and then up to
30 seconds for a forced stop, with the laptop offline. Once.

| Item | SHA-256 |
|---|---|
| Tool-v4, freeze 12 (`tool-v4/SHA256SUMS.txt`) | a34f9ece621b649373bc4da5402ef4c08b09e6fd17a1bebe9240d2d56197ad25 |
| The configuration (`rf4_config.json`) | 450be80648a9f08c2bfc7b1a5643b130267574567cca853a17a28cfdb583b33a |
| Plan R4 | 7b6298a60bceaea14e61bc41c8560f81222fec3df612eebb4daf38f073ae40c7 |
| Clarification record | d17b623f3eeefa8fedde60142bdf31f038fb0f59ece9d231f642cc308bed0ebf |

## The record the runner checks

`ap4-freeze-12/ap4.json`, SHA-256 32e0587e69d859ce6f393302f559bec7446eca90fe8efd110ec559a38b4ff7a2. The owner types this hash on the laptop, from the chat (CL-6, TR5). The record is used up when the
first probe is about to start. The first AP4 record (ee60909f…f6b2) was used up on 2026-12-16 and stays as it is.

## What the owner was told could happen

- If a start fails, the work pauses. Nothing is retried, repaired or downloaded, and another try needs a new approval.
- If a network connection is seen, RF4 ends for good.

## Not approved by this

- Any import, any database and any session: each session needs AP5. Nor AP6 or AP7.
- Starting Nethermind for RF4 on any other computer.
- Any push to GitHub.
