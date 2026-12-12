# C6B7D9 Cross-Client Reproducibility, part 1: feasibility assessment

- Date: 2026-12-12
- Prepared by: Claude, an AI research assistant working for the repository owner. This is not independent review.
- Status: FEASIBILITY_ASSESSED. No client was installed, nothing was downloaded, and no reproduction was attempted.
- ConsensusReadiness: NOT_ESTABLISHED
- Builds on: C6B7D8 (historical consensus assurance), which ChatGPT accepted within its documented scope on 2026-12-12.

## Question

Can an independently developed execution client reproduce the C5I execution replay of blocks 1 to 4,501,968? C5I ran it with geth 1.17.10.

The assessment answers that in five parts:
- which clients are suitable, and which historical rules they support;
- what data they need, and how much computing;
- what the results must be compared with;
- what an independent reviewer would need;
- what blocks the work.

## Result in brief

1. **No second client is installed.** Geth 1.17.10, used by C5I, is the only execution client on this computer (C1). Different versions of geth are not independent execution clients.
2. **Nethermind fits this computer best.** It is written in C# and documents Windows support. It imports era1 archives from a local folder, takes a block range and accepts an optional trusted accumulator. Its 2.3.0 release publishes signed checksums.
   - Its documentation does not say whether the era import checks state roots and Ethash seals (C21). A pilot must establish that.
3. **Besu is the candidate for a second proof-of-work check.** It is written in Java, and it is the only candidate whose documentation says block import checks proof of work unless told not to (C11). That makes it the candidate for a second, independent header-rule check (DEF-06).
   - It needs Java 25 or later; Java 8 is installed (C2, C12).
   - Its current documentation does not mention Windows.
4. **Reth is independent but checks less, and cannot run here.** It is written in Rust. Its source checks neither the Ethash seal nor the difficulty of pre-merge headers (C8). It checks receipts roots and logs blooms only from Byzantium on (C9).
   - It is documented for Linux and macOS only, and WSL is not installed here. It is BLOCKED on this computer (C24).
   - It suits a reviewer's Linux machine.
5. **The other candidates are weaker.**
   - Erigon began as a fork of go-ethereum, so it is at most partly independent of geth. Its archive node needs 32 GB of memory (C17).
   - Nimbus's execution client is described as a proof of concept, with experimental Windows support (C16).
   - The executable specification (EELS) covers Frontier to Byzantium but has no tool for replaying mainnet (C18). It suits single-transition spot checks at most.
6. **Data.** The 550 pinned archives on this computer hold every block needed.
   - Since July 2025, clients may drop pre-merge history (C19), so syncing from peers is not a dependable source.
   - A second archive host exists, but its checksums could not be read (C26).
7. **Cost baseline.** C5I's geth import of blocks 131,072 to 4,501,968 took 42.5 hours of import time on this computer; 27.3 of those hours were spent on the last 150 epochs.
   - Its archive database grew to 377 GB, and its peak memory was 5.44 GB (C4).
   - Free disk space: 1.21 TB on D: and 15.6 TB on H: (C3).
   - What another client would need is not established.
8. **The baseline replay is now tied to the verified archives.** The reports of the baseline replay stages, which cover epochs 0 to 15, record the same archives, epoch roots, block hashes and total difficulties as the pins and C6B7D8 (C5). The stages are C5G, C5G2, C5H, C5H3 and C5H4.
   - Together with the C6B7D8 cross-check of epochs 16 to 549, this ties every epoch of the geth replay to the verified archives.
   - This answers ChatGPT's qualification that the baseline evidence remained separate. The baseline's execution itself remains REPORTED.
9. **Next step, needing your approval:** a pilot with Nethermind 2.3.0 over epochs 0 to 15, including a negative control (P1).

## ChatGPT's disposition of C6B7D8

On 2026-12-12 ChatGPT accepted C6B7D8 as complete within its documented scope, with six qualifications. ChatGPT's acceptance is an AI assistant's review for the owner, not independent review. Each qualification is tracked as follows.

| Qualification | Where it is tracked |
|---|---|
| Historical commitment authentication depends on the published Portal accumulator | C6B7D8 assumption A1; DEF-07 |
| Full-range header verification uses one reference implementation | DEF-06; candidates in this report |
| Different geth versions are not independent execution clients | Adopted here (I4); DEF-05 |
| The C5I cross-check covers the 534 listed epochs; the baseline evidence remains separate | Epochs 0 to 15 linked in this part (section "Baseline replay link"); the baseline's execution stays REPORTED |
| Independent human review and separate-environment reproduction remain outstanding | DEF-08, DEF-09, DEF-10 |
| The original execution replay was not repeated during C6B7D8 | DEF-05; planned in P1 and P2 |

## Method

- **Documentation only.** The sources were read on 2026-12-12 through AI web-fetch and web-search tools. They are listed with what each supports in `ppcr_c6b7d9_sources.json` (S1 to S29).
  - Statements taken from them are REPORTED: they say what the documentation or source code says, not what the software does here.
- **Local facts.** These come from `tool/ppcr_c6b7d9_baseline.py`, which ran with exit code 0. The script:
  - checks the pinned C5I report and the C6B7D7 bundle against the C6B7D8 manifest;
  - derives C5I's import cost;
  - compares the baseline replay reports with the pins and the C6B7D8 results;
  - reads the mainnet fork blocks from go-ethereum v1.10.26's source;
  - records the computer's environment with each command's exit code.
- **Nothing changed on the computer.** No client was installed or run against any database. No archive or package was downloaded. The only network use was reading documentation and one release's metadata.

## Comparison framework

A cross-client reproduction is accepted only if every row passes. Each reference value comes from earlier evidence.

| ID | Level | Compared | Reference | Pass condition |
|---|---|---|---|---|
| CF1 | Inputs | The archives the client reads, or an RLP stream made from them | 550 SHA-256 pins (`nimbus-frozen.json`, VERIFIED in C6B7D8); C5I's recorded RLP hash per epoch | Every file read matches its pin; an RLP stream matches C5I's recorded hashes |
| CF2 | Client identity | Release, version, commit, package checksum and signature, and configuration (network, sync mode, chain specification, flags) | The official release; Nethermind 2.3.0 publishes signed SHA-256 checksums (S20) | Recorded; checksum and signature verified before first use |
| CF3 | Execution evidence | That each block was executed and checked, not only stored | Client documentation and logs, plus a negative control | Logs show execution; a crafted block with a wrong state root is rejected, and the check that rejected it is recorded |
| CF4 | Block commitments | The hash of the last block of each epoch, and of the head | The C6B7D8 per-epoch table (550 hashes); block 4,501,968 = 0xfa31f3dc…ac91 | All equal |
| CF5 | Total difficulty | Total difficulty of the head | 1,389,678,654,717,580,798,036 at block 4,501,968 (C6B7D8) | Equal, where the client reports it |
| CF6 | Execution results | Gas used, receipts root, logs bloom and state root of every block | The block headers, which commit to all four | Every block accepted; the checks the client performed are recorded, because they differ between clients |
| CF7 | Pre-Byzantium receipts | Intermediate state roots in the receipts of blocks below 4,370,000 | Receipts roots in the headers | Recorded whether the client computes and checks them. Reth checks receipts roots only from Byzantium on (S6) |
| CF8 | Snapshot state | State root at block 4,501,968; balance, nonce, code hash and storage root of the WalletLibrary and of the 585 wallets | 0xb1f01f4c…a53b; the account data of C6B7B. The wallet list stays private and is pinned by its hash | Equal; account proofs verify against the state root with independently written code; only aggregates and the list hash are published |
| CF9 | Critical transition | Block 4,501,969: the WalletLibrary account after the self-destruct, and that transaction's receipt | The archive's block and receipts for 4,501,969; earlier stages' values | Equal |
| CF10 | Consensus configuration | Fork blocks, DAO fork support and special cases in the client's mainnet configuration | go-ethereum v1.10.26 `MainnetChainConfig` (VERIFIED in this part, C6); section "Historical rules in range" | Same fork blocks and DAO support; the special cases handled |
| CF11 | Record | Exit codes, durations, peak memory, disk use, power events | — | Recorded for every command; the computer kept awake, or every sleep recorded |

## Candidate clients

"Demonstrated here" stays NOT_ESTABLISHED for every client until a run on this computer shows it: documented capability is not demonstrated compatibility.

| Client | Language and origin | Reads the archives | Pre-merge checks documented | Platform on this computer | Documented resources for today's mainnet | Independence from geth | Demonstrated here |
|---|---|---|---|---|---|---|---|
| Nethermind 2.3.0 | C#, a separate codebase | Era1 from a local folder, with a block range and an optional trusted accumulator (S15) | The archives' accumulator and content (S15); Ethash cache for seal checks in archive sync (S17). Checks during era import not stated | Windows 10 or later documented (S18, S19) | 16 GB memory and 4 cores; archive 128 GB (S18) | Different language | NOT_ESTABLISHED |
| Besu | Java | Era1 in FULL sync mode (S9); block files with start and end blocks (S10) | Proof of work (mixHash) during block import unless skipped (S10) | Needs Java 25 (Java 8 installed); Windows not documented (S12, S14) | JVM memory at least 8 GB (S11) | Different language | NOT_ESTABLISHED |
| Reth | Rust | Era1 from a folder, with a stop block (S1); RLP files (S2) | No seal or difficulty check (S7); receipts root and bloom from Byzantium on; gas used for every block (S6) | Linux and macOS only (S4); WSL not installed: BLOCKED | Archive at least 2.8 TB, 16 GB or more memory (S5) | Different language | NOT_ESTABLISHED |
| Nimbus (execution) | Nim | Era1 and era files (S21) | Not stated | Windows support experimental (S22) | At least 200 GB free; a mainnet import takes several days (S21) | Different language | NOT_ESTABLISHED |
| Erigon | Go; began as Turbo-Geth, a fork of go-ethereum (S25) | Not documented on the pages read (S24) | Not stated | Native Windows build or WSL2 (S24); Linux expected (S23) | Archive needs 32 GB memory (S23) | PARTIAL at most | NOT_ESTABLISHED |
| EELS | Python; the executable specification | No mainnet replay tool (S27) | Specifies every fork from Frontier (S27) | Python 3.15.2 installed; compatibility not checked | Not assessed; single-transition spot checks at most | Separate project | NOT_ESTABLISHED |
| Other geth versions | Go | — | — | — | — | Not independent | — |

**Nethermind** is proposed for the pilot for four reasons:
- it documents Windows;
- it reads the pinned archives directly, up to a chosen block;
- its release checksums are signed;
- it is written in another language.

The pilot must establish what its era import checks: execution, state roots, receipts roots (including pre-Byzantium intermediate roots) and Ethash seals. Its documentation says only that blocks after the head are processed like forward sync (S15). Its default limits on downloading old bodies concern network sync, not era import, but the pilot records the whole configuration.

**Besu** is the candidate for DEF-06 because its block import checks proof of work by default. Its block import reads block files, so it needs an RLP stream made from the pinned archives, checked against C5I's recorded RLP hashes (CF1). Java 25 and Besu itself would have to be installed, and whether it runs on Windows is not established.

**Reth** checks less on pre-merge blocks than the other clients: no seal, no difficulty, and receipts roots only from Byzantium on. A Reth run would still be valuable as an independent execution by a reviewer on Linux. Its results would then be compared through CF8, the state at the snapshot.

**Erigon** shares geth's origins, so agreement between geth and Erigon is weaker evidence than agreement with Nethermind, Besu, Reth or Nimbus.

**Nimbus's execution client** is described as a proof of concept.

**EELS** could check single transitions, such as block 4,501,969, only from a supplied pre-state. Holding the whole 2017 state as its pre-state is not practical on this computer (A4), so it could compare touched accounts only, not state roots.

## Historical rules in range

The fork blocks below come from go-ethereum v1.10.26's `MainnetChainConfig`, read from source by the baseline script (C6). They equal C5I's fork checkpoints.

| Fork | Block | Notes |
|---|---|---|
| Frontier | 0 | Genesis |
| Homestead | 1,150,000 | |
| DAO fork | 1,920,000 | Supported. Changed balances outside normal execution. C6B7D8 checked the extra-data rule for blocks 1,920,000 to 1,920,009 |
| Tangerine Whistle (EIP-150) | 2,463,000 | |
| Spurious Dragon (EIP-155, EIP-158) | 2,675,000 | Empty accounts are cleared from here on |
| Byzantium | 4,370,000 | Receipts carry a status code instead of an intermediate state root |
| Constantinople | 7,280,000 | Outside the range: the archives end at block 4,505,599 |

A second client must reproduce these special cases. Each would show up as a rejected block if it were handled differently.
- **DAO fork:** the irregular balance change at block 1,920,000.
- **RIPEMD-160 touch:** at block 2,675,119 an out-of-gas call still touches the empty RIPEMD-160 precompile account (EIP-4747, C20).
- **Empty-account clearing:** state clearing from Spurious Dragon on.
- **Pre-Byzantium receipts:** intermediate state roots in the receipts.

## Data availability

- **The pinned archives.** 550 archives, 18,657,820,713 bytes, holding blocks 0 to 4,505,599. Their pins and structure were VERIFIED in C6B7D8.
  - The era1 format stores, for each block, its header, body, receipts and total difficulty.
  - Epochs 0 to 15 total 67,329,817 bytes.
- **Clients that read the archives directly:** Nethermind, Besu, Reth and Nimbus. Geth does too, but it is not independent.
- **RLP stream.** Besu's and Reth's block import read RLP files. A stream made from the archives can be checked against C5I's recorded RLP hashes per epoch.
- **Peers.** Since July 2025, clients may drop pre-merge history (S28), so whether peers can serve pre-merge bodies is NOT_ESTABLISHED (C25).
- **Portal network.** It serves pre-merge history checked against the accumulator, and is a possible second data source. It was not assessed here.
- **A second archive host** (S26). Its listing could not be read, so its checksums have not been compared with the pins (C26, P4).

## Computing requirements

C5I's geth import on this computer is the only measured reference. The figures come from the pinned C5I report (C4).

| Epochs | Blocks | Import time (hours) |
|---|---|---|
| 16–99 | 131,072–819,199 | 0.23 |
| 100–199 | 819,200–1,638,399 | 0.96 |
| 200–299 | 1,638,400–2,457,599 | 3.93 (epoch 299 has no metrics; it was retried) |
| 300–399 | 2,457,600–3,276,799 | 10.09 |
| 400–499 | 3,276,800–4,095,999 | 12.43 |
| 500–549 | 4,096,000–4,501,968 | 14.84 |
| Total | 131,072–4,501,968 | 42.47 (152,904 seconds; median epoch 125 seconds) |

- **Geth's figures.** Geth ran in archive mode with preimages. Its database grew from 0.49 GB at block 131,071 to 377.0 GB at block 4,501,968, and its peak working set was 5.44 GB.
- **This computer:**
  - Windows 11 (build 26200);
  - Intel Core i9-10920X, 24 logical processors;
  - 16.8 GB of memory;
  - free disk space: C: 486.9 GB, D: 1,213.6 GB, H: 15,584.4 GB (C3).
- **Estimates (assumptions A3 to A5):**
  - Pilot P1 (epochs 0 to 15): about 115 MB downloaded, under 5 GB of disk, under an hour.
  - Full run P2: one to several days, and up to about 400 GB if every historical state is kept, so the data folder goes on D:.
  - Neither has been measured for any other client.
- **Sleep.** C6B7D8's run was interrupted by two system sleeps. A multi-day run needs the computer kept awake, or every sleep recorded (CF11).

## Baseline replay link (epochs 0 to 15)

C6B7D8 tied C5I's listed epochs (16 to 549) to the verified archives. The baseline epochs were replayed in earlier stages: C5G2 replayed epochs 0 to 5, and C5H replayed epochs 6 to 15. This part compares their recorded values with the pins and C6B7D8's results.

| Report | Held in | Stage and status | Epochs | Compared: archive hash, epoch root, last hash, total difficulty | Mismatches |
|---|---|---|---|---|---|
| `ppcr_v24_0c5g_report.json` | the owner's files; pinned from this part on | V24.0C5G, PASS_ARCHIVE_VALIDATION | 0 | 1, 1, 1, 0 | 0 |
| `ppcr_v24_0c5g_replay_report.json` | the owner's files; pinned from this part on | V24.0C5G, PASS_GETH_IMPORT_REEXPORT | 0 | 1, 1, 1, 0 | 0 |
| `ppcr_v24_0c5g2_report.json` | the owner's files; pinned from this part on | V24.0C5G2, PASS_TRANSACTION_BEARING_IMPORT_REEXPORT | 0–5 | 0, 6, 6, 6 | 0 |
| `ppcr_v24_0c5h_report.json` | C6B7D7 bundle | V24.0C5H, PASS_BOUNDED_REPLAY_BENCHMARK | 6–15 | 10, 10, 10, 10 | 0 |
| `ppcr_v24_0c5h3_report.json` | C6B7D7 bundle | V24.0C5H3, PASS_GO_PYTHON_HISTORICAL_DIFFERENTIAL | 0–15 | 16, 16, 16, 16 | 0 |
| `ppcr_v24_0c5h4_report.json` | C6B7D7 bundle | V24.0C5H4, PASS_BOUNDED_GO_GETH_REPLAY | 6–15 | 10, 10, 10, 10 | 0 |

- **Epochs 1 to 5.** C5G2 records epoch roots, last hashes and total difficulties for these epochs, not archive hashes, so their link rests on those values. C5H3, a differential check rather than a geth replay, lists the archive hashes of all 16 epochs.
- **The replay chain:** C5G2 (epochs 0 to 5), then C5H (6 to 15), then C5I (16 to 549).
- **What this does not show.** It shows which archives those stages read. It does not re-check their execution or their state roots.

Pilot reference values. The hashes and total difficulties were VERIFIED in C6B7D8; the state roots are REPORTED by the geth replay stages.

| Block | Hash | Total difficulty | State root recorded | Recorded by |
|---|---|---|---|---|
| 8,191 | 0xa6860fefa339c963e1bb622526cc8dd4344eedd2a9b969e74de5cccc445fbed4 | 1,344,623,723,034,024 | 0x5e184cd804670d251e30fdb3260b92031edc70077b4d1e8d7694bc660895ee7d | C5G |
| 49,151 | 0x7b9f62b3613d7e41204c5a1c65e2dee968d7bbf2b8a2aebf6ccbb9a7624f2b9d | 47,074,701,306,662,616 | 0x6b0b504ca589533db4e93591d64b7e2a26d1fd5bbb850040eea0dbc4317bb57f | C5G2 |
| 131,071 | 0x45211a1571c1c9e7fdcd25525d065303adb4c7c17c2dd7db11042fcd94ca97d4 | 309,205,010,906,057,467 | 0xa596f61ac83ff6d065cca420a6151f229f4550c09bfdf358db1d7ebaacf96eed | C5H |

## Blockers

| ID | Blocker | Status | Safe alternative |
|---|---|---|---|
| B1 | Every candidate client must be downloaded and run, which needs the owner's approval | OUTSTANDING | Documentation-only work until approved (this part) |
| B2 | The full run takes days and hundreds of gigabytes, which needs the owner's approval | OUTSTANDING | The pilot first, to measure before committing |
| B3 | Reth does not run on Windows, and WSL is not installed | BLOCKED | Nethermind here; Reth on a reviewer's Linux computer. Installing WSL would change the system and needs approval |
| B4 | Besu needs Java 25, and its Windows support is not established | NOT_ESTABLISHED | Nethermind for execution; Besu later for proof of work, if it runs |
| B5 | An independent environment, human review and third-party reproduction need people outside the project | OUTSTANDING | Prepare the material (this part, C8) |

## Proposed plan

Nothing in this plan has started. Each step needs the owner's approval first.

| ID | Step | Purpose | Resources (estimate) | Effect on existing data | Approval |
|---|---|---|---|---|---|
| P1 | Pilot with Nethermind 2.3.0. Download `nethermind-2.3.0-8b187c8c-windows-x64.zip` (115,362,953 bytes), `SHA256SUMS` and `SHA256SUMS.asc` from its GitHub release, plus Nethermind's public signing key (source and size named before download). Verify them. Copy archives 0 to 15 (67,329,817 bytes) into an isolated folder and re-verify their pins. Import up to block 131,071 into a new data folder on D:, with networking off and JSON-RPC on localhost only. Compare CF2 to CF6 and CF10 at blocks 8,191, 49,151 and 131,071. Verify account proofs with independent code. Run a negative control: a crafted copy of archive 15 whose last block has a wrong state root | Find out what the client checks, and measure its cost | About 115 MB download, under 5 GB disk, under an hour | None: new folders only; the original archives and databases untouched; nothing installed system-wide | Downloads and running new software |
| P2 | Full run of blocks 0 to 4,501,968 with the client chosen after P1. Compare CF4 to CF8, then continue to block 4,501,969 for CF9 | Reproduce C5I with an independent client | One to several days; up to about 400 GB on D:; computer kept awake | None: new data folder | Long computation |
| P3 | Besu proof-of-work check over a sample that includes every fork boundary, from an RLP stream made from the archives and checked against C5I's RLP hashes, with a flipped-nonce negative control | Second header-rule implementation (DEF-06) | Java 25 and Besu downloads (sizes named before download); hours | None | Downloads and running new software |
| P4 | Compare the 550 pins with the checksums published by the second archive host | A second data source for the archives | One small file (name and size confirmed before download) | None | Download |
| P5 | Give the framework and the pilot results to a qualified reviewer; a third party repeats the run on its own computer, preferably Linux with Reth or another client | Independent review and reproduction | The reviewer's own | None | The owner recruits; the assistants prepare the material |

## Requirements for independent review

- **What reviewers receive:**
  - this report and `ppcr_c6b7d9_sources.json`;
  - the comparison framework and the reference values;
  - the archive pins;
  - the baseline record;
  - the run records of P1 and P2.
- **What they check:**
  - the client configuration against CF10;
  - the execution evidence and the negative control (CF3);
  - the results against CF4 to CF9.
- **Their own environment.** They download the client and the archives themselves, and verify the pins and the release signatures themselves.
- **Who can review.** A qualified independent person, such as a member of a client team or an independent security researcher. Review by ChatGPT or Claude does not count.
- **What closes DEF-05:** an independently developed client executes blocks 1 to 4,501,968, meets CF4 to CF8 and rejects the negative control, with all of it recorded and reproducible.
  - DEF-08 and DEF-09 close only when a third party does this on its own computer.

## Acceptance criteria

| ID | Criterion | Met | Evidence |
|---|---|---|---|
| AC1 | Candidate clients identified, with language, origin, documented historical support and platform, each with a source | Yes | Section "Candidate clients"; S1 to S27 |
| AC2 | Documented capability kept separate from demonstrated compatibility; every client recorded NOT_ESTABLISHED here | Yes | Candidate table; C21, C22 |
| AC3 | Local environment recorded by a script with each command's exit code; no personal paths in the published output | Yes | `ppcr_c6b7d9_baseline.json` (exit 0); profile path replaced once |
| AC4 | Resource baseline derived by script from the C5I report, after checking its pin | Yes | C4; baseline `Inputs` |
| AC5 | Baseline replay evidence for epochs 0 to 15 compared with the pins and C6B7D8, with no mismatch | Yes | Section "Baseline replay link"; C5 |
| AC6 | Comparison framework covers block commitments, execution results, state roots and consensus assumptions, each with a reference and a pass condition | Yes | CF1 to CF11 |
| AC7 | Blockers and needed approvals recorded; nothing installed, downloaded or run against any database | Yes | B1 to B5; section "Method" |
| AC8 | Every claim classified with the eight classes; independence recorded in six categories | Yes | Claims; I1 to I6 |
| AC9 | No claim of reproduction; ConsensusReadiness NOT_ESTABLISHED | Yes | C23; status |
| AC10 | Previous package manifests still verify, and the new files are pinned | Yes | `ppcr_c6b7d9_status.json`, `PreviousManifestVerification` |

## Claims

| ID | Claim | Classification | Basis |
|---|---|---|---|
| C1 | No execution client other than geth 1.17.10 is on this computer's PATH (Nethermind, Besu, Reth, Erigon and Nimbus not found) | VERIFIED | Baseline `Environment` |
| C2 | Installed runtimes: Java 1.8.0_471 and .NET 6.0.11. WSL is not installed (exit code 1) | VERIFIED | Baseline `Environment` |
| C3 | On 2026-12-12: 16.8 GB of memory, 24 logical processors, free disk space C: 486.9 GB, D: 1,213.6 GB, H: 15,584.4 GB | VERIFIED | Baseline `Environment` |
| C4 | C5I's geth import of blocks 131,072 to 4,501,968 took 152,904 seconds (42.47 hours) of import time; the archive database grew from 0.49 GB to 377.0 GB; peak working set 5.44 GB | REPORTED | The contemporaneous C5I measurement, derived by script from the pinned report |
| C5 | The C5G, C5G2, C5H, C5H3 and C5H4 reports record, for epochs 0 to 15, archive hashes, epoch roots, last block hashes and total difficulties equal to the pins and C6B7D8's results: 0 mismatches | VERIFIED | Baseline `BaselineReplayLink` |
| C6 | The mainnet fork blocks in go-ethereum v1.10.26 are Homestead 1,150,000, DAO 1,920,000 (supported), EIP-150 2,463,000, EIP-155 and EIP-158 2,675,000, and Byzantium 4,370,000. They equal C5I's fork checkpoints; Constantinople (7,280,000) is outside the range | VERIFIED | Baseline `ForkConfiguration`, from `params/config.go` |
| C7 | Reth documents Linux and macOS; Windows support is tracked, not available | REPORTED | S4 |
| C8 | Reth's header validation for pre-merge blocks checks neither the Ethash seal nor the difficulty | REPORTED | S7 (rendered source, version not recorded) |
| C9 | Reth checks receipts roots and logs blooms only from Byzantium on, and gas used for every block | REPORTED | S6 |
| C10 | Reth imports era1 archives from a local folder and can stop at a chosen block | REPORTED | S1, S3 |
| C11 | Besu's block import checks proof of work (mixHash) unless `--skip-pow-validation-enabled` is given, and takes start and end blocks | REPORTED | S10 |
| C12 | Besu requires Java 25 or later; its installation documentation covers macOS and Linux and does not mention Windows | REPORTED | S11, S12 |
| C13 | Besu's era1 import works only in FULL sync mode, from a local path or a URL | REPORTED | S9 |
| C14 | Nethermind documents Windows 10 or later. Its era import reads a local folder, takes a block range and an optional trusted accumulator, and runs at startup | REPORTED | S15, S18, S19 |
| C15 | Nethermind 2.3.0 (2026-12-02) publishes a Windows x64 package of 115,362,953 bytes with signed SHA-256 checksums | REPORTED | S20 (metadata only) |
| C16 | Nimbus's execution client is described as a proof of concept, with experimental Windows support | REPORTED | S21, S22 |
| C17 | Erigon began as Turbo-Geth, a fork of go-ethereum; its archive node needs 32 GB of memory | REPORTED | S23, S25 (origin from search results) |
| C18 | EELS covers Frontier through Byzantium; its repository describes no tool for replaying mainnet blocks | REPORTED | S27 |
| C19 | Since July 2025 execution clients support partial history expiry and may drop pre-merge bodies and receipts | REPORTED | S28 (search result) |
| C20 | EIP-4747 describes block 2,675,119, where an out-of-gas call touches the empty RIPEMD-160 account, as a special case of state clearing | REPORTED | S29 (search result) |
| C21 | Whether Nethermind's or Besu's era import executes every block and checks its state root, receipts root and Ethash seal | NOT_ESTABLISHED | Not stated in their documentation; P1 |
| C22 | Compatibility of any second client with these archives and this computer | NOT_ESTABLISHED | No client installed or run |
| C23 | Cross-client reproduction of the replay | NOT_ESTABLISHED | Not attempted |
| C24 | Running Reth on this computer | BLOCKED | C2, C7 |
| C25 | Availability of pre-merge bodies from peers | NOT_ESTABLISHED | Not tested; C19 |
| C26 | Agreement of the 550 pins with a second archive host | OUTSTANDING | S26; P4 |
| C27 | A second client's cost is of the same order as geth's measured cost | ASSUMPTION | A3 |
| C28 | The 2017 state fits in this computer's memory for a second client | ASSUMPTION | A4 |

## Independence

| ID | Category | Status | Basis | Effect of the proposed plan |
|---|---|---|---|---|
| I1 | Independent implementations | PARTIAL | Unchanged from C6B7D8: one header-rule implementation over the full range (go-ethereum v1.10.26), the replay in geth, and the assistants' own tools | P1 and P2 add an implementation in another language; P3 a second header-rule implementation |
| I2 | Independent computing environments | NOT_ESTABLISHED | All work runs on the owner's computer. WSL on the same computer would not count | Unchanged by P1 to P4; needs P5 |
| I3 | Independent data sources | PARTIAL | Archives from one host; the accumulator from Trin and the specification tests | P4 adds a second host |
| I4 | Independent execution clients | NOT_ESTABLISHED | Geth only. Different geth versions are not independent clients | P2 would add one, on the owner's computer |
| I5 | Independent human reviewers | NOT_ESTABLISHED | None. ChatGPT and Claude work for the owner | Needs P5 |
| I6 | Independent third-party reproduction | NOT_ESTABLISHED | None | Needs P5 |

## Assumptions

| ID | Assumption | Consequence if wrong |
|---|---|---|
| A1 | The documentation and rendered source describe the releases that would be used | A client behaves differently; the pilot is there to find out before the full run |
| A2 | A client written in another language shares no source code with geth | It is still weaker than full independence, because designs and shared errors can travel between projects |
| A3 | A second client's time and disk use are of the same order as geth's measured figures | The full run takes longer or needs more disk; the pilot measures first |
| A4 | The 2017 state fits within 16.8 GB of memory for a second client (geth peaked at 5.44 GB) | The run fails or slows; the pilot shows memory use first |
| A5 | The pilot's small cost (under an hour, under 5 GB) follows from geth's cost for the same epochs | Only the pilot's duration changes |
| A6 | The owner can keep the computer awake for a multi-day run | Sleeps stretch the run; they are recorded |

## Known limitations

| ID | Limitation |
|---|---|
| L1 | Sources were read through AI tools that summarise pages. No page was archived, and quotations were not kept. Part of the Nethermind configuration reference was read only through a summary. S14, S25, S28 and S29 rest on search-result summaries only |
| L2 | The Reth source-code claims come from the source rendered on reth.rs on 2026-12-12; its version was not recorded |
| L3 | No client was installed or run, so nothing about a second client's compatibility, speed or resource use was measured |
| L4 | The second archive host's listing loads through JavaScript and could not be read |
| L5 | The baseline link shows which archives the baseline stages read. It does not re-check their execution or state roots |
| L6 | This assessment, and any run proposed for this computer, share the owner's environment and operator |
| L7 | The three C5G reports are pinned from this part on, not from when they were made. Like the C5H reports, they contain the owner's folder paths, so they stay in the local package and out of the repository |
| L8 | The first two baseline runs printed a path from the owner's profile (geth's build information). They are kept in the local package only; the final run replaces that path |

## Remaining requirements

| ID | Requirement | Who | Approval |
|---|---|---|---|
| R1 | Pilot P1 with Nethermind 2.3.0 | The project | Downloads and running new software |
| R2 | Establish in P1 what the client checks during era import, with a negative control | The project | With R1 |
| R3 | Full run P2 after P1 | The project | Long computation |
| R4 | A second header-rule implementation (DEF-06): Besu (P3), or Nethermind if P1 shows it checks seals | The project | Downloads |
| R5 | A second archive source (P4) | The project | Download |
| R6 | Reproduction by a third party on its own computer, and review by qualified people (P5) | People outside the project | The owner recruits |
| R7 | Record which special cases each client implements: the DAO change, the RIPEMD-160 touch, pre-Byzantium receipts | The project, then reviewers | None |
| R8 | ChatGPT's challenge of this assessment (handoff in this folder) | ChatGPT, for the owner | None |

## Execution record

| Run | Tool SHA-256 | Exit | Output | Note |
|---|---|---|---|---|
| 1 | d47c8789b9fd5fe8c68ca225731611208c6f9ee2381e8c8ddccb20a5e1385de5 | 0 | `dev/baseline-run1/` | Before the C5G reports were added. Local package only (L8) |
| 2 | c8e948cd3ec36c8dace0e990a4dc0acb4cc6e91ccc1a1bd3eb152ec036e6a3ee | 0 | `dev/baseline-run2/` | Before the profile-path redaction. Its script was rebuilt and matches this hash. Local package only (L8) |
| 3 | 0e7ea3523d34e9dc6cd47d872d42dab56889e9d73ed893eb17ec4cf76e9af5b7 | 0 | `run/ppcr_c6b7d9_baseline.json` | Final |

Each run's exit code is in its `baseline_exit.txt`. All three passed. Runs 1 and 2 are superseded, not failed.

## Files

| File | Purpose |
|---|---|
| `ppcr_c6b7d9_report.md` | This report |
| `ppcr_c6b7d9_sources.json` | Sources S1 to S29, with method and what each supports |
| `ppcr_c6b7d9_status.json` | Machine-readable status |
| `ppcr_c6b7d9_manifest.json` | SHA-256 pins of the review package's files |
| `ppcr_c6b7d9_chatgpt_handoff.md` | Handoff to ChatGPT |
| `results/ppcr_c6b7d9_baseline.json` and `results/baseline_*.txt` | Final baseline run: output, stdout, stderr, exit code |
| `tools/ppcr_c6b7d9_baseline.py`, `tools/ppcr_c6b7d9_record.py` | The baseline and record scripts |

The local review package also holds the three C5G reports and `ppcr_c6b7d9_evidence.zip`, which contains the tools, the final run and both development runs.

## AI assistance

Claude (Anthropic) did the following for the repository owner:
- read the sources through AI tools;
- wrote and ran the scripts;
- wrote this report.

ChatGPT reviews it for the owner. Neither is an independent reviewer, and their agreement is not independent validation.
