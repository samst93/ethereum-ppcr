# PPCR evidence index

Updated: 2026-12-18

This index covers every report on the validation branch: where it is, what kind of evidence it is, and how to check its integrity.

- **Contemporaneous** evidence was produced when the work was done.
- **Retrospective** evidence re-checks or reconciles it later. It does not replace contemporaneous evidence (C6B7D7B).

To check a folder that has `SHA256SUMS.txt`, run `sha256sum -c SHA256SUMS.txt` inside it.

## Reports on the branch

| Path | Stage | Contents | Kind | Integrity file | Added |
|---|---|---|---|---|---|
| `reports/REGRESSION_BASELINE.md` | Regression baseline | Regression results | Contemporaneous | none | 86c483d, 2026-11-26 |
| `reports/V21_VALIDATION.md` | V21 | Validation record | Contemporaneous | none | 73f3abc, 2026-11-26 |
| `reports/historical-validation/` | Historical validation | Report index and evidence, 8 files | Contemporaneous | `SHA256SUMS.csv` | 894e006, 2026-11-26 |
| `reports/ppcr_v20_6_source_fingerprints.csv` | V20.6 | Source fingerprints | Contemporaneous | none | 3d0952e, 2026-11-26 |
| `reports/research-checkpoint-2/` | V23.7 | Research checkpoint 2, 8 files | Contemporaneous | `SHA256SUMS.txt` | d6dd0ec, 2026-11-27 |
| `reports/research-checkpoint-3/` | V24.0B3F8 | Research checkpoint 3, 12 files | Contemporaneous | `SHA256SUMS.txt` | 860da78, 2026-11-27 |
| `reports/c6b7d2c6-environment-validation.md` | C6B7D2C6 | Upstream EVM environment validation | Contemporaneous | none | dc02c2e, 2026-12-06 |
| `reports/c6b7d2c6-h1b-upstream-regression.md` | C6B7D2C6-H1B | Upstream regression results | Contemporaneous | none | 65f7f42, 2026-12-06 |
| `reports/c6b7d2c6-h2bc-tracer-regression.md` | C6B7D2C6-H2B, H2C | Upstream tracer regression | Contemporaneous | none | e56c652, 2026-12-06 |
| `reports/c6b7d3-historical-header-corroboration.md` | C6B7D3 | Historical headers compared across providers | Contemporaneous | none | ad0370c, 2026-12-06 |
| `reports/c6b7d3f-historical-ethash-seals.md` | C6B7D3F | Historical Ethash seals | Contemporaneous | none | ba06b1d, 2026-12-07 |
| `reports/c6b7d3g-difficulty-transitions.md` | C6B7D3G | Byzantium difficulty transitions | Contemporaneous | none | 0cd6c2c, 2026-12-07 |
| `reports/c6b7d3h2-three-header-verification.md` | C6B7D3H2 | Ethash verification of three headers | Contemporaneous | none | 723613b, 2026-12-07 |
| `reports/c6b7d3i-canonicality-assessment.md` | C6B7D3I | Scoped canonicality assessment | Contemporaneous | none | 618b18f, 2026-12-07 |
| `reports/c6b7d6-independent-ethash-verification.md` | C6B7D6 | Independent Ethash verification of blocks 4,501,967 to 4,501,969 | Retrospective | none | ec22e40, 2026-12-11 |
| `reports/independent-review-2026-12-11/` | Independent review | Skeptical review, state root recomputation and RPC cross-check, 7 files. AI review, not third-party review | Retrospective | `SHA256SUMS.txt` | 81f21fe, 2026-12-11 |
| `reports/c6b7d7-reproducibility-remediation/` | C6B7D7 | Reproducibility remediation, 32 files | Retrospective | `SHA256SUMS.txt`, `ppcr_c6b7d7_manifest.json`, `ppcr_c6b7d7_inputs_manifest.json` | a706be5, 2026-12-11 |
| `reports/c6b7d7a-geth-signature-verification/` | C6B7D7A | Signature of the geth installer, 11 files | Retrospective | `SHA256SUMS.txt`, `ppcr_c6b7d7a_manifest.json` | a430491, 2026-12-11 |
| `reports/c6b7d7b-evidence-classification/` | C6B7D7B | Evidence classification, independence, open decisions, 6 files | Documentation | `SHA256SUMS.txt`, `ppcr_c6b7d7b_manifest.json` | 4669edd, 2026-12-11 |
| `reports/c6b7d7c-authorship-attestation/` | C6B7D7C | The owner's authorship attestation, 6 files | Documentation | `SHA256SUMS.txt`, `ppcr_c6b7d7c_manifest.json` | 1a5badc, 2026-12-11 |
| `reports/c6b7d8-historical-consensus-assurance/` | C6B7D8 | Header-chain and accumulator checks, C5I cross-check, reproduction guide, run record, results, tools, handoff to ChatGPT | Retrospective | `SHA256SUMS.txt`, `ppcr_c6b7d8_manifest.json` | the commit that adds it, 2026-12-12 |
| `reports/c6b7d9-cross-client-feasibility/` | C6B7D9 part 1 | Cross-client feasibility assessment: candidate clients, comparison framework, plan, sources, baseline record (including the baseline replay link for epochs 0 to 15), tools, handoff to ChatGPT | Documentation; retrospective check of the baseline records | `SHA256SUMS.txt`, `ppcr_c6b7d9_manifest.json` | the commit that adds it, 2026-12-12 |
| `reports/c6b7d9-pilot-p1-nethermind/` | C6B7D9 pilot P1 | Nethermind 2.3.0 offline import of blocks 1 to 131,071: plan and three revisions, two stop records, tools and their tests, run records with personal data replaced, evaluation, report, status, handoff to ChatGPT; 2,317 files | Contemporaneous run records; retrospective checks of the inputs and of the preparation manifest | `SHA256SUMS.txt`, `ppcr_c6b7d9_p1_manifest.json`, `pilot/PREPARATION_MANIFEST.sha256` | 6c435c0, 2026-12-12 |
| `reports/c6b7d9-p1-review-addendum/` | C6B7D9 P1 review addendum | ChatGPT's disposition of P1, corrections K1 to K8 (32 claims after correction), the facts record behind them, the revised isolation and reproducibility plan (pilot P1B), handoff to ChatGPT; 7 files. The P1 folder is unchanged | Documentation; retrospective corrections | `SHA256SUMS.txt`, `ppcr_c6b7d9_p1_review_status.json` | the commit that adds it, 2026-12-12 |
| `reports/c6b7d9-pilot-p1b-nethermind/` | C6B7D9 pilot P1B | Nethermind 2.3.0 controls C0 and N1 to N6 and resource measurements RF1 to RF3, offline on the owner's computer with every network adapter off: plan revisions P1B-1 and P1B-2, the owner's approvals, the frozen tool versions and their test results, the preparation record, attempt 1 (stopped at the wait) and attempt 2's run records with personal data replaced, evaluation, extract-folder check, report, status, handoff to ChatGPT; 277 files | Contemporaneous run records; retrospective evaluation under criteria fixed before the runs | `SHA256SUMS.txt`, `ppcr_c6b7d9_p1b_status.json` | e49a5fa, 2026-12-13 |
| `reports/c6b7d9-p1b-review-addendum/` | C6B7D9 P1B review addendum | ChatGPT's disposition of P1B, corrections L1 to L6 (21 claims after correction), procedural limitation PL1, a facts record and the script that made it, the RF4 resource-assessment plan (not started), handoff to ChatGPT; 11 files. The P1B folder is unchanged | Documentation; retrospective corrections; a facts record read from published copies and local records | `SHA256SUMS.txt`, `ppcr_c6b7d9_p1b_review_status.json` | 030a1cf, 2026-12-13 |
| `reports/c6b7d9-rf4-plan-revision-1/` | C6B7D9 RF4 plan revision R1 | ChatGPT's disposition of the P1B review addendum and the RF4 plan, the revised plan R1 (not approved, not started), the record of each required change, status, handoff to ChatGPT; 6 files. The original plan is unchanged | Documentation; a prospective plan revision | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_revision_1_status.json` | e7c58bc, 2026-12-13 |
| `reports/c6b7d9-rf4-plan-revision-2/` | C6B7D9 RF4 plan revision R2 | ChatGPT's review of R1, the revised plan R2 (not approved, not started), the record of how each inconsistency and qualification is dealt with, the script that made R2 from R1 (it rebuilds R2's exact bytes from the published R1), status, handoff to ChatGPT, and ChatGPT's acceptance of R2 with five clarifications for its execution; 8 files. The original plan and R1 are unchanged | Documentation; a prospective plan revision | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_revision_2_status.json` | 922b777, 2026-12-13 |
| `reports/c6b7d9-rf4-plan-revision-3/` | C6B7D9 RF4 plan revision R3 | The plan adapted to the owner's spare laptop (E1), with ChatGPT's clarifications of R2 written in and a budget for the laptop (not approved, not started); the record of every change; the script that made R3 from R2 (it rebuilds R3's exact bytes from R2); status; handoff to ChatGPT; 7 files. The original plan, R1 and R2 are unchanged | Documentation; a prospective plan revision | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_revision_3_status.json` | f4b8042, 2026-12-13 |
| `reports/c6b7d9-rf4-plan-revision-4/` | C6B7D9 RF4 plan revision R4 | ChatGPT's review of R3, and where R4 deals with each point; the revised plan R4 (not approved, not started); the record of every change; the script that made R4 from R3 (it rebuilds R4's exact bytes from the published R3); a facts record of the disks behind the earlier figures, and the read-only script that made it; status; handoff to ChatGPT; 10 files. The original plan and R1 to R3 are unchanged | Documentation; a prospective plan revision; a retrospective facts record | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_revision_4_status.json` | 0bb1d3d, 2026-12-15 |
| `reports/c6b7d9-rf4-r4-review/` | C6B7D9 RF4: ChatGPT's review of R4 | ChatGPT's acceptance of R4's research design, with binding clarifications CL-6 to CL-14 for its execution (not approved, not started); a facts record of geth's per-archive times and growth, and the read-only script that made it; status; 6 files. R4 is unchanged | Documentation; a prospective clarification record; a retrospective facts record | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_r4_review_status.json` | 7ce4798, 2026-12-15 |
| `reports/c6b7d9-rf4-tool-v4/` | C6B7D9 RF4: tool-v4 and the laptop's preparation | The tools for RF4's sessions and their evaluation (freeze 7), with their notes; the plan's rules against the code and tests; test results on the owner's PC (freeze 7) and the laptop (freeze 5); the faults that replaced six earlier freezes; the preparation of the inputs; the laptop's stage records (its raw setup records are withheld, with their SHA-256); the owner's approvals AP1 to AP3, AP8 and AP9; status; handoff to ChatGPT; 86 files. Nethermind has not run | Tools and tests with made-up data; preparation records; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_tool_v4_status.json` | b1bb458, 2026-12-15 |
| `reports/c6b7d9-rf4-tool-v4-freeze-8/` | C6B7D9 RF4: ChatGPT's review of freeze 7, and freeze 8 | What freeze 7 did in a test of each finding, and what freeze 8 changed; freeze 8's code, pins and test results on the owner's PC; the rule table; kit 2's manifest and configuration; a dry run on the owner's PC as if it were offline; the helper for the next laptop step; status; handoff to ChatGPT; 71 files. Nethermind has not run, and freeze 8 has not run on the laptop | Tools and tests with made-up data; preparation records; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_freeze_8_status.json` | 3f865a8, 2026-12-15 |
| `reports/c6b7d9-rf4-laptop-stage-3/` | C6B7D9 RF4: freeze 8 and the dry run on the offline laptop | Freeze 8's test results on the laptop, the offline checks, kit 2's check, the dry run's records, a comparison of the Wi-Fi adapter between two offline checks (one observation not explained), status, handoff to ChatGPT; 31 files. Nethermind has not run | Tests with made-up data; a dry run without a node; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_laptop_stage_3_status.json` | c3ca7f5, 2026-12-15 |
| `reports/c6b7d9-rf4-tool-v4-freeze-9/` | C6B7D9 RF4: ChatGPT's review of freeze 8 and the laptop's dry run, and freeze 9 | What freeze 8 did in a test of each finding, and what freeze 9 changed; every changed line; freeze 9's code, pins and test results on the owner's PC; the rule table; one claim of the stage 3 report withdrawn; the offline update for the laptop; status; handoff to ChatGPT; 67 files. Nethermind has not run, and freeze 9 has not run on the laptop | Tools and tests with made-up data; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_freeze_9_status.json` | 7a07ced, 2026-12-15 |
| `reports/c6b7d9-rf4-laptop-stage-4/` | C6B7D9 RF4: freeze 9 and its dry run on the offline laptop | The offline update, freeze 9's test results on the laptop, the offline checks, the dry run's records, the route test (the prediction held, the explanation behind it was refuted), status, handoff to ChatGPT; 31 files. Nethermind has not run | Tests with made-up data; a dry run without a node; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_laptop_stage_4_status.json` | 4dfdf7e, 2026-12-15 |
| `reports/c6b7d9-rf4-tool-v4-freeze-10/` | C6B7D9 RF4: ChatGPT's review of freeze 9 and its dry run, and freeze 10 | What freeze 9 did with a violation seen during phase B's wait, and what freeze 10 changed; every changed line; freeze 10's code, pins and test results on the owner's PC; the rule table; the offline update for the laptop; status; handoff to ChatGPT; 66 files. Nethermind has not run, and freeze 10 has not run on the laptop | Tools and tests with made-up data; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_freeze_10_status.json` | f381400, 2026-12-15 |
| `reports/c6b7d9-rf4-laptop-stage-5/` | C6B7D9 RF4: freeze 10 and its dry run on the offline laptop | The offline update, freeze 10's test results on the laptop, the offline checks, the dry run's records with its wait, the route prediction (it held; its cause is not established), status, handoff to ChatGPT; 31 files. Nethermind has not run | Tests with made-up data; a dry run without a node; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_laptop_stage_5_status.json` | 18c45ab, 2026-12-15 |
| `reports/c6b7d9-rf4-laptop-stage-6/` | C6B7D9 RF4: the client start check on the offline laptop | The owner's approval AP4; `nethermind.exe --version` and `--help` on the laptop, with their gate, watcher and counter records; one point open before session 1 (the contents of the client's unpacked files); the helper; status; handoff to ChatGPT; 38 files. No import, no database | Execution of two commands of the client; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_laptop_stage_6_status.json` | 9a5bbb9, 2026-12-15 |
| `reports/c6b7d9-rf4-freeze-12-laptop-stage-7/` | C6B7D9 RF4: tool-v4 freeze 12 and its dry run on the offline laptop | The answer to F10-01; the tools, their tests on both computers, ChatGPT's candidate and Claude's corrections as a diff, the comparison of the client's 596 unpacked files, the dry run's records, the helper, status, handoff to ChatGPT; 91 files. Nethermind has not run | Tests with made-up data; a dry run without a node; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_freeze_12_status.json` | e9dc952, 2026-12-18 |
| `reports/c6b7d9-rf4-laptop-stage-8/` | C6B7D9 RF4: the client start check with freeze 12 on the offline laptop | The owner's second approval AP4; `nethermind.exe --version` and `--help` on the laptop, with their gate, watcher and counter records and the looks at the client's 596 unpacked files before and after; the helper; status; handoff to ChatGPT; 39 files. No import, no database | Execution of two commands of the client; no measurement | `SHA256SUMS.txt`, `ppcr_c6b7d9_rf4_laptop_stage_8_status.json` | the commit that adds it, 2026-12-18 |

Kinds:
- The reports listed as contemporaneous were committed when the work was done. This index records when they were added; it does not re-examine them.
- The C6B7D7 inputs manifest records the era1 range wrongly. The C6B7D8 final report corrects it (DEF-16), and the file stays unchanged.

## Evidence held outside the repository

**The owner's review package.** It is local and not published. It holds the original contemporaneous evidence:

- the C5I final report;
- the C6B7B, C6B7C2C, C6B7D1 and C6B7D4 reports;
- the C6B7D3 console outputs;
- inside the C6B7D7 reproducibility bundle: the C5I run logs, the C5H baseline and the C6B4 dump log;
- from C6B7D9 part 1: the three C5G reports, which record the replay of epochs 0 to 5. Like the C5H reports, they contain the owner's folder paths, so they are not published.

It also holds each stage's package files. Each stage's package manifest is published in that stage's folder; the latest, `ppcr_c6b7d9_manifest.json`, lists 51 files. Each stage's record step first checks that the files pinned by the previous stage's manifest are unchanged, and records the result as `PreviousManifestVerification` in its final report or, for C6B7D9 part 1, its status file.

**The pilot's raw data.** C6B7D9 pilot P1's data folder (D:\PPCR_C6B7D9_PILOT, about 30 GB) holds:

- the raw run records, which contain the computer's public IPv6 address and local paths;
- the node databases and keys;
- the client, the downloads and the crafted control archives.

The published copies replace the personal data. `pilot/run/nodes-final/ppcr_c6b7d9_pilot_collect.json` in the pilot's folder gives each raw file's SHA-256.

**P1B's raw data.** C6B7D9 pilot P1B's data folder (D:\PPCR_C6B7D9_P1B, about 37.5 GB) holds the raw run records, the node databases and keys, and copies of P1's inputs. The published copies replace the personal data; `p1b/run/collect-a2b/ppcr_c6b7d9_p1b_collect.json` in P1B's folder gives each raw file's SHA-256.

**Data held locally.** The 550 era1 archives (18,657,820,713 bytes, from Nimbus) and the C5I replay database are not published. The P1B review addendum's facts record also reads C5I's per-epoch record (`validation-recovery-299/checkpoint.json`, SHA-256 4066e483ea842e668cb032dc595170596b3f584dc2b3dc5bfd638dae3a1fddb6), which is not published either. Their pins are: `inputs/nimbus-frozen.json` in the C6B7D8 folder, and C6B7D7's inputs manifest.

**Third-party files.** The four Portal accumulator files are referenced by repository, commit, git blob ID and SHA-256 in the C6B7D8 report, and are not copied.

## Privacy

Published folders contain:
- no raw account inventories;
- no personal paths, credentials, email addresses or the owner's network addresses;
- no tools that act on live networks or on third-party assets.

Each stage's commit is checked for these before the owner approves the push.
