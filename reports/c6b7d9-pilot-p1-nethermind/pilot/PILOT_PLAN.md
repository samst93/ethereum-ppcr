# C6B7D9 pilot P1: Nethermind 2.3.0 offline import of mainnet blocks 0 to 131,071

**Status:** PREPARED, not run. Nothing has been downloaded, and Nethermind has not been run. Running the pilot
needs the repository owner's approval (section 12).

- **Date:** 2026-12-12.
- **Stage:** C6B7D9 cross-client reproducibility, after part 1 (commit 9a2ae37).
- **Prepared by:** Claude, the project's AI research assistant. Nothing here is independent review.
- **ConsensusReadiness:** NOT_ESTABLISHED.

## 1. Purpose

Part 1 of C6B7D9 set out what an independent reproduction with another execution client would need. Pilot P1
is the smallest practical trial of that method.

- **Client.** Nethermind 2.3.0 is written in C# and shares no code with geth.
- **Run.** It imports mainnet blocks 1 to 131,071 from the same 16 era1 archives (numbers 0 to 15) that
  C6B7D8 checked, and executes them.
- **Comparison.** The pilot compares the outcome with the archives' own commitments and with the values geth
  reported.
- **Controls.** Five negative controls show whether the import actually rejects bad data.

P1 tests the method: the tools, the isolation and the controls. It does this before any larger run toward the
evidence snapshot at block 4,501,968. It reproduces nothing near that block.

## 2. What the pilot can and cannot show

**If every acceptance criterion in section 7 holds,** the pilot supports one claim. It is VERIFIED only for this
block range, these archives and this computer:

> Nethermind 2.3.0 imported and executed mainnet blocks 1 to 131,071 from the C6B7D8-checked era1 archives.
> Its own block validation accepted every block, which means the post-execution state root, receipts root,
> gas used and bloom matched each header. (That this validation is in force during the import is REPORTED
> from the source; controls N4 and N5 test it.)
>
> At blocks 8,191, 49,151 and 131,071, the node's account proofs verify against the archive header's state
> root. At those three blocks, that root equals the one geth reported.

**Independence,** in the six categories of the directive:

| Category | P1 |
|---|---|
| Independent implementation | For execution only: Nethermind (C#) against geth (Go). The pilot's checking tools and expected values were written by the same AI assistant, so they are not independent |
| Independent execution client | Yes, if the runs pass |
| Independent computing environment | No: the same computer as C6B7D8 |
| Independent data source | No: the same era1 archives that C6B7D8 checked |
| Independent human reviewers | No |
| Independent third-party reproduction | No |

**Out of scope.** These stay NOT_ESTABLISHED whatever P1's result:

- **Blocks after 131,071.** The pilot's range lies entirely under Frontier rules. CF10 compares the later forks
  only as configuration, without executing them: Homestead (1,150,000), the DAO fork (1,920,000), EIP-150
  (2,463,000), EIP-155/158 (2,675,000) and Byzantium (4,370,000).
- **The evidence snapshot and the wallets.** Nothing about block 4,501,968, or about the Parity wallets'
  storage, authorization or eligibility.
- **Proof-of-work checking by the import.** The source reading suggests the import may not check it. Control
  N3 observes what actually happens.

## 3. Inputs already prepared (offline)

**On D:\PPCR_C6B7D9_PILOT\inputs,** a new folder on the data drive. Nothing else on that drive was touched.

- **genuine\\**:
  - copies of era1 archives 0 to 15, each checked against its pin before and after copying;
  - checksums.txt, in the line format that Nethermind's exporter writes (`<sha256> <file name>`).
- **trusted\accumulators.txt**: the 16 epoch accumulator roots. Each equals the archive's stored value and
  C6B7D8's root, and C6B7D8 pinned those roots to Nimbus's frozen list.
- **nc1-checksum to nc5-rule**: one archive 0 each for the controls (section 6). Each folder's checksums.txt
  matches its file, except in nc1, where the mismatch is intended.

**Expected values:** run/prepare/ppcr_c6b7d9_pilot_expected.json (SHA-256 a010a6b9…e12c8). It holds:

- the header fields, hash and total difficulty at blocks 0, 8,191, 49,151 and 131,071;
- the account probes, including one absent account;
- three receipt samples, at blocks 46,147, 119,416 and 131,070.

## 4. Downloads requested

Each file goes into a new, empty folder of its own under D:\PPCR_C6B7D9_PILOT\downloads.

| # | File | Bytes | Source | Folder |
|---|---|---|---|---|
| 1 | nethermind-2.3.0-8b187c8c-windows-x64.zip | 115,362,953 | Nethermind's GitHub release 2.3.0 | downloads\zip |
| 2 | SHA256SUMS | 646 | the same release | downloads\sums |
| 3 | SHA256SUMS.asc (signature) | 833 | the same release | downloads\asc |
| 4 | Nethermind public signing key | about 3,200 | keyserver.ubuntu.com, key 0xAD1279765093C6759CD8A40024A774616F1E617E | downloads\key |
| 5 | Installation docs page (publishes the key fingerprint) | 57,601 (may vary) | docs.nethermind.io/get-started/installing-nethermind/ | downloads\docs |

- **Total:** about 115.43 MB.
- **Release files:** these come from
  `https://github.com/NethermindEth/nethermind/releases/download/2.3.0/<file name>`, as listed in the
  release metadata.
- **How:** curl over HTTPS only (`--proto =https`). The response headers and the final URL are recorded.
- **Expected SHA-256,** from GitHub's API:
  - zip: 83384699c14f44d0bea8eed002f531fef961e35d0a189f7505407d0aa3ade350;
  - SHA256SUMS: 7d478896371c8bfb4027dc9c5804baf0392c6249b8a734b755a0e38437294691;
  - SHA256SUMS.asc: 6cb025ec30c9ef8e004b632019345c2ad17977c4469d8b5dc5aa94b35c5178ff.
- **Release metadata already held:** the API response was fetched earlier as metadata only, with no asset
  downloaded. It is kept with its provenance in evidence/github-release-api/.

## 5. Verification and setup before the first run

1. **`ppcr_c6b7d9_pilot_release.py verify`** must report PASS_RELEASE_VERIFIED, or nothing is unpacked or run.
   It requires:
   - **Fingerprint published twice.** Fingerprint AD12 7976 5093 C675 9CD8 A400 24A7 7461 6F1E 617E appears
     both in the release notes and on the docs page.
   - **Key.** Exactly that key is imported, in a new temporary gpg home that is deleted afterwards (the user's
     keyring is neither read nor changed). Its user ID is "Nethermind <devops@nethermind.io>".
   - **Signature.** gpg reports a good signature on SHA256SUMS by that primary key, with no problem status.
   - **Digests.** SHA256SUMS lists the zip's actual SHA-256. GitHub's sizes and digests agree for all three
     release files.
   - **Safe zip.** No zip entry has an absolute path, a drive letter or "..".
2. **`extract`** unpacks into the new folder D:\PPCR_C6B7D9_PILOT\client. It records an inventory of every file,
   a tree hash and the hash of nethermind.exe. Nothing is installed, and the registry and system are not touched.
3. **`cf10`** compares Nethermind's chainspec/foundation.json with geth v1.10.26, and must report PASS_CF10. It
   covers:
   - every fork block named in section 2;
   - the DAO beneficiary and the 116 DAO accounts (against geth's params/dao.go);
   - the block rewards: 5 ETH from block 0, 3 ETH from Byzantium;
   - the Byzantium difficulty-bomb delay of 3,000,000.
4. **`variant`** writes the NC5 chainspec, D:\PPCR_C6B7D9_PILOT\chainspec\foundation-reward-4eth.json. The
   block-0 reward changes from 5 ETH to 4 ETH, and nothing else changes.
5. **`nethermind.exe --version` and `--help`** run, with their output saved. Neither starts a node.
6. **`ppcr_c6b7d9_pilot_specs.py write`, then `options`.** Every option the runs use must appear in `--help`.
   - If an option is missing, the specs are corrected before any run, and the correction is recorded.
   - If an isolation option cannot be set, the pilot stops and asks.

## 6. Isolation and the run matrix

**Options for every run.** Each run uses Nethermind's built-in `mainnet_archive` configuration, its own
`--data-dir`, the run's `--Era.*` options, and these settings:

```
--Init.DiscoveryEnabled false  --Init.PeerManagerEnabled false  --Init.WebSocketsEnabled false
--Network.MaxActivePeers 0  --Network.EnableExternalIpResolution false
--Network.ExternalIp 127.0.0.1  --Network.LocalIp 127.0.0.1  --Network.P2PPort 30399  --Network.DiscoveryPort 30399
--EthStats.Enabled false  --HealthChecks.Enabled false  --Sync.FastSync false  --Sync.SnapSync false
--JsonRpc.Enabled true  --JsonRpc.Host 127.0.0.1  --JsonRpc.Port 18545
```

`--Sync.FastSync false` matters: according to the 2.3.0 source (REPORTED), only then does the era import
execute blocks above the head instead of only storing them.

**What the launcher does** (`ppcr_c6b7d9_pilot_launch.py`):

- **Starting.** It runs one node at a time, in a hidden console of its own, with NETHERMIND_* environment
  variables removed.
- **Watching.**
  - Every 2 seconds: the head (eth_blockNumber) and the node's memory.
  - Every 4 seconds: the node's sockets (netstat), flagging any connection to an address that is not
    loopback.
- **Checking.** The checks run while the node is still up. They verify proofs with the pilot's own Merkle code
  against the archive header's state root, not against anything the node says.
- **Stopping.** A console Ctrl+C. Only if the node has not exited 300 seconds later does the launcher terminate
  it, through the handle of the process it started.
- **Keeping awake.** It asks Windows to keep the computer awake for the run, which changes no setting.
- **Recording.** Everything goes into launch_record.json, with the user's home folder written as `<home>`.

**The run matrix:**

| Run | Database | Era1 data | Blocks | Trusted accumulators | Expected |
|---|---|---|---|---|---|
| P1-R1 | pos (new) | genuine archive 0 | 1–8,191 | yes | head 8,191; main check PASS at 0 and 8,191; proofs at 8,191 |
| P1-R2 | pos | genuine archives 1–5 | 8,192–49,151 | yes | head 49,151; main check PASS; receipt sample 46,147; proof at 8,191 informational |
| P1-R3 | pos | genuine archives 6–15 | 49,152–131,071 | yes | head 131,071; main check PASS with all receipt samples; proofs below the head informational |
| P1-R4 | pos | none: restart only | none | none | head 131,071; main check PASS (the database kept everything) |
| P1-C0 | c0 (new) | genuine archive 0 | 1–8,191 | no | head 8,191; main check PASS. Control for N1, N3 and N4 |
| P1-N1 | n1 (new) | archive 0 with the state root of 8,191 altered; checksum line of the genuine file | 1–8,191 | no | checksum rejection; head 0 |
| P1-N2 | n2 (new) | the same altered archive, with a matching checksum | 1–8,191 | yes | accumulator not trusted; head 0 |
| P1-N3 | n3 (new) | archive 0 with one nonce bit of 8,191 flipped, file made consistent | 1–8,191 | no | observation: head 8,191 means proof of work is not checked; head 8,190 means it is |
| P1-N4 | n4 (new) | archive 0 with the state root of 8,191 altered, file made consistent | 1–8,191 | no | 8,191 rejected after execution; head 8,190 |
| P1-N5 | n5 (new) | genuine archive 0, with a chainspec that gives a 4 ETH Frontier reward | 1–8,191 | yes | block 1 rejected for its state root; head 0 |

- **Order:** R1, R2, R3, R4, then C0 and N1 to N5.
- **Follow-ups.** If a run's node exits by itself after its import, its query-only follow-up runs and is
  judged instead. The follow-up (`<run>q`) uses the same database with no import, and its spec is already
  prepared.
- **Crafted files.** The Go checker from C6B7D8 (geth v1.10.26 code) rejects both crafted files at block 8,191
  with "invalid mix digest" (run/craft).

## 7. Acceptance criteria

These criteria were fixed before any run. `ppcr_c6b7d9_pilot_evaluate.py` applies them, and it was tested on
19 synthetic cases (run/evaluate-test).

**Positive runs** (R1 to R4 and C0) pass only if all of these hold:

- the wait ended because the head reached the target, and the head equals the target exactly;
- the main check is PASS, and its own head reading equals the target;
- no non-loopback connection was seen.

The head condition is needed because the RPC check skips a checkpoint above the head rather than failing it. R3
must also have checked every receipt sample.

**Rejection controls** (N1, N2, N4 and N5) count as REJECTED_AS_EXPECTED only if all of these hold:

- the final head equals the expected head, and no higher head was ever seen;
- the node reported the mainnet genesis hash;
- the expected log patterns appear in the run's output and in none of its control run's output. The patterns
  are checksum for N1, accumulator for N2, and both invalid and state root for N4 and N5. The control runs are
  C0 for N1 and N4, and R1 for N2 and N5.

The other verdicts:

| Situation | Verdict |
|---|---|
| A head above the expected head | NOT_REJECTED, a failure |
| A head below the expected head, or no head reading | INCONCLUSIVE |
| The expected head without the log patterns | REJECTED_REASON_UNCONFIRMED |

**N3** is an observation: either determinate outcome is recorded as a finding.

**The pilot is PASS_PILOT** only if all of these hold:

- the release verification, the options check and CF10 passed;
- every positive run passed;
- every rejection control is REJECTED_AS_EXPECTED;
- N3 has a determinate outcome;
- no run saw a non-loopback connection.

Otherwise it is FAIL, PARTIAL or INCOMPLETE, as the evaluator defines them. A run is not repeated until it
passes. Every attempt and its exit code are kept.

## 8. Stop conditions

- **The release verification fails.** Nothing is unpacked or run.
- **A run shows a connection to a non-loopback address.** No further runs; report.
- **The package asks for an installation,** for example a .NET runtime. Stop and ask; no installation is part of
  this request.
- **A run fails.** At most one corrective attempt, and only for a cause identified in the records at the
  configuration level, such as an option name, or `--FlatDb.Enabled false` if proofs at the head are not
  served. The failed run is kept. Otherwise, stop and report.
- **Windows asks whether to let nethermind.exe through the firewall.** Choose Cancel. The pilot needs no network,
  and the runs go on either way. Windows may then keep a block rule for nethermind.exe, which can be removed
  later.

## 9. Resources and effect on existing data

| Resource | Estimate |
|---|---|
| Network | About 115.43 MB of downloads. The node itself runs with networking off |
| Disk (D: has 1,213.5 GB free) | The downloads, the unpacked client (the verify step reports its size) and seven databases. Under 5 GB in total (an ASSUMPTION; the launcher records each database's size) |
| Memory | 15.7 GB installed, and only 1.8 GB was available when measured today. Nethermind's need here is unknown; the launcher records its peak. Closing large programs before the runs is advisable |
| CPU | 24 logical processors |
| Time | 1 to 3 hours in total (an ASSUMPTION). The launcher caps each run at 1 hour |

**Effect on existing data.** Writing happens only in new folders, under D:\PPCR_C6B7D9_PILOT (downloads, client,
chainspec, specs, db, runs) and in PPCR_C6B7D9\pilot. Nothing else is touched: not the historical database, not
PPCR_ERA1, not earlier evidence, not the repository. There is no installation, no system-setting change, no
commit and no push.

## 10. Tools and offline tests

| Tool | Purpose | Offline test | Recorded result |
|---|---|---|---|
| ppcr_c6b7d9_pilot_prepare.py | inputs and expected values | real run | PASS_PREPARED, 160 checks, 0 failures |
| ppcr_c6b7d9_pilot_craft.py | negative-control archives | real run, plus the C6B7D8 Go checker | PASS_CRAFTED, 21 checks |
| ppcr_c6b7d9_pilot_lib.py, ppcr_c6b7d9_pilot_rpc.py | RLP, snappy, era1, tries, proofs, ecrecover; the node checks | genesis trie rebuild (8,893 accounts, geth's root) and a mock node with 9 honest or lying behaviours | PASS_SELFTEST, 68 checks |
| ppcr_c6b7d9_pilot_launch.py, ppcr_c6b7d9_pilot_ctrlc.py | run and stop one node, record everything | a stand-in node: graceful stop, stalled head, Ctrl+C ignored (forced stop), early exit | PASS_LAUNCHER_TEST, 4 scenarios |
| ppcr_c6b7d9_pilot_release.py | verify, unpack, CF10, NC5 chainspec | geth 1.17.10's signature (verified in C6B7D7A); unsafe zips; altered chainspecs | PASS_RELEASE_TOOL_TEST, 16 checks |
| ppcr_c6b7d9_pilot_specs.py | write the specs, check options against --help | trial in a scratch folder only (19 specs; a missing option detected) | not recorded: the real specs need the unpacked client |
| ppcr_c6b7d9_pilot_evaluate.py | the acceptance criteria | synthetic run records, 19 cases | PASS_EVALUATOR_TEST |

**Failed attempts, kept in dev/** with a README each. All of these hold local paths and stay local.

- **Launcher test, attempt 1** (failed). The stand-in node never received Ctrl+C, because the parent shell's
  "ignore Ctrl+C" flag is inherited. The launcher now clears that flag for the child.
- **Attempt 2** (failed). The test passed a relative marker path, which the node resolved from its own folder.
  Paths are now absolute.
- **Attempt 3** (passed). It was superseded only because its records held the user's home path.
- **Earlier trials.** Trials in a scratch folder, before the recorded runs, found and fixed four bugs in
  prepare and craft: a probe comparison, a leftover expression, guessed failure keys from the Go checker, and
  manifest parsing.

## 11. Open points

These are REPORTED from AI reading of the source, until the runs observe them.

- **Exit after import.** Whether the node exits once the import ends is unknown. The follow-ups are ready either
  way.
- **Proofs at the head.** Whether eth_getProof works at the head with FlatDb on is unknown. The fallback is a
  recorded revision: `--FlatDb.Enabled false`, in a new database.
- **Proofs below the head.** These may need `ArchiveProofServeEnabled`; they are informational only.
- **Total difficulty.** If it is not reported, that is a note, not a failure.
- **Proof of work.** Whether the import checks it at all; N3 shows this.
- **Log messages.** The exact rejection messages are unknown. The evaluator reports
  REJECTED_REASON_UNCONFIRMED rather than guessing.
- **Not checked: build provenance.** GitHub's build-provenance attestation needs the gh CLI, which is not
  installed. Installing it would need approval.
- **Trust in the key.** It rests on Nethermind's own channels, its GitHub release notes and its docs site. A
  compromise of both would not be detected.
- **Network monitoring.** netstat samples every 4 seconds, so a short connection could be missed. No firewall
  rule is used, because that would be a system-setting change.
- **Raw logs.** These are scanned for personal data before anything is proposed for the repository.

## 12. Approval needed

1. **Downloading the five files in section 4,** about 115.43 MB in total.
2. **Unpacking Nethermind 2.3.0 and running it offline.** It is unpacked into D:\PPCR_C6B7D9_PILOT\client and run
   offline on this computer as set out above, one node at a time: `--version` and `--help`, up to 10 runs, and up
   to 9 query-only follow-ups.

**Not requested:** any installation, firewall rule, system setting, commit or push. The results will come back
with a report, register updates and a ChatGPT handoff. Any commit will be asked for separately.
