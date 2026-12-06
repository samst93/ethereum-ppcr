# C6B7D2C6-H2B/H2C — upstream tracer regression

Date: 2026-12-06. Status: upstream tracer package passed on direct rerun, according to operator-provided evidence.

## H2B

Command: `go test ./eth/tracers/internal/tracetest -count=1 -v` (PowerShell output pipeline).

Uploaded report `ppcr_c6b7d2c6h2b_report.txt` records passing legacy, native, native-with-log and flat delegation tracing cases, including parent-value handling. The package summary reads `PASS` and `ok github.com/ethereum/go-ethereum/eth/tracers/internal/tracetest 1.176s`, but the appended shell exit code is 1. The discrepancy is retained, not silently corrected; its cause is unknown.

## H2C

Direct command without output pipeline: `go test ./eth/tracers/internal/tracetest -count=1`.

Operator console reports `ok github.com/ethereum/go-ethereum/eth/tracers/internal/tracetest 1.831s`, `DIRECT_TEST_EXIT_CODE=0`, and `C6B7D2C6H2C_PASS`.

## Limitations

This documents general upstream regression evidence, not independently reproduced tests or a dedicated historical Byzantium delegation matrix. It does not establish historical state execution, canonicality, ownership, eligibility, cross-client correctness or consensus validation. Original logs retained offline. Main specification unchanged.
