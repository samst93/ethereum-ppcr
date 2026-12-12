# C6B7D9 pilot P1: plan revision 2

- **Date:** 2026-12-12.
- **Written:** after run P1-R1, before run P1-R2.
- **Status:** PILOT_PLAN.md and revision 1 are left unchanged. This addendum states what changes and why.

## What P1-R1 showed

**Nethermind 2.3.0 starts JSON-RPC only after the era import has finished.** Run P1-R1 showed this:

| Event | Seconds after the process started |
|---|---|
| Import of blocks 1 to 8,191 began | 9 |
| Import finished, at 100 % | 180 |
| JSON-RPC answered for the first time | 192.6 |

- **Where it is recorded:** `WaitEnded.rpcUpAfterSeconds` in `runs/P1-R1/launch_record.json`.
- **The head timeline has a single point,** block 8,191. The plan assumed that the head could be watched while
  the import ran. It cannot.
- **Effect on the launcher:** the stall check ("head unchanged for N seconds") applies only once JSON-RPC is
  up. During an import, the only bound is the startup limit (`startupSeconds`). After that limit the launcher
  stops the node and records "JSON-RPC did not come up".

## Estimate for the remaining imports

- **Measured rate:** P1-R1 imported 8,191 blocks with no transactions in about 171 seconds, roughly 48 blocks per
  second.
- **Archives 6 to 15:** these hold 42,854 of the 46,368 transactions in archives 0 to 15, counted from the
  genuine archives.

| Run | Blocks | Estimate at the measured rate | Startup limit before this revision |
|---|---|---|---|
| P1-R2 | 40,960 | about 850 seconds | 1,800 seconds |
| P1-R3 | 81,920 | 1,700 seconds or more | 1,800 seconds |

At 1,700 seconds or more, P1-R3 would very likely hit its startup limit.

## Change

- **The change:** `startupSeconds` for P1-R2 and P1-R3 is raised from 1,800 to 3,600 seconds. That equals the plan's
  one-hour cap per run (`timeoutSeconds`), which is unchanged.
- **What stays the same:** the arguments, targets, checks and all other runs.
- **Where the new specs are:** the specs tool was changed, and the specs were written to the new folder
  D:\PPCR_C6B7D9_PILOT\specs-rev2.
- **Check:** a comparison with the specs P1-R1 ran from found exactly two differences, these two values.
- **Rule from here on:** P1-R1 ran from D:\PPCR_C6B7D9_PILOT\specs. Every later run uses specs-rev2.

## Effect

- **A hung import** is still stopped after one hour at most.
- **Total time:** the plan's estimate of 1 to 3 hours in total still holds.
- **If P1-R3 needs more than one hour,** it will be recorded as a failed run, not extended.
