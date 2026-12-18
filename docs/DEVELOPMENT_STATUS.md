# PPCR Development Status

Updated: 2026-12-18

## Completed research milestones

- Historical inventory of candidate wallets (first pass: 284 candidates; superseded by the full-state enumeration below).
- Historical WalletLibrary bytecode analysis.
- Historical owner membership inventory reconciliation.
- Bounded authorization invariant testing.
- Python and Geth differential validation.
- Cross-provider corroboration of three block state roots.
- Historical WalletLibrary account inclusion and non-inclusion verification.
- Synthetic Merkle Patricia Trie storage proof tests.
- Bounded bulk replay of blocks 0 to 4,501,968 with upstream Geth 1.17.10 from era1 archives (C5I).
- Full-state enumeration at block 4,501,968 of accounts whose runtime code equals the wallet code (C6B7D1).
- Ethash seal verification of blocks 4,501,967 to 4,501,969 (C6B7D6).
- Independent recomputation of the state root at block 4,501,968 (independent review, 2026-12-11).
- Reproducibility remediation: stream digest defined and reproduced, import-log gap closed, Geth binary traced to the official build, WalletLibrary code and storage at block 4,501,968 verified, reproducibility bundle (C6B7D7).
- Geth installer signature verification (C6B7D7A), evidence classification and independence record (C6B7D7B), and the owner's authorship attestation (C6B7D7C).
- Historical consensus assurance: proof of work and consensus rules of every header and uncle in blocks 0 to 4,505,599, era1 epoch roots 0 to 549 matched to the Portal pre-merge accumulator (a trusted commitment), and the archives replayed by C5I identified as the archives verified (C6B7D8). ChatGPT accepted C6B7D8 within its documented scope; that is an AI assistant's review, not independent review.
- Cross-client feasibility assessment: candidate clients, comparison framework and run plan, with the baseline replay records for epochs 0 to 15 tied to the verified archives (C6B7D9 part 1).
- Cross-client pilot P1 (C6B7D9), 2026-12-12. Nethermind 2.3.0, an independently written client, imported blocks 1 to 131,071 from the verified archives. Its headers and state roots agree with geth's at four checkpoints, and proofs from its own state verify. The pilot ended with its isolation criterion FAILED: the client contacted an IP-lookup service despite its offline settings. Its rejection controls N2 to N5 did not run. ChatGPT accepted the FAIL verdict with eight corrections (P1 review addendum); the comparisons are scoped research evidence, not an offline reproduction.
- Cross-client pilot P1B (C6B7D9), 2026-12-13. Nethermind 2.3.0 ran P1's controls on the owner's computer with every network adapter off, and containment, checked from outside the client, held (CONTAINED). The positive control passed. The checksum, accumulator and state-root controls were rejected as expected. The difficulty control was rejected, but the criterion fixed before the run did not confirm its reason, so the verdict is PARTIAL. Without a trusted accumulator file, the era import accepted one tested block whose proof of work is invalid (one header and configuration only); it rejected an altered receipt. A restart adds 25 arena files of the configured size once (DEF-28, bounded on Windows). ChatGPT accepted the PARTIAL and CONTAINED verdicts within their documented scope on 2026-12-13. Its corrections, a new deficiency for the client's unexplained connection (DEF-29) and the RF4 resource-assessment plan are in the P1B review addendum. ChatGPT then accepted the addendum at its documented scope, and the RF4 plan on condition of a revision, which is made as R1 and, after ChatGPT's review of R1, refined as R2, which ChatGPT accepted at its research-design scope, and then adapted as R3 to the owner's spare laptop (not approved by the owner, not started).

## Candidate inventory

- Snapshot block: 4,501,968
- Exact runtime-code matches: 585
- Matches holding ETH: 175 (513,537.869434745980492533 ETH in total)
- Provisionally consistent: 535 (research checkpoint 2)
- Quarantined: 50 (research checkpoint 2)

The figures of 2026-11-26 (284 candidates: 260 consistent, 24 quarantined) are superseded.

## Remaining validation

- Full cryptographic wallet storage proof verification.
- Historical authorization equivalence.
- Deterministic recovery eligibility.
- Consensus implementation validation.
- Independent security review.
- Cross-client testing (C6B7D9): pilot P1 failed its isolation criterion; pilot P1B ran the rejection controls under containment (P1BVerdict PARTIAL). The owner approved RF4's plan (R4, with clarifications CL-6 to CL-14), its environment (the owner's spare laptop, also intended for P2) and its budget on 2026-12-15: a bounded import to at most block 1,925,119, for exploratory estimates of P2's disk, memory and time, not upper bounds. Its tools (tool-v4) are written and frozen, and the laptop is prepared and offline (`reports/c6b7d9-rf4-tool-v4/`). Nethermind has not run there. ChatGPT's review of the tools asked for corrections, made as freeze 8 (`reports/c6b7d9-rf4-tool-v4-freeze-8/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-3/`). ChatGPT accepted the dry run within its scope, and asked for targeted corrections, made as freeze 9 (`reports/c6b7d9-rf4-tool-v4-freeze-9/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-4/`). ChatGPT accepted both within their scope, with one issue to resolve first, made as freeze 10 (`reports/c6b7d9-rf4-tool-v4-freeze-10/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-5/`), and ChatGPT accepted both. The client start check passed there under the owner's approval AP4 (`reports/c6b7d9-rf4-laptop-stage-6/`). ChatGPT accepted it within its scope, and held AP5 until the client's unpacked files are checked (F10-01). Freeze 12 does that; those files match on the laptop, and its tests and a dry run without a node passed there (`reports/c6b7d9-rf4-freeze-12-laptop-stage-7/`). Under a new approval AP4, the client start check passed again with freeze 12 (`reports/c6b7d9-rf4-laptop-stage-8/`). Review of freeze 12 is outstanding: the owner goes on without ChatGPT's for the time being. Next: the preparation of session 1, and the owner's approval AP5 for it, and the full run only after the gate G1 to G7 (DEF-26, DEF-28, DEF-29, DEF-30).
- A second, independently written check of the header rules and proof of work over the full range.
- Third-party reproduction of the replay and the state root.
- Independent anchoring of history: blocks 0 to 4,505,599 match the Portal pre-merge accumulator (C6B7D8), but the accumulator is a trusted commitment that has not been derived independently, and blocks after 4,505,599 are not checked.
- Population completeness (585 exact matches against the commonly cited 587).
- Control-flow proof of the wallet code.
- Restoration specification: storage choice and fork timestamp (the code and code hash are now verified).

## Registers

- Milestone register and roadmap status: `docs/MILESTONE_REGISTER.md`
- Deficiency register: `docs/DEFICIENCY_REGISTER.md`
- Evidence index: `docs/EVIDENCE_INDEX.md`

## Research limitations

The project remains experimental.
Synthetic execution tests do not establish historical
authorization equivalence.

Cross-provider state root agreement does not independently
establish consensus canonicality.

No final recovery eligibility determination has been made.

ConsensusReadiness: NOT_ESTABLISHED.

No independent human review or third-party reproduction has taken place. ChatGPT and Claude are research assistants working for the repository owner; their review is not independent validation.

A valid, anchored history does not establish authorization, eligibility or the safety of restoring code. The library storage policy remains unresolved pending qualified independent security review.
