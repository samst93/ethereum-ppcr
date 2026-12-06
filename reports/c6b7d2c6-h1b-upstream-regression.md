# C6B7D2C6-H1B — upstream regression results

Status: PASS (reported package outcomes; uploaded log reviewed on 2026-12-06).

Command: `go test ./core/vm ./core/vm/runtime -count=1 -v`

Operator-reported upstream checkout: `1df30b18d9ed35ee9d28ffd4648442c2204554ad`.

| Package | Result | Reported elapsed time |
| --- | --- | --- |
| core/vm | PASS | 23.169s |
| core/vm/runtime | PASS | 0.750s |

Uploaded log inspection: 2,729 PASS markers (including tests and subtests), zero FAIL markers, two SKIP markers. Skipped tests: TestWriteExpectedValues and TestEip2929Cases. Both package summaries report ok.

Evidence file: `ppcr_c6b7d2c6h1b_report.txt`. SHA256 of uploaded bytes: `ebdc9f7526f34e1823cde01941de0ae18284834095118e7de45a6681b9aa886d`. Log contains 5,523 lines. The raw log is retained separately, not committed here. The captured file does not include the shell exit-code marker; the two package summaries establish the reported package outcomes.

These results are general upstream regression evidence, not independently rerun tests, cross-client validation, historical state execution evidence, or proof of recovery eligibility. Historical canonicality, ownership, proofs, consensus validation and external reproducibility remain open. Main specification unchanged.
