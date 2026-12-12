# PPCR C6B7D7: reproducibility and documentation remediation

- **Date:** 2026-12-11
- **Run by:** Claude (Anthropic, model Opus 5.5), working for the repository owner. It is the same assistant that wrote the 2026-12-11 independent review, so this is not an independent check of its own work.
- **Milestone:** ChatGPT proposed this stage after reading the independent review. It asked for C6B7D7 to close the review's reproducibility and documentation findings.
- **Supersedes:** `ppcr_c6b7d6_final_report.json` as the review package's latest final report. The earlier files are unchanged.
- **Result:** all five C6B7D7 checks pass, and each exited with code 0. Five deficiencies are closed or partly closed. The three critical ones remain open: canonicality, third-party reproduction and the specification.

## What changed, deficiency by deficiency

Priorities are ChatGPT's.

| Deficiency | Priority | Now | Evidence |
|---|---|---|---|
| Undefined account RLP stream digest | High | **Closed** | `ppcr_c6b7d7_stream_digest_result.json` |
| Ten-block import-log gap | Medium | **Closed** | `log_gap/ppcr_c6b7d7_log_gap_result.json` |
| Geth binary provenance | High | **Mostly closed** (signature not checked) | `ppcr_c6b7d7_geth_installer_result.json`, `gethstore/ppcr_c6b7d7_gethstore_result.json` |
| Incomplete reproducibility package | High | **Closed for this package**: every input is now bundled, or referenced with a pin | `ppcr_c6b7d7_reproducibility_bundle.zip`, `ppcr_c6b7d7_inputs_manifest.json`, `ppcr_c6b7d7_REPRODUCE.md` |
| Specification assumptions | Critical | **Partly**: code, code hash and storage now verified | `library/ppcr_c6b7d7_library_snapshot_result.json` |
| Outdated status document | Medium | Update drafted for the repository | `docs/DEVELOPMENT_STATUS.md` (draft) |
| Placeholder authorship | Medium | Facts listed; the owner's attestation is still needed | this report, last section |
| Population discrepancy | High | Open | none new |
| Canonicality | Critical | Open | none new |
| Third-party reproduction | Critical | Open. The bundle and REPRODUCE.md are meant to enable it. | none new |

ChatGPT's list leaves out two gaps the review raised:
- the storage of the 585 wallets has not been verified;
- the control flow of the 925-byte wallet code has not been proven.

Both remain open.

**Label collision.** ChatGPT's reply labelled the independent review "C6B7D5", but C6B7D5 is already the name of an earlier stage. This report calls the review "the independent review (2026-12-11)".

## 1. Account RLP stream digest: closed

`ppcr_c6b7b_verify.py` defines the digest (SHA-256 `0587d40d…f543`, lines 118–192). It is a SHA-256 over every account, in trie-key order, of three parts:
1. the 32-byte trie key;
2. the length of the account RLP, as 4 big-endian bytes;
3. the account RLP: `RLP([nonce, balance, storageRoot, codeHash])`.

The independent review could not reproduce the digest because neither of its two guesses included the length prefix.

New code written from this definition reproduces `240a491888c5829d084d8cfd5e38fa70250e576002e62d77f18d5d6961c19362` exactly. It reads the dump with SHA-256 `326def62…7bd0` (10,301,327 accounts) and found:
- no address whose keccak256 differs from its key;
- no keys out of order.

The new code uses pycryptodome for keccak and its own RLP encoder. It does not import C6B7B's code.

## 2. Ten-block import-log gap: closed

The import logs do not cover blocks 2,449,613 to 2,449,622. The check covered those ten blocks plus one neighbour on each side.

**Method.** For each of the 12 blocks, the check ran geth's read-only `dump --limit 1` against the replay's archive database, with the pipeline's own flags. It then compared the block hash and state root that geth reported with the headers served by Tenderly and dRPC.

**Result.**
- All 12 blocks matched both providers on block hash and state root.
- The database's data files did not change. Only the empty `LOCK` file's timestamp changed, because Pebble takes that lock whenever it opens the database.

**Conclusion.** In an archive database, a block's post-state exists only if geth executed that block. geth also stores a block only after its computed state root matches the header. So the interrupted era-299 import had executed and stored these blocks before it stopped, and the recovery run found them already present. The gap is in the logs only, not in the replay.

## 3. Geth binary provenance: mostly closed

Two checks link the replay's geth to the official build:

- **The installed binary comes from the installer.** `C:\Program Files\Geth\geth.exe` has SHA-256 `42098940…6cbf`, the hash the C5I report pins. It is byte-identical to file 3 of the 10 files in the installer `geth-windows-amd64-1.17.10-1df30b18.exe` (SHA-256 `c60a49da…8528`). The installer's LZMA payload was decoded with Python's standard library, because 7-Zip is not installed.
- **The installer matches the official listing.** Its size (76,495,840 bytes) and Content-MD5 equal the entry in the official geth build store listing (`gethstore.blob.core.windows.net/builds`, last modified 2026-10-23 13:47:44 GMT). The listing XML is kept as evidence.

**Still open.** The PGP signature has not been verified. That needs the 800-byte `.asc` file and the geth Windows builder key, which have not been downloaded. Neither binary carries an Authenticode signature.

MD5 is a weak hash, but here it only has to resist a second preimage against an existing official file, and no practical attack of that kind is known. The signature check is still the proper way to close this item.

## 4. Package completeness: closed for this package

**`ppcr_c6b7d7_reproducibility_bundle.zip`** is deterministic: its entries are sorted and carry a fixed timestamp. Its `BUNDLE_INDEX.json` checks each file against the pins that already exist for it. The bundle contains:

- **Replay tools (C5I).** All 25 files listed in C5I's `SHA256SUMS.txt`, plus:
  - the era1 converter binary that the report pins (`exeSha256`);
  - the frozen Nimbus manifest (`manifestSha256`).
- **C6B7 tools.** The C6B5 scanner and the C6B7B, C6B7C2 and C6B7C2C scripts, all pinned by the C6B7 evidence `SHA256SUMS.csv`. Also the D1 coverage script, which no report pins.
- **D1 inventory.** The 585-wallet candidate file (pinned by D1's `candidateInventorySha256`), with the C6B5 report and the C6B6 reconciliation.
- **C5H baseline evidence.** The C5H, C5H3 and C5H4 reports and `PPCR_V24_0C5H2_EVIDENCE.zip`, which `replay.py` and `bulk.py` pin.
- **Independent review.** The review's checkers and results.
- **This stage.** The C6B7D7 checkers, the runner, the run record and all outputs.
- **Logs.**
  - The complete C5I run directory, except the 352 GiB database and an 11 MB era-299 RLP file that can be regenerated from era 299.
  - The stderr of the C6B4 state dump.

**`ppcr_c6b7d7_inputs_manifest.json`** covers what is too large to include: the era1 archives, the dump, the database, the geth installer and binary, the source commits and the Python environment.

**`ppcr_c6b7d7_REPRODUCE.md`** gives the commands for a third party, starting from genesis.

**Not closed:**
- The C5H baseline database (blocks 0–131,071) is pinned only by an inventory of the operator's own database directory. A third party should replay from genesis instead (see REPRODUCE.md).
- Stages D3A to D3H remain console transcripts. Scripted checks now cover their claims:
  - header agreement, by the RPC cross-check at 539 checkpoints;
  - Ethash, by D6.
- The bundled logs and the C6B4 log contain the operator's local paths, which include the Windows user name.

## 5. The WalletLibrary at block 4,501,968: values for the specification

These values come from the dump whose state root was independently recomputed. They were cross-checked against geth's read-only dump.

- **Runtime code.** 5,903 bytes. `keccak256` = `0x15e25447f2cb376d8b0f5c72a2f8053c293dbe32dd1c3a354ce1fdb6dc76dfb4`, which equals the account's `codeHash`. The full code is in `library/ppcr_c6b7d7_wallet_library_runtime_4501968.hex`. These are the values the specification lists as `ORIGINAL_RUNTIME_CODE` and `CODE_HASH`.
- **Account.** Nonce 1, balance 0.
- **Storage.** The storage root is `0xed5b8b35…e638`. geth's dump returned five slots. Independent code rebuilt the storage trie from them and got exactly this root, so the list below is complete and exact:

| Slot | Value | Reading by WalletLibrary's declaration order |
|---|---|---|
| 0 | (absent, so 0) | `m_required` = 0 |
| 1 | `0x02` | `m_numOwners` = 2 |
| 2, 3 | (absent) | `m_dailyLimit` = 0, `m_spentToday` = 0 |
| 4 | `0x4444` | `m_lastDay` = day 17,476 (2017-11-06) |
| 6 | `0xae7168deb525862f4fee37d987a971b385b96952` | `m_owners[1]` |
| 7 | `0xae7168deb525862f4fee37d987a971b385b96952` | `m_owners[2]` |
| `keccak256(owner ‖ 261)` = `0x64dc84…41e0` | `0x02` | `m_ownerIndex[0xae71…6952]` = 2 |

The column on the right is an interpretation. It assumes the library's published Solidity source, which declares `m_required`, `m_numOwners`, `m_dailyLimit`, `m_spentToday` and `m_lastDay`, then `uint[256] m_owners`, then the mapping `m_ownerIndex` at slot 261. The mapping slot was recomputed and matches, which supports that layout.

The storage is what an `initWallet` call by `0xae71…6952` leaves behind. That call made the account the library's only owner and set the required confirmations to 0. Restoring this storage as it was would make that account the owner of the library contract again. Restoring empty storage would leave the library uninitialised, so anyone could call `initWallet` on it. The specification has to choose between these. `FORK_TIMESTAMP` and `INIT_SLOTS` remain decisions for its authors.

## 6. How the checks were run

`ppcr_c6b7d7_run_checks.py` ran every check as a separate Python process and recorded each exit code in `ppcr_c6b7d7_run_record.json`. Its status is `PASS_ALL_CHECKS_EXIT_0`.

| Check | Exit code | Status | Seconds |
|---|---|---|---|
| stream_digest | 0 | PASS_DIGEST_REPRODUCED | 169.2 |
| log_gap | 0 | PASS_GAP_BLOCK_STATES_PRESENT | 12.6 |
| library_snapshot | 0 | PASS_LIBRARY_SNAPSHOT_VERIFIED | 6.1 |
| geth_installer | 0 | PASS_INSTALLED_BINARY_IN_INSTALLER | 6.3 |
| gethstore_listing | 0 | PASS_INSTALLER_MATCHES_OFFICIAL_LISTING | 0.9 |

**How the runs were set up:**
- geth was started only through Python's `subprocess`, never through PowerShell.
- Every output is UTF-8 without a byte-order mark.
- Each result records its checker's SHA-256.

**Network access:**
- `eth_getBlockByNumber` requests to Tenderly and dRPC for the 12 gap-check blocks.
- Queries of the geth build store's public listing. These returned only file metadata.

No geth build, signature or other file was downloaded.

## 7. Placeholder authorship: facts for the owner

The repository's history has 14 commits authored as `YOUR_GITHUB_NAME` and 24 as `samst`. All four tags point at commits with the placeholder author:

| Tag | Commit |
|---|---|
| `v0.2-research-checkpoint.1` | `f64dc96` |
| `v0.2-research-checkpoint.2` | `45c7d32` |
| `v0.2-research-checkpoint.2.1` | `d6dd0ec` |
| `v0.2-research-checkpoint.3` | `860da78` |

The history has not been rewritten. Only the repository owner can state who made these commits; until they do, this item stays open. Signed tags or commits would close the rest of the review's requirement 11.

## What remains

In the review's priority order:
1. Third-party reproduction.
2. Trustless anchoring of history: either the Portal accumulator, or proof-of-work and total difficulty for every header.
3. A second execution client.
4. Storage of the 585 wallets.
5. Population: 585 against the commonly cited 587, and dependents whose code differs.
6. Control flow of the wallet code.
7. The specification's storage choice and fork timestamp.
8. Signed records.
9. Security and EIP review.

C6B7D7 only makes these possible to start. It does not perform any of them.
