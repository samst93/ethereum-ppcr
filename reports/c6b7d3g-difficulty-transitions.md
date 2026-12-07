# C6B7D3G — Byzantium difficulty transitions

PASS: independent Python arithmetic on operator-uploaded dRPC header JSON for heights 4501967–4501969. Both parent-hash string comparisons matched. Parent difficulty at 4501967: 1428974965765861. Both parents report the empty uncle-list hash.

| Child height | Timestamp delta | Adjustment | Bomb | Computed difficulty | Declared difficulty |
|---|---:|---:|---:|---:|---:|
| 4501968 | 17 | 0 | 8192 | 1428974965774053 | 1428974965774053 |
| 4501969 | 34 | -2 | 8192 | 1427579482417233 | 1427579482417233 |

Calculation: adjustment=max((1 if parent uncle hash is empty else 2)-delta//9,-99); bomb=2**((child_height-3000000)//100000-2) for these heights; difficulty=max(131072,parent_difficulty+(parent_difficulty//2048)*adjustment)+bomb. Both match exactly. This is a local EIP-100/EIP-649 arithmetic check, not full header validation. The newly supplied 4501967 parent hash was compared as a string, not independently reconstructed or seal-verified in this step. Earlier operator seal checks covered 4501968 and 4501969 only. No independent full-chain fork-choice authentication, uncle validity, transaction execution, ownership or eligibility claim. Main specification unchanged.
