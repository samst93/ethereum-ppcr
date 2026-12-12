# PPCR historical validation: independent skeptical review

Date: 2026-12-11
Reviewer: Claude (Anthropic), working in the operator's environment at the operator's request.

Materials reviewed:

- The 17 files in `PPCR_External_Review`: the 10 files through stage C6B7D4, plus the 7 files of stage C6B7D6.
- The reviewer reports on branch `validation/c6b7d2c6` of `samst93/ethereum-ppcr` (at commit `ec22e40`), and `docs/DEVELOPMENT_STATUS.md`.
- Local artifacts that those reports depend on but the package does not contain.

## Disclosure and limits of independence

1. **Stage C6B7D6 is the reviewer's own work.** This reviewer produced stage C6B7D6 earlier in the same engagement. That covers the seven `ppcr_c6b7d6_*` files and `reports/c6b7d6-independent-ethash-verification.md`. It is shown below as reviewer-produced and should not be counted as external confirmation.
2. **The new checks share the operator's machine and inputs.** They use code written for this review, independently of the PPCR tooling. That makes this an independent implementation, not an independent environment or an independent party.

## Classification used

- **Verified**: recomputed or re-checked by this review from primary data. The method and output are named.
- **Reported**: stated in a report, log or operator console, and not re-executed here.
- **Assumption**: a premise the conclusions rely on that the evidence does not test.
- **Unsupported**: a conclusion, label or implication that the evidence does not carry.

## File key

| Label | File |
|---|---|
| C5I | `ppcr_v24_0c5i_batch8_final_report.json` |
| B | `ppcr_c6b7b_report_20261204-164405.json` |
| C2C | `ppcr_c6b7c2c_report_20261204-193627.json` |
| D1 | `ppcr_c6b7d1_report_20261204-194506.json` |
| D3A | `ppcr_c6b7d3a_report.txt` |
| D3C2 | `ppcr_c6b7d3c2_headers.json` |
| D3E3 | `ppcr_c6b7d3e3_ethash_report.txt` |
| D3G | `ppcr_c6b7d3g_parent_header.json` |
| D4 | `ppcr_c6b7d4_final_report.json`, `ppcr_c6b7d4_manifest.json` |
| D6 | `ppcr_c6b7d6_final_report.json`, `ppcr_c6b7d6_manifest.json`, `ppcr_c6b7d6_independent_ethash_report.json`, `ppcr_c6b7d6_go_reference_test_output.txt`, `ppcr_c6b7d6_ethash_check.py`, `ppcr_c6b7d6_three_header_seal_test.go`, `ppcr_c6b7d6_run_go_ethash_reference_test.ps1` (reviewer-produced) |
| Repo | `samst93/ethereum-ppcr`, `reports/*.md` and `docs/DEVELOPMENT_STATUS.md` on `validation/c6b7d2c6` |
| Local | Outside the package, on the operator's machine (paths relative to the user profile): `ai-agent\PPCR_V24_0C5I\` (replay tools; run logs in `validation-recovery-299\`), `ai-agent\PPCR_ERA1\` (550 era1 archives), `Downloads\ppcr_c6b4_full_state.jsonl` (state dump), `Downloads\ppcr_c6b5_candidates_20261204-161350.json` (D1 inventory) |
| Review | This review's checks: `ai-agent\PPCR_INDEPENDENT_REVIEW\` |

## Summary

The package strongly supports one narrow statement: the account state committed by the header of block 4,501,968 contains exactly 585 accounts whose runtime code hashes to `0x5d85058c…1eeb`. That runtime is 925 bytes. 175 of the accounts are funded, and together they hold 513,537.869434745980492533 ETH.

This review reproduced the header's state root from the 6.5 GB account dump with independently written trie code. The dump, the enumeration and the balances are therefore bound to that header by Keccak-256, not by trust in the PPCR tooling.

Everything beyond that statement is weaker:

- **The link from that header to the canonical chain** rests on four things:
  - agreement among third-party RPC providers and explorers;
  - proof-of-work checks on three headers, produced by this reviewer;
  - a single-client replay whose consensus engine performs no proof-of-work verification;
  - the difficulty formula, which that replay does enforce.
- **The replay is careful and internally consistent.** Its 539 checkpoints agree with two public providers. But its state-root validation is geth's, and it cannot be rerun from the package.
- **Several things are not established by any evidence in the package:** storage contents (owners, thresholds, limits), the completeness of the affected population, control-flow semantics, authorization, eligibility and external reproducibility. The reports themselves say so.
- **The headline status `EVIDENCE_INTEGRITY_PASS` (D4, D6) means only that file hashes match.**

| Claim | Classification | Basis |
|---|---|---|
| Package files are unchanged since pinning | Verified | D4, D6 manifests; D3A |
| Headers 4,501,967 to 4,501,969 hash correctly and link to each other | Verified | D3C2, D3G |
| Block 4,501,969 contains the library kill transaction `0x47f7cff7…f690` | Verified | D3C2 |
| The account dump reproduces the header's state root `0xb1f01f4c…a53b` | Verified with a second implementation | C2C; Review |
| Account counts, address preimages, code hashes, total balance | Verified | B; Review |
| 585 exact matches, 175 funded, 513,537.869… ETH, PUSH20 and DELEGATECALL offsets | Verified, wallet by wallet | D1; Local inventory; Review |
| No other deployed bytecode contains the library address | Verified | D1; Review |
| Replay of blocks 131,072 to 4,501,968 matched every header state root | Reported by geth; totals, logs and 539 checkpoints checked | C5I; Local logs; Review |
| Blocks 0 to 131,071 | Reported; evidence outside the package | C5I |
| Ethash seals of blocks 4,501,967 to 4,501,969 | Verified, but reviewer-produced | D6 |
| Ethash seals and total difficulty of every other block | Not verified by anyone | C5I; geth source |
| Block 4,501,968 is canonical | Assumption, corroborated by third parties | D3C2; Repo `c6b7d3*`, `c6b7d3i` |
| Storage of the 585 wallets | Not verified in this package | B, C2C (`NOT_PERFORMED`) |
| The 585 are the complete affected population | Unsupported | D1 (`indirectDependencies: NOT_EXCLUDED`) |
| Ownership, authorization, eligibility, consensus readiness | Unsupported, and not claimed by the reports | D1, D4, D6 |
| External reproducibility | Not demonstrated | D4, D6 (`OUTSTANDING`) |

## 1. Historical replay methodology

Files: C5I. Local: `PPCR_V24_0C5I\README.txt`, `bulk.py`, `replay.py`, `run.ps1`, `nimbus-frozen.json`, `validation-recovery-299\`.

**Method as documented.**
- **Archives.** The replay uses era1 archives from `mainnet.era1.nimbus.team`, each holding 8,192 blocks.
- **Conversion.** A custom Go verifier (`ppcr_era_c5i_local.exe`, built from `era.go` and `core.go`) checks each archive and converts it to RLP.
- **Import.** The RLP is imported with upstream geth 1.17.10 using `geth import`, in hash-scheme archive mode with no peers and no RPC.
- **Baseline.** The import starts from a baseline database that already holds eras 0 to 15 (blocks 0 to 131,071).
- **Coverage.** C5I covers eras 16 to 549: 4,370,897 blocks and 78,257,104 transactions, ending at block 4,501,968.

**Verified**
- **Report arithmetic.** C5I has 534 contiguous eras. Each era stops at block 8,192·(n+1)−1, except the last, which stops at 4,501,968 after 4,561 of its 8,192 blocks. The totals (4,370,897 blocks, 78,257,104 transactions, 706,618 contract creations) equal the sums of the per-era values. The only fields where "archive" and "emitted" values differ are in era 549, as the truncation requires.
- **Archive pinning.** For all 534 eras, C5I's archive SHA-256, size and accumulator prefix match three things:
  - the frozen manifest `nimbus-frozen.json`, whose SHA-256 equals C5I's `manifestSha256`;
  - `PPCR_ERA1\checksums.txt`;
  - the archive file names.

  The `checksums.txt` that Nimbus serves today is identical to the local copy (1,897 entries).
- **Tooling.** The seven sources listed in C5I `context.sourceSha256` match the local files. `exeSha256` matches `ppcr_era_c5i_local.exe`. `gethSha256` matches `C:\Program Files\Geth\geth.exe`, which reports `1.17.10-stable`, commit `1df30b18d9ed…`, Go 1.27.3.
- **Execution.** `bulk.py` and `replay.py` run `geth import`, which processes every block in full; it is not a history-only import.
  - All 534 import logs record processed segments with gas totals. None contains an error, invalid-block or bad-block message.
  - In each era, the last logged segment ends at that era's stop block.
  - The one exception is era 299, whose import was interrupted on 28 November (`import-299.log`) and resumed on 29 November. The resumed run is in `recovery-299-*.stderr.log`; it imports blocks 2,449,623 to 2,457,599 and ends at hash `0xe0d038…`, as recorded in `epoch-299-authentication.json`.
- **Final state.** geth's head markers (`LastBlock.txt`, `LastHeader.txt`) point to `0xfa31f3dc…ac91`. geth's own dump at block 4,501,968 (`state-4501968.jsonl`, `dump-4501968.log`) starts with state root `0xb1f01f4c…a53b`.
- **Public agreement.** C5I lists 539 checkpoint blocks: 534 era ends and 5 fork activations. The hash and state root of every one equal those served by Tenderly (539 of 539) and by dRPC (516 of 516; dRPC did not return 23 blocks). Output: `Review\ppcr_replay_rpc_crosscheck_result.json`.
- **Consensus engine.** In the geth 1.17.10 source at commit `1df30b18`, the engine for pre-merge blocks is `beacon.New(ethash.NewFaker())` (`eth/ethconfig/config.go:246`). It enforces the difficulty formula (`consensus/ethash/consensus.go:236`) but contains no proof-of-work verification.

**Reported (not re-executed)**
- That geth matched the state root, receipts root, gas used and difficulty of every block from 131,072 to 4,501,968. C5I's own label for this is `stateRootValidation: DELEGATED_TO_GETH_IMPORT`.
- Blocks 0 to 131,071, which come from the C5H baseline. Its evidence (the C5H, C5H2 and C5H3 reports and `PPCR_V24_0C5H2_EVIDENCE.zip`) is not in the package. `baselineSha256` is a hash of a directory inventory, so it cannot be checked against any single file.
- The total difficulty at block 4,501,968 (1,389,678,654,717,580,798,036). Neither provider returns total difficulty.

**Discrepancy, explained.** geth's logged segments account for 4,370,887 blocks and 78,257,083 transactions. That is 10 blocks and 21 transactions fewer than C5I reports. The gap is blocks 2,449,613 to 2,449,622, at the era-299 interruption:
- the interrupted run wrote up to block 2,449,621 without a final log line;
- the recovery log reports "Loaded most recent local block number=2,449,621";
- the recovery's first segment starts at block 2,449,623, so block 2,449,622 was already in the database and was skipped without being logged.

Every later block was executed on top of this state, and the final state root matches the header. So the gap cannot affect the final state, but it is a hole in the log-based audit trail.

**Strengths**
- The replay is fully offline.
- Its inputs were pinned before it ran.
- Its recovery logic fails closed.
- It records a hash, root, total difficulty and RLP digest for every era.
- Its labels are honest about what it does not attest.

**Weaknesses**
- **Single client.** A geth defect in 2015–2017 rules would go unnoticed. No second client (for example Erigon, Nethermind, Besu or reth) was run.
- **No proof-of-work verification anywhere in the replay**, as the source shows. C5I labels this `powSealValidation: NOT_ATTESTED`.
- **Archives are largely publisher-trusted.** `README.txt` says archives after the first 48 bundled pins are "publisher-trusted rather than independently authenticated". The public-node agreement at every era boundary covers this in practice, but only relative to those providers.
- **The tools were untested on the historical path.** `README.txt` says historical replay, live Nimbus access, Windows resource APIs and fork samples were "not tested in this environment", meaning where the tool was built.
- **The replay cannot be rerun from the package.** The archives (about 18 GB), tools, baseline database, geth binary and logs are all outside it.

## 2. Documented trust assumptions

**Strengths.** Limits are stated in machine-readable fields and repeated in prose:

| Report | Fields |
|---|---|
| C5I | `canonicality: NOT_ATTESTED`, `powSealValidation: NOT_ATTESTED`, `completeness: NOT_ESTABLISHED` |
| B | `stateRootReconstruction: NOT_PERFORMED`, `storageTrieVerification: NOT_PERFORMED` |
| C2C | storage tries `NOT_PERFORMED` |
| D1 | `controlFlowSemantics: NOT_PROVEN`, `indirectDependencies: NOT_EXCLUDED`, `eligibilityCompleteness: NOT_ESTABLISHED` |
| D4, D6 | `FullChainCanonicality: NOT_ESTABLISHED`, `ConsensusReadiness: NOT_ESTABLISHED`, `ExternalReproducibility: OUTSTANDING` |

The repo reports mark console-derived results as "operator-reported".

**Assumptions relied on but not stated as assumptions in the package**
- **A1.** geth 1.17.10 implements the Frontier-through-Byzantium rules exactly. Geth is the only oracle for execution.
- **A2.** The geth binary is an authentic official build. Its hash is pinned, but it was not checked against published release checksums or signatures. `Repo reports/historical-validation/README.md` lists "Geth source provenance remains unverified".
- **A3.** RPC providers and explorers (dRPC, Tenderly, Etherscan, Blockscout) serve the canonical chain and do so independently of one another.
- **A4.** Nimbus publishes authentic era1 archives (`README.txt`: "publisher-trusted").
- **A5.** Operator-console results were transcribed accurately. This covers C6B7D3F, C6B7D3H2, H1B, H2B/H2C and the environment validation, whose raw logs are "retained offline".
- **A6.** Identical runtime code is the right criterion for the affected population. D1 flags this itself.

**Weakness.** D4's manifest pinned only 6 of the package's 10 files; D3A, D3E3 and D4's own report were outside it. D6's manifest pins 15 files.

## 3. Evidence integrity and consistency

**Verified**
- **Pinned files.** All 6 files pinned by `ppcr_c6b7d4_manifest.json` match. So do all 15 pinned by `ppcr_c6b7d6_manifest.json`, and the fingerprints in D3A. The 10 original files are unchanged.
- **State root.** The same root `0xb1f01f4c…a53b` appears in C5I, B, C2C, D1 and D3C2.
- **Input hash.** The same input hash `326def62…` appears in B, C2C and D1. It equals the SHA-256 of `Downloads\ppcr_c6b4_full_state.jsonl` (6,522,440,450 bytes), which was recomputed during this review's own pass over that file.
- **D1 inventory.** D1's `candidateInventorySha256` matches `Downloads\ppcr_c6b5_candidates_20261204-161350.json`.

**What fingerprints do not show.** Matching SHA-256 values show only that a file has not changed since it was pinned. They say nothing about whether its content is correct, who produced it, or whether anything is valid by consensus rules. The manifests are unsigned, and the same operator who produced the results wrote them.

**Discrepancy.** B's `accountRlpStreamSha256` (`240a4918…`) could not be reproduced. The two obvious definitions give different values: the concatenated account RLP gives `ca554895…`, and key followed by RLP gives `10f3fd39…`. B does not define this digest, so it has no evidential value until it is defined.

Other discrepancies are in the table below.

## 4. Independent state-root reconstruction

Files: C2C, B. Review: `ppcr_state_root_recompute.py`, `ppcr_state_root_recompute_result.json`.

**Reported.** C2C reconstructs root `0xb1f01f4c…a53b` from the dump with a streaming trie builder (SHA-256 `efb2a166…`) and a driver (`08b4486f…`).

**Verified by this review**
- **New code.** The checker is new code written from the Yellow Paper (RLP, hex-prefix encoding, Merkle Patricia trie). It was written without reading the PPCR builder.
- **Self-test.** It reproduces the mainnet genesis state root `0xd7f8974f…0544` from geth's 8,893-account genesis allocation. It also agrees with a plain recursive construction in 67 randomized cases.
- **Full pass.** One streaming pass over the full dump took 346 seconds and hashed the input as it read it. Results:
  - The recomputed root is `0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b`, equal to the header.
  - Counts: 10,301,327 accounts; 2,349,287 contracts; 7,952,040 accounts without code. Every address preimage and every contract code hash checks, with no mismatches. These equal B.
  - The total balance is 95,560,090.397479999999999997 ETH, equal to B.
  - The target family is 585 accounts, 175 funded, 513,537.869434745980492533 ETH. The runtime is 925 bytes, with PUSH20 library offsets [209, 620, 744] and DELEGATECALL offsets [284, 695, 819]. The 585 addresses and balances are identical, one for one, to the D1 inventory.
  - No other contract code contains the library address `0x863df6bf…07b4`. This agrees with D1's empty `literalMatchesOutsideTargetFamily`.
  - At this block the library account has nonce 1 and zero balance. Its code hash is `0x15e25447f2cb376d8b0f5c72a2f8053c293dbe32dd1c3a354ce1fdb6dc76dfb4` (5,903 bytes). Its storage root is non-empty: `0xed5b8b35…e638`.

**What this establishes.** The recomputed root equals the root in header 4,501,968. So every account's nonce, balance, storage root and code hash in the dump is exactly what that header commits to, and no account is missing or extra. For those fields, the dump's origin (the geth replay database) no longer matters. It follows that D1's enumeration is complete for this code hash at this block.

**What it does not establish**
- **Canonicality.** It does not show that the header is canonical (section 7).
- **Storage contents.** Only storage roots are bound; no storage trie is verified in the package. `Repo research-checkpoint-2/CHECKPOINT.md` reports 15,354 selected storage proofs, but that evidence is not in this package.
- **Independence.** "Independent" here means independent code. Both reconstructions read the same file on the same machine.

## 5. Historical header provenance

Files: D3C2, D3G. Repo: `c6b7d3-historical-header-corroboration.md`, `c6b7d3g-difficulty-transitions.md`.

**Verified**
- The three headers (4,501,967 to 4,501,969) hash to their stated hashes from their 15 fields, and their parent links hold.
- Block 4,501,969 contains the library kill transaction.
- Earlier in this engagement, this reviewer fetched the same headers from Tenderly, and all 19 fields were equal.
- Besides dRPC, Tenderly, nodies, ZAN, Blast API, bloXroute, MEV Blocker and 1RPC returned the same hash for block 4,501,968. That corroboration was not saved as packaged evidence.

**Reported**
- Etherscan and Blockscout screenshots; the repo says the raw evidence is "retained offline".
- The Byzantium difficulty arithmetic for blocks 4,501,968 and 4,501,969. This is consistent with geth enforcing difficulty during import.

**Weaknesses**
- Both packaged header files come from one provider (`eth.drpc.org`), and nothing signs them.
- A header that hashes correctly from its fields shows only that the hash binds those fields. It does not show that the block is canonical.

## 6. Ethash verification

Files: D3E3, D4, D6. Repo: `c6b7d3f-historical-ethash-seals.md`, `c6b7d3h2-three-header-verification.md`, `c6b7d6-independent-ethash-verification.md`.

- **D3E3 is not a test result.** `TEST_EXIT_CODE=-1` is Windows PowerShell 5.1 terminating `go` on its first stderr line under `$ErrorActionPreference = "Stop"`; no test ran. D4 correctly kept Ethash `OUTSTANDING`. D3E3 is evidence of nothing, either way.
- **C6B7D3F and C6B7D3H2 report passes from the operator console.** In D3H2, `go test` printed PASS but exited 1 because of a Windows file-lock error, and a standalone binary then passed. These are reported only; their logs are not in the package.
- **D6 (reviewer-produced).**
  - go-ethereum v1.10.26 (commit `e5eb32ac…`, a release that still verifies Ethash seals, unmodified except for added test files) passes `TestHashimoto` and a three-header seal test with mutation controls. Exit code 0.
  - An independent Python implementation of Yellow Paper appendix J produces the same seal hashes and mix digests.
  - The proof-of-work results are 4.11×, 1.50× and 1.09× below target.

  This is verified, but by this reviewer.
- **Still outstanding.** The seals of every other block are unchecked, because the replay client does not verify them (section 1). Proof of work is verified for 3 of 4,501,969 blocks, and cumulative work (total difficulty) for none.

## 7. Canonicality

Files: C5I (`canonicality: NOT_ATTESTED`), D4 and D6 (`FullChainCanonicality: NOT_ESTABLISHED`). Repo: `c6b7d3i-canonicality-assessment.md`.

**Evidence for**
- Many providers and two explorers serve the same hash for block 4,501,968.
- The replayed chain agrees with two providers at 539 checkpoints.
- Three seals are valid.
- geth enforced the difficulty formula throughout the replay.

Every header commits to its parent's hash. So agreement on block 4,501,968's hash implies agreement on its whole ancestry.

**Limits.** None of this evidence is trustless:
- Nothing checks proof of work and total difficulty from genesis.
- Nothing ties the era1 accumulators to an independently maintained commitment to pre-merge history. The Portal Network's historical-hashes accumulator is such a commitment, and it commits to the same per-era accumulator roots that era1 files carry.
- The providers may share infrastructure and data sources.

In practice, it is implausible that every major provider and explorer serves a non-canonical block 4,501,968. But the package does not demonstrate canonicality, and its reports correctly say so.

## 8. Scientific reproducibility

**Strengths**
- Inputs, tools and outputs are pinned by SHA-256.
- C5I records the hashes of its sources and binaries, and those hashes match the local files.
- D6 packages its checker and its test harness.
- `Repo research-checkpoint-2/CHECKPOINT.md` reports a Linux reproduction of the V23.5 and V23.6 verifiers.
- This review reproduced C2C's result with independent code.

**Weaknesses**
- **No second machine or second party.** Nothing has been reproduced by a second party or on a second machine. That includes this review.
- **Missing inputs.** The package lacks the inputs needed to rerun its main claims: the dump, the C2C builder and driver, the D1 inventory, and the replay tools, baseline database and logs. They exist on the operator's machine, and only their hashes are recorded in the package.
- **Interactive stages.** Several stages were run as interactive console commands. Their commands survive only in the console history, and several results are transcriptions from the console.
- **Harness defects.** Windows PowerShell 5.1 harness problems changed recorded outcomes:
  - D3E3 recorded −1.
  - H2B printed PASS but exited 1, for an unknown reason (`Repo c6b7d2c6-h2bc-tracer-regression.md`).
  - D3H2 printed PASS but exited 1.
  - The environment validation notes that a failed execution returned exit code 0 (`Repo c6b7d2c6-environment-validation.md`).

  Mixed encodings (UTF-16 in D3A and D3E3, byte-order marks in the D4 and D6 JSON) make byte-level reproduction harder.
- **Weak record provenance.** 14 of the repository's 37 commits, including those behind all four checkpoint tags, carry the placeholder author name `YOUR_GITHUB_NAME`. Nothing is signed.

## 9. Are the conclusions supported by the evidence?

**Supported, within their stated scope**
- File integrity, in its narrow sense.
- The state-root reconstruction, now by two implementations.
- The exact-code enumeration at block 4,501,968. This includes its completeness for that code hash, since the dump is the complete committed state.
- The replay's agreement with the public chain at its checkpoints.
- Valid seals on three headers.

**Supported only with qualification**
- **"Independent"** in `IndependentStateRoot` and `IndependentEthash` means independent code, not an independent party or environment.
- **`HistoricalReplay: REPORTED_PASS`** is an accurate label: the pass is geth's.

**Unsupported, or easily misread**
- **U1.** The headline `Status: EVIDENCE_INTEGRITY_PASS` (D4, D6) reads like a validation verdict, but it only means that hashes match. Do not quote it without the `NOT_ESTABLISHED` fields beside it.
- **U2.** Any reading of 585 as the complete affected population. Exact-code matching misses wallets with different bytecode that still depend on the library, for example through a proxy or a library address held in storage, and wallets deployed after the snapshot. The figure is also not reconciled with the commonly cited one (about 587 wallets and about 513,774 ETH).
- **U3.** Any statement about owners, signers, thresholds, authorization, eligibility or consensus readiness. No packaged evidence addresses these, and the reports do not claim them.
- **U4.** The candidate counts in `Repo docs/DEVELOPMENT_STATUS.md` (284 candidates: 260 consistent, 24 quarantined), dated 2026-11-26. They are superseded by D1 and the research checkpoints (585: 535 consistent, 50 quarantined).

## Discrepancies

| # | Discrepancy | Files | Assessment |
|---|---|---|---|
| 1 | Ethash is `OUTSTANDING` in the package while repo reports record console passes | D4; Repo `c6b7d3f`, `c6b7d3h2` | Consistent: the console passes were never captured as packaged evidence. Closed for three headers by D6, which is reviewer-produced. |
| 2 | `TEST_EXIT_CODE=-1` | D3E3 | A harness failure, not a test. No evidential value. |
| 3 | 284 / 260 / 24 against 585 / 535 / 50 | `docs/DEVELOPMENT_STATUS.md` vs D1, Repo checkpoints 2 and 3 | The status document is stale. |
| 4 | 585 wallets and 513,537.87 ETH, against the commonly cited 587 and about 513,774 ETH | D1; public accounts | Unreconciled. Balances keep changing after the freeze: the same 585 hold 515,035.14 ETH at block 26,494,170 (Repo checkpoint 2), so any comparison must fix the block. No other code family embeds the library address at block 4,501,968 (Review). The extra two may have been deployed after the snapshot, or may reach the library without embedding its address; this needs to be tested. |
| 5 | PASS printed with exit code 1 | Repo `c6b7d2c6-h2bc`, `c6b7d3h2` | H2B's cause is unknown; D3H2's is a file lock. Treat both as not independently established. |
| 6 | Logged import segments are 10 blocks and 21 transactions short of C5I | Local `import-299.log`, `recovery-299-*.stderr.log` | Explained by the era-299 interruption (section 1). The final state is unaffected, but the audit trail has a gap. |
| 7 | `accountRlpStreamSha256` cannot be reproduced | B | The digest is undefined. |
| 8 | D4 manifest pins 6 of 10 files | `ppcr_c6b7d4_manifest.json` | A coverage gap, closed by D6's 15-file manifest. |
| 9 | Total difficulty unverified | C5I | Providers no longer serve total difficulty. |
| 10 | Placeholder author on 14 commits and all four checkpoint tags | Repo history | A provenance gap. |
| 11 | The restoration spec leaves the code and code hash as TBD | Repo `main`: `Restore WalletLibrary code at 0x863DF6BF specification and evidence appendix.txt` | The verified state at block 4,501,968 commits to code hash `0x15e25447…dfb4` (5,903 bytes). The library's storage at that block is non-empty, which bears on the spec's choice between storage options A and B. |

## 10. Remaining requirements for independent technical validation

In priority order:

1. **Third-party reproduction.** Someone else, on another machine and operating system, reproduces the results from public inputs (era1 archives from Nimbus and a second mirror) and publishes signed hashes of the outputs.
2. **Trustless anchoring of history.** Check every era1 accumulator root against the Portal Network historical-hashes accumulator, and/or verify the Ethash seals and total difficulty of every header from genesis to 4,501,968. The packaged v1.10.26 reference can do the latter.
3. **A second client.** Replay to 4,501,968 with a different execution client and compare state roots at the era checkpoints C5I already records.
4. **Storage.** Verify the storage tries, or full storage proofs, of all 585 wallets against the storage roots that the verified account trie now binds: owners, required confirmations, daily limits and pending operations.
5. **Population.** Reconcile 585 with the commonly cited 587. Search for library dependents with different code, including proxies, library addresses held in storage, and wallets deployed after the snapshot. Fix the block at which balances are measured.
6. **Semantics.** Prove the control flow of the 925-byte runtime: that every path to DELEGATECALL targets the library (D1: `NOT_PROVEN`).
7. **Package completeness.**
   - Add the following, or reference them with hashes and retrieval instructions: the baseline (eras 0 to 15) evidence, the replay and C2C tools, the D1 inventory, and the raw logs now "retained offline".
   - Turn interactive console commands into scripts.
   - Define B's stream digest.
8. **Binary provenance.** Check the geth 1.17.10 binary against the official release checksums and signatures, or rebuild it reproducibly from commit `1df30b18` and compare.
9. **Harness hygiene.** Run native tools through a runner that preserves exit codes and stderr (for example `Start-Process -RedirectStandardError -PassThru`). Write UTF-8 without byte-order marks. Record the exit code in every report.
10. **Specification.** Fill in `ORIGINAL_RUNTIME_CODE` and `CODE_HASH` from the committed state at block 4,501,968. Decide what storage the restored library should have, given that its storage at the snapshot is non-empty.
11. **Record provenance.** Give the evidence repository real, consistent authorship and signed tags or commits.
12. **Security and protocol review.** Have the restoration specification reviewed for security and through the EIP process. This is outside data validation.

## Appendix: the reviewer's checks

The checks are in `ai-agent\PPCR_INDEPENDENT_REVIEW\` on the operator's machine. They are also published in `reports/independent-review-2026-12-11/` on branch `validation/c6b7d2c6`.

The published copy differs in one file. In place of `ppcr_state_root_recompute_result.json` it holds `ppcr_state_root_recompute_summary.json`, which is the same result with three changes:

- It leaves out the list of 585 wallet addresses and balances, because the repository keeps raw account inventories out. The list stays pinned by `candidateListSha256`, and that hash can be recomputed from the C6B7D1 inventory.
- Local paths are shortened to file names.
- It defines its digest fields in plain words.

The folder's `SHA256SUMS.txt` pins every published file, and its `.gitattributes` keeps them byte-exact on checkout.

| File | SHA-256 |
|---|---|
| `ppcr_state_root_recompute.py` | `9ea1e0500d93474a461b6e252a69a35e2970565b3e206ed09a0a428b74d4b838` |
| `ppcr_state_root_recompute_result.json` (local only) | `ad874c99cee2189813f4504c0459c072bca7cada3d45c0766ab28865175d73e3` |
| `ppcr_state_root_recompute_summary.json` | `d022f2f27837ad705b7029e8c7ff41ee0e170ed2c481517238de0d9616fc2144` |
| `ppcr_replay_rpc_crosscheck.py` | `b293da94152fd4f03ced9c7b43316dc5f89347bf7ad3f3463015552948e2c855` |
| `ppcr_replay_rpc_crosscheck_result.json` | `74218158593bcece616452ea083c62c89b2c7e4a8cdd4a004806760360ce2bb8` |

To reproduce them (Python 3 with pycryptodome; about 6 minutes for the first command):

```
python -I ppcr_state_root_recompute.py <state dump .jsonl> <output .json> 0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b 0x5d85058ca470c3561426ba7b1675197b2aa848173843dc79d36e3ec14ce91eeb 0x863df6bfa4469f3ead0be8f9f2aae51c91a907b4 <go-ethereum v1.10.26 core/genesis_alloc.go>
python -I ppcr_replay_rpc_crosscheck.py ppcr_v24_0c5i_batch8_final_report.json <output .json>
```

The other checks named in this review were run as one-off scripts over the files cited:

- report arithmetic and archive pinning;
- source and binary hashes;
- the import-log scan and segment totals;
- the geth source reading;
- the comparison with the D1 inventory.

Their results are as stated above.
