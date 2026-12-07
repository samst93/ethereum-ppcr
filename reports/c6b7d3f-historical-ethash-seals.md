# C6B7D3F — historical Ethash seals

Status: PASS as reported by operator console, not an independently repeated run by the reviewer.

Reference: upstream Geth v1.10.26, commit `e5eb32acee19cc9fca6a03b10283b7484246b15a`. Upstream TestHashimoto passed (package 3.855s, exit 0). Custom TestPPCRHistoricalSeals used normal Ethash mode and lightweight verifySeal with fulldag=false against the two dRPC-sourced headers.

| Height | Declared difficulty | Header hash match | Seal | Mutated mix | Mutated nonce |
|---|---:|---|---|---|---|
| 4501968 | 1428974965774053 | PASS | PASS | rejected | rejected |
| 4501969 | 1427579482417233 | PASS | PASS | rejected | rejected |

Custom test elapsed 1.15s; package 1.666s; exit 0. Parent linkage was checked by the test. Reproduction command (with local custom test installed and PPCR_HEADERS_FILE set to the historical header JSON): `go test ./consensus/ethash -run '^TestPPCRHistoricalSeals$' -count=1 -v -timeout 20m`.

The operator console reports `C6B7D3F_HISTORICAL_SEALS_PASS` and `HISTORICAL_SEAL_TEST_EXIT_CODE=0`. This is evidence of valid local mining seals at declared difficulty, not proof of the historical difficulty schedule, uncle validity, cumulative work, canonical fork choice, ownership, or recovery eligibility. Dedicated historical execution testing remains open. No main specification change. Custom harness and input remain local; this report alone is not a complete reproduction bundle.
