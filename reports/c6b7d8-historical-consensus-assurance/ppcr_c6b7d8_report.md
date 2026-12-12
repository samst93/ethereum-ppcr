# PPCR C6B7D8: historical consensus assurance

- Stage: C6B7D8, Historical Consensus Assurance
- Date: 2026-12-12
- Branch: `validation/c6b7d2c6`, following C6B7D7C (commit 1a5badc7bca2876015f920d03af227b1616dcde5)
- Done by Claude, an AI research assistant (Anthropic's Claude Code, model Opus 5.5), on the repository owner's computer. ChatGPT planned the stage. Both assistants work for the owner, so nothing here is independent validation.
- ConsensusReadiness: NOT_ESTABLISHED

## Question

The earlier stages rely on archived block headers. Do those headers follow Ethereum's historical consensus rules? Do they match a commitment to the canonical chain that is kept outside this project?

## Result in brief

1. **Consensus checks pass.** Every header from block 1 to block 4,505,599, and all 356,975 uncles, pass go-ethereum v1.10.26's Ethash consensus checks, including proof of work. There were no failures.
2. **The archives are internally consistent.** Each header hashes to the value its child block and its archive's accumulator use. Numbering and parent links are unbroken, and total difficulty adds up from genesis.
3. **The epoch roots match the Portal accumulator.** The 550 era1 epoch roots, recomputed from these headers, equal entries 0 to 549 of the Portal network's pre-merge accumulator. Ethereum client teams publish that accumulator as a fixed commitment to the pre-merge chain. Trin's copy hashes to the root that Trin pins in its source code.
4. **The snapshot block is covered.** The hash, total difficulty and state root of block 4,501,968 are therefore the ones that commitment records.
5. **The verifier rejects deliberate faults.** One flipped nonce bit at block 100, and one at block 4,501,968, were each rejected.
6. **These are the archives C5I replayed.** C5I's own report lists epochs 16 to 549. Each listed archive matches its pin, and its recorded accumulator root matches the root recomputed here. C5I's last block, hash and state root are the snapshot's.

This stage does not show:
- that the accumulator itself is correct (it was not derived here);
- anything about blocks after 4,505,599;
- that the transactions execute correctly (execution was not re-run);
- anything about wallet storage contents, ownership, authorization, eligibility, or whether restoring code is safe.

Every check ran on one computer, with tools written by an AI assistant.

## Five kinds of assurance

The owner's directive asks for these to be kept apart.

| ID | Kind | What it would show | Evidence in this project | Classification |
|---|---|---|---|---|
| K1 | Provider corroboration | Independent RPC providers and explorers return the same data | C6B7D3 (headers); cross-provider state roots of three blocks; the independent review's RPC cross-check; C6B7D7 (Tenderly and dRPC post-states) | CORROBORATED |
| K2 | Cryptographic consistency | The archived data agrees with its own hashes and roots | C6B7D8 (every header, parent link, total difficulty, uncle list, block index and accumulator root in 550 archives); C6B7C2C and the independent review (state root recomputed from the account data); C6B7D7 (stream digest, library storage root) | VERIFIED |
| K3 | Historical commitment authentication | The data matches a commitment produced, and relied on, outside this project | C6B7D8: epoch roots 0 to 549 equal the Portal pre-merge accumulator | VERIFIED; ASSUMPTION |
| K4 | Consensus rule verification | Each block obeys the protocol rules of its time | C6B7D8: header and uncle rules with proof of work for blocks 1 to 4,505,599, one implementation. C6B7D6: independent Ethash code for blocks 4,501,967 to 4,501,969. C5I: execution of blocks 1 to 4,501,968 by geth 1.17.10, using a test engine that skips proof of work | VERIFIED; REPORTED |
| K5 | Full-chain canonicality | This is the chain the Ethereum network accepted | K3 and K4 support it, but it rests on assumption A1 | NOT_ESTABLISHED |

- **K1.** Agreement between providers shows that they serve the same data. It is not trustless verification: providers can run the same software or take their data from the same source.
- **K3.** The match with the accumulator is verified. That the accumulator commits to the canonical chain is an assumption (A1). Three client codebases publish the same accumulator. That corroborates that it is the value the Portal clients use, not that it was derived more than once.
- **K4.** The execution evidence (C5I) is contemporaneous and comes from one client. Its engine skipped proof of work; C5I's report records seal validation as "NOT_ATTESTED". C6B7D8 now checks proof of work for the same blocks, with a different go-ethereum version. C5I's report lists the archives it replayed, and they are the archives verified here (C19).
- **K5.** Under proof of work, nodes accepted the valid chain with the most work. One archived chain cannot show that no heavier valid chain existed. The project relies on the accumulator as evidence of which chain the network accepted. The accumulator was built from the pre-merge chain and is fixed in client code.

### Changes since C6B7D3I

The scoped canonicality assessment C6B7D3I listed three things as not attested. Their status now:

- **Full historical header consensus validation and uncle validity:** VERIFIED for blocks 0 to 4,505,599, with one implementation.
- **Complete cumulative-work chain authentication:** VERIFIED for the same blocks. Total difficulty is summed from genesis over headers that each pass the proof-of-work check. The accumulator's records hold the same totals.
- **Canonical fork choice:** still NOT_ESTABLISHED, because it rests on A1.

## Inputs and provenance

### Era1 archives

- 550 files (epochs 0 to 549, blocks 0 to 4,505,599), 18,657,820,713 bytes, read but not changed.
- Each file matched the SHA-256 and size listed for it in `nimbus-frozen.json` (SHA-256 `7c05bb08279130ba2aa49f79f1a3bdf3c03f15b9ba2d21639d98d71a1621d34b`).
- That pin list records its source as https://mainnet.era1.nimbus.team/, and C6B7D7's inputs manifest pins it.

**Correction.** C6B7D7's inputs manifest describes the archives as "blocks 0-4,505,855". They hold blocks 0 to 4,505,599: 550 epochs of 8,192 blocks. The pinned file stays unchanged; this report and the C6B7D8 final report record the correction.

### Portal accumulator files

The four files were downloaded on 2026-12-12 with the owner's approval, each into its own empty folder. Before use, each was checked against the size and git blob ID that GitHub reports for it.

| File | Repository, commit, folder | Bytes | Git blob | SHA-256 |
|---|---|---|---|---|
| `merge_macc.bin` | ethereum/trin `30aeef83a32ed30e747141137f0b89e1f7da8cbe`, `crates/validation/src/assets/` | 60,708 | `32a7aa2c3c3411343cb28d9797fa7ba8ef8d7e27` | `a2368bfa82a89a898b31dca6f37aa287918bd671bd74058912bc440c2288d791` |
| `constants.rs` | same commit, `crates/validation/src/` | 319 | `31e68f94d74b28b61566dbb593c9113aef47f90f` | `05ef036b8543cb97477a0fdbc95c1209ddb2b5303a4ba48629c120ae135cba6e` |
| `header_validator.rs` | same commit, `crates/validation/src/` | 25,015 | `c1dc9c9c468bc836ed504cae6ae1ad719efab00d` | `abfc618bfc2066c1166de0d27a0adec91d4f6959557352954a82fdc4d8a1ad0f` |
| `historical_hashes_accumulator.ssz` | ethereum/portal-spec-tests `938744a83d4f85dcdcf9bac12b798e15f2eac2b1`, `tests/mainnet/history/accumulator/` | 60,712 | `c3357a3860a15c98a51996b851ac4e6d865ba27f` | `d9d40597cad5f5ad0485780ea73f2bb512fa9088cdf843b891eba5cde07665cb` |

Two more copies were checked only through GitHub's metadata; they were not downloaded:

- **Ultralight.** ethereumjs/ultralight at `76d287f9c616ab5cea8292303e423aba37511b04` holds `packages/portalnetwork/test/networks/history/testData/merge_macc.bin`, with the same git blob as Trin's file.
- **Nimbus.** status-im/portal-mainnet at `aed1792435e2fe2b3220791dcbae1fb7018c6ed6` holds `config/historical_hashes_accumulator.ssz`, with the same git blob as the spec test file. Nimbus's Portal client uses this repository for its network configuration.

Identical files suggest that the copies were copied from one another. They corroborate which value the clients use. They do not show that anyone derived it more than once.

### Software and machine

- **go-ethereum source:** tag v1.10.26, commit `e5eb32acee19cc9fca6a03b10283b7484246b15a`. Two untracked `_test.go` files from C6B7D6 sit in the checkout; `go build` does not compile test files, so they are not part of the verifier.
- **Go and the build:** Go 1.27.4 windows/amd64. The verifier is built with `go build -trimpath`, with the module proxy off. The result file lists all 24 modules.
- **Verifier binary:** SHA-256 `674204c764bc579c234f487c251e7954e5fefb0395567568728aab4c1612df90`. Rebuilding from the same sources on the same machine gave the same hash.
- **Python:** 3.15.2, run isolated (`python -I`), standard library only.
- **Machine:** Windows 11 Home 10.0.26200; Intel Core i9-10920X with 24 logical processors; 16,838,279,168 bytes of RAM.

## Method

### Header chain: `tools/main.go`

Per archive:

- **Pin:** SHA-256 and size checked against the pin, and the short hash in the file name checked against the pin.
- **Strict parse:** the e2store entries must come in order: a version entry; then header, body, receipts and total difficulty for each block; then the accumulator root and the block index.
- **Block index:** start and count must match, and each offset must point at that block's header entry.
- **Accumulator root:** recomputed from the block hashes and total difficulties (an SSZ list of up to 8,192 header records), then compared with the stored root and with the file name.

Per block:

- **Header:** decoded, and its Keccak-256 hash computed.
- **Chain links:** the number is one more than the parent's; the parent hash equals the previous header's hash; total difficulty equals the parent's plus this block's difficulty.
- **Uncles:** decoded from the body; the hash of the uncle list must equal the header's uncle hash.
- **Genesis:** it has no parent, so its hash and difficulty are checked against the known genesis instead.
- **Known blocks:** the hashes of blocks 4,501,967, 4,501,968 and 4,501,969, and the state root of 4,501,968, are checked against their known values.

The consensus checks use go-ethereum v1.10.26's `consensus/ethash` in normal mode, with `params.MainnetChainConfig`.

`VerifyHeaders` runs with seal verification on every header after genesis. For each header it checks:

- extra data of at most 32 bytes;
- a timestamp later than the parent's;
- difficulty equal to the formula of the header's fork (Frontier, Homestead or Byzantium);
- a gas limit of at most 2^63 − 1, within 1/1024 of the parent's, and not below 5,000;
- gas used not above the gas limit;
- no base fee;
- a block number one more than the parent's;
- the Ethash seal: mix digest and difficulty target, verified with the light cache method that nodes use;
- the DAO fork extra data at blocks 1,920,000 to 1,920,009;
- the EIP-150 fork block hash at block 2,463,000.

`VerifyUncles` runs on every block that has uncles. It checks:

- at most two uncles;
- no duplicates, and no uncle that is also an ancestor;
- each uncle's parent is among the block's ancestors of up to seven generations, but is not the block's own parent;
- each uncle passes the same header checks, seal included.

This stage does not check transactions roots, receipts roots, logs blooms, gas used against the transactions, or state transitions. C5I's geth import checked those for blocks 1 to 4,501,968 (REPORTED).

**Negative controls.** The `-tamper-nonce N` option flips one bit of block N's nonce in memory before verification.

### Accumulator comparison: `tools/ppcr_c6b7d8_accumulator_check.py`

- **SSZ hashing:** written for this check, using SHA-256 from the Python standard library. No SSZ library is used.
- **Trin's file:** a container with one field, a list of 1,897 roots (limit 131,072). Its root is compared with `DEFAULT_PRE_MERGE_ACC_HASH` in `constants.rs`. The script also checks that `header_validator.rs` contains Trin's `test_pre_merge_accumulator`, which asserts that same equality.
- **Spec file:** a container with two fields: historical epochs (limit 2,048), and the current epoch, which is empty. Its root is computed.
- **Comparisons:** the two lists are compared entry by entry. Each of the 550 roots in the verifier's table is compared with the accumulator's entry for that epoch, and with the archive's stored root.

### Link to the C5I replay: `tools/ppcr_c6b7d8_c5i_crosscheck.py`

C5I's contemporaneous final report, `ppcr_v24_0c5i_batch8_final_report.json`, is pinned in C6B7D7C's manifest. For each epoch it lists, it records the archive's SHA-256 and the accumulator root stored in the archive. It also records the number, hash and state root of the last block replayed.

The script compares:

- each listed archive's SHA-256 with the pin list;
- each listed accumulator root with the root C6B7D8 recomputed;
- the last block, hash and state root with the snapshot that the verifier read.

## Acceptance criteria and results

| ID | Criterion | Observed | Met |
|---|---|---|---|
| AC1 | Every archive matches its pinned SHA-256 and size, and its file name matches the pin | 550 of 550 | Yes |
| AC2 | Every archive parses strictly, and its block index is valid | 550 of 550 | Yes |
| AC3 | Every archive's stored accumulator root equals the root recomputed from its headers and total difficulties | 550 of 550 | Yes |
| AC4 | Block numbers run 0 to 4,505,599 without a gap; every parent hash equals the previous header's hash; total difficulty adds up | 4,505,600 blocks, 0 failures | Yes |
| AC5 | Every header after genesis passes VerifyHeaders with seal verification | 4,505,599 of 4,505,599 | Yes |
| AC6 | Every uncle passes VerifyUncles, seal included, and every uncle list hashes to its header's uncle hash | 356,975 of 356,975 | Yes |
| AC7 | The genesis hash and difficulty, the hashes of blocks 4,501,967 to 4,501,969, and the state root of block 4,501,968 match their known values | All match | Yes |
| AC8 | A flipped nonce bit at block 100, and one at block 4,501,968, are each rejected | Both rejected with an invalid mix digest (5 and 8 failures in all); exit code 1 | Yes |
| AC9 | Trin's file hashes to Trin's pinned constant, and Trin's test asserts that equality | Equal; test present | Yes |
| AC10 | Both accumulator copies decode to the same list of 1,897 epoch roots | Identical | Yes |
| AC11 | Each of the 550 recomputed epoch roots equals the accumulator's entry for its epoch | 550 of 550, 0 mismatches | Yes |
| AC12 | Exit codes are written to files: verifier 0, accumulator check 0 | Verifier 0; accumulator check rerun 0, its result identical to the first run's | Yes |
| AC13 | Rebuilding the verifier from the published sources gives the binary used in the run | Same SHA-256, on the same machine | Yes |
| AC14 | Every archive listed in C5I's final report matches its pin and the accumulator root recomputed here, and C5I's last block, hash and state root equal the snapshot's | 534 of 534 listed epochs (16 to 549); last block, hash and state root equal; exit code 0 | Yes |

## Observed results

- **Coverage:** 550 archives and 4,505,600 blocks. 4,505,599 headers and 356,975 uncles were verified. 78,606,738 transactions were counted but not executed.
- **Total difficulty at block 4,501,968:** 1,389,678,654,717,580,798,036.
- **Epoch roots:** `ppcr_c6b7d8_epoch_roots.txt` lists the 550 recomputed roots and has SHA-256 `42debaf4942bffda7faea55bc0fa67c42ee4fa2aa6d78cab1ec2f8cdb8f107e2`. Its content is deterministic, so a reproduction should give the same file.
- **Trin's accumulator root:** `0x8eac399e24480dce3cfe06f4bdecba51c6e5d0c46200e3e8611a0b44a3a69ff9`, equal to Trin's constant.
- **Spec-format root:** computed here as `0xec8e040fd6c557b41ca8ddd38f7e9d58a9281918dc92bdb72342a38fb085e701`. Claude did not find a published value to compare it with. The spec copy is therefore tied to the commitment through its epoch list, which is identical to Trin's.
- **C5I's archives:** the 534 epochs that C5I's final report lists (16 to 549) all match. Epochs 0 to 15 are not listed in that report, so this check does not cover them; their archives are still among the 550 verified here.
- **Development runs:** archives 0 to 1 and 548 to 549 passed. The two negative controls failed as intended:
  - block 100: an invalid mix digest, then the knock-on failures at block 101 and in the archive's root;
  - block 4,501,968: the same, plus two uncles whose parent was no longer an ancestor.

## Execution and resources

- **Purpose:** check proof of work and the consensus rules of every header and uncle in the archives that C5I replayed, and anchor their epoch roots to the Portal accumulator.
- **Effect on existing data:** none. The archives and the pin list were read but not changed. Outputs went to new folders, and both tools refuse to overwrite their outputs.
- **Estimate at launch:** 15 to 25 minutes with 20 worker threads, based on the development runs (1 to 3 seconds per archive). The run started before the owner's directive of 2026-12-12 asked for resource estimates to be documented beforehand, so this section records it afterwards.
- **Actual timing:** the run started at 03:54:45Z and finished at 12:37:33Z (31,367 seconds).
- **System sleep:** the computer slept twice during the run, for 1,204 seconds from 04:04:57Z and 29,256 seconds from 04:25:18Z. Windows' power and clock events, kept in `ppcr_c6b7d8_power_events.txt`, record both. The sleeps account for the two slow archives: 435 (1,206 seconds) and 443 (29,264 seconds).
- **Actual compute:** about 908 seconds. The median archive took 1.5 seconds.
- **Memory:** not measured. The engine keeps up to three Ethash verification caches in memory and verifies seals with them. It never generates the full dataset.

## Claims and classifications

The classifications are VERIFIED, REPORTED, CORROBORATED, ASSUMPTION, OUTSTANDING, NOT_ESTABLISHED, FAILED and BLOCKED. VERIFIED here means checked by code published with this report, written by an AI assistant and run on the owner's computer. No claim in this stage is FAILED or BLOCKED.

| ID | Claim | Classification | Basis |
|---|---|---|---|
| C1 | The 550 era1 archives are byte-identical to the files in the pinned Nimbus list | VERIFIED | 550 of 550 SHA-256 and size matches |
| C2 | The pinned list is the one Nimbus published | REPORTED | Recorded with its source in C5I and pinned in C6B7D7; not fetched again. The anchoring in C6 does not depend on it |
| C3 | The archives are internally consistent: header hashes, numbering, parent links, total difficulty, uncle-list hashes, block indexes, accumulator roots and file names | VERIFIED | C6B7D8 verifier |
| C4 | Every header from block 1 to 4,505,599, and every uncle, passes go-ethereum v1.10.26's Ethash header and uncle checks, proof of work included | VERIFIED | One implementation; 0 failures |
| C5 | go-ethereum v1.10.26's checks correctly implement the historical consensus rules | ASSUMPTION | Reference client; compared with independent code only for blocks 4,501,967 to 4,501,969 (C6B7D6) |
| C6 | The 550 recomputed epoch roots equal entries 0 to 549 of the Portal pre-merge accumulator | VERIFIED | 550 of 550 |
| C7 | Trin's accumulator file hashes to the root Trin pins, and the spec test file holds the same 1,897 epoch roots | VERIFIED | SSZ code written for this check |
| C8 | Trin, Ultralight's test data, the Portal spec tests and Nimbus's network configuration carry the same accumulator | CORROBORATED | Identical git blob IDs; Ultralight and portal-mainnet checked through GitHub metadata only |
| C9 | The Portal accumulator commits to Ethereum's canonical pre-merge chain | ASSUMPTION | Not derived here (A1) |
| C10 | The hash, total difficulty and state root of block 4,501,968 are the ones the accumulator commits to | VERIFIED | Epoch 549 matches, and the header with that hash holds that state root. Meaningful only as far as C9 holds |
| C11 | Blocks 0 to 4,505,599 are the canonical Ethereum chain | NOT_ESTABLISHED | Supported by C4, C6 and provider corroboration; rests on C9 |
| C12 | Blocks 4,505,600 to 15,537,393 extend this chain | OUTSTANDING | Not checked |
| C13 | The transactions of blocks 1 to 4,501,968 execute to the recorded state roots | REPORTED | C5I contemporaneous logs, one client; reconciled in C6B7D7 |
| C14 | The archived blocks' transactions roots and receipts roots match their contents | REPORTED | Checked by C5I's geth import, not by C6B7D8 |
| C15 | The verifier rejects tampered headers | VERIFIED | Two negative controls |
| C16 | Rebuilding the verifier from the published sources gives the binary used in the run | VERIFIED | Same machine only; another environment is R4 |
| C17 | The two system sleeps during the run did not affect the results | ASSUMPTION | Sleep suspends a process without changing its memory. An uninterrupted rerun takes about 15 minutes |
| C18 | C6B7D8 is independent third-party validation | NOT_ESTABLISHED | Tools written by an AI assistant and run on the owner's computer |
| C19 | The archives C5I replayed for epochs 16 to 549 are the archives C6B7D8 verified, and C5I ended at the snapshot's block, hash and state root | VERIFIED | C5I's contemporaneous final report against the pins and recomputed roots. Epochs 0 to 15 are not listed in that report |

## Independence

Each category is assessed separately. PARTIAL summarises a category in which some items are established and others are not.

| ID | Category | Status | Established | Not established |
|---|---|---|---|---|
| I1 | Independent implementations | PARTIAL | State root, account counts, total balance and the 585-account enumeration (second trie implementation, independent review); C6B7B stream digest and library storage root (C6B7D7); Ethash seals of blocks 4,501,967 to 4,501,969 (C6B7D6); epoch roots 0 to 549 computed by Claude's Go code and matched with roots published by others, and Trin's accumulator root reproduced by Claude's Python code (C6B7D8) | Execution of blocks 1 to 4,501,968 (one client); header rules and proof of work over the full range (one implementation). Apart from go-ethereum, Claude wrote every reproduction: they are independent of the original scripts, not of each other |
| I2 | Independent computing environments | NOT_ESTABLISHED | None | Every execution and check ran on the owner's single Windows 11 computer. Research checkpoint 2 reports a Linux rerun of the V23.5 and V23.6 proof verifiers only (not re-examined) |
| I3 | Independent data sources | PARTIAL | Era1 archives (Nimbus); RPC providers and explorers (C6B7D3, C6B7D7, independent review); the geth build store (C6B7D7A); the Portal accumulator published under three GitHub organisations (ethereum, ethereumjs, status-im) | Whether the accumulator copies were derived independently of one another. Nimbus publishes both the archives and one copy of the accumulator |
| I4 | Independent execution clients | NOT_ESTABLISHED | None | Only go-ethereum: geth 1.17.10 for execution (C5I) and go-ethereum v1.10.26 for the header rules (C6B7D8) |
| I5 | Independent human reviewers | NOT_ESTABLISHED | None | ChatGPT and Claude are AI assistants working for the owner. No human expert or outside organisation has reviewed the evidence or the specification |
| I6 | Independent third-party reproduction | NOT_ESTABLISHED | None | Nothing has been reproduced by anyone outside the project |

## Unsupported assumptions

| ID | Assumption | Effect if wrong | How to remove it |
|---|---|---|---|
| A1 | The Portal pre-merge accumulator commits to the canonical pre-merge chain | C6 and C10 would no longer anchor anything, and C11 would lose its main support | Derive the accumulator from an independently obtained copy of the pre-merge headers, ideally by a third party with another client |
| A2 | go-ethereum v1.10.26 implements the historical header and uncle rules correctly | An error shared by the software that produced the chain and by the checker would go unnoticed | Check the headers with independently written code (another client's Ethash, or the Python execution specifications), at least for samples and every fork boundary |
| A3 | geth 1.17.10 executed blocks 1 to 4,501,968 correctly (C5I) | Little effect on the account records at block 4,501,968, which their recomputed state root binds to the anchored header. It matters for claims about how that state arose, and for storage contents until they are verified against their storage roots | Re-execute with a second client (C6B7D9), and verify storage contents (C6C) |
| A4 | The owner's computer, operating system and toolchain did not alter any result | Any result could be affected | Reproduce in a separate environment (R4) |
| A5 | GitHub served the Portal files as committed | A substituted file would pass, because the expected git blob IDs also came from GitHub | Obtain the accumulator through another channel, such as a client release, a Portal node or a third party, and compare |
| A6 | The era1 pin list is Nimbus's own publication | Only the integrity check of the copies is affected; the anchoring comes from the accumulator match | Fetch the list from Nimbus again and compare |
| A7 | The system sleeps did not affect the results | Small; see C17 | Rerun without interruption |

## Known limitations

| ID | Limitation |
|---|---|
| L1 | The accumulator is a trusted commitment. This stage checks agreement with it, not how it was derived |
| L2 | Coverage is blocks 0 to 4,505,599, which is 550 of the accumulator's 1,897 epochs |
| L3 | One implementation of the header rules covers the full range. Proof of work is checked with the light cache method that nodes use for verification |
| L4 | Execution was not re-run here. Transactions roots, receipts roots and state transitions rest on C5I: one client, contemporaneous logs, and an engine without proof-of-work checks |
| L5 | One computing environment and one operator. An AI assistant wrote and ran the tools and wrote this report |
| L6 | The computer slept twice during the full run; the process resumed and completed |
| L7 | No published value of the spec-format accumulator root was found to compare with. The spec copy is tied to Trin's through identical epoch lists |
| L8 | Nothing in this stage concerns wallet storage contents, ownership, authorization, eligibility, or the safety of restoring the library. A valid history does not establish any of these |

## Remaining requirements for qualified independent reviewers

| ID | Requirement | Who can meet it | Stage |
|---|---|---|---|
| R1 | Derive the pre-merge accumulator, or at least epochs 0 to 549, from headers obtained independently of the Nimbus archives, and compare it with the published root | An independent third party, or the project with another data source | C6B7D9, C8 |
| R2 | Check the header rules and proof of work with independently written code, over the full range or over a documented sample that includes every fork boundary | The project can prepare it; a second client team's code is preferred | C6B7D9 |
| R3 | Re-execute blocks 1 to 4,501,968 with a second execution client and compare state roots | The project, with the owner's approval for the computing time and software | C6B7D9 |
| R4 | Reproduce C6B7D8 in a separate environment and compare `ppcr_c6b7d8_epoch_roots.txt` and the result counts | An independent third party | C8 |
| R5 | Human review of the verifier and the accumulator check, including which checks they make and which they omit | A qualified independent reviewer | C7, C8 |
| R6 | Check that blocks 4,505,600 to 15,537,393 connect this chain to the merge (era1 epochs 550 to 1,896 against the accumulator) | The project, after downloading a large dataset; only if reviewers require it | Not scheduled |

Questions of storage, authorization and eligibility belong to C6C. The library storage policy stays unresolved until qualified independent experts review it.

## Files

The repository folder holds the following. The owner's review package holds the report, the reproduction guide, the run record, the results and the final report at its top level, and everything else in `ppcr_c6b7d8_evidence.zip`. The handoff to ChatGPT is published only in the repository.

| File | Contents |
|---|---|
| `ppcr_c6b7d8_report.md` | This report |
| `ppcr_c6b7d8_final_report.json` | Machine-readable status: the classifications above, the statuses carried forward from C6B7D7C, and the roadmap. It supersedes `ppcr_c6b7d7c_final_report.json` |
| `ppcr_c6b7d8_manifest.json` | SHA-256 of every file in the review package |
| `ppcr_c6b7d8_REPRODUCE.md` | How to reproduce this stage, and what to compare |
| `ppcr_c6b7d8_chatgpt_handoff.md` | Handoff to ChatGPT, with questions to challenge the evidence |
| `results/ppcr_c6b7d8_run_record.json` | Machine, toolchain, build, commands, exit codes, timing and resources |
| `results/ppcr_c6b7d8_power_events.txt` | Windows power and clock events during the run |
| `results/history/` | Verifier result, per-epoch table and epoch roots of the full run |
| `results/accumulator/`, `results/accumulator-rerun/` | Accumulator check results; the rerun is byte-identical |
| `results/c5i-crosscheck/` | Check of C5I's recorded archives against the pins and recomputed roots |
| `results/dev/` | Development runs, including the two negative controls |
| `results/*.txt` | Standard output, standard error and exit code of each run |
| `inputs/nimbus-frozen.json` | The pinned list of 550 archives |
| `tools/` | Verifier source (`main.go`, `go.mod`, `go.sum`), accumulator check, C5I cross-check, run-record and package-record scripts |

The four Portal files are not copied into the repository. Their commit-pinned sources, git blob IDs and SHA-256 hashes are listed above and in the accumulator result.

## AI assistance

Claude (Anthropic's Claude Code, model Opus 5.5) wrote the verifier, the accumulator check and the record scripts, ran them, and wrote this report, at the request of the repository owner. The owner approved each download and each push. ChatGPT (OpenAI) planned the stage and reviews its results.

The assistants' agreement with each other is not independent validation, security approval or consensus validity.
