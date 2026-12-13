# C6B7D9 pilot P1B: Nethermind 2.3.0 controls and resource measurements, run offline on the owner's computer (E3)

- **Date:** 2026-12-13.
- **Milestone:** C6B7D9 Cross-Client Reproducibility. This is pilot P1B, from the isolation plan published in 26eb50b.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Verdicts,** from the acceptance criteria fixed before the runs (T3):
  - `P1BVerdict`: **PARTIAL**;
  - `ContainmentVerdict`: **CONTAINED**.
- **ConsensusReadiness:** NOT_ESTABLISHED.
- **Times and paths:**
  - Times are UTC. The computer's local time is UTC − 5 hours, and node log lines use local time.
  - Paths beginning `p1b/` are in this folder.
  - `D:\PPCR_C6B7D9_P1B` is P1B's data folder on the owner's computer. Its run records are published here as copies
    with personal data replaced, under `p1b/run/collect-a2b/` (section 12). Its databases (37.5 GB) are not published.

## 1. Summary

**Why P1B.** Pilot P1 ran Nethermind 2.3.0, an execution client written in C# that shares no code with
go-ethereum.

- Its positive runs agreed with geth, but its isolation FAILED: the node reached an IP-lookup service despite its
  offline options (DEF-26). Its rejection controls N2 to N5 never ran.
- P1B repeats those controls with containment made outside the client: on the owner's computer with every network
  adapter off (environment E3, the owner's choice).
- It adds two observations, N3 (a bad proof of work) and N6 (an altered receipt).
- It measures the unexplained growth of the node's data folder (DEF-28).

**Results.**

| Item | Input | Result |
|---|---|---|
| Containment (IC5) | Network adapters off; checks outside the client | **CONTAINED** |
| P1B-C0, positive | Genuine archive 0, blocks 1 to 8,191 | **PASS** |
| P1B-N1, rejection | Archive whose checksum line does not match | **REJECTED_AS_EXPECTED** |
| P1B-N2, rejection | N1's altered archive with a matching checksum line, run with trusted accumulators | **REJECTED_AS_EXPECTED** |
| P1B-N4, rejection | State root of block 8,191 altered | **REJECTED_AS_EXPECTED** (head 8,190) |
| P1B-N5, rejection | Genuine archive, chain specification with Homestead moved to block 1 | **REJECTED_REASON_UNCONFIRMED** (section 4.3) |
| P1B-N3, observation | One nonce bit of block 8,191 flipped, run without trusted accumulators | **ACCEPTED**: the era import did not check the proof of work |
| P1B-N6, observation | Archive 5 with block 46,147's receipt altered (21,000 → 21,001) | **REJECTED_BY_IMPORT**: "Mismatched receipt root. Block number 46147" |
| RF1 to RF3 | Three restarts, an import and restart with 64 MiB arena files, the total | **MEASURED** (section 5) |
| T1, T2 | Tool pins; the .NET extract folder | Both hold |

**Why PARTIAL and not PASS.**

- PASS_P1B requires N1, N2, N4 and N5 to be REJECTED_AS_EXPECTED.
- N5 reached the expected head (0), and the node rejected block 1 with the message "incorrect difficulty
  17171480576 instead of 16349396992". The plan expected that reason.
- The evaluator's pattern, fixed before the run, looked for "invalid … difficulty" on one line. Nethermind writes
  "incorrect difficulty", after a header printed over several lines, so the pattern found no match.
- Under the fixed rule, a rejection without its expected log line is REJECTED_REASON_UNCONFIRMED, and the stage
  verdict is PARTIAL.
- That verdict stands. Reading the log after the run is recorded separately (section 4.3) and does not change it.

**What this does and does not show.**

| Question | Answer |
|---|---|
| Were P1B's runs offline? | Yes, as far as the checks reach (section 3). No network adapter was up, and no hardware adapter's transmit counter moved, from containment to the final check |
| Does it show what the client attempts when it is online? | No. Under containment, an attempt fails locally before any packet, so it is invisible to the watcher. DEF-26's question about the client stays open |
| Does Nethermind's era import reject a bad checksum, an untrusted accumulator or a bad state root? | Yes, for these inputs: N1, N2 and N4 |
| Does it reject a block whose difficulty breaks the chain's rules? | Head 0 is VERIFIED. That the reason was the difficulty is REPORTED by the node's own log, read after the run; the fixed criterion did not confirm it |
| Does it check proof of work? | Not in the era import without trusted accumulators: block 8,191 with an invalid proof of work was imported (N3). With trusted accumulators, the accumulator check rejects an altered archive (N2) |
| Does it check receipts? | Yes, for N6: the import failed on the receipt root at block 46,147 and kept nothing from archive 5. Whether the node serves receipts it computed or the archive's is still not shown (P1's K3) |
| Is DEF-28 explained? | Bounded on Windows for a database of 8,192 blocks: the first restart adds 25 arena files of the configured size, and later restarts add none (section 5) |
| Does any of this bear on blocks above 49,151, the DAO fork, the snapshot at block 4,501,968 or the WalletLibrary? | No |

## 2. Attempts, approvals and plan revisions

| Attempt | Tools, configuration | Times (UTC) | Outcome |
|---|---|---|---|
| 1 | tool-v2, `runner_config.json` (bf3acf79…c462) | 2026-12-13 13:11:47 to 13:13:53 | INTERRUPTED at the wait by the owner's Ctrl+C. Containment NOT_ESTABLISHED. Nothing ran |
| 2 | tool-v3, `runner_config_a2.json` (86900289…c210) | 13:48:53 to 14:41:30 | SEQUENCE_DONE: 12 runs, no follow-up needed |

**Attempt 1.**

- Every one of its 62 readings failed only P2 and P4: Windows keeps the Wi-Fi's default routes while Airplane mode
  is on.
- tool-v2's gate counted a route whatever the state of its interface, so it could not pass. This was a design flaw
  in the gate, not an error of the owner.
- Plan revision P1B-2 records it and changes the gate (tool-v3, section 3).
- Attempt 1's records are kept as they are (`p1b/run/collect-a2b/runner-a1/`).

**Plan revisions** (both written before the runs they affect):

- `p1b/ppcr_c6b7d9_p1b_plan_revision_1.md` (P1B-1, before attempt 1): E3's limits, the documentation-address canary,
  the route lookup P4, the resource rules and the natural-end rule.
- `p1b/ppcr_c6b7d9_p1b_plan_revision_2.md` (P1B-2, before attempt 2): attempt 1, the gate's flaw, P2 and P4 aware of
  interface status, the A1 rule judged by transmit counters, and the transmit-counter criterion added to IC5.

**Approvals.**

- `p1b/run/approval/ppcr_c6b7d9_p1b_owner_approval.md`: attempt 1, recorded before it ran.
- `p1b/run/approval-a2/ppcr_c6b7d9_p1b_owner_approval_a2.md`: revision P1B-2 and attempt 2.
  - The owner's "Approved" reached Claude only once the computer was back online, after attempt 2 had finished.
  - So this record was written after the run, and says so.
  - It confirms that the run used the approved pin file and configuration.

## 3. Containment (IC1 to IC7)

**How it was established.**

- The runner started at 13:48:53. The owner then turned on Airplane mode.
- The checks first passed 18 seconds after the waiting began. Five passing readings followed, 2 seconds apart, with
  the transmit counters unchanged. Then the full check passed, at 13:49:20.
- The full check's active part, A1, sent a connection attempt to 203.0.113.1 and 2001:db8::1. Both failed locally
  with error 10065 ("no route to host") within 2 ms. No hardware adapter's transmit counter moved.
- In the final check, the IPv4 attempt failed with 10065 and the IPv6 attempt with 10051 ("network unreachable").

**The state under containment.**

- In every reading, only the loopback interface was up. The Wi-Fi (interface 9) was down, with its media
  disconnected, and both Ethernet ports were down.
- **The Wi-Fi's routes.**
  - Its IPv4 default route, which Windows marks immortal, stayed in the table throughout.
  - Its IPv6 default route, learned from a router advertisement, had 815 seconds left at 13:49:20. It was gone by
    the readings before RF1a.
  - While a route was present, Windows' route lookup returned interface 9 for that outside address. Once the IPv6
    route had gone, the lookup returned "network unreachable" (1231).
  - As revision P1B-2 provides, routes and lookups through a down interface are recorded with its status, not
    failed. Attempt 1 stopped on exactly this.
- **The transmit counters** of the three hardware interfaces, in the establishing check and in every later
  reading:
  - Wi-Fi: 29,130,273 bytes, 31,058 unicast packets and 655 non-unicast packets;
  - Ethernet and Ethernet 2: 0.

**The readings.** All passed.

| Where | Readings | Result |
|---|---|---|
| Sequencer, before and after each run (full check, with A1) | 24 | All passed |
| Launchers, before each start and after each stop | 24 | All passed |
| Launchers, every 2 s during the runs | 883 | All passed; no breach, no failed first reading |
| Runner's final check (with A1) | 1 | Passed |
| Transmit counters compared with the establishing check | 49 | Equal in all 49 |
| Network watcher, TCP tables every 0.25 s and UDP every second (P1's tool, unchanged) | 12,340 | NO_FINDINGS, no errors; largest gap 2.05 s; it ran from 13:49:21 to 14:41:30, covering every run |
| Launchers' netstat samples | every 4 s | No non-loopback remote address |

**IC6 and IC7.**

- Inputs: the runner's preflight checked every spec, input, client file and the expected-values file against their
  manifests.
- Outputs: they leave only through the collect tool (T4).
- Keys: no node key, keystore or jwt-secret was read or copied. They are in the databases, which were not
  collected. The collect tool skips such files by name; none was in the folders it copied.

**What containment does not show.**

- An outbound attempt under containment fails inside the computer:
  - the canary's attempts failed in 2 ms;
  - with no DNS server, a name lookup fails before any address is known.
- Such an attempt leaves no TCP entry for the watcher to see. "No findings" therefore shows that nothing left the
  computer. It does not show that the client attempted nothing.
- The node's log shows that the offline options took effect. It used the explicit IP overrides (127.0.0.1 and ::1)
  and logged that discovery and the peer manager were skipped. No log line mentions an IP lookup. This is REPORTED
  by the node. DEF-26's question, why the client reached api6.ipify.org in P1, is not answered here.

## 4. Controls

### 4.1 Runs

| Run | Started | Seconds | Ended because | Final head | Verdict |
|---|---|---|---|---|---|
| P1B-C0 | 13:49:22 | 199.6 | target reached | 8,191 | PASS |
| P1B-N1 | 13:52:42 | 109.7 | head unchanged for 90 s | 0 | REJECTED_AS_EXPECTED |
| P1B-N2 | 13:54:33 | 109.2 | head unchanged for 90 s | 0 | REJECTED_AS_EXPECTED |
| P1B-N3 | 13:56:23 | 189.3 | target reached | 8,191 | ACCEPTED |
| P1B-N4 | 13:59:34 | 270.2 | head unchanged for 90 s | 8,190 | REJECTED_AS_EXPECTED |
| P1B-N5 | 14:04:05 | 109.2 | head unchanged for 90 s | 0 | REJECTED_REASON_UNCONFIRMED |
| P1B-N6 | 14:05:55 | 1,819.1 | head unchanged for 120 s | 40,959 | REJECTED_BY_IMPORT |
| P1B-RF1a | 14:36:16 | 66.1 | target reached | 8,191 | (resources) main check PASS |
| P1B-RF1b | 14:37:23 | 65.1 | target reached | 8,191 | (resources) main check PASS |
| P1B-RF1c | 14:38:29 | 17.7 | target reached | 8,191 | (resources) main check PASS |
| P1B-RF2 | 14:38:48 | 145.4 | target reached | 8,191 | (resources) main check PASS |
| P1B-RF2r | 14:41:14 | 15.8 | target reached | 8,191 | (resources) main check PASS |

**How the runs ended.**

- Every run ended naturally, as revision P1B-1 requires for a verdict.
- The launcher then stopped the node with a console Ctrl+C (exit code 130).
- No node exited by itself, so no follow-up was needed.
- Windows logged no sleep or resume during any run.

### 4.2 The positive control and the rejections

**P1B-C0.** The node reported Nethermind 2.3.0+8b187c8c, chain ID 1, no peers and head 8,191. The check passed:

| Check | Result |
|---|---|
| Genesis hash | As expected |
| Headers at blocks 0 and 8,191 | Equal the archive's; their hashes recompute to the expected values |
| State root at block 8,191 | Equals the value geth reported |
| Account proofs | Five present-account proofs and one absent-account proof verify against that root |

**N1, N2 and N4.**

- Each stopped at its expected head, with the genesis hash matching.
- Each run's output contains the expected reason, and the outputs of its control runs do not:

| Run | Reason in its output | Not in |
|---|---|---|
| N1 | Checksum | C0 |
| N2 | Accumulator not trusted | C0, and P1's R1 |
| N4 | Invalid state root | C0 |

### 4.3 N5: rejected, reason not confirmed by the fixed criterion

**The input and the expectation.** The genuine archive 0 was run with P1's NC5 chain specification, in which
Homestead starts at block 1. The plan expected "block 1 rejected for its difficulty; head 0".

**The fixed criterion.**

- Head 0, with no higher head ever, and the genesis hash matching: both met.
- The pattern `invalid[^\n]*difficulty|difficulty[^\n]*(invalid|mismatch|differ|wrong|bad)` in the run's own output:
  **0 matches**.
- Verdict: **REJECTED_REASON_UNCONFIRMED**.

**What the node wrote,** read after the run. The header is printed over several lines:

```
Invalid block header (Hash: 0x88e96d4537bea4d9c05d12549907b32561d3bf31f45aae734cdc119f13406cb6
Difficulty: 17171480576
TotalDifficulty:
) - incorrect difficulty 17171480576 instead of 16349396992
Invalid block header (0x88e96d…6cb6) - seal parameters incorrect
The import failed with the message: Block validation failed: InvalidSealParameters: Could not be validated.
```

**Reading.**

- 0x88e96d…6cb6 is mainnet block 1, and 17,171,480,576 is its real difficulty.
- The node computed 16,349,396,992 under the changed rule and rejected the block.
- So the node names the expected reason. The pre-fixed pattern did not cover the word "incorrect", nor a header
  printed across lines.

**Classification.**

- The rejection (head 0) is VERIFIED.
- The reason is REPORTED by the node's log and read after the run.
- N5's verdict and the stage's PARTIAL do not change. Confirming the reason under fixed criteria would need a new,
  approved criterion and a new run.

### 4.4 N3 and N6: observations

**N3.**

- Archive 0 had one nonce bit of block 8,191 flipped, with the file made consistent. It was run without trusted
  accumulators, as P1 planned.
- P1's crafting checked this archive with C6B7D8's geth-based checker: block 8,191 fails "header consensus rules and
  proof of work" ("invalid mix digest"). P1B's input copy has the same SHA-256, 5c35abf8…c8eb.
- Nethermind imported it to head 8,191. Block 8,191 has the altered header's hash, 0xe8ba0185…64fe, not the genuine
  0xa6860fef…bed4.
- So the era import does not check proof of work, at least for this block. Without trusted accumulators, nothing
  else stopped the altered header. With them, the accumulator check rejects an altered archive (N2).

**N6.**

- Archive 5 had block 46,147's receipt altered: cumulative gas 21,000 became 21,001. The headers and the accumulator
  were unchanged, and the checksum line was matched.
- The node imported archives 0 to 4. At 14:33:40 it logged "The import failed with the message: Mismatched receipt
  root. Block number 46147."
- It started with head 40,959, the last block of archive 4, which stayed unchanged for 120 seconds. Nothing from
  archive 5 was kept.
- So the era import checks the archive's receipts against the header's receipt root and rejects a mismatch.
- **What N6 cannot show.** N6 was meant to tell computed receipts from stored ones. Because the import rejected
  the archive, neither kind of receipt could be read. P1's K3 (receipt computation) therefore stays
  NOT_ESTABLISHED.

## 5. Resources (RF1 to RF3, DEF-28)

**Data folders.** Arena files are the node's flat database files. "On disk" is the space Windows allocated.

| Run | Data folder | Bytes | On disk | Arena files | Arena size each |
|---|---|---|---|---|---|
| P1B-C0 (import) | C0's | 2,190,745,148 | same | 2 | 1,073,741,824 (1 GiB, default) |
| P1B-RF1a (restart 1) | C0's | 29,015,976,588 | same | 27 | 1 GiB |
| P1B-RF1b (restart 2) | C0's | 29,016,752,677 | same | 27 | 1 GiB |
| P1B-RF1c (restart 3) | C0's | 29,017,448,642 | same | 27 | 1 GiB |
| P1B-RF2 (import, `--FlatDb.ArenaFileSizeBytes 67108864`) | RF2's | 176,261,450 | same | 2 | 67,108,864 (64 MiB) |
| P1B-RF2r (restart) | RF2's | 1,835,706,928 | same | 27 | 64 MiB |

**What the measurements show** (VERIFIED for these runs, on Windows):

- **The first restart adds 25 arena files of the configured size.** This happened in both folders: 2 files became 27.
  This reproduces P1's R4 (DEF-28).
- **Later restarts add none.** RF1b and RF1c grew by under 1 MB each.
- **The growth scales with the arena file size,** exactly 16 to 1:
  - 25 × 1 GiB = 26,843,545,600 bytes;
  - 25 × 64 MiB = 1,677,721,600 bytes.
- **The files are fully allocated.** Their size on disk equals their length, and none is sparse.

**Interpretation, by the rule the plan fixed before the run:** "If the growth shrinks with the file size, the files
are reserved space; if not, they hold data". It shrank, so the added files are reserved space. Their contents were
not inspected.

**Not shown:**

- behaviour with a larger database (RF4 was excluded);
- behaviour under Linux, where the client's help says freed arena space is returned to the disk;
- whether a full-history database restarts the same way.

DEF-28 is therefore **bounded, not closed**. P2's disk budget still needs RF4.

**Other resources.**

- **RF3, all P1B data folders together:** 37,504,244,862 bytes in 8 folders. The 150 GB cap was never approached:
  no run was capped or skipped, and the free-space floor was never reached.
- **Free space on D: at N6's start:** 1,173,425,160,192 bytes.
- **Peak working set:** 0.59 to 1.37 GB per run. N6 reached 1.24 GB and RF2 1.37 GB.
- **Duration:** the sequence took 3,129 seconds (52 minutes). N6's import of 40,960 blocks plus its rejection took
  30 minutes.

## 6. Tools and records (T1 to T7)

**T1, tools.**

| Version | Status | Pin file SHA-256 | Use |
|---|---|---|---|
| tool-v1 | FAILED_FREEZE. Its pin file lists itself | — | Never used |
| tool-v2 | Frozen, 20 files | `fccae6a2f50b130dfca770c3c0517eb2601aa013368fd3595338536a1741c2fb` | Attempt 1 |
| tool-v3 | Frozen, 20 files. Six files changed from tool-v2 | `3fa93fccc7e62ce016e0d641924aa4ff29290e31831105f6ee2fcb855fa34033` | Attempt 2 |

- The six files changed in tool-v3 are the gate, the evaluator, the runner and their tests.
- Attempt 2's preflight checked all 20 pins.
- All six test suites pass from each frozen version (`p1b/run/tests/`, `p1b/run/tests-v3/`). Tool-v3's are:
  - gate 45/45;
  - collect 9/9;
  - evaluator 32/32;
  - launcher 28/28;
  - sequencer 13/13;
  - runner 16/16.

**T2, the .NET extract folder.**

- Every launch set `DOTNET_BUNDLE_EXTRACT_BASE_DIR` to `D:\PPCR_C6B7D9_P1B\dotnet-extract`, and `%TEMP%\.net` did
  not change. T2 holds.
- The bundle tool compared the extract folder with P1's bundle manifest (`p1b/run/bundle-a2/`):
  - all 596 bundled files are present and equal;
  - the tool's status is FAIL because of one extra file, `log.txt`, the node's own startup log ("Nethermind is
    starting up", version 2.3.0+8b187c8c), written into the folder it runs from;
  - P1 recorded the same result for its temporary folder. The status is kept as the tool gave it.

**T3, criteria fixed before the runs.**

- The evaluator ran from tool-v3, with exit code 1 (PARTIAL), and nothing on stderr. Its output is
  `p1b/run/evaluate-a2/ppcr_c6b7d9_p1b_evaluation.json`.
- No criterion was changed after the run.

**T4, collection.**

- `p1b/run/collect-a2b/` holds all 15 folders: 12 runs, attempt 2's runner records, its gate logs, and attempt 1's
  runner records. Each was copied with personal data replaced (8 node-key notices and 2 home-folder paths).
- A first collection, `p1b/run/collect-a2`, missed two folders because of how Claude called the tool. It is kept
  locally and not published, since it is a subset of `collect-a2b`. A note in `p1b/run/notes/` explains it.
- Six further files contain the home folder: three test results, the two dry-run configurations and revision
  P1B-2, whose owner command names it. They are published as copies made by the same tool, with the home folder
  replaced. `p1b/run/publish-redacted-a2/ppcr_c6b7d9_p1b_collect.json` gives each raw and copied SHA-256. The
  owner's approval pins the raw revision (a20a9091…3dfbc), and the copy record gives the same raw hash.

**T5, failed attempts are kept:** tool-v1, attempt 1, and the first collection.

**T6, attribution:** no finding needed attributing.

**T7, the network watcher:** it ran beside the whole sequence (section 3).

## 7. Errors in the method, found and recorded

1. **The containment gate's routes (attempt 1).**
   - Windows keeps the default routes of an adapter that is down.
   - The gate counted them, so it could never pass in Airplane mode.
   - Found from attempt 1's records; fixed in revision P1B-2 before attempt 2.
2. **N5's log pattern.**
   - The pattern was too narrow for Nethermind's wording.
   - Found after the run. Not changed: the criterion stays as fixed, and N5's verdict stands.
   - A later run would need a revised, approved criterion.
3. **The first collection's call.** A repeated option kept only its last value. The collection was repeated; both
   copies are kept.
4. **The approval record for attempt 2 was written after the run,** because the owner's message reached Claude only
   once the computer was back online.

Claude designed, built and tested every one of these tools. The errors above are its own.

## 8. Claims

Every claim, with its basis, is in `ppcr_c6b7d9_p1b_status.json` (Claims).

| ID | Claim | Classification |
|---|---|---|
| P1B-C1 | Attempt 2 used the approved tools (tool-v3, all 20 pins checked) and configuration | VERIFIED |
| P1B-C2 | No network interface other than loopback was up while containment held | VERIFIED (931 gate readings, 2 s apart during runs) |
| P1B-C3 | No hardware network adapter transmitted from the establishing check to the final check | VERIFIED (transmit counters equal in 49 readings) |
| P1B-C4 | No TCP connection to a non-loopback address appeared during the sequence | VERIFIED (watcher, 0.25 s; netstat, 4 s) |
| P1B-C5 | The client attempted no outside connection | NOT_ESTABLISHED (attempts fail locally and are invisible) |
| P1B-C6 | Only interfaces that are up pass packets, so routes on a down interface cannot carry traffic | ASSUMPTION (P1 made it too; the transmit counters check it) |
| P1B-C7 | The client that ran is the signed release: 596 of 596 bundled files equal P1's manifest | VERIFIED |
| P1B-C8 | C0: headers at blocks 0 and 8,191, the state root at 8,191 (equal to geth's) and six account proofs check out | VERIFIED |
| P1B-C9 | The era import rejects an archive whose checksum line does not match (N1) | VERIFIED |
| P1B-C10 | The era import rejects an altered archive against trusted accumulators (N2) | VERIFIED |
| P1B-C11 | The era import rejects a block whose state root is wrong, after executing it (N4) | VERIFIED |
| P1B-C12 | Under a chain specification with Homestead at block 1, the import stops at head 0 (N5) | VERIFIED |
| P1B-C13 | N5's rejection was for the block's difficulty | REPORTED (the node's log, read after the run; the fixed criterion did not confirm it) |
| P1B-C14 | Without trusted accumulators, the era import accepts a header whose proof of work is invalid (N3) | VERIFIED (for block 8,191) |
| P1B-C15 | The era import rejects an archive whose receipt does not match the header's receipt root (N6) | VERIFIED (block 46,147) |
| P1B-C16 | The first restart of a database adds 25 arena files of the configured size, fully allocated; later restarts add none | VERIFIED (Windows; two 8,192-block databases, arena sizes 1 GiB and 64 MiB) |
| P1B-C17 | The disk budget of a full run can be set | NOT_ESTABLISHED (RF4 not run) |
| P1B-C18 | Nethermind's results agree with geth's beyond block 8,191 | NOT_ESTABLISHED by P1B (not tested here). P1's checkpoints to 131,071 are unchanged and keep their classifications |
| P1B-C19 | The node serves receipts it computed, not the archive's (N6's purpose) | NOT_ESTABLISHED (the import rejected the archive first) |
| P1B-C20 | The added arena files are reserved space, not data | CORROBORATED: the plan's rule fixed before the runs (growth that scales with the file size), full allocation, and no growth on later restarts. The files' contents were not inspected |

**Counts:** 20 claims: 13 VERIFIED, 1 CORROBORATED, 1 REPORTED, 1 ASSUMPTION, 4 NOT_ESTABLISHED.

## 9. Independence

| Category | P1B |
|---|---|
| Independent implementation | For execution, yes: Nethermind (C#) and go-ethereum (Go) share no code. The checking tools, expected values and containment checks were written by the same AI assistant, so they are not independent |
| Independent execution client | Nethermind 2.3.0, for the controls above and blocks 1 to 8,191 (C0). The full comparison (DEF-05) is outstanding |
| Independent computing environment | No: the owner's computer, as in C6B7D8 and P1 (DEF-09) |
| Independent data source | No: the era1 archives C6B7D8 checked, and P1's crafted controls |
| Independent human reviewers | No |
| Independent third-party reproduction | No |

ChatGPT and Claude are research assistants working for the repository owner. Their agreement is not independent
human approval.

## 10. Known limitations

1. **E3 is the owner's everyday computer.**
   - Containment was set up before the client was started, but the client and inputs were already on the computer
     (IC2 met only weakly).
   - Nobody other than the owner checked containment.
2. **Containment cannot see failed attempts** (section 3). DEF-26's cause is not found.
3. **The containment checks and the evaluator were designed and tested by Claude.** Two of their flaws were found
   only in use (section 7).
4. **N5's reason is not confirmed by the fixed criterion.**
5. **N3 and N6 cover one block each.**
6. **Resource measurements cover two small databases, on Windows only.** RF4 and the Linux comparison are not done.
7. **P1B covers blocks 1 to 8,191,** plus N6's import to 40,959. P1's agreement to block 131,071 is not re-checked.
8. **Attempt 2's approval record was written after the run** (section 2).

## 11. Register changes proposed

| Entry | Proposed status | Change |
|---|---|---|
| DEF-05 | OUTSTANDING | Progress added: P1B's controls under containment (C0 PASS; N1, N2 and N4 rejected as expected; N5 rejected, reason unconfirmed; N3 accepted; N6 rejected by import) |
| DEF-26 | OUTSTANDING | P1B meets the first alternative of its closing criterion for P1B's 12 runs: isolation outside the client, with a fast watcher showing no outside connection. It stays open for review, because the checks were made by the same AI assistant, the client's behaviour is unexplained, and every later run needs the same containment |
| DEF-27 | OUTSTANDING | P1's lost files are still lost. P1B kept every tool version (T1), so the gap did not recur |
| DEF-28 | OUTSTANDING (resource planning) | Bounded on Windows for 8,192-block databases (section 5). A full run's disk budget still needs RF4 |

## 12. Records

| Path | What |
|---|---|
| `ppcr_c6b7d9_p1b_report.md`, `ppcr_c6b7d9_p1b_status.json`, `ppcr_c6b7d9_p1b_chatgpt_handoff.md` | This report, its status, the handoff |
| `p1b/ppcr_c6b7d9_p1b_plan_revision_1.md`, `_2.md` | The plan revisions (revision 2 as a copy with the home folder replaced) |
| `p1b/tool-v1/SHA256SUMS.txt` | The failed freeze's pin file. Its tool files equal tool-v2's |
| `p1b/tool-v2/`, `p1b/tool-v3/` | The frozen tools, with their pin files |
| `p1b/run/freeze/`, `p1b/run/freeze-v3/` | Freeze records |
| `p1b/run/tests/`, `p1b/run/tests-v3/` | Test results, exit codes and output, from each frozen version. Three results are copies with the home folder replaced |
| `p1b/run/prepare/`, `p1b/run/prepare-logs/` | The preparation record (PASS_PREPARED, 54 checks), the N6 crafting record, and the preparation's exit code and output |
| `p1b/run/preflight-dryrun/`, `p1b/run/preflight-dryrun-v3/` | Preflight dry runs. The configurations are copies with the home folder replaced |
| `p1b/run/approval/`, `p1b/run/approval-a2/` | The owner's approvals |
| `p1b/run/collect-a2b/`, `p1b/run/collect-a2b-logs/` | The run records, copied with personal data replaced (T4), and the copy's output |
| `p1b/run/publish-redacted-a2/`, `p1b/run/publish-redacted-a2-logs/` | The copy record for the six files above, and the copy's output |
| `p1b/run/evaluate-a2/` | The evaluation, with its exit code and output |
| `p1b/run/bundle-a2/` | The extract-folder check |
| `p1b/run/notes/` | Notes: no run found at the first report of completion (attempt 1's approval), and the first collection |
| `SHA256SUMS.txt` | SHA-256 of every file in this folder |

**Not published:**

- `ppcr_c6b7d9_p1b_collect_test.py` in tool-v2 and tool-v3 (identical, SHA-256 21c496e4…f6b7, listed in each folder's
  `SHA256SUMS.txt`).
  - The staging screen refuses any file with an e-mail-shaped string. This test contains, as test data, an address at the
    reserved example.org domain, besides the vendor's public address.
  - It is withheld rather than altered, so the two published tool folders lack this one file. Its results are
    published (`p1b/run/tests*/collect-test*`);
- the databases (37.5 GB), and the raw records on `D:` (local only);
- the first collection, `p1b/run/collect-a2` (a subset of `collect-a2b`);
- the tests' working folders inside `p1b/run/tests/` and `p1b/run/tests-v3/` (about 131 MB each);
- the inputs, which are P1's published archives and crafted controls, pinned in P1's records;
- the development copies and dry runs (`p1b/dev/`, `p1b/scratch/`).

## 13. Remaining requirements

- **N5's reason under a fixed criterion.** Optional; it needs a revised criterion and the owner's approval for a run.
- **DEF-26.** Review of whether P1B's containment closes it for P1B's runs, and the containment of any later run.
- **DEF-28 and P2's disk budget.** RF4, a bounded segment beyond block 131,071, needs its own approval. A Linux
  comparison needs an environment the owner chooses.
- **Gate G1 to G7 before P2,** the full replay to block 4,501,968. P1B speaks to G1 (containment, for these runs), G3
  (resources, partly) and G4 (tools). The rest stays open.
- **DEF-05:** blocks 1 to 4,501,968 executed by the second client and compared under the framework.
- **Independent human review and third-party reproduction** (C8).

## 14. AI assistance

- Claude wrote the tools, the tests, the plan revisions, the evaluation and this report.
- The owner chose the environment, approved each step, turned the network off and on, and started the runs.
- ChatGPT reviewed P1 and set the corrections that P1B follows. It has not yet reviewed P1B.
- No person other than the owner has checked any of it.
