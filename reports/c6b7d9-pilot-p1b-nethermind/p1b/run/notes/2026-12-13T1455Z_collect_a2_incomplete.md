# Note: the first collection of attempt 2's records is incomplete; use collect-a2b

- **Written:** 2026-12-13, about 14:55Z, by Claude.
- **What happened:** the collect tool was started with `--extra` given three times. Its option takes a list
  (`nargs="*"`), and a repeated option keeps only its last value, so `run/collect-a2` holds the 12 run folders
  and `runner-a1` only: `runner-a2` and `logs-a2` are missing. The tool did what it was told; the call was wrong.
- **What was done:** the collection was repeated into `run/collect-a2b`, with the three folders given after one
  `--extra`. That copy holds all 15 folders and is the one used. Both used tool-v3 unchanged.
- **Kept:** `run/collect-a2` and its logs (`run/collect-a2-logs`), as made (T5).
