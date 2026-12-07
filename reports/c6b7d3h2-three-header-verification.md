# C6B7D3H2 — three-header Ethash verification

Status: PASS on operator-reported standalone execution. Reviewer has not independently rerun the executable.

Reference: Geth v1.10.26, commit e5eb32acee19cc9fca6a03b10283b7484246b15a. The extended local harness TestPPCRThreeHistoricalSeals checked header hashes and normal-mode lightweight Ethash seals at heights 4501967, 4501968 and 4501969. All three seals passed; all three mutated mix digests and all three mutated nonces were rejected. Dataset preparation separately reported two matching parent links. Earlier difficulty arithmetic covered the two child transitions.

Initial go test invocation reported test PASS but process exit 1 due to a Windows temporary executable unlink sharing violation. Standalone compilation with go test -c succeeded (exit 0); direct execution succeeded (exit 0), test duration 1.15s. Operator marker C6B7D3H2_CLEAN_PASS.

Operator-reported SHA256 of ppcr_ethash_reference_test.exe: `714FBD6D3187E7F6218973EE559D672F8CA80B4895E2221AA4B160D99A50DA4D`.

Input: ppcr_c6b7d3h_headers.json. Local harness: consensus/ethash/ppcr_three_header_test.go. Reproduction requires these local artifacts and pinned reference source. Command: `go test -c -o ppcr_ethash_reference_test.exe ./consensus/ethash`, then set PPCR_HEADERS_FILE to the input JSON and run the executable with `-test.run=^TestPPCRThreeHistoricalSeals$ -test.v -test.count=1 -test.timeout=20m`.

Scope: three valid consecutive header seals at declared difficulty, local linkage, and negative controls. External explorer/RPC corroboration is not independent trustless fork-choice authentication. No full cumulative-work chain verification, uncle validation, transaction execution proof, ownership or eligibility certification is claimed. Dedicated historical execution and full external reproducibility remain open. Main specification unchanged.
