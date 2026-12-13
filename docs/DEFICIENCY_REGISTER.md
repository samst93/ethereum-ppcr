# PPCR deficiency register

Updated: 2026-12-12

This register lists every known deficiency, open or closed. IDs are stable, and closed items stay listed. The register was created at C6B7D8 from:

- the outstanding items of the C6B7D7C final report;
- the "Remaining validation" list of the development status document;
- the findings of C6B7D8.

C6B7D9 part 1 updated DEF-05 and DEF-06, added DEF-24, and closed DEF-25. C6B7D9 pilot P1 updated DEF-05 and added DEF-26. Its review addendum added DEF-27 and DEF-28, and kept DEF-05 and DEF-26 OUTSTANDING.

Classifications follow the owner's directive: VERIFIED, REPORTED, CORROBORATED, ASSUMPTION, OUTSTANDING, NOT_ESTABLISHED, FAILED and BLOCKED.

The assistants (ChatGPT and Claude) can prepare work toward closing an item. They cannot close an item that requires independent human review, and their agreement does not close anything.

## Open

| ID | Deficiency | Status | Recorded in | Closing criteria | Who can close it | Stage |
|---|---|---|---|---|---|---|
| DEF-01 | The storage of the 585 wallets (owners, required confirmations, daily limits, pending operations) is not verified against their storage roots | OUTSTANDING | Development status; C6B7D7B | Storage of every candidate wallet verified against its storage root under the authenticated state root at block 4,501,968, by published code, and reviewed | The project prepares; qualified independent reviewers confirm | C6C |
| DEF-02 | Historical authorization equivalence: the control flow of the 925-byte wallet code is not proved | OUTSTANDING | Development status; C6B7D7B | A control-flow proof of the wallet code, and an authorization model reviewed by qualified experts | Qualified independent experts | C6C, C6D |
| DEF-03 | Recovery eligibility is not determined | NOT_ESTABLISHED | Development status | An eligibility method approved through independent review. The assistants do not determine eligibility; historical balance, matching code and recorded ownership are not enough | Qualified independent experts | C6C, C7 |
| DEF-04 | Full historical canonicality | OUTSTANDING | C6B7D3I; C6B7D7B | DEF-07 closed, and a reviewed argument for canonical fork choice. Progress so far: C6B7D8 verified proof of work and the consensus rules for blocks 0 to 4,505,599, and anchored them to the Portal accumulator as a trusted commitment | The project, then independent review | C6B7D9, C8 |
| DEF-05 | No second execution client | OUTSTANDING | C6B7D7B | Blocks 1 to 4,501,968 executed by an independently developed client, meeting the C6B7D9 comparison framework (CF4 to CF8) and rejecting its negative control. Progress: C6B7D9 part 1 assessed the candidates. In pilot P1, Nethermind 2.3.0 executed blocks 1 to 131,071 and agrees with geth at four checkpoints. Its isolation FAILED (DEF-26), and the rejection controls N2 to N5 did not run | The project, with the owner's approval for software and computing time | C6B7D9 |
| DEF-06 | The header rules and proof of work over the full range rest on one implementation (go-ethereum v1.10.26) | OUTSTANDING | C6B7D8 | Headers checked by independently written code, over the full range or a documented sample that includes every fork boundary. Candidates (C6B7D9 part 1): Besu's block import, which checks proof of work by default, or Nethermind if the pilot shows that it checks seals | The project | C6B7D9 |
| DEF-07 | The Portal pre-merge accumulator has not been derived independently | OUTSTANDING | C6B7D8 | The accumulator, or at least epochs 0 to 549, derived from headers obtained independently of the Nimbus archives and compared with the published root | An independent third party, or the project with another data source | C6B7D9, C8 |
| DEF-08 | No third-party reproduction | NOT_ESTABLISHED | C6B7D7B | An independent party reproduces the replay, the state root and C6B7D8 in its own environment and publishes the results | An independent third party | C8 |
| DEF-09 | No independent computing environment | NOT_ESTABLISHED | C6B7D7B | The checks are rerun on hardware and software outside the owner's control | An independent third party | C8 |
| DEF-10 | No independent human security review | NOT_ESTABLISHED | C6B7D7B | Review by qualified independent protocol and security experts, with their findings published | Qualified independent experts | C7, C8 |
| DEF-11 | Population completeness: 585 exact matches against the commonly cited 587, and dependents whose code differs | OUTSTANDING | Development status; C6B7D7B | The difference explained with evidence | The project | C6C |
| DEF-12 | Signed records: no commit or tag is signed | OUTSTANDING | C6B7D7B | The owner signs commits or tags, or publishes signed checksums, with a published key | The owner | C8 |
| DEF-13 | Library storage policy: which storage, if any, a restoration would use | OUTSTANDING; decision kept UNRESOLVED | C6B7D7 | A decision by qualified independent protocol and security review. It must not be chosen from the authenticated historical storage alone | Qualified independent experts and the owner | C6C, C7 |
| DEF-14 | Restoration specification: storage choice and fork timestamp | OUTSTANDING | Development status | Depends on DEF-13 and on C7 | Independent review, then the owner | C7 |
| DEF-15 | Consensus implementation validation of the proposed change | OUTSTANDING | Development status | The change implemented and tested by client teams | Client teams | C7 |
| DEF-24 | The 550 era1 archives come from one host (Nimbus); no second host's checksums have been compared with the pins | OUTSTANDING | C6B7D9 part 1 | The pins compared with checksums published by a second host, such as ethpandaops, making the archive identity CORROBORATED | The project, with the owner's approval of the download | C6B7D9 |
| DEF-26 | A client run cannot be shown to be offline. Nethermind 2.3.0 connected to an IP-lookup service (api6.ipify.org) despite `--Network.EnableExternalIpResolution false` and explicit external addresses; the positive runs' 4-second socket sampling could not have seen such a connection | OUTSTANDING | C6B7D9 pilot P1 | Runs isolated by means outside the client (an outbound firewall rule made by the owner, or a computer without outside access), with a fast network watcher showing no outside connection; or the cause found and an option shown to stop it | The owner (isolation), then the project | C6B7D9 |
| DEF-27 | The preparation versions of two P1 tools were not kept and could not be recovered: the evaluator `ppcr_c6b7d9_pilot_evaluate.py` (pinned c478ae13...) and its test `ppcr_c6b7d9_pilot_evaluate_test.py` (pinned 09628b34...). No node run depends on them, but the evaluator test's results at preparation cannot be regenerated from a kept tool | OUTSTANDING | C6B7D9 P1 review addendum (K6) | The files found with their pinned hashes. If they are not found, the gap stays recorded, and later pilots keep every tool version before use (P1B rule T1) | The project | C6B7D9 |
| DEF-28 | Unexplained growth of Nethermind's data folder: from 2,450,286,008 to 29,141,028,492 bytes during a 41-second restart with no import (R4), as 25 arena files of 1,073,741,824 bytes each, the default `--FlatDb.ArenaFileSizeBytes`. No disk budget for a full run can be set until it is explained or bounded | OUTSTANDING (resource planning) | C6B7D9 P1 review addendum (K8) | The growth explained or bounded by measurement (P1B's RF1 to RF3), and P2's disk budget set from it | The project, with the owner's approval for the disk use | C6B7D9 |

## Closed

| ID | Deficiency | How it was closed | Classification | Stage |
|---|---|---|---|---|
| DEF-16 | C6B7D7's inputs manifest records the era1 archives as blocks 0 to 4,505,855; they hold blocks 0 to 4,505,599 | A correction record in the C6B7D8 final report; the pinned file is unchanged | VERIFIED (range read from the archives) | C6B7D8 |
| DEF-17 | The C6B7B account stream digest was not defined | Defined from C6B7B's own code and reproduced with independent code | VERIFIED | C6B7D7 |
| DEF-18 | Blocks 2,449,613 to 2,449,622 are absent from the C5I import logs | Reconciled retrospectively: the replay's database holds each block's post-state, matching Tenderly and dRPC. The contemporaneous logs remain as they are | VERIFIED (retrospective) | C6B7D7 |
| DEF-19 | Provenance of the geth 1.17.10 binary | Traced to the official build, and its installer's PGP signature verified | VERIFIED | C6B7D7, C6B7D7A |
| DEF-20 | WalletLibrary code and storage at block 4,501,968 | Verified against the state at block 4,501,968 | VERIFIED | C6B7D7 |
| DEF-21 | Completeness of the review package | Every input bundled or referenced with a pin | VERIFIED | C6B7D7 |
| DEF-22 | Authorship of the 14 commits made as `YOUR_GITHUB_NAME` | The owner's statement: made by the owner, or by Claude working for the owner | REPORTED | C6B7D7C |
| DEF-23 | Proof of work verified for only three headers | Proof of work and consensus rules of every header and uncle in blocks 0 to 4,505,599 verified with one implementation. The independent-implementation part continues as DEF-06 | VERIFIED | C6B7D8 |
| DEF-25 | The baseline replay evidence for epochs 0 to 15 was not tied to the verified archives (ChatGPT's qualification on C6B7D8) | The C5G, C5G2, C5H, C5H3 and C5H4 reports compared with the pins and C6B7D8's results: no mismatch. Their execution stays REPORTED | VERIFIED (the records match) | C6B7D9 part 1 |
