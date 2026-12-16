# C6B7D9 RF4: the owner's approval AP4

- **Recorded (UTC):** 2026-12-16T02:06:17Z, before Nethermind was started anywhere for RF4.
- **Given (UTC):** 2026-12-16T02:05:08Z, in the Claude Code chat, by the repository owner, in answer to the question "Do you approve AP4,
  Nethermind's first start on your laptop?". The message before it described what is below.
- **The owner's words:** "Yes, I approve AP4"
- **Before it:** ChatGPT accepted freeze 10 and laptop stage 5 (commits f381400 and 18c45ab) and recommended asking for AP4. That review is
  advisory. It is not this approval.

## What was approved

**The client start check on the owner's laptop (R4, section 9, step 5; CL-11):**

1. `nethermind.exe --version`, then
2. `nethermind.exe --help`,

each on its own, for at most 5 minutes and then up to 30 seconds for a forced stop, with the laptop offline, under the gate and the watcher.

| Item | SHA-256 |
|---|---|
| Tool-v4, freeze 10 (`tool-v4/SHA256SUMS.txt`) | 9bf76c7f5c5b3899bd2a3558e0243f124c67b92ae33d2185a553048510e149be |
| The configuration (`rf4_config.json`) | 450be80648a9f08c2bfc7b1a5643b130267574567cca853a17a28cfdb583b33a |
| Plan R4 | 7b6298a60bceaea14e61bc41c8560f81222fec3df612eebb4daf38f073ae40c7 |
| Clarification record | d17b623f3eeefa8fedde60142bdf31f038fb0f59ece9d231f642cc308bed0ebf |

## The record the runner checks

`ap4.json`, SHA-256 ee60909ff9a9f7be7102d1bfc94e246d3b07b7b3c84d1964414cdd5eadc0f6b2. The owner types this hash on the laptop, from the chat
(CL-6, TR5). On the USB stick it stands only in the manifest that IC6 requires, and the helper does not show it. The record is used up when the first probe is about to start.

## What the owner was told could happen

- If a probe fails, RF4 pauses. Nothing is retried, repaired, downloaded or installed, and another try needs a new approval.
- If a network connection is seen, RF4 ends for good.

## Not approved by this

- Any import, any database and any session: each session needs AP5. Nor AP6 (past decision point D1) or AP7 (deleting RF4's database).
- Starting Nethermind for RF4 on any other computer.
- P2, any download or installation, any purchase, and any commit or push.
