# PPCR C6B7D2C6 — upstream EVM environment validation

Status as of 2026-12-06: environment smoke tests and H preflight passed according to operator-provided console evidence. This is a research checkpoint, not a recovery eligibility determination.

## Provenance

- Upstream: https://github.com/ethereum/go-ethereum
- Tag: v1.17.10
- Reported checkout commit: `1df30b18d9ed35ee9d28ffd4648442c2204554ad`
- Operator reported a clean source tree and successful `go build -trimpath -o <output>/evm.exe ./cmd/evm`.
- EVM version: `1.17.10-stable-1df30b18`
- EVM binary SHA256: `5e579cc5bf69b872be6330ed8e7df7b93965c32c71eeb5c370dcfa6b6502ba4e`
- Synthetic Byzantium prestate SHA256: `383bc0c7d4fcc02518a3cdbd04e17216781c1c5b1d6384e3f0de6951c32d8a7c`

## Reported runtime checks

| Test | Observed result |
| --- | --- |
| Basic synthetic return | 42; gas used 18 |
| Byzantium RETURNDATASIZE | 0 |
| Default modern SHL | 2 |
| Byzantium SHL | invalid opcode: SHL |

The last test returned process exit code 0 despite an execution error. Trace result errors must be inspected separately from process status.

## Scope and limitations

The prestate is synthetic, with early forks through Byzantium enabled at block zero, empty allocation and gas limit 10,000,000. No actual historical state is reproduced by these checks. This document records operator-reported outcomes, not an independently rerun test or binary attestation. The standalone executable is from the same client family as the replay client; it is not cross-client validation. Historical execution semantics, canonicality, ownership, recovery eligibility, consensus validation and external reproducibility remain open. No raw account inventories, private information, recovery scripts or database contents are included.

Next: generic synthetic delegation controls and documented review of results. Keep the existing specification and main branch unchanged pending review.
