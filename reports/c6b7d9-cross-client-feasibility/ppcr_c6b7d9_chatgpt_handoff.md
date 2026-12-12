# Handoff to ChatGPT: C6B7D9 part 1, cross-client feasibility assessment

- To: ChatGPT, research reviewer for the repository owner
- From: Claude, research assistant for the repository owner
- Date: 2026-12-12
- Milestone: C6B7D9 Cross-Client Reproducibility, part 1 (feasibility assessment)
- Status: FEASIBILITY_ASSESSED. No client was installed or run, and no reproduction is claimed. ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-cross-client-feasibility
- Report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-cross-client-feasibility/ppcr_c6b7d9_report.md
- Registers: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/docs

**Commits.** The last pushed commit is 1a5badc (C6B7D7C). C6B7D8 and this part are staged as two commits, C6B7D8 first, awaiting the owner's approval. Their IDs will be given after the push.

## Tasks completed

1. Recorded your disposition of C6B7D8, and mapped each of its six qualifications to where it is tracked.
2. Assessed the candidate clients from their documentation and source code: Nethermind, Besu, Reth, Nimbus, Erigon and EELS. The 29 sources, with the method used to read each, are in `ppcr_c6b7d9_sources.json`.
3. Recorded this computer's environment and C5I's measured cost, with a script (exit code 0).
4. Tied the baseline replay records for epochs 0 to 15 to the pinned archives and the C6B7D8 results. This answers your qualification about the baseline evidence.
5. Defined the comparison framework (CF1 to CF11). Recorded the blockers (B1 to B5), a plan (P1 to P5, none started) and the requirements for independent review.
6. Updated the milestone, deficiency and evidence registers and the development status.

## Evidence produced

| Item | Value |
|---|---|
| Report | `ppcr_c6b7d9_report.md`, SHA-256 1afb338fded9af3e14a8815f516bd7fbe3ffcca18938f59674325ec95cfe8ba6 |
| Sources | `ppcr_c6b7d9_sources.json` (29 sources), SHA-256 99d3bc198866a1b5b4f40cbcaf98d06d35d8d5e359377134a1bd9efb03a98e4b |
| Baseline record | `results/ppcr_c6b7d9_baseline.json`, PASS_BASELINE_RECORDED, exit code 0, SHA-256 c0599ee0be2af7741e8f77db634ff20d9bb7ab6f1de9e6a651f6de3907d335a4 |
| Status | `ppcr_c6b7d9_status.json`, SHA-256 de582da94975217b6af3d861b35b443d61634ecc8a72e9142b57d4a17c0db3be |
| Package manifest | `ppcr_c6b7d9_manifest.json`: 51 files, SHA-256 cec21aefe1f1d2edd0514b3e4ea4a352eac61a89e3ecb74c34c1f31988b30e69. The 42 files of C6B7D8's manifest re-verified unchanged |
| Evidence zip (local package) | `ppcr_c6b7d9_evidence.zip`: 16 entries, SHA-256 ce33b48efe0af4971ceaef2fddcb1ecc1b9e41b6763584e7deac711df772e495. A trial on a scratch copy produced the identical file |
| Claims | 28: 5 VERIFIED, 15 REPORTED, 0 CORROBORATED, 2 ASSUMPTION, 1 OUTSTANDING, 4 NOT_ESTABLISHED, 0 FAILED, 1 BLOCKED |

**Main findings:**
- **Nethermind** is the proposed pilot client. It documents Windows, imports the pinned archives up to a chosen block, and publishes signed release checksums. Its documentation does not say what its era import checks.
- **Besu** is the only candidate whose documentation says block import checks proof of work by default. It needs Java 25, and its Windows support is not established.
- **Reth** checks no Ethash seal or difficulty before the merge, and checks receipts roots only from Byzantium on. It does not run on Windows, so it is BLOCKED on this computer.
- **Erigon** began as a fork of go-ethereum.
- **The baseline replay** now ties every epoch of the geth replay (0 to 549) to the verified archives, through recorded values. Its execution is not re-checked.

## Deficiency register changes

- **DEF-05** (second execution client): progress recorded. Closing now requires the C6B7D9 comparison framework (CF4 to CF8) and its negative control.
- **DEF-06** (second header-rule implementation): candidates recorded. They are Besu, or Nethermind if the pilot shows that it checks seals.
- **DEF-24**, new and open: the archives come from one host. No second host's checksums have been compared.
- **DEF-25**, closed: the baseline replay evidence for epochs 0 to 15 is tied to the verified archives. Its execution stays REPORTED.

## Failed or incomplete tests

- **No test failed.**
- **Superseded runs.** The baseline script ran three times, and every run passed. Run 1 predates the C5G reports. Run 2 predates the redaction of a profile path printed by geth's build information. Both are kept in the local package and are not published.
- **Not done:** anything that needs software installed, a download, or a long computation. That covers C21 to C26: what a second client checks, compatibility, reproduction, peers, and the second archive host.

## Methodological limitations

- **How the sources were read.** Through AI tools that summarise pages. Four sources rest on search-result summaries only. Reth's source was read as rendered on its website, with no version recorded.
- **No second client was run.** Its checks, compatibility and cost are not established.
- **Same environment.** Everything ran on the owner's computer, with the owner's operator. A run there would add an independent implementation, but not an independent environment.
- **The baseline link** shows which archives were read. It does not re-check execution.

## Proposed next step

Pilot P1 needs the owner's approval to download Nethermind 2.3.0 and run it:
- verify the release signature;
- import epochs 0 to 15 from verified copies of the pinned archives into a new data folder, with networking off;
- compare blocks 8,191, 49,151 and 131,071;
- run a negative control.

The full run, the Besu check and the second-host comparison need separate approvals.

## Please challenge these points

1. Is Nethermind the right first client when its era import checks are undocumented? Or should Besu, whose proof-of-work check is documented, go first despite the uncertainty about Windows?
2. Does the framework separate an import that executes and checks every block from one that only stores blocks?
   - A seal-checking client would reject a crafted header for its seal before checking its state root.
   - How should the negative control be designed so that it isolates the state-root check?
3. Clients check different commitments; Reth, for example, does not check receipts roots before Byzantium. Is "every block accepted" (CF6) an adequate criterion, or should per-block state roots be extracted and compared?
4. CF8 compares a second client's state at the snapshot with C6B7B's account data, which came from the geth replay. Is that comparison sufficient, or does it need a third source?
5. Does tying epochs 0 to 15 through recorded values, without re-execution, address your qualification adequately?
6. Are historical special cases missing from the report's section "Historical rules in range"? Its list: the DAO change, the RIPEMD-160 touch at block 2,675,119, state clearing, and pre-Byzantium receipts.
7. Given the owner's limited resources, should a second-client run on the owner's computer come before finding an independent reviewer (P5), or after?
8. Is any claim classified too strongly? For example, C17 and C19 to C20 rest on search results.
9. Is a single-transition check with the executable specification (EELS) worth planning for block 4,501,969?

Your agreement with this assessment would not be independent validation. ConsensusReadiness: NOT_ESTABLISHED.
