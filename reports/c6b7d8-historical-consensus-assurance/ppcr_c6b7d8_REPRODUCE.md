# Reproducing PPCR C6B7D8

This guide lets someone outside the project repeat C6B7D8 and compare their results with the published ones. A reproduction in a separate environment by an independent party is requirement R4. It has not been done yet.

## What you need

- **Era1 archives.** The 550 era1 archives for epochs 0 to 549 (blocks 0 to 4,505,599), 18,657,820,713 bytes, from https://mainnet.era1.nimbus.team/. Their names, sizes and SHA-256 hashes are in `inputs/nimbus-frozen.json`; the verifier checks every file against that list.
- **go-ethereum source.** Tag v1.10.26, commit `e5eb32acee19cc9fca6a03b10283b7484246b15a`.
- **Go.** The published binary was built with Go 1.27.4. Other versions should give the same results, but a different binary hash.
- **Python 3.** The published run used 3.15.2, standard library only.
- **The four Portal accumulator files**, listed at the end of this guide.
- **Time.** About 15 minutes of computation for the full run, with 20 worker threads on a 24-thread Intel Core i9-10920X. Memory use was not measured.

## Layout

The verifier's `go.mod` points at the go-ethereum checkout through a relative path, `../../ppcr-ethash-reference-v1.10.26`:

```
<work>/
  ppcr-ethash-reference-v1.10.26/    go-ethereum checkout at tag v1.10.26
  c6b7d8/
    tool/                            main.go, go.mod and go.sum from tools/
    inputs/nimbus-frozen.json
```

Alternatively, delete the `replace` line and let Go fetch go-ethereum v1.10.26 from the module proxy. The source is the same, but the build information changes, so the binary hash will differ.

The run record uses this local layout (`tool/`, `run/`, `dev/`). In the repository, the same files are under `tools/` and `results/`.

## Steps

1. **Check the go-ethereum source.** `git -C ppcr-ethash-reference-v1.10.26 rev-parse HEAD` must print `e5eb32acee19cc9fca6a03b10283b7484246b15a`.

2. **Build the verifier.** In `c6b7d8/tool`:

   ```
   go mod download
   GOPROXY=off GOSUMDB=off go build -trimpath -o ppcr_c6b7d8_history_check.exe .
   ```

   With Go 1.27.4 on windows/amd64, the binary's SHA-256 should be `674204c764bc579c234f487c251e7954e5fefb0395567568728aab4c1612df90`.

3. **Run the verifier over all 550 archives:**

   ```
   ppcr_c6b7d8_history_check.exe -era1 <archive folder> -pins ../inputs/nimbus-frozen.json -out ../run/history -from 0 -to 549 -workers 20
   ```

   Exit code 0 means every check passed, 1 means at least one check failed, and 2 means a usage or I/O error. The verifier refuses to overwrite earlier results.

4. **Run the negative controls.** Each must fail with exit code 1.

   ```
   ppcr_c6b7d8_history_check.exe -era1 <archive folder> -pins ../inputs/nimbus-frozen.json -out ../dev/neg-b100 -from 0 -to 0 -tamper-nonce 100
   ppcr_c6b7d8_history_check.exe -era1 <archive folder> -pins ../inputs/nimbus-frozen.json -out ../dev/neg-b4501968 -from 548 -to 549 -tamper-nonce 4501968
   ```

   The published controls had 5 and 8 failures respectively, each including `invalid mix digest` at the tampered block.

5. **Download the four Portal files** from the commit-pinned addresses below, each into its own empty folder, and check each file's size, git blob ID and SHA-256.

6. **Run the accumulator check** with Python in isolated mode. Keep the downloaded files out of the folder that holds the script.

   ```
   python -I tool/ppcr_c6b7d8_accumulator_check.py merge_macc.bin constants.rs header_validator.rs historical_hashes_accumulator.ssz run/history/ppcr_c6b7d8_epochs.csv run/accumulator/ppcr_c6b7d8_accumulator_result.json
   ```

7. **Optionally, run the C5I cross-check.** This needs C5I's final report, `ppcr_v24_0c5i_batch8_final_report.json`, from the owner's review package; the repository does not hold it. C6B7D7C's manifest pins it.

   ```
   python -I tool/ppcr_c6b7d8_c5i_crosscheck.py ppcr_v24_0c5i_batch8_final_report.json inputs/nimbus-frozen.json run/history/ppcr_c6b7d8_epoch_roots.txt run/history/ppcr_c6b7d8_history_result.json run/c5i-crosscheck/ppcr_c6b7d8_c5i_crosscheck.json
   ```

   It should report `PASS_C5I_ARCHIVES_ARE_THE_VERIFIED_ARCHIVES`: 534 listed epochs (16 to 549), all matching.

## What to compare

- **Epoch roots.** `run/history/ppcr_c6b7d8_epoch_roots.txt` is deterministic. Its SHA-256 should be `42debaf4942bffda7faea55bc0fa67c42ee4fa2aa6d78cab1ec2f8cdb8f107e2`.
- **Verifier result,** `ppcr_c6b7d8_history_result.json`. These fields should match the published values exactly: `Status` (`PASS_HEADER_CHAIN_VERIFIED`), `FailureCount` (0), `Counts`, `Range`, `KnownBlocks` and `Snapshot` (including the total difficulty, 1389678654717580798036). The times, the duration, `Workers` and `Tool` depend on the machine.
- **Per-epoch table,** `ppcr_c6b7d8_epochs.csv`. Every column except `seconds` should match.
- **Accumulator result.** These fields should match: `Status`, `TrinRoot`, `SpecRootComputed`, `AccumulatorEpochs` (1,897), `EpochsCompared` (550), `MismatchCount` (0) and `Checks`, all true. The hash recorded for the CSV under `Files.epochsCsv` will differ, because the CSV records each archive's run time.

The reproduction agrees with the published run when all of these match and acceptance criteria AC1 to AC11 in the report hold.

## Please report

- your operating system, CPU and Go version;
- the go-ethereum commit;
- the binary's SHA-256;
- every exit code;
- the SHA-256 of `ppcr_c6b7d8_epoch_roots.txt`;
- any difference from the published results, however small.

A difference is a finding to record, not a reason to adjust the comparison.

## Portal accumulator files

| File | Address | Bytes | Git blob |
|---|---|---|---|
| `merge_macc.bin` | https://raw.githubusercontent.com/ethereum/trin/30aeef83a32ed30e747141137f0b89e1f7da8cbe/crates/validation/src/assets/merge_macc.bin | 60,708 | `32a7aa2c3c3411343cb28d9797fa7ba8ef8d7e27` |
| `constants.rs` | https://raw.githubusercontent.com/ethereum/trin/30aeef83a32ed30e747141137f0b89e1f7da8cbe/crates/validation/src/constants.rs | 319 | `31e68f94d74b28b61566dbb593c9113aef47f90f` |
| `header_validator.rs` | https://raw.githubusercontent.com/ethereum/trin/30aeef83a32ed30e747141137f0b89e1f7da8cbe/crates/validation/src/header_validator.rs | 25,015 | `c1dc9c9c468bc836ed504cae6ae1ad719efab00d` |
| `historical_hashes_accumulator.ssz` | https://raw.githubusercontent.com/ethereum/portal-spec-tests/938744a83d4f85dcdcf9bac12b798e15f2eac2b1/tests/mainnet/history/accumulator/historical_hashes_accumulator.ssz | 60,712 | `c3357a3860a15c98a51996b851ac4e6d865ba27f` |

A file's git blob ID is the SHA-1 of `blob <size>`, a zero byte, and then the file's contents. Its SHA-256 is listed in the report.

Getting the accumulator through another channel, such as a client release, a Portal node or a third party, would also address assumption A5.
