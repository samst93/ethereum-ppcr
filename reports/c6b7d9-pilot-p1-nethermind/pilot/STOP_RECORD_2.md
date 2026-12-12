# C6B7D9 pilot P1: stop record 2 (the corrective attempt also connected out; the pilot ends)

- **Date:** 2026-12-12.
- **Written by:** Claude, the project's AI research assistant. This is not independent review.
- **Status:** the pilot has ended under plan revision 3: "Any further non-loopback connection, seen by the
  launcher or the watcher. No further runs, and the pilot ends with no further correction."
- **Not run, and not to be run in this pilot:** controls N2, N3, N4 and N5.
- **Verdicts** from the evaluator (`run/evaluate-final`):
  - `PilotVerdict`: FAIL;
  - `VerdictWithCorrectiveAttempt`: FAIL.
- **ConsensusReadiness:** NOT_ESTABLISHED.

## What happened

Run P1-N1-a2 was control N1 again, as the one corrective attempt. It had the same arguments as attempt 1 plus
`--Network.ExternalIpV4 127.0.0.1 --Network.ExternalIpV6 ::1`.

| Time (UTC) | Event | Source |
|---|---|---|
| 21:14:12 | The second network watcher starts, reading the TCP tables every 0.25 s | watcher summary |
| 21:14:24 | The launcher starts the node (PID 43500); the watcher sees it at its next reading | launch record; watcher |
| 21:14:43 | The import is rejected as intended: "Checksum verification failed" | node stdout |
| 21:14:43.343 | The node logs "Using the external IP override: NetworkConfig.ExternalIpV6 = ::1", after the same lines for ExternalIp and ExternalIpV4 | node file log |
| 21:14:48.592 | An entry owned by PID 43500 appears: `tcp6 <own-address>:49754 -> [2607:f2d8:1:3c::4]:443 ESTABLISHED`. The watcher writes its stop file at the same reading | watcher events |
| 21:14:48.84 | The same local port is in TIME_WAIT with no owner: this side closed the connection | watcher events |
| 21:16:21 | The launcher stops the node with Ctrl+C after 90 seconds without a new head. Exit code 130 | launch record |
| 21:16:21 | The sequencer finds the stop file and starts nothing more: "network watcher stop file present … (after P1-N1-a2)". Exit code 2 | sequence record |

- **`<own-address>`** replaces this computer's own public IPv6 address. The watcher never writes it.
- **2607:f2d8:1:3c::4** is api6.ipify.org: its AAAA and reverse (PTR) records agree (stop record 1).
- **The launcher's own sampling** (29 samples, every 4 seconds) did not see the connection. Only the new watcher
  did.

## What it shows

| Point | Classification |
|---|---|
| The node opened a TCP connection to api6.ipify.org on port 443, and it was established | VERIFIED (watcher, entry owned by the node's process) |
| This side closed it within about a quarter of a second | VERIFIED (TIME_WAIT on the same local port) |
| The two overrides were applied and logged as used | VERIFIED (configuration dump; Network.IPResolver lines) |
| Explicit external addresses prevent the lookup, as `--help` implies | FAILED. This was the corrective attempt's premise |
| The connection was an IPv6 address lookup | ASSUMPTION. It rests on the service's purpose and the URL literal in Nethermind.Network.dll; the code path was not traced |
| What was sent | NOT_ESTABLISHED. There was no packet capture. Most likely an HTTPS request, which tells the service this computer's public IPv6 address |
| The connection was refused or blocked | No. It was established |

## What it changes

- **Isolation fails for this client, as configured.** No combination of documented Nethermind 2.3.0 options
  tried in this pilot keeps the node from contacting an outside service. The plan's isolation criterion has
  FAILED.
- **The earlier runs probably made the same lookup.**
  - R1 to R4 and C0 had the same network options as N1's attempt 1, which made such a connection.
  - The lookup came 5 seconds after network start in attempt 2, and those nodes ran 12 to 20 seconds after it.
  - The 4-second sampling missed it in attempt 2, so their clean records do not show that they were offline.
  - "R1 to R4 and C0 made no outbound connection" is therefore NOT_ESTABLISHED. That they made the lookup too is
    an ASSUMPTION.
- **Their execution results are unaffected.**
  - The node had no peers: discovery and the peer manager were off, the peer limit was 0, and every check read 0
    peers.
  - The lookup carries no chain data.
  - The blocks, state roots and receipts the checks compared all match the local archives and geth's values.
- **The rejection controls remain unrun.** Whether Nethermind's era import checks state roots (N4), header
  difficulty (N5), untrusted accumulators (N2) and seals (N3) is still not shown by a control. N1, the checksum,
  rejected its input in both attempts.

## A deviation found afterwards: where the bundle was unpacked

After the last run, a search of the user's AppData and temporary folders found `%TEMP%\.net\nethermind`. It was
created at 21:14:26 UTC, as P1-N1-a2 started.

- **The cause is an operator error:**
  - the launcher passes on the environment of the command that starts it, and does not set
    `DOTNET_BUNDLE_EXTRACT_BASE_DIR` itself;
  - the six earlier runs were started with it set, as plan revision 1 requires, and their launch records list it;
  - the corrective sequence was started without it.
- **The effect:** the .NET host unpacked the 596 bundled files into its default folder, outside the pilot's
  folders, about 245 MB.
- **The code was still the verified release.** All 596 files equal the bundle manifest; the only extra file is the
  node's own startup log (`run/bundle-temp-a2`).
- **The network finding is unaffected.**
- **The folder is left in place** for the owner to decide on.

## Possible next steps (each needs the owner's decision; none is part of this pilot)

1. **A new pilot for N2 to N5 with an outbound block.** The owner, as administrator, adds a Windows Firewall rule
   that blocks outbound traffic from D:\PPCR_C6B7D9_PILOT\client\nethermind.exe, and removes it afterwards.
   - The watcher and the launcher's sampling would still run.
   - Isolation would rest on the rule, which is a system setting change.
2. **A computer or network without outside access** for the controls, or a different client for P2.
3. **Telling Nethermind's developers.** Version 2.3.0 contacts api6.ipify.org with
   `--Network.EnableExternalIpResolution false` and explicit `--Network.ExternalIpV4` and `--Network.ExternalIpV6`.
   - Sending such a report is a message on the owner's behalf, so it is the owner's to send.
   - The records here could support it, after the owner has read them.
