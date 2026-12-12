# C6B7D9 pilot P1: plan revision 1

- **Date:** 2026-12-12.
- **Written:** after the approved downloads, the release verification, the unpacking and CF10, but **before
  Nethermind was run for the first time.**
- **Status of the plan:** PILOT_PLAN.md is left unchanged. This addendum states what changes and why.

## What was found

| Finding | Detail |
|---|---|
| Configs and chain specs are inside nethermind.exe | The 266 MB executable is a .NET single-file bundle, format 6.0, with 596 files, none compressed (`run/bundle/ppcr_c6b7d9_pilot_bundle_manifest.json`). The mainnet chain specification is the bundled file chainspec/foundation.json. An identical copy is the resource `Nethermind.Config.chainspec.foundation.json` of Nethermind.Config.dll: 887,936 bytes, SHA-256 a31352004f5f8015357cd4ecd3693553300af4113cab97ee724f81f6c14dc89a |
| It is in go-ethereum's genesis format | It has a `config` object with fork blocks, the genesis fields and `alloc`. It has no Parity-style `engine` section, so it has **no block-reward field** and **no DAO account list**. The client's code supplies both |
| The DAO list is in code | Nethermind.Blockchain.dll holds the DAO refund contract as a string literal, followed by the 116 drain addresses |
| The bundle header's flags field is 1 | In .NET this marks the "NetcoreApp3 compatibility" mode, in which the host unpacks the whole bundle (about 273 MB) into a folder on first start. The default folder is under the user's temporary folder |

## Changes

1. **CF10 uses a new tool, `ppcr_c6b7d9_pilot_cf10.py`.** The `cf10` and `variant` commands of
   ppcr_c6b7d9_pilot_release.py assume the Parity format, so they are not used.
   - **What it compares,** against go-ethereum v1.10.26's own source:
     - the fork blocks, chain id and terminal total difficulty;
     - the genesis fields;
     - all 8,893 allocation accounts and their balances;
     - the DAO refund contract and drain list.
   - **What it recomputes:** the genesis state root from Nethermind's allocation (0xd7f8974f…0544) and the
     genesis hash (0xd4e56740…8fa3).
   - **Result:** PASS_CF10, 30 checks (`run/cf10`).
   - **Attempt 1 failed** on one check: the tool only accepted address literals with a 0x prefix, and the refund
     contract is written without one. That attempt is kept in `dev/cf10-attempt1-address-prefix`.
   - **Not compared:** block rewards and difficulty-bomb delays, because they are not in the file. Frontier's
     5 ETH reward is exercised by the execution of blocks 1 to 131,071 itself.
   - **DAOForkSupport:** go-ethereum sets it to true, while the shipped file has `daoForkBlock` but no
     `daoForkSupport` key. Which way Nethermind applies the DAO rule is not shown here. It lies outside the
     pilot's blocks and is recorded as an open point for later runs.
2. **NC5 is redefined.** A 4 ETH reward cannot be expressed in this format.
   - **The change:** NC5 now uses the shipped chain specification with `config.homesteadBlock` moved from
     1,150,000 to 1, and nothing else changed. The file is D:\PPCR_C6B7D9_PILOT\chainspec\foundation-homestead-at-block-1.json,
     recorded in `run/cf10/ppcr_c6b7d9_pilot_variant.json`.
   - **Why block 1 must be rejected:** in the genuine archive 0, block 1's difficulty is 17,171,480,576, which is
     Frontier's rule. Homestead's rule (EIP-2) would require 16,349,396,992. A client that applies the configured
     fork schedule must therefore reject block 1 in header validation, leaving the head at 0.
   - **What it now tests:** header validation under the configured schedule, not execution. N4 still tests a
     rejection after execution (an invalid state root).
3. **The evaluator reads rejection reasons from each run's own output.** It reads stdout.txt and stderr.txt with
   line-level patterns, instead of the launcher's word counts. The patterns are case-insensitive:

   | Control | A line must show | Control run whose lines must not match |
   |---|---|---|
   | N1 | a checksum failure | C0 |
   | N2 | an untrusted accumulator | R1 |
   | N4 | an invalid state root | C0 |
   | N5 | an invalid difficulty | R1 |

   - **Why the change:** a harmless line in a control run, such as one naming the trusted accumulator file, can
     no longer block a confirmation. A stray word in a control run's output can no longer count as a reason
     either.
   - **Tests:** the test now has 21 cases (`run/evaluate-test`: PASS_EVALUATOR_TEST). Version 1 (19 cases) is
     kept in `dev/evaluate-test-v1-superseded`.
4. **The bundle is unpacked into a pilot folder.** Every Nethermind process runs with `DOTNET_BUNDLE_EXTRACT_BASE_DIR`
   set to the new folder D:\PPCR_C6B7D9_PILOT\dotnet-extract, so nothing lands in the user's temporary folder.
   The variable is set only in the pilot's own processes, and no system or user setting changes.
   - **Check:** after the first start, the unpacked files are compared with the bundle manifest's per-file
     SHA-256 values.

## New tools

| Tool | Purpose |
|---|---|
| ppcr_c6b7d9_pilot_download.py | The approved downloads (`run/download`: PASS_DOWNLOADED, 115,425,207 bytes) |
| ppcr_c6b7d9_pilot_bundle.py | Lists the bundle and extracts files from it. Lists and extracts .NET manifest resources. Nothing is executed |
| ppcr_c6b7d9_pilot_cf10.py | CF10 and the NC5 chain specification |

## What does not change

- the acceptance criteria for the positive runs;
- the expected heads of N1 to N4;
- the run order;
- the stop conditions;
- the claim that is sought, and its limits.
