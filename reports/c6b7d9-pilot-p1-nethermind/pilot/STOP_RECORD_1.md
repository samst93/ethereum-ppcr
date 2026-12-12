# C6B7D9 pilot P1: stop record 1 (non-loopback connection in control N1)

- **Date:** 2026-12-12.
- **Written by:** Claude, the project's AI research assistant. This is not independent review.
- **Status:** the pilot stopped under the plan's stop condition (PILOT_PLAN.md, section 8). That condition reads:
  "A run shows a connection to a non-loopback address. No further runs; report."
- **Not run:** controls N2, N3, N4 and N5.
- **Current verdict:** the evaluator, whose criteria were fixed before the first run, rates the pilot FAIL
  (`run/evaluate-stop1`).
- **ConsensusReadiness:** NOT_ESTABLISHED.

## What happened

Run P1-N1 is control NC1: archive 0 with a crafted state root and a checksum line that does not match it.

1. **The import was rejected as intended.** At 13:34:42 local time the node printed "The import failed with the
   message: Checksum verification failed. Checksum: 0x02a2e434…, Expected: 0x9c3f42e0…". Its head stayed at 0.
2. **The node did not exit.** It finished starting up and printed "Waiting for peers…" every 10 seconds. The
   launcher stopped it with Ctrl+C after its head had stayed unchanged for 90 seconds.
3. **A non-loopback connection appeared.** During that time the launcher's socket sampling, filtered to the node's
   process, recorded one entry:

   ```
   tcp [<own-ipv6>]:54327 -> [2607:f2d8:1:3c::4]:443 SYN_SENT
   ```

   - `<own-ipv6>` replaces this computer's own public IPv6 address. It is personal data and appears only in the
     raw local record.
   - The sequencer stopped there, as designed. N2 to N5 were not started.

## What it was

| Question | Answer | Classification |
|---|---|---|
| Whose address is 2607:f2d8:1:3c::4? | api6.ipify.org. Its AAAA record and the address's reverse (PTR) record agree | VERIFIED |
| What is that service? | A public HTTPS service that returns the caller's IPv6 address | REPORTED (the service's public purpose) |
| Does the client know it? | Nethermind.Network.dll contains the literals https://api6.ipify.org, https://api.ipify.org, https://6.ident.me and https://4.ident.me. No other assembly contains an external IP-lookup address | VERIFIED (string scan of the assemblies) |
| Was lookup switched off? | Yes. `--Network.EnableExternalIpResolution false` and `--Network.ExternalIp 127.0.0.1` were applied, as the node's configuration dump shows. `--help` says the option turns off "public HTTPS services" for missing IPv4 and IPv6 addresses. `--Network.ExternalIpV6` was not set | VERIFIED |
| Why did the node connect? | Most likely it tried to resolve its missing external IPv6 address despite the setting. The code path was not traced, and no log line records the request | ASSUMPTION |
| Did the connection complete? | Unknown. Only SYN_SENT was seen, and sampling is every 4 seconds | NOT_ESTABLISHED |
| What could api6.ipify.org have received? | If the connection completed: an HTTPS request from this computer's public IPv6 address, naming api6.ipify.org in the TLS handshake. Nothing in the pilot's data (archives, databases, keys or logs) is sent by such a lookup | ASSUMPTION (from the service's purpose; the request was not captured) |
| Did earlier runs do the same? | None was recorded in P1-R1 to P1-R4 or P1-C0. Those nodes stayed up for 12 to 20 seconds after starting their network, against 100 seconds for N1. These times run from the "external IP override" line to the shutdown line of each log. Sampling every 4 seconds cannot exclude short connections | NOT_ESTABLISHED |

The evidence is in `run/stop1-investigation/ppcr_c6b7d9_pilot_n1_connection.json`.

## Results up to the stop

Every figure in this table comes from the redacted copies in `run/nodes-stop1`, through
`ppcr_c6b7d9_pilot_summary.json`.

| Run | What it did | Import | JSON-RPC up after | Head | Main check | Verdict |
|---|---|---|---|---|---|---|
| P1-R1 | Imported blocks 1 to 8,191 with the trusted accumulators | 171 s, 47.9 blocks/s | 192.6 s | 8,191 | PASS, 19 items | PASS |
| P1-R2 | Imported blocks 8,192 to 49,151 | 905 s, 45.3 blocks/s | 934.0 s | 49,151 | PASS, 30 items, including the receipt sample at block 46,147 | PASS |
| P1-R3 | Imported blocks 49,152 to 131,071 | 2,555 s, 32.1 blocks/s | 2,582.2 s | 131,071 | PASS, 940 items, including receipts of 151 transactions in 3 sample blocks | PASS |
| P1-R4 | Restart, no import | none | 37.8 s | 131,071 | PASS, 940 items | PASS |
| P1-C0 | Imported blocks 1 to 8,191 without trusted accumulators | 201 s, 40.8 blocks/s | 221.3 s | 8,191 | PASS, 19 items | PASS |
| P1-N1 | Crafted state root, mismatched checksum line | rejected at once | 21.5 s | 0 | observe: genesis hash matched | FAIL_NETWORK. Without the connection it would have been REJECTED_AS_EXPECTED: the expected head, the mainnet genesis, and the checksum-failure line present in N1 and absent from C0 |

**Informational checks.** The proofs below the head in R2 and R3 were refused with "State proofs at historical
block … are not supported", as the plan anticipated.

**What the main checks covered:**
- at blocks 0, 8,191, 49,151 and 131,071: header fields equal to the archive, a recomputed hash equal to the
  returned and expected hash, and a state root equal to geth's;
- account proofs at the head verified with the pilot's own Merkle code;
- in R2 to R4, receipts compared with the archive.

## What this changes

- **The offline claim.** The plan's runs were meant to be offline. N1 shows that the client attempted an
  outbound connection although its documented setting was off. "The runs made no outbound connection" is
  therefore NOT_ESTABLISHED for every run, not only for N1.
- **The positive runs.** Their execution results are unaffected; an IP lookup carries no chain data. Their
  verdicts stand under the evaluator, whose network criterion is "no non-loopback connection was seen".
- **The controls.** The ones that show whether the import actually checks a state root (N4), a header's
  difficulty (N5), an untrusted accumulator (N2) and a seal (N3) have not run. Without them, the claim that
  Nethermind checked every block rests on the source reading (REPORTED).

## Options for the owner

These are the options for the four remaining controls. Each needs the owner's decision, because the stop
condition says "no further runs".

1. **One corrective attempt, configured.**
   - **The change:** add `--Network.ExternalIpV6 ::1` and `--Network.ExternalIpV4 127.0.0.1` to the remaining
     specs, so that no external address is left to resolve. Change nothing else.
   - **The runs:** N1 again (as attempt 2, with attempt 1 kept as FAIL_NETWORK), then N2 to N5.
   - **Safeguard:** the same socket watching applies, and any further non-loopback connection stops the pilot
     for good.
   - **Requires:** no system change.
   - **Risk:** if the client still connects, one more lookup may reach the service before it is seen.
2. **The same, behind a firewall rule.**
   - **The rule:** the owner adds a Windows Firewall rule, as administrator, that blocks outbound traffic from
     D:\PPCR_C6B7D9_PILOT\client\nethermind.exe, and removes it afterwards.
   - **Effect:** an attempt is blocked rather than merely detected, though a blocked attempt may no longer show in
     the socket sampling.
   - **Requires:** a system setting change, made by the owner.
3. **Stop here.** Report P1 as FAIL on the isolation criterion, with R1 to R4 and C0 passed, and N1's rejection
   reason confirmed. N2 to N5 would be planned for a later session, under whichever isolation the owner chooses.
