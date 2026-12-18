# PPCR milestone register and roadmap status

Updated: 2026-12-18

This register is the consolidated roadmap status report that the owner's research directive of 2026-12-12 asks for. It lists the completed, outstanding and blocked milestones.

Claims use the directive's classifications: VERIFIED, REPORTED, CORROBORATED, ASSUMPTION, OUTSTANDING, NOT_ESTABLISHED, FAILED and BLOCKED. VERIFIED means checked by published code on the owner's computer. No milestone has had independent human review or third-party reproduction.

**Repository state on 2026-12-12, before these updates:**
- `validation/c6b7d2c6` was at 1a5badc (C6B7D7C), with no later commits.
- `main` was at 2ae03ee.
- C6B7D8 is added by the commit that adds `reports/c6b7d8-historical-consensus-assurance/`.
- C6B7D9 part 1 is added by the next commit, which adds `reports/c6b7d9-cross-client-feasibility/`.
- C6B7D9 pilot P1 was added by 6c435c0, which adds `reports/c6b7d9-pilot-p1-nethermind/`.
- The C6B7D9 P1 review addendum is added by the commit after 6c435c0, which adds `reports/c6b7d9-p1-review-addendum/`.
- C6B7D9 pilot P1B was added by e49a5fa, which adds `reports/c6b7d9-pilot-p1b-nethermind/`.
- The C6B7D9 P1B review addendum was added by 030a1cf, which adds `reports/c6b7d9-p1b-review-addendum/`.
- The C6B7D9 RF4 plan revision R1 was added by e7c58bc, which adds `reports/c6b7d9-rf4-plan-revision-1/`.
- The C6B7D9 RF4 plan revision R2 was added by 922b777, which adds `reports/c6b7d9-rf4-plan-revision-2/`.
- The C6B7D9 RF4 plan revision R3 was added by f4b8042, which adds `reports/c6b7d9-rf4-plan-revision-3/`.
- The C6B7D9 RF4 plan revision R4 was added by 0bb1d3d, which adds `reports/c6b7d9-rf4-plan-revision-4/`.
- ChatGPT's review of R4, with clarifications CL-6 to CL-14, was added by 7ce4798, which adds `reports/c6b7d9-rf4-r4-review/`.
- RF4's tools (tool-v4) and the laptop's preparation were added by b1bb458, which adds `reports/c6b7d9-rf4-tool-v4/`.
- ChatGPT's review of those tools, with the corrected freeze 8, was added by 3f865a8, which adds `reports/c6b7d9-rf4-tool-v4-freeze-8/`.
- Freeze 8's tests and the dry run on the laptop were added by c3ca7f5, which adds `reports/c6b7d9-rf4-laptop-stage-3/`.
- ChatGPT's review of both, with the corrected freeze 9, was added by 7a07ced, which adds `reports/c6b7d9-rf4-tool-v4-freeze-9/`.
- Freeze 9's tests and dry run on the laptop were added by 4dfdf7e, which adds `reports/c6b7d9-rf4-laptop-stage-4/`.
- ChatGPT's review of both, with the corrected freeze 10, was added by f381400, which adds `reports/c6b7d9-rf4-tool-v4-freeze-10/`.
- Freeze 10's tests and dry run on the laptop were added by 18c45ab, which adds `reports/c6b7d9-rf4-laptop-stage-5/`.
- The client start check on the laptop, under the owner's approval AP4, was added by 9a5bbb9, which adds `reports/c6b7d9-rf4-laptop-stage-6/`.
- Tool-v4 freeze 12, with its tests and dry run on the laptop, was added by e9dc952, which adds `reports/c6b7d9-rf4-freeze-12-laptop-stage-7/`.
- The client start check with freeze 12, under the owner's second approval AP4, is added by the commit after e9dc952, which adds `reports/c6b7d9-rf4-laptop-stage-8/`.

## Completed milestones

Each milestone is complete within its documented scope.

| Milestone | Date | Scope | Classification of the main result | Evidence | Commit |
|---|---|---|---|---|---|
| Regression baseline | 2026-11-26 | Regression results | REPORTED | `reports/REGRESSION_BASELINE.md` | 86c483d |
| V21 validation | 2026-11-26 | Validation record | REPORTED | `reports/V21_VALIDATION.md` | 73f3abc |
| Historical validation | 2026-11-26 | Report index and evidence | REPORTED | `reports/historical-validation/` | 894e006 |
| V20.6 source fingerprints | 2026-11-26 | Source fingerprints | REPORTED | `reports/ppcr_v20_6_source_fingerprints.csv` | 3d0952e |
| Research checkpoint 2 (V23.7) | 2026-11-27 | Candidate classification (535 consistent, 50 quarantined); includes a Linux rerun of the V23.5 and V23.6 proof verifiers | REPORTED | `reports/research-checkpoint-2/` | d6dd0ec |
| Research checkpoint 3 (V24.0B3F8) | 2026-11-27 | Checkpoint record | REPORTED | `reports/research-checkpoint-3/` | 860da78 |
| V24.0C5I bounded historical replay | before 2026-12-04 | Blocks 0 to 4,501,968, executed by geth 1.17.10 from era1 archives, with a test engine that skips proof of work | REPORTED (contemporaneous logs); import-log gap reconciled in C6B7D7 | Owner's review package; reproducibility in C6B7D7 | not in the repository |
| C6B7B account-state validation | 2026-12-04 | Accounts at block 4,501,968 | REPORTED; stream digest VERIFIED in C6B7D7 | Owner's review package | not in the repository |
| C6B7C2C state-root reconstruction | 2026-12-04 | State root at block 4,501,968 from the account data | REPORTED; root recomputed and VERIFIED in the independent review | Owner's review package | not in the repository |
| C6B7D1 runtime classification | 2026-12-04 | 585 accounts whose runtime code equals the wallet code | REPORTED; enumeration VERIFIED in the independent review | Owner's review package | not in the repository |
| C6B7D2C6 environment validation and regressions | 2026-12-06 | Upstream EVM environment, upstream regression, tracer regression | REPORTED | `reports/c6b7d2c6-*.md` | dc02c2e, 65f7f42, e56c652 |
| C6B7D3 header corroboration | 2026-12-06 | Historical headers compared across providers | CORROBORATED | `reports/c6b7d3-historical-header-corroboration.md` | ad0370c |
| C6B7D3F, C6B7D3G, C6B7D3H2 | 2026-12-07 | Ethash seals and Byzantium difficulty transitions of three headers | REPORTED; seals VERIFIED again in C6B7D6 | `reports/c6b7d3f-*.md`, `c6b7d3g-*.md`, `c6b7d3h2-*.md` | ba06b1d, 0cd6c2c, 723613b |
| C6B7D3I scoped canonicality assessment | 2026-12-07 | Decision to proceed under stated canonicality assumptions | Scoped decision, partly superseded by C6B7D8 | `reports/c6b7d3i-canonicality-assessment.md` | 618b18f |
| C6B7D4 evidence integrity | 2026-12-07 | Integrity of the evidence files | REPORTED | Owner's review package | not in the repository |
| Independent review | 2026-12-11 | State root and enumeration recomputed with a second trie implementation; RPC cross-check. AI review, not third-party review | VERIFIED | `reports/independent-review-2026-12-11/` | 81f21fe |
| C6B7D6 limited Ethash verification | 2026-12-11 | Seals of blocks 4,501,967 to 4,501,969, with independent code and go-ethereum v1.10.26 | VERIFIED | `reports/c6b7d6-independent-ethash-verification.md` | ec22e40 |
| C6B7D7 reproducibility remediation | 2026-12-11 | Stream digest, import-log gap, geth binary, WalletLibrary code and storage at block 4,501,968, reproducibility bundle | VERIFIED; the import-log gap is reconciled retrospectively, and the logs stay as they are | `reports/c6b7d7-reproducibility-remediation/` | a706be5 |
| C6B7D7A geth release signature | 2026-12-11 | PGP signature of the geth 1.17.10 installer | VERIFIED | `reports/c6b7d7a-geth-signature-verification/` | a430491 |
| C6B7D7B evidence classification | 2026-12-11 | Contemporaneous and retrospective evidence; independence; open decisions | Documentation; no new claim | `reports/c6b7d7b-evidence-classification/` | 4669edd |
| C6B7D7C authorship attestation | 2026-12-11 | Authorship of the 14 placeholder commits | REPORTED (the owner's statement) | `reports/c6b7d7c-authorship-attestation/` | 1a5badc |
| C6B7D8 historical consensus assurance | 2026-12-12 | Proof of work and consensus rules of every header and uncle in blocks 0 to 4,505,599; epoch roots 0 to 549 matched to the Portal pre-merge accumulator; the archives C5I replayed identified as these archives | VERIFIED within scope; canonicality rests on ASSUMPTION A1. ChatGPT accepted it within its documented scope on 2026-12-12, with six qualifications. That is an AI assistant's review, not independent review | `reports/c6b7d8-historical-consensus-assurance/` | the commit that adds its folder |

The dates of C5I, C6B7B, C6B7C2C, C6B7D1 and C6B7D4 come from their evidence files in the owner's review package. The repository does not hold those files.

## Outstanding milestones

| Milestone | Objective | What the assistants can prepare | What needs people or resources outside the project | Depends on | Status |
|---|---|---|---|---|---|
| C6B7D9 Cross-Client Reproducibility | Requirements for independent reproduction with another execution client | Part 1, done: client assessment, comparison framework, run plan, and the baseline replay records for epochs 0 to 15 tied to the verified archives (`reports/c6b7d9-cross-client-feasibility/`). Pilot P1, run on 2026-12-12 (`reports/c6b7d9-pilot-p1-nethermind/`): Nethermind 2.3.0 executed blocks 1 to 131,071 and agrees with geth at four checkpoints. The pilot ended with its isolation criterion FAILED, because the client contacted an IP-lookup service despite its offline settings; rejection controls N2 to N5 did not run. ChatGPT accepted the FAIL verdict on 2026-12-12 and required eight corrections, which are recorded with a revised isolation and reproducibility plan, pilot P1B (`reports/c6b7d9-p1-review-addendum/`). Pilot P1B, run on 2026-12-13 (`reports/c6b7d9-pilot-p1b-nethermind/`) on the owner's computer with every network adapter off: containment held (CONTAINED); C0 passed; N1, N2 and N4 were rejected as expected; N5 was rejected with its reason unconfirmed by the criterion fixed before the run, so P1BVerdict is PARTIAL; N3: an era import run without a trusted accumulator file accepted one tested header (block 8,191) whose proof of work is invalid, which is all that was tested (P1B review addendum, L4); N6 was rejected on its receipt root; RF1 to RF3 bounded DEF-28 on Windows. ChatGPT accepted the PARTIAL and CONTAINED verdicts on 2026-12-13 within their documented scope; its corrections L1 to L6 and the RF4 resource-assessment plan are recorded in `reports/c6b7d9-p1b-review-addendum/`. ChatGPT then accepted the addendum at its documented scope, and the RF4 plan on condition of a revision, made as R1 (`reports/c6b7d9-rf4-plan-revision-1/`) and, after ChatGPT's review of R1, refined as R2 (`reports/c6b7d9-rf4-plan-revision-2/`), which ChatGPT accepted at its research-design scope, and adapted as R3 to the owner's spare laptop (`reports/c6b7d9-rf4-plan-revision-3/`). ChatGPT's review of R3 asked for a targeted revision, made as R4 (`reports/c6b7d9-rf4-plan-revision-4/`). ChatGPT accepted R4's research design, subject to binding clarifications CL-6 to CL-14 (`reports/c6b7d9-rf4-r4-review/`). The owner approved R4 with that record, the laptop and the budget on 2026-12-15. RF4's tools are written and frozen, and the laptop is prepared and offline (`reports/c6b7d9-rf4-tool-v4/`). ChatGPT's review of the tools asked for corrections, made as freeze 8 (`reports/c6b7d9-rf4-tool-v4-freeze-8/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-3/`). ChatGPT accepted the dry run within its scope, and asked for targeted corrections, made as freeze 9 (`reports/c6b7d9-rf4-tool-v4-freeze-9/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-4/`). ChatGPT accepted both within their scope, with one issue to resolve first, made as freeze 10 (`reports/c6b7d9-rf4-tool-v4-freeze-10/`). Its tests and a dry run without a node passed on the offline laptop (`reports/c6b7d9-rf4-laptop-stage-5/`), and ChatGPT accepted both. The client start check passed there under the owner's approval AP4 (`reports/c6b7d9-rf4-laptop-stage-6/`). ChatGPT accepted it within its scope, and held AP5 until the client's unpacked files are checked (F10-01). Freeze 12 does that; those files match on the laptop, and its tests and a dry run without a node passed there (`reports/c6b7d9-rf4-freeze-12-laptop-stage-7/`). Under a new approval AP4, the client start check passed again with freeze 12 (`reports/c6b7d9-rf4-laptop-stage-8/`). Review of freeze 12 is outstanding: the owner goes on without ChatGPT's for the time being. Next: the preparation of session 1, and the owner's approval AP5 for it; the full run only after the gate G1 to G7 | The owner: a way to isolate the client (an outbound firewall rule, or a computer without outside access), and approval for any installation, large download or long computation | C6B7D8 | IN PROGRESS: part 1 complete; pilot P1 ended with PilotVerdict FAIL, accepted by ChatGPT with corrections; pilot P1B ran with ContainmentVerdict CONTAINED and P1BVerdict PARTIAL, accepted by ChatGPT within their scope; RF4's plan is revised (R1; R2, which ChatGPT accepted; R3, for the owner's spare laptop; R4, which ChatGPT accepted with clarifications CL-6 to CL-14) and approved by the owner; its tools are frozen and await review; no session has run (DEF-26, DEF-28, DEF-29, DEF-30) |
| C6C Historical Storage and Authorization Assurance | Expert assurance on storage integrity, authorization semantics and eligibility assumptions | The review brief | Qualified independent experts | DEF-01, DEF-02, DEF-13 | OUTSTANDING |
| C6D Evidence and Proof Specification Review | Requirements that any evidence-verification system would have to meet | A requirements document, illustrated only with synthetic examples in isolated test environments | Independent review of the requirements | C6C | OUTSTANDING |
| C7 Protocol Specification and Security Review | Prepare PPCR for assessment by protocol and security specialists | Review preparation: consensus compatibility, invariants, historical against current semantics, state transitions, consent, governance, economics, implementation risk, adversarial assumptions, activation | Ethereum protocol and security specialists, and client teams | C6C, C6D | OUTSTANDING |
| C8 Independent External Reproducibility | Make the research reviewable outside the owner's environment | Evidence inventory, versioned documentation, provenance and dependency records, reproduction requirements, expected outputs, limitations, open security questions, acceptance criteria, AI-assistance disclosure | Real independent human review, and reproduction in a separate environment | All of the above | OUTSTANDING |
| C9 EIP Research Submission Preparation (proposed addition) | Material for an informed governance discussion | Motivation, security considerations, alternatives, assumptions, compatibility, governance implications, evidence references, limitations | No readiness claim before C7 and C8 are met; no endorsement claimed without documented evidence | C7, C8 | OUTSTANDING |

## Blocked milestones

None at present.

Running Reth on the owner's computer is BLOCKED: Reth does not run on Windows, and WSL is not installed (C6B7D9, B3). C6B7D9 itself is not blocked, because other clients are available.

Running Nethermind 2.3.0 offline using only its own options is BLOCKED: it contacted an IP-lookup service despite `--Network.EnableExternalIpResolution false` and explicit external addresses (C6B7D9 pilot P1, DEF-26). Isolation from outside the client, which only the owner can set up, is the alternative. The P1B plan compares the options (`reports/c6b7d9-p1-review-addendum/`). P1B used one: the owner turned every network adapter off, and containment held for P1B's 12 runs (`reports/c6b7d9-pilot-p1b-nethermind/`). Why the client connects out is still unknown (DEF-29).

Work that needs people outside the project is OUTSTANDING, not BLOCKED. It becomes BLOCKED only if a needed party or resource is confirmed to be unavailable.

## Constraints on every milestone

- ConsensusReadiness: NOT_ESTABLISHED, until the required technical, security, reproducibility and governance assessments are actually complete.
- The library storage policy stays unresolved until qualified independent experts have reviewed it.
- No live network changes, no broadcast transactions, no operational recovery transactions, and no mechanism that bypasses account authorization.
- The owner approves every push. No history rewriting, no force-push, and no merge into `main` without explicit approval.
- ChatGPT and Claude are research assistants working for the owner. Their agreement is not independent human security approval.
