# Reproducing the PPCR historical validation (C6B7D7)

This file explains how someone other than the operator can rerun the evidence in this package from public inputs, and what each step should produce.

The operator's own run is in `ppcr_c6b7d7_reproducibility_bundle.zip`. `BUNDLE_INDEX.json` inside it lists every file with its SHA-256 and the earlier pin it matches. `ppcr_c6b7d7_inputs_manifest.json` lists the inputs that are too large to include, with their pins and sources.

## What you need

- **Disk:** about 400 GB free.
  - era1 archives: 18.7 GB.
  - geth archive database: about 352 GiB.
  - state dump: 6.5 GB.
- **geth 1.17.10** (commit `1df30b18d9ed35ee9d28ffd4648442c2204554ad`).
- **Go**, to rebuild the era1 converter from `tools/c5i/era.go` and `core.go`. On Windows you can use the bundled `tools/c5i/ppcr_era_c5i_local.exe` instead.
- **Python 3 with pycryptodome.** The original C6B7 scripts in `tools/c6b7/` also need rlp, eth-hash and trie. The versions are in the inputs manifest.
- **Time.** On the operator's machine:
  - geth import: about 42.5 hours (152,904 s).
  - era1 conversion: 38 minutes.
  - full state dump: 1.5 hours.
  - each Python check over the dump: 3 to 6 minutes.

## 0. Check the package

1. Compare every file in the package with `ppcr_c6b7d7_manifest.json`. It records the SHA-256 of each file in upper-case hex.
2. Unzip the bundle and compare each entry with `BUNDLE_INDEX.json`.

## 1. Get geth 1.17.10

Download `geth-windows-amd64-1.17.10-1df30b18.exe` from `https://gethstore.blob.core.windows.net/builds/`.

- **Check the installer.** Its SHA-256 must be `c60a49dad2514b89032a012799a9085eb6b7768529ff7a9710b75487183a8528`.
- **Check the signature.** Verify the PGP signature in the `.asc` file beside the installer, using the Windows builder key listed on `https://geth.ethereum.org/downloads`.
- **Check the installed binary.** The installed `geth.exe` must have SHA-256 `42098940cfdd611616a8d7e8b59fec5ec904e4698531586b968f10d2d6ec6cbf`. `tools/c6b7d7/ppcr_c6b7d7_geth_installer_check.py` extracts the binary from the installer and compares the two.

On other systems you can build geth from the same commit. A different binary is acceptable: the results must match the state roots, not the binary's bytes.

## 2. Get the era1 archives

You need epochs 0 to 549, which cover blocks 0 to 4,505,855: 550 files, 18,657,820,713 bytes in total.

- **Source:** `https://mainnet.era1.nimbus.team/` or another mirror.
- **File names:** the file for epoch N is `mainnet-NNNNN-<short hash>.era1`.
- **Pins:** `tools/c5i/nimbus-frozen.json` pins each file as `[short hash, bytes, SHA-256]`. Check every file against its pin.

These pins come from the publisher. For an anchor that does not depend on the publisher, compare each file's accumulator root with the Portal Network historical-hashes accumulator. That check has not been done yet.

## 3. Replay to block 4,501,968

Start from an empty geth data directory. For each epoch N from 0 to 549, convert the archive to RLP blocks, then import them:

```
ppcr_era_c5i_local --archive mainnet-NNNNN-xxxxxxxx.era1 --start <N*8192> --parent <previous stopHash> --td <previous stopTD> --stop <min(4501968, N*8192+8191)> --sha256 <pinned SHA-256> --out epoch-N.rlp
geth --datadir DB --state.scheme hash --gcmode archive --cache.preimages --maxpeers 0 --nodiscover --ipcdisable --http=false --ws=false import epoch-N.rlp
```

- **What the converter does.** It checks the archive against its pin and checks that the blocks link up (parent hashes and total difficulty). It prints JSON that includes `stopHash`, `stopStateRoot` and `stopTD`.
- **Chaining epochs.** Pass `stopHash` and `stopTD` to the next epoch. For epoch 0, leave out `--parent` and `--td`: the defaults start from genesis.
- **The last epoch.** For epoch 549, also pass `--expect-stop-hash 0xfa31f3dc57eddd5e481406b66b92d0968a6cec8f27bb459db9b8e97a5731ac91 --expect-stop-root 0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b`.

`tools/c5i/bulk.py` is the operator's implementation of this loop: see the function `native` and the `import` call. However, `bulk.py` also expects the operator's own C5H baseline database for epochs 0 to 15, so another party should run the loop from genesis instead.

geth 1.17.10 replays pre-merge blocks with `ethash.NewFaker()`. That engine enforces difficulty but does not check proof-of-work, so seals need a separate check (step 9).

**Check after each epoch.** Run:

```
geth --datadir DB --state.scheme hash dump --limit 1 <stop block>
```

The first line of the output is `{"root": ...}`. Compare that root with the epoch's `result.stopStateRoot` in `ppcr_v24_0c5i_batch8_final_report.json`. The replay must finish at block 4,501,968, with the block hash and state root given in the table below.

## 4. Dump the state at block 4,501,968

```
geth --datadir DB --state.scheme hash dump --nostorage 4501968 > ppcr_c6b4_full_state.jsonl
```

The output starts with a `{"root": ...}` line, followed by one JSON line per account. geth 1.17.10 produces 6,522,440,450 bytes with SHA-256 `326def62a6711efadf60bd8c225219c543798d3536d5b5a426ee4fe0f31a7bd0`. Another geth version may format the lines differently. That changes the file's hash but not the results of the checks below.

## 5. Recompute the state root independently

`GENESIS_ALLOC_GO` below is `core/genesis_alloc.go` from go-ethereum v1.10.26.

```
python -I tools/review-2026-12-11/ppcr_state_root_recompute.py --selftest GENESIS_ALLOC_GO
python -I tools/review-2026-12-11/ppcr_state_root_recompute.py ppcr_c6b4_full_state.jsonl result.json 0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b 0x5d85058ca470c3561426ba7b1675197b2aa848173843dc79d36e3ec14ce91eeb 0x863df6bfa4469f3ead0be8f9f2aae51c91a907b4 GENESIS_ALLOC_GO
```

Expected results:
- status `PASS_INDEPENDENT_STATE_ROOT_RECOMPUTATION`;
- the counts, balances and candidate-list digest in the table below. `results/review-2026-12-11/ppcr_state_root_recompute_summary.json` defines how the candidate-list digest is computed.

## 6. Reproduce C6B7B's account stream digest

```
python -I tools/c6b7d7/ppcr_c6b7d7_stream_digest.py ppcr_c6b4_full_state.jsonl digest.json 240a491888c5829d084d8cfd5e38fa70250e576002e62d77f18d5d6961c19362
```

The digest is a SHA-256. For every account, in trie-key order, it hashes three things in sequence:
1. the 32-byte trie key;
2. the length of the account RLP, as 4 big-endian bytes;
3. the account RLP: `RLP([nonce, balance, storageRoot, codeHash])`.

## 7. Check the WalletLibrary account

```
python -I tools/c6b7d7/ppcr_c6b7d7_library_snapshot.py <geth> DB ppcr_c6b4_full_state.jsonl outdir
```

The script does two things:
- It checks the library's code against its code hash.
- It reads the library's storage through geth's read-only dump and rebuilds the storage trie. The rebuilt root must equal the account's storage root.

The operator's output is in `results/c6b7d7/library/`.

## 8. Compare headers with public providers

```
python -I tools/review-2026-12-11/ppcr_replay_rpc_crosscheck.py ppcr_v24_0c5i_batch8_final_report.json rpc.json
```

This compares the hash and state root at all 539 C5I checkpoints with Tenderly and dRPC. For a replay of your own, also compare your roots with the C5I report.

## 9. Check the Ethash seals (C6B7D6)

The package's `ppcr_c6b7d6_*` files check the seals of blocks 4,501,967 to 4,501,969 in two ways:
- the Go reference test (`ppcr_c6b7d6_run_go_ethash_reference_test.ps1` with `ppcr_c6b7d6_three_header_seal_test.go`), run against go-ethereum v1.10.26 (commit `e5eb32acee19cc9fca6a03b10283b7484246b15a`);
- the independent checker `ppcr_c6b7d6_ethash_check.py`.

Both must pass.

## 10. Rerun the original tools

`tools/c6b7/` contains the unchanged scripts that produced C6B5, C6B7B, C6B7C2C and C6B7D1.

- Their input and output paths are fixed in the code. They read `ppcr_c6b4_full_state.jsonl` from the `Downloads` folder in your home directory; D1 also reads `ppcr_c6b5_candidates_20261204-161350.json` from there.
- They write reports with a timestamp in the name to the same folder.
- The C6B5 candidate inventory should reproduce with SHA-256 `d6c78f355eb6c99cc02fdb78b2d269b1ea8810a309457911105ad8101bdc1217`. The operator's copy is `inputs/c6b5/`.

## Expected values

| Quantity | Value |
|---|---|
| Block 4,501,968 hash | `0xfa31f3dc57eddd5e481406b66b92d0968a6cec8f27bb459db9b8e97a5731ac91` |
| State root | `0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b` |
| Accounts | 10,301,327 (2,349,287 with code, 7,952,040 without, 4,821,785 with a balance) |
| Total balance | 95,560,090,397,479,999,999,999,997 wei |
| C6B7B `accountRlpStreamSha256` | `240a491888c5829d084d8cfd5e38fa70250e576002e62d77f18d5d6961c19362` |
| Wallet code hash | `0x5d85058ca470c3561426ba7b1675197b2aa848173843dc79d36e3ec14ce91eeb` (925 bytes) |
| Accounts with that code | 585 (175 with a balance), holding 513,537,869,434,745,980,492,533 wei in total |
| Candidate-list digest | `3b3eef65945d9f1169132e862196d5cfe69990bd8e2963f100191d32bc4c503e` |
| Library `0x863df6bf…07b4` | nonce 1, balance 0, code hash `0x15e25447f2cb376d8b0f5c72a2f8053c293dbe32dd1c3a354ce1fdb6dc76dfb4` (5,903 bytes), storage root `0xed5b8b35e4a9a6fdc83d92d706416519d4f0d25d60f26d9b35adc29b7921e638` (5 slots) |

## What a reproduction does not establish

- **Proof-of-work.** Only the seals of blocks 4,501,967 to 4,501,969 are checked. geth import does not check proof-of-work.
- **Canonicality.** The replayed chain is shown to be the chain two RPC providers serve, at 539 checkpoints. It is not anchored trustlessly.
- **The wallets themselves.** Nothing here checks the storage of the 585 wallets, the completeness of the affected population, or the control flow of the wallet code.

## Publishing a reproduction

Publish the following, and sign them, for example with a signed git tag or a detached PGP signature:
- the SHA-256 of each output (the dump and the result JSON files);
- your geth version and operating system.
