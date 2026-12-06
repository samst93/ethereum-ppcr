# C6B7D3 — historical header corroboration

Status: external corroboration and cryptographic header reconstruction PASS, 2026-12-06. Full trustless canonicality not established.

Operator-provided explorer screenshots from Etherscan and Blockscout corroborate historical metadata; Blockscout screenshots corroborate both block hashes and their parent linkage. Operator-provided JSON retrieved from https://eth.drpc.org contains both historical block headers. Uploaded file `ppcr_c6b7d3c2_headers.json` SHA256: `4167cee3e4f5ddd12a7d20f9b4e0cf540b3790d17a125260b7b33f117d1f46f8`.

| Height | Recomputed hash | State root | RLP bytes |
| --- | --- | --- | --- |
| 4501968 | `0xfa31f3dc57eddd5e481406b66b92d0968a6cec8f27bb459db9b8e97a5731ac91` | `0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b` | 526 |
| 4501969 | `0x894f3aac1c8a0c9b05d2cbe6c0c9af907ca44a1c96aeda69a0ec064b9a74b790` | `0xbbe30a4416aa0f5ddc3d61e56b670565f6174513df3fb24525f7e2a5a7da9e1b` | 525 |

Both hashes were independently recomputed from the uploaded data using a small Python RLP encoder and OpenSSL `dgst -keccak-256 -binary`. Parent linkage also checked and matched. Reproduce by RLP encoding the following ordered fields: parentHash, sha3Uncles, miner, stateRoot, transactionsRoot, receiptsRoot, logsBloom, difficulty, number, gasLimit, gasUsed, timestamp, extraData, mixHash, nonce. Encode numeric fields as minimal unsigned big-endian byte strings (zero as empty); decode all other fields as raw hex bytes. Hash the resulting RLP list with Ethereum Keccak-256, not NIST SHA3-256. Compare with the reported block hashes.

The pre-event root matches the previously reported C6B7C2C reconstruction. These checks authenticate the header contents relative to externally corroborated hashes; they do not independently establish canonical fork choice, Ethash seal validity, transaction/receipt trie contents, or historical contract execution semantics. Dedicated historical execution tests remain open; pinned fixture discovery returned no matching files. No ownership, recovery eligibility or consensus validation claim is made. Raw evidence retained offline. Main specification unchanged.
