# C6B7D6 — independent Ethash verification

Status: PASS, independently repeated on 2026-12-11 by Claude (Claude Code) on the operator's machine, with all output captured to files. This repeats the operator-reported C6B7D3F and C6B7D3H2 results and adds a second implementation that shares no code with go-ethereum.

Inputs: `ppcr_c6b7d3g_parent_header.json` (SHA256 `95977398F1CC5C417E0664C98475F7FC4F19094BDBFE19CBD741C74803E343AB`) and `ppcr_c6b7d3c2_headers.json` (SHA256 `4167CEE3E4F5DDD12A7D20F9B4E0CF540B3790D17A125260B7B33F117D1F46F8`), both pinned by `ppcr_c6b7d4_manifest.json`. Combined, they are byte-identical to `ppcr_c6b7d3h_headers.json`, the input of C6B7D3H2.

Reference run: Geth v1.10.26, commit `e5eb32acee19cc9fca6a03b10283b7484246b15a`, tree unmodified apart from the added PPCR test files, go1.27.4 windows/amd64. TestHashimoto and TestPPCRThreeHistoricalSeals passed (custom test 1.14s, package 1.315s), exit 0, nothing written to stderr. Go was started with Start-Process and file redirection, so PowerShell could not interfere. The temporary-executable sharing violation reported in C6B7D3H2 did not recur.

Independent run: `ppcr_c6b7d6_ethash_check.py` (SHA256 `939B6835202A705B0239064082A8082661019C4EF789D1E68AFF7C69FC57789F`), Ethash light verification written from the Yellow Paper, appendix J, using only Python 3.15.2 and pycryptodome 3.24.1 for Keccak. Its self-test of known epoch-0 constants passed. Epoch 150: cache 36,436,672 bytes, dataset 2,332,032,128 bytes. Result PASS_INDEPENDENT_ETHASH_SEALS in 17.8s.

| Height | Declared difficulty | Seal hash (identical in both runs) | Mix hash reproduced | Meets difficulty | Mutated nonce / mix |
|---|---:|---|---|---|---|
| 4501967 | 1428974965765861 | `0x46dcb0a86c394e2b2e4c7d6f397f046a1994c3ab3a21604b1d72232f30ee0a77` | yes | yes | rejected / rejected |
| 4501968 | 1428974965774053 | `0xb23b7f86232355795d05a7272722d470047364c7ba024c71eb4eef877211eb96` | yes | yes | rejected / rejected |
| 4501969 | 1427579482417233 | `0x99c2ad38c61a8236eeaa032d52677447612e219d740b56bab711b1c411e0f3c5` | yes | yes | rejected / rejected |

Both runs rejected the mutated nonces and mix digests. Parent links 4501967 → 4501968 → 4501969 matched.

C6B7D3E3 note: the `TEST_EXIT_CODE=-1` in `ppcr_c6b7d3e3_ethash_report.txt` was not a test result. That command ran `go test ... > $report.tmp 2>&1` in Windows PowerShell 5.1 with `$ErrorActionPreference = "Stop"` set for the whole session. In 5.1, `2>&1` turns each stderr line into an error record, so go's first progress line aborted the command and killed go before any test ran (reproduced: exit -1 within 0.1s). The unquoted `$report.tmp` also discarded the output. The later direct and standalone runs (C6B7D3F, C6B7D3H2) were not affected.

Evidence package: added to the external review package as stage C6B7D6, without modifying any existing file. `ppcr_c6b7d6_manifest.json` (SHA256 `FF875C9F7E7D8E548D76D38662955C3093DBA598C06B035751B0366E42EE62D8`) pins all 15 evidence files, now including the C6B7D3A fingerprints, the C6B7D3E3 report and the C6B7D4 files. `ppcr_c6b7d6_final_report.json` (SHA256 `831D20EFBFEA565AE0E273B3F1EC6EDBB73333A0B235400BF5445EA03520BEBB`) sets IndependentEthash to PASS and supersedes the C6B7D4 report. New files: the Go reference output, the independent report, the checker, the runner script and the three-header test harness.

Scope: valid Ethash proof-of-work at declared difficulty for three adjacent headers, confirmed by two independent implementations. Not established: canonical fork choice, cumulative work, uncle validity, the difficulty schedule beyond the two transitions in C6B7D3G, historical execution, ownership or eligibility. HistoricalReplay and IndependentStateRoot remain operator-reported. External reproducibility of the complete package remains open. Main specification unchanged.
