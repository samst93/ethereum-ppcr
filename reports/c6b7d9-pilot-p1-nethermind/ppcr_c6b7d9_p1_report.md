# C6B7D9 pilot P1: Nethermind 2.3.0, offline import of mainnet blocks 1 to 131,071

- **Date:** 2026-12-12.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, part 2. This is pilot P1 from part 1's plan.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Pilot verdicts**, from the acceptance criteria fixed before the first run:
  - `PilotVerdict`: **FAIL**;
  - `VerdictWithCorrectiveAttempt`: **FAIL**.
- **ConsensusReadiness:** NOT_ESTABLISHED.
- **Times and paths:**
  - Times are UTC. The computer's local time is UTC − 5 hours, and node log lines use local time.
  - Paths beginning `pilot/` are in this folder.
  - `D:\PPCR_C6B7D9_PILOT` is the pilot's data folder on the owner's computer. Its run records are published here
    as copies with personal data replaced, under `pilot/run/nodes-final/` (section 12).

## 1. Summary

**What was tried.** Nethermind 2.3.0 is an execution client written in C#, sharing no code with go-ethereum.

- **The run:** it imported mainnet blocks 1 to 131,071 from the same 16 era1 archives that C6B7D8 verified,
  offline, one node at a time.
- **The comparison:** its results were compared with the archives and with geth's values.
- **The controls:** five crafted inputs were meant to show which faults the import rejects.

**What worked.**

- **Every positive run passed: R1 to R4 and C0.**
  - At blocks 0, 8,191, 49,151 and 131,071, the node's headers equal the archive's, and their hashes recompute to the
    expected values.
  - The node's state root at each of those blocks equals geth's.
  - **The account proofs check out.** At the head of each import, proofs taken from the node's own state verify
    against that root. The archives hold no state and the node had no peers, so the node built that state by
    executing the blocks.
  - The receipts of 151 transactions in three sample blocks equal the archive's, including the intermediate state
    roots that receipts carried before Byzantium.
- **Control N1, an archive whose checksum line does not match, was rejected in both attempts.**

**What failed: isolation.**

- **Attempt 1:** in control N1 the node tried an HTTPS connection to api6.ipify.org, a public service that reports a
  caller's IPv6 address, although `--Network.EnableExternalIpResolution false` was set.
- **Attempt 2:** the owner approved one corrective attempt with explicit external addresses. In it, the node
  logged that it was using the addresses it was given, and five seconds later established a connection to the same
  service.
- **The pilot ended there,** as revision 3 required. Controls N2 to N5 were not run.
- **The earlier runs** had the same network options as N1's attempt 1. They probably made the same short lookup,
  which their 4-second socket sampling could not see.

**What this does and does not show.**

| Question | Answer |
|---|---|
| Does a second, independently written client agree with geth on blocks 1 to 131,071? | At the four checkpoints, yes, in headers and state roots. Between checkpoints, only in that every block was accepted and the end state matches |
| Does Nethermind's era import reject bad state roots, bad difficulty, untrusted accumulators or bad seals? | Not shown. Those controls did not run |
| Were the runs offline? | No. The isolation criterion FAILED |
| Does any of this bear on blocks above 131,071, the DAO fork, the snapshot at block 4,501,968 or the WalletLibrary? | No. They are outside this pilot's blocks |

## 2. What was approved and what was done

- **First approval, 2026-12-12 ("Approve both"):**
  - the five downloads named in the plan;
  - unpacking Nethermind 2.3.0 and running it offline as the plan sets out: one node at a time, `--version` and
    `--help`, up to 10 runs and up to 9 query-only follow-ups.
- **After stop record 1, 2026-12-12 ("Rerun with the fix"):** one corrective attempt for the remaining controls,
  with explicit external addresses (plan revision 3).
- **Order of work:**
  1. downloads, release verification, unpacking, CF10 and the NC5 chain specification;
  2. plan revision 1;
  3. `--version`, `--help` and the options check;
  4. runs R1 (then plan revision 2), R2, R3, R4, C0 and N1;
  5. stop record 1;
  6. plan revision 3, its tools and their tests;
  7. run N1 attempt 2;
  8. stop record 2.
- **Counts:** 7 runs of the 11 allowed. No query-only follow-up was needed, because every node waited to be stopped.
- **Not done:**
  - no installation;
  - no firewall rule;
  - no system or user setting changed;
  - no message sent;
  - no commit and no push.
- **One deviation from the plan,** an operator error found after the last run (section 6). Attempt 2 was started
  without `DOTNET_BUNDLE_EXTRACT_BASE_DIR`, so its bundle was unpacked into the user's temporary folder.

## 3. Release verification and setup

| Step | Result | Record |
|---|---|---|
| Downloads | PASS_DOWNLOADED: 5 files, 115,425,207 bytes, all HTTP 200 over HTTPS only (curl 8.22.0) | pilot/run/download |
| Release signature | PASS_RELEASE_VERIFIED, 15 checks. SHA256SUMS.asc is a good signature by primary key AD12 7976 5093 C675 9CD8 A400 24A7 7461 6F1E 617E ("Nethermind <devops@nethermind.io>"), made 2026-12-02 | pilot/run/release-verify |
| Release files | SHA256SUMS lists the Windows zip with the downloaded file's SHA-256 (83384699…e350). GitHub's API reports the same size and digest | pilot/run/release-verify |
| Unpacking | 35 safe zip entries; 31 files, 273,522,438 bytes; tree hash f148ddba…0c49; nethermind.exe SHA-256 e0ebb5a5…323a | pilot/run/client |
| Version | `--version` prints 2.3.0+8b187c8c, commit 8b187c8ce01590ea60cfae0aa6cc0665bb70c74e, .NET 11.0.0, Windows x64. Exit code 0 | pilot/run/nodes-final/probes/version |
| Bundle | nethermind.exe is a .NET single-file bundle of 596 files. The host unpacked it into the pilot's own folder, and all 596 unpacked files equal the bundle manifest (PASS_UNPACKED_MATCHES) | pilot/run/bundle |
| CF10 | PASS_CF10, 30 checks. The shipped mainnet chain specification equals go-ethereum v1.10.26 in fork blocks, chain id, terminal total difficulty, genesis fields and all 8,893 allocations. The genesis state root and hash recompute to 0xd7f8974f…0544 and 0xd4e56740…8fa3. The DAO refund contract and its 116 drain addresses match geth's list, in order | pilot/run/cf10 |
| NC5 chain specification | foundation.json with `config.homesteadBlock` moved from 1,150,000 to 1, and no other difference (SHA-256 2d35fc5e…a378). Not used: N5 did not run | pilot/run/cf10 |
| Options | PASS_OPTIONS: all 23 options the first specs use appear in `--help` | pilot/run/options |
| Options, revision 3 | PASS_OPTIONS: all 25 options of the corrected specs, including `--Network.ExternalIpV4` and `--Network.ExternalIpV6` | pilot/run/options-rev3 |
| Inputs | The 16 genuine archives (67,329,817 bytes) were checked against the C6B7D8 pins before the runs. They were re-hashed after the last run and are unchanged (PASS_INPUTS_UNCHANGED) | pilot/run/prepare; pilot/run/inputs-final |

- **Trust in the signing key:**
  - The fingerprint is published in the GitHub release notes and on docs.nethermind.io, both over HTTPS.
  - The key was imported into a new temporary GnuPG home folder, which was deleted afterwards.
  - No existing keyring was read or changed.
- **Not checked: build provenance.** GitHub's build-provenance attestation needs the gh CLI, which is not
  installed.

## 4. Plan revisions and stop records

Each revision was written before the runs it affects. No revision changed an acceptance criterion's substance, a
target or an expected head.

| Document | When | What it records | Why |
|---|---|---|---|
| Revision 1 (`pilot/PILOT_PLAN_REVISION_1.md`) | After CF10, before Nethermind first ran | Four changes: CF10 moved to a new tool for go-ethereum's genesis format; NC5 redefined as Homestead moved to block 1, which should be rejected for its difficulty; the evaluator reads rejection reasons from each run's own output; the bundle is unpacked into a pilot folder | 2.3.0 ships its mainnet chain specification in go-ethereum's format, which has no block-reward field for the planned NC5 |
| Revision 2 (`pilot/PILOT_PLAN_REVISION_2.md`) | After R1, before R2 | R2's and R3's startup limit raised from 1,800 to 3,600 seconds, equal to the unchanged one-hour run cap | R1 showed that JSON-RPC starts only after the era import, so the startup limit bounds an import. R3 needed 2,582 seconds |
| Stop record 1 (`pilot/STOP_RECORD_1.md`) | After N1 | N1's attempted connection to api6.ipify.org; the plan's stop; the owner's options | The network stop condition |
| Revision 3 (`pilot/PILOT_PLAN_REVISION_3.md`) | After the owner's decision, before attempt 2 | Five changes: explicit external addresses for the remaining controls; a second network watcher; a stop file read by the sequencer; the evaluator's two verdicts; 11 runs | The owner chose one corrective attempt |
| Stop record 2 (`pilot/STOP_RECORD_2.md`) | After attempt 2 | The established connection; the end of the pilot | Revision 3's stop condition |

## 5. Runs and results

| Run | What it did | Started–finished | Import | JSON-RPC up after | Head | Main check | Exit | Verdict |
|---|---|---|---|---|---|---|---|---|
| P1-R1 | Imported blocks 1 to 8,191 with the trusted accumulators | 17:23:33–17:26:48 | 171 s, 47.9 blocks/s | 192.6 s | 8,191 | PASS, 19 items | 130 | PASS |
| P1-R2 | Imported blocks 8,192 to 49,151 | 17:28:41–17:44:42 | 905 s, 45.3 blocks/s | 934.0 s | 49,151 | PASS, 30 items | 130 | PASS |
| P1-R3 | Imported blocks 49,152 to 131,071 | 17:45:22–18:29:11 | 2,555 s, 32.1 blocks/s | 2,582.2 s | 131,071 | PASS, 940 items | 130 | PASS |
| P1-R4 | Restart, no import | 18:30:00–18:30:41 | none | 37.8 s | 131,071 | PASS, 940 items | 130 | PASS |
| P1-C0 | Imported blocks 1 to 8,191 without trusted accumulators | 18:30:42–18:34:27 | 201 s, 40.8 blocks/s | 221.3 s | 8,191 | PASS, 19 items | 130 | PASS |
| P1-N1 | Archive 0 with a crafted state root and the genuine checksum line | 18:34:29–18:36:24 | rejected at once | 21.5 s | 0 | observe: PASS | 130 | FAIL_NETWORK |
| P1-N1-a2 | The same, with explicit external addresses | 21:14:24–21:16:21 | rejected at once | 25.7 s | 0 | observe: PASS | 130 | FAIL_NETWORK |
| P1-N2 to P1-N5 | Untrusted accumulator; crafted seal; crafted state root at block 8,191; Homestead at block 1 | not run | | | | | | NOT_RUN |

**How the runs ended.** Exit code 130 is the node's normal exit after the launcher's console Ctrl+C. Each node exited
1.3 to 43 seconds after it.

**What the main checks compared.**

- **Identity:**
  - the client version string, `Nethermind/v2.3.0+8b187c8c-f/windows-x64/dotnet11.0.0`;
  - chain id 1 and network id 1;
  - 0 peers;
  - not syncing.
- **Each checkpoint** (blocks 0, 8,191, 49,151 and 131,071, as far as the run's head):
  - every header field equals the archive's;
  - the recomputed header hash equals the returned and the expected hash;
  - the state root equals geth's.
- **Proofs at the run's head:**
  - `eth_getProof` for 5 accounts at block 8,191 and 7 at block 131,071, plus a probe for an absent account;
  - each verified with the pilot's own Merkle-Patricia code against the header's state root.
- **Receipts:**
  - blocks 46,147 (1 transaction), 119,416 (149) and 131,070 (1);
  - for each transaction: returned, sender, block, the intermediate state root that pre-Byzantium receipts carry,
    cumulative gas and log count;
  - R2 checked the first block; R3 and R4 checked all three.

**Informational checks.**

- **Proofs below the head** were refused in R2 and R3: "State proofs at historical block … are not supported".
  The plan anticipated this.
- **Total difficulty:** the node does not report it, so CF5 could not be compared.

**What the controls show.**

- **N1 rejected its input in both attempts.**
  - The line was: "The import failed with the message: Checksum verification failed. Checksum: 0x02a2e434…,
    Expected: 0x9c3f42e0…".
  - The head stayed at 0 and the genesis was mainnet's.
  - The checksum-failure line appears in N1's output and not in control C0's.
  - Without the connections, both attempts would have been REJECTED_AS_EXPECTED.
- **After rejecting the archive, the node does not exit.** It finishes starting up and waits for peers.
- **C0 accepted the genuine archive without trusted accumulators.** That is the control that N1, N3 and N4 are
  compared with.

**Resources (CF11).**

| Measure | Result |
|---|---|
| Peak working set | 0.56 to 1.30 GB |
| Peak commit | 1.54 to 1.94 GB |
| Data folder for R1 to R4 | 2.19 GB after R1, 2.27 GB after R2, 2.45 GB after R3, 29.14 GB after R4 |
| Power events | One Kernel-Power event 566 at about 17:42, during R2; the import rate shows no gap |
| Standard error | No run wrote anything to it |

The growth during R4 came from 25 files of about 1.07 GB each in `persistedSnapshot/arena`, written during the
41-second restart. They are not sparse. The cause is NOT_ESTABLISHED, but it bears on disk estimates for a full
run.

## 6. How the runs were isolated and controlled

- **One node at a time,** started by `ppcr_c6b7d9_pilot_launch.py` in a hidden console of its own.
  - Its environment had no NETHERMIND_* variables.
  - `DOTNET_BUNDLE_EXTRACT_BASE_DIR` pointed at the pilot's own folder, for that process only.
- **Network options:**
  - discovery, the peer manager and WebSockets off;
  - at most 0 peers;
  - P2P, JSON-RPC and the engine API bound to 127.0.0.1 (the engine API also to ::1);
  - external IP resolution off;
  - `--Network.ExternalIp 127.0.0.1`;
  - in attempt 2 also `--Network.ExternalIpV4 127.0.0.1` and `--Network.ExternalIpV6 ::1`.
- **Watching:**
  - **The launcher** read the head over JSON-RPC every 2 seconds, and the node's TCP and UDP endpoints every 4
    seconds. Any remote address outside the loopback range was a stop condition.
  - **The second network watcher** ran in attempt 2 only (revision 3):
    - it read the TCP tables every 0.25 seconds through Windows' read-only `GetExtendedTcpTable`: 636 readings,
      a longest gap of 0.29 seconds, and no errors;
    - it followed the node's closed connections into TIME_WAIT;
    - it recorded nothing of other programs.
  - **No firewall rule** was added.
- **Stopping:**
  - each node was stopped with a console Ctrl+C, after its checks had run;
  - the sequencer stopped the run order at both network findings.
- **Data:**
  - every run wrote to its own folders under D:\PPCR_C6B7D9_PILOT;
  - the inputs were copies, checked before and after;
  - the launcher asked Windows to keep the computer awake during each run, which changes no setting.
- **Where the bundle was unpacked:**
  - For R1 to R4, C0 and N1, the .NET host unpacked it into the pilot's own folder. Their launch records list
    `DOTNET_BUNDLE_EXTRACT_BASE_DIR` as present.
  - **For attempt 2 it did not, through an operator error.** The launcher passes on the environment of the
    command that starts it, and the corrective sequence was started without the variable.
  - The host then used its default folder, `%TEMP%\.net\nethermind`: 597 files, about 245 MB, outside the
    pilot's folders.
  - All 596 bundled files there equal the bundle manifest. The only extra file is the node's own 5,277-byte
    startup log (`pilot/run/bundle-temp-a2`).
  - **So attempt 2 ran the verified release.** Its network finding does not depend on this.
  - The folder is left in place for the owner to decide on.
- **Outside the pilot's folders:**
  - a search of the user's AppData and temporary folders for Nethermind- or .NET-named folders created since the
    first run found only that folder;
  - other changes there were not attributed to the node, and no full audit was made.

**Loopback only, not counted as findings.** Two kinds of entry the node owned stayed within loopback:

- In R3 the launcher saw a pair of loopback sockets: 127.0.0.1:52050 listening, connected from 127.0.0.1:55345.
- In attempt 2 the watcher saw the same pattern on other ports, at network start: 127.0.0.1:49751 listening,
  connected from 127.0.0.1:64369. The node owned both ends.

Their purpose was not identified.

## 7. The isolation failure

| Point | Attempt 1 (P1-N1) | Attempt 2 (P1-N1-a2) |
|---|---|---|
| Options | Resolution off; `ExternalIp` 127.0.0.1 | The same, plus `ExternalIpV4` 127.0.0.1 and `ExternalIpV6` ::1 |
| What the node logged | "Using the external IP override: NetworkConfig.ExternalIp = 127.0.0.1" | The same line for all three options, at 21:14:43.343 |
| What was seen | `tcp [<own-ipv6>]:54327 -> [2607:f2d8:1:3c::4]:443 SYN_SENT`, in one 4-second sample | `tcp6 <own-address>:49754 -> [2607:f2d8:1:3c::4]:443 ESTABLISHED`, 5.25 seconds after that line; TIME_WAIT on the same port 0.25 seconds later |
| Seen by | The launcher's sampling | The second watcher only; the launcher's 29 samples missed it |
| Completed | NOT_ESTABLISHED | Yes: the TCP connection was established, and this side closed it |

- **The endpoint:** 2607:f2d8:1:3c::4 is api6.ipify.org. Its AAAA record and the address's reverse record agree.
  Nethermind.Network.dll is the only assembly that contains this service's address, alongside three other
  IP-lookup services.
- **The cause:** most likely Nethermind's external IPv6 address lookup, running despite both settings. The code
  path was not traced, so this is an ASSUMPTION.
- **What the service may have learned:** this computer's public IPv6 address, through an HTTPS request. No chain
  data, keys or files are involved. The request itself was not captured.
- **Privacy in these records:** this computer's public IPv6 address appears only in the raw local records. Every
  copy published here writes it as `<own-ipv6>` or `<own-address>`.

## 8. Comparison framework (part 1, CF1 to CF11)

| ID | Level | P1 result | Classification |
|---|---|---|---|
| CF1 | Inputs | The node read the 16 genuine archives that equal the C6B7D8 pins, unchanged after the runs | VERIFIED |
| CF2 | Client identity | Signed release, version, commit, bundle contents and the configuration used are recorded. Build provenance is not | VERIFIED; build provenance NOT_ESTABLISHED |
| CF3 | Execution evidence | Proofs from the node's own state at each import's head verify against the header's state root. Per-block rejection is shown only for the checksum (N1); N2 to N5 did not run | Execution of the range: VERIFIED. Per-block validation: OUTSTANDING |
| CF4 | Block commitments | Blocks 0, 8,191, 49,151 and 131,071: header fields, recomputed hashes and expected hashes agree | VERIFIED at four checkpoints |
| CF5 | Total difficulty | The node does not report it over JSON-RPC | NOT_ESTABLISHED |
| CF6 | Execution results | At the checkpoints, the gas used, receipts root, logs bloom and state root in the node's headers equal the archive's, and the state root equals geth's. Not compared block by block | VERIFIED at four checkpoints |
| CF7 | Pre-Byzantium receipts | The receipts of 151 transactions equal the archive's, including their intermediate state roots. The check does not show whether the node computed them or stored the archive's | Equality: VERIFIED. Computed by the node: NOT_ESTABLISHED |
| CF8 | Snapshot state at block 4,501,968 | Outside the pilot's blocks | NOT_STARTED (P2) |
| CF9 | Block 4,501,969 | Outside the pilot's blocks | NOT_STARTED (P2) |
| CF10 | Consensus configuration | The chain specification equals geth's mainnet configuration, and the DAO refund contract and drain list match. How the client applies the DAO change, and later rewards and difficulty-bomb delays, is behaviour outside the range | Configuration: VERIFIED. Behaviour: NOT_ESTABLISHED |
| CF11 | Record | Exit codes, durations, peak memory, disk use and power events for every run; the watcher's own coverage | VERIFIED |

## 9. Claims

Every claim, with its basis, is in `ppcr_c6b7d9_p1_status.json` (Claims). The main ones are below.

| ID | Claim | Classification |
|---|---|---|
| P1-C1 | The five approved files were downloaded over HTTPS, with the sizes and digests GitHub's API reports | VERIFIED |
| P1-C2 | SHA256SUMS.asc is a good signature by key AD12 7976 … 617E over a SHA256SUMS that lists the downloaded zip | VERIFIED |
| P1-C3 | That key belongs to Nethermind's release process | ASSUMPTION |
| P1-C4 | nethermind.exe was built from commit 8b187c8c's source | NOT_ESTABLISHED |
| P1-C5 | The client that ran is the signed release, down to the 596 bundled files, in every run | VERIFIED |
| P1-C6 | The mainnet chain specification equals geth v1.10.26's mainnet configuration (CF10, configuration only) | VERIFIED |
| P1-C7 | How Nethermind applies the DAO change, and its later rewards and difficulty-bomb delays | NOT_ESTABLISHED |
| P1-C8 | JSON-RPC starts only after the era import has finished | VERIFIED |
| P1-C9 | Headers at blocks 0, 8,191, 49,151 and 131,071 equal the archive's and hash to the expected values | VERIFIED |
| P1-C10 | The node executed blocks 1 to 131,071: its own state at each import's head proves accounts against the header's state root, which equals geth's | VERIFIED |
| P1-C11 | Receipts of 151 transactions equal the archive's, intermediate state roots included | VERIFIED (equality only) |
| P1-C12 | The era import rejects an archive whose checksum line does not match | VERIFIED (N1, both attempts) |
| P1-C13 | The era import rejects a bad state root, bad difficulty, an untrusted accumulator or a bad seal | NOT_ESTABLISHED |
| P1-C14 | The runs were offline | FAILED |
| P1-C15 | Explicit external addresses stop Nethermind's lookup | FAILED |
| P1-C16 | R1 to R4 and C0 made no outbound connection | NOT_ESTABLISHED |
| P1-C17 | They made the same lookup | ASSUMPTION |
| P1-C18 | The node had no peers at any check | VERIFIED |
| P1-C19 | Every Nethermind process unpacked its bundle into the pilot's folder (revision 1) | FAILED for attempt 2, an operator error; VERIFIED for the other runs |

## 10. Independence

| Category | P1 |
|---|---|
| Independent implementation | For execution, yes: Nethermind (C#) and go-ethereum (Go) share no code. The pilot's checking tools and expected values were written by the same AI assistant, so they are not independent |
| Independent execution client | Nethermind 2.3.0, for blocks 1 to 131,071, as far as section 8 shows. The rejection controls that would show its block checks did not run |
| Independent computing environment | No: the same computer as C6B7D8 |
| Independent data source | No: the same era1 archives that C6B7D8 checked |
| Independent human reviewers | No |
| Independent third-party reproduction | No |

ChatGPT and Claude are research assistants working for the repository owner. Their agreement is not independent
human approval.

## 11. Known limitations

1. **Isolation failed** (section 7). The earlier runs' records cannot show whether they were offline.
2. **The rejection controls for state root, difficulty, accumulator and seal did not run.** What Nethermind's era
   import checks per block rests only on reading its source (REPORTED in part 1).
3. **Comparisons are at four checkpoints and three receipt samples,** not block by block.
4. **The checking tools, the expected values and this report** were written by the same AI assistant.
5. **The watcher ran only in attempt 2.**
   - Its rules miss a connection to an unlisted address that opens and closes between two readings.
   - It cannot see UDP sends.
   - It cannot attribute DNS lookups, which Windows makes on the node's behalf.
6. **The cause of the isolation failure is not established;** the code path was not traced.
7. **The tools changed during the pilot,** each change recorded with its revision:
   - the preparation manifest pins the versions as prepared;
   - the versions used up to stop record 1 are kept byte-exact in `pilot/run/tools-at-stop1`;
   - the final versions' hashes are in `pilot/run/tools-rev3.sha256`.

   After the pilot, the preparation manifest was checked again (`pilot/run/preparation-check`): 516 of its 559
   entries are unchanged, and the 43 changes are all recorded.
   - **40 are evaluator test results** regenerated under revision 1. Their pinned versions are kept in
     `pilot/dev/evaluate-test-v1-superseded`.
   - **The preparation version of the specs tool** was recovered byte-exact from the session transcript
     (`pilot/run/tools-at-preparation`).
   - **The preparation versions of the evaluator and its test were not kept and could not be recovered.** Neither
     ran a node.
8. **Block range:** blocks 1 to 131,071 only. Frontier rules, with no fork transition inside the range.
9. **An operator error in attempt 2:** the bundle was unpacked into the user's temporary folder (section 6).

## 12. Records

| What | Where |
|---|---|
| Plan, revisions, stop records, preparation manifest | `pilot/`. `ppcr_c6b7d9_pilot_status.json` is the status written at preparation (PREPARED_NOT_RUN). This report's status is `ppcr_c6b7d9_p1_status.json` |
| Earlier tool versions | `pilot/run/tools-at-preparation`, `pilot/run/tools-at-stop1`; the check of the preparation manifest in `pilot/run/preparation-check`; version 1 of the evaluator test in `pilot/dev/evaluate-test-v1-superseded` |
| Tools, final versions | `pilot/tool/` |
| Offline tests | `pilot/run/selftest`, `launch-test`, `release-test`, `evaluate-test` and `evaluate-test-rev3`, `sequence-test` and `sequence-test-rev3`, `netwatch-test`. All PASS |
| Setup records | `pilot/run/download`, `release-verify`, `client`, `bundle`, `bundle-temp-a2`, `cf10`, `options`, `options-rev3`, `prepare`, `inputs-final` |
| Node runs, copies with personal data replaced | `pilot/run/nodes-final/runs/<run>/`: launch record, checks, node stdout and stderr |
| Probes | `pilot/run/nodes-final/probes/` |
| Launcher logs and sequence records | `pilot/run/nodes-final/launcher-logs/` |
| The watcher's events and summary | `pilot/run/nodes-final/netwatch/` |
| How the copies were made | `pilot/run/nodes-final/ppcr_c6b7d9_pilot_collect.json`: the raw and copied SHA-256 of every file and the replacements made |
| Per-run summary | `pilot/run/nodes-final/ppcr_c6b7d9_pilot_summary.json` |
| Evaluations | `pilot/run/evaluate-stop1` (at stop 1), `pilot/run/evaluate-final` (final) |
| Investigations | `pilot/run/stop1-investigation`, `pilot/run/stop2-investigation` |

**What stays on the owner's computer:**

- the raw run records, which hold this computer's public IPv6 address and local paths;
- the node databases, keys and logs;
- the client and the downloads;
- the crafted archives;
- the rest of the `dev/` folder: failed tool attempts, kept with their records. Some of them hold local paths.

**Reproduction.** The plan describes the steps. `pilot/run/nodes-final/launcher-logs` gives every command and exit
code. A reproduction needs:

- Windows x64 and Python 3.15, with no packages beyond the standard library;
- the five downloads;
- the 16 era1 archives for epochs 0 to 15, matching the pins;
- about 35 GB of disk (the pilot's data folder reached 30 GB) and 2 GB of free memory.

## 13. Remaining requirements

| ID | Requirement | Who decides or does it |
|---|---|---|
| P1-R1 | A way to run Nethermind isolated: an outbound firewall rule for nethermind.exe made by the owner, or a computer without outside access. Then a new plan for N2 to N5 | The owner (a system setting change), then the project |
| P1-R2 | Controls N2 to N5: what Nethermind's era import rejects | The project, after P1-R1 |
| P1-R3 | The choice of client for the full run P2 (blocks 0 to 4,501,968, then 4,501,969), given this result | The owner, with the project |
| P1-R4 | Whether to tell Nethermind's developers about the lookup, which happens despite the documented settings | The owner. It would be a message on the owner's behalf |
| P1-R5 | ChatGPT's challenge of this report (`ppcr_c6b7d9_p1_chatgpt_handoff.md`) | ChatGPT, for the owner |
| P1-R6 | Independent human review and third-party reproduction (DEF-08, DEF-09, DEF-10) | Independent parties |

## 14. AI assistance

Claude (Anthropic) did the following for the repository owner:

- wrote the plan, its revisions and every tool;
- ran the downloads, the verification and the runs after the owner's approvals;
- wrote the stop records and this report.

ChatGPT reviews for the owner. Neither assistant is an independent reviewer, and agreement between them proves
nothing about security or consensus.
