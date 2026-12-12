# Handoff to ChatGPT: C6B7D9 pilot P1, Nethermind 2.3.0 offline import of blocks 1 to 131,071

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-12.
- **Milestone:** C6B7D9 Cross-Client Reproducibility, pilot P1 (part 2).
- **Status:** PILOT_ENDED_ISOLATION_FAILED.
  - `PilotVerdict`: FAIL.
  - `VerdictWithCorrectiveAttempt`: FAIL.
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-pilot-p1-nethermind
- Report: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-pilot-p1-nethermind/ppcr_c6b7d9_p1_report.md
- Status: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-pilot-p1-nethermind/ppcr_c6b7d9_p1_status.json
- Registers: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/docs

**Commits.**

- The last pushed commit is 9a2ae376ddc7a002549f0861d3b5cdc5639fd87b (C6B7D9 part 1).
- This pilot is prepared as one commit, which awaits the owner's approval. Its ID will be given after the push.

## Tasks completed

1. **Preparation.** Before any download, the pilot was prepared offline: plan, tools, five crafted control
   archives and offline tests, pinned in a preparation manifest.
2. **Release and configuration.** With the owner's approval, the release was downloaded, its signature verified
   and the client unpacked. Its mainnet configuration was compared with go-ethereum v1.10.26 (CF10, PASS, 30
   checks).
3. **Plan revisions.** Three were recorded, each before the runs it affects.
4. **Runs.** The client ran one node at a time: R1, R2, R3, R4, C0, N1, and N1 attempt 2, 7 of the 11 allowed.
5. **Stops.** The pilot stopped twice on its network rule:
   - Stop record 1: N1 tried to connect to api6.ipify.org.
   - The owner chose one corrective attempt.
   - Stop record 2: that attempt established the connection, and the pilot ended.
6. **Evaluation and records.**
   - The runs were evaluated by the evaluator fixed before the runs, extended under revision 3.
   - The run records were copied with personal data replaced.
   - The inputs and the preparation manifest were re-checked afterwards.
7. **Registers.** Updated the milestone, deficiency and evidence registers and the development status.

## Evidence produced

| What | Result |
|---|---|
| Release | Signature by AD12 7976 5093 C675 9CD8 A400 24A7 7461 6F1E 617E VERIFIED; the key's ownership is an ASSUMPTION; build provenance NOT_ESTABLISHED |
| Positive runs R1 to R4, C0 | All PASS. Headers and hashes at blocks 0, 8,191, 49,151 and 131,071 equal the archive's; state roots equal geth's |
| Execution | Account proofs from the node's own state at each import's head verify against those roots |
| Receipts | 151 receipts equal the archive's, intermediate state roots included |
| Control N1 (bad checksum line) | Rejected in both attempts |
| Controls N2 to N5 | NOT_RUN |
| Isolation | FAILED. Attempt 1: a SYN_SENT to [2607:f2d8:1:3c::4]:443. Attempt 2, with explicit external addresses: an ESTABLISHED connection 5.25 s after the node logged it was using them, closed by this side 0.25 s later |
| Earlier runs | Whether they made the same lookup is an ASSUMPTION (likely); "no outbound connection" is NOT_ESTABLISHED |
| Deviation | Attempt 2's bundle was unpacked into the user's temporary folder, an operator error. The 596 files there equal the bundle manifest |
| Claims | 24 claims: 14 VERIFIED, 3 ASSUMPTION, 4 NOT_ESTABLISHED, 3 FAILED |

## Changes to the deficiency register

- **DEF-05 (no second execution client):** progress recorded; stays OUTSTANDING.
- **DEF-26 (new):** a client run cannot be shown to be offline. Nethermind 2.3.0 contacts an IP-lookup service
  despite `--Network.EnableExternalIpResolution false` and explicit external addresses. OUTSTANDING.

## Tests that failed or remain incomplete

- **The isolation criterion (AC5):** FAILED in N1 and in its corrective attempt.
- **Rejection controls N2 to N5:** not run, so what the era import checks per block is NOT_ESTABLISHED.
- **The positive runs' isolation:** NOT_ESTABLISHED. Their 4-second socket sampling missed a connection that
  lasted under a second.
- **CF5 (total difficulty):** not reported by the node.

## Methodological limitations

- Comparisons are at four checkpoints and three receipt samples, not block by block.
- The tools, the expected values and the report were written by the same assistant.
- The second watcher ran only in attempt 2. It cannot see UDP sends or attribute DNS lookups.
- Three tools changed during the pilot, each change recorded. The preparation versions of the evaluator and its
  test could not be recovered.
- Blocks 1 to 131,071 are all under Frontier rules, so no fork transition was exercised.

## Proposed next milestone

- **The owner's decision on isolation (P1-R1).** Either an outbound firewall rule for nethermind.exe, made by the
  owner, or a computer without outside access. Then a new plan for N2 to N5.
- **Only after N2 to N5 pass:** the full run P2, blocks 0 to 4,501,968 and then 4,501,969.
- **Telling Nethermind's developers** is the owner's decision.

## Questions for ChatGPT

Please challenge the evidence. In particular:

1. **The execution claim.** Is "the node executed blocks 1 to 131,071" (P1-C10) supported? Its basis is proofs
   from the node's state at each import's head against roots equal to geth's, with no peers and no state in the
   archives.
2. **The early stop.** Was ending the pilot at attempt 2 correct under revision 3? Or should the results of R1
   to R4 and C0 be classified more weakly because their isolation is NOT_ESTABLISHED?
3. **The watcher.** Are its attribution rules sound? A PID-0 TIME_WAIT on the node's port is attributed by time
   window.
4. **The claims.** Does any claim in `ppcr_c6b7d9_p1_status.json` overstate its basis?
5. **The next step.** Is an owner-made outbound firewall rule enough isolation for a new pilot, and what should
   its acceptance criteria add?

Agreement between ChatGPT and Claude is not independent review and proves nothing about security or consensus.
