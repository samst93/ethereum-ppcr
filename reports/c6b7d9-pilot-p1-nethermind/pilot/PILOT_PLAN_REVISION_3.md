# C6B7D9 pilot P1: plan revision 3 (the corrective attempt after stop record 1)

- **Date:** 2026-12-12.
- **Written:** after stop record 1, before any further run.
- **Status:** PILOT_PLAN.md, revisions 1 and 2, and STOP_RECORD_1.md are left unchanged. This addendum states what
  changes and why.

## The owner's decision

On 2026-12-12 the owner answered the question in stop record 1 with **"Rerun with the fix"**. That was the first
option:

- add the two external address options to the remaining controls;
- rerun N1 as attempt 2, keeping attempt 1 recorded as FAIL_NETWORK;
- then run N2 to N5;
- end the pilot for good if any further outside connection appears.

## How this fits the plan

PILOT_PLAN.md section 8 has two rules that apply:

1. **Network rule:** "A run shows a connection to a non-loopback address. No further runs; report."
   - The report is stop record 1.
   - The further runs below happen only because the owner decided so after reading it.
2. **Corrective-attempt rule:** "At most one corrective attempt, and only for a cause identified in the records at
   the configuration level."
   - **The cause, at the configuration level:**
     - attempt 1 set an external IPv4 address (`--Network.ExternalIp 127.0.0.1`) but no external IPv6 address;
     - the node then contacted api6.ipify.org, an IPv6 lookup service (stop record 1).
   - **Why the fix should work:** `--help` describes `--Network.ExternalIpV6` this way: "When unset and
     `EnableExternalIpResolution` is enabled, it is resolved automatically." It says explicit overrides "are still
     used".
   - **Why the cause is not certain:** resolution was disabled in attempt 1. So the node did not behave as `--help`
     describes, and the fix rests on the assumption that an explicit address prevents the lookup.
   - **This is the pilot's one corrective attempt.** Whatever its result, no further correction follows.

Section 7 says "A run is not repeated until it passes". N1 is run again once, as this corrective attempt; it is
not repeated after that.

## What changes

### 1. The remaining controls' arguments

- **The change:** add `--Network.ExternalIpV4 127.0.0.1 --Network.ExternalIpV6 ::1` after
  `--Network.ExternalIp 127.0.0.1`. That leaves no external address for the node to look up.
- **Everything else stays:**
  - every other argument;
  - the import inputs and the target;
  - the 90-second stable wait, the 1,800-second startup limit and the 3,600-second run cap;
  - the "observe" check.
- **N1's attempt 2** is `P1-N1-a2`, with a new run folder (`runs/P1-N1-a2`) and a new, empty database
  (`db/n1-a2`). Attempt 1's folders are left as they are. Its follow-up, if needed, is `P1-N1-a2q`.
- **Where the specs are:** `D:\PPCR_C6B7D9_PILOT\specs-rev3`, 10 specs.
  - They are derived from `specs-rev2` by `ppcr_c6b7d9_pilot_specs.py derive3`.
  - A comparison with their sources found only the expected differences (ONLY_EXPECTED_DIFFERENCES): the four
    added arguments, plus the new name, folders and note for N1's attempt 2.
- **Before any run,** the new options are checked against `--help` with the existing options check, into a new
  record.

### 2. A second network watcher

The launcher's own sampling (every 4 seconds, filtered to the node's process) is unchanged. A new tool,
`ppcr_c6b7d9_pilot_netwatch.py`, runs beside it for the whole sequence.

- **Which process it watches:** every process whose image is `D:\PPCR_C6B7D9_PILOT\client\nethermind.exe`. It
  identifies them by their full image path through the Windows API.
- **How it reads the tables:**
  - every 0.25 seconds, the TCP connection tables for IPv4 and IPv6, through `GetExtendedTcpTable`, a read-only
    Windows call;
  - once a second, the UDP endpoint tables.
- **When it reports a finding** (any one of these):
  1. **An open connection:** a TCP entry owned by the node, in any state, whose remote address is not loopback.
  2. **A closed connection seen open before:** an entry with no owner (Windows shows closed connections in
     TIME_WAIT this way), on a local port the node was seen to use, whose remote address is not loopback.
  3. **A lookup service:** a new entry with no owner, or owned by the node, whose remote address is one of the
     IP-lookup services. This catches a connection that opened and closed between two readings, if Windows keeps
     its closed state.
     - **The addresses,** resolved by DNS on 2026-12-12 before the runs:
       - 5.9.17.229 for 4.ident.me;
       - 2a01:4f8:160:91c1::10 for 6.ident.me;
       - 2607:f2d8:1:3c::4 for api6.ipify.org.
     - **Left out on purpose:** api.ipify.org's IPv4 addresses (172.67.74.152, 104.26.12.205 and 104.26.13.205).
       They belong to Cloudflare and are shared with many other websites, so a match would not identify the
       service.
- **What it ignores:** entries owned by other programs. They are never recorded.
- **What it records:**
  - every new entry the node owns, with loopback entries counted and only the first 200 listed;
  - every finding;
  - the processes it saw;
  - how often it actually read the tables, including the longest gap between two readings.
- **Privacy:**
  - this computer's own addresses are written as `<own-address>`;
  - remote addresses that are not public are written as `<non-global-address>`;
  - public remote addresses are written in full, because they show what was contacted.
- **On a finding,** it writes a stop file. The sequencer reads that file before every run and starts nothing once it
  exists.
- **Limits:**
  - **UDP sends** are not visible in these tables; only bound UDP endpoints are.
  - **DNS lookups** are made by the Windows DNS Client service, so they are not attributed to the node.
  - **A short connection to another address,** opened and closed between two readings, can still be missed.
  - **The lookup services** could answer from addresses other than the three above.

### 3. The sequencer

`ppcr_c6b7d9_pilot_sequence.py` gains `--stop-file`. If that file exists, no further run or follow-up starts, and
the sequence stops with the watcher's finding as its reason. Its own rules are unchanged:

- a launcher failure stops the sequence;
- a non-loopback entry in a launch record stops it;
- a node that exits by itself gets its query-only follow-up.

### 4. The evaluator

- **Attempt 2's criteria:** `P1-N1-a2` is judged by N1's criteria:
  - head 0;
  - the mainnet genesis;
  - a checksum-failure line present in the run and absent from control C0.
- **The watcher's findings:** a finding counts as a non-loopback connection of the run whose node process it names.
  It can only turn that run's verdict into FAIL_NETWORK.
- **Two pilot verdicts:**
  - **`PilotVerdict` (primary):** the fixed criteria of section 7, over every attempt. Attempt 1 saw a non-loopback
    connection, so this verdict can no longer be PASS_PILOT. It stays FAIL whatever attempt 2 shows.
  - **`VerdictWithCorrectiveAttempt` (secondary, defined here before the runs):** the same rules, with N1 judged by
    attempt 2 instead of attempt 1.
    - It answers one question: did the remaining controls behave as expected once the configuration was corrected?
    - It never replaces the primary verdict.
    - It does not cover runs R1 to R4 or C0, whose isolation stays NOT_ESTABLISHED (stop record 1).
- **Before any run,** the evaluator's test gains cases for these rules and must pass, into a new record.

### 5. The number of runs

The approval of 2026-12-12 covered up to 10 runs and up to 9 query-only follow-ups.

- **Runs:** with N1's attempt 2 the pilot has 11. The owner's decision covers the eleventh.
- **Follow-ups:** the limit of 9 is unchanged. None has been used so far.

## What does not change

- **For N1 to N5:** the expected heads, the log patterns, the control runs used for comparison, and N3's role as an
  observation.
- **The launcher:** unchanged, with its 4-second sampling.
- **Earlier runs:** R1 to R4 and C0 are not rerun. Their results and their NOT_ESTABLISHED isolation stand as stop
  record 1 describes them.
- **The other stop conditions** of section 8, including Cancel at any firewall prompt.

## Stop conditions for this attempt

- **Any further non-loopback connection,** seen by the launcher or the watcher. No further runs, and the pilot ends
  with no further correction.
- **The node refuses one of the new options,** for example it exits at start or reports an invalid value. That is
  the corrective attempt's result: stop and report.
- **A tool fails,** whether the launcher, the watcher or the sequencer. Stop and report; no run is repeated.
