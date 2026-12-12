# PPCR C6B7D7C: authorship of the placeholder commits

- **Date:** 2026-12-11
- **Written by:** Claude (Anthropic, model Opus 5.5), at the repository owner's direction.
- **Relation to C6B7D7:** an addendum. C6B7D7B left the owner's statement about the commits authored as `YOUR_GITHUB_NAME` as the one provenance item pending.
- **Supersedes:** `ppcr_c6b7d7b_final_report.json` as the latest final report. No evidence file was changed.

## The commits

14 commits carry `YOUR_GITHUB_NAME <YOUR_GITHUB_EMAIL>` as both author and committer. They were made between 2026-11-26 16:39 and 2026-11-27 20:16 (UTC−5), from "Initialize PPCR research repository" (`e17e7b3`) to "Publish PPCR research checkpoint 3" (`860da78`). All four checkpoint tags point at them:

| Tag | Commit |
|---|---|
| `v0.2-research-checkpoint.1` | `f64dc96` |
| `v0.2-research-checkpoint.2` | `45c7d32` |
| `v0.2-research-checkpoint.2.1` | `d6dd0ec` |
| `v0.2-research-checkpoint.3` | `860da78` |

## The owner's statement

Claude asked the owner who made these commits. The owner's answer, given on 2026-12-11:

> It was either you or I

That is, the owner made the commits, or Claude, an AI assistant working for the owner, did. No third party made them.

## What the local records show

- **How the identity was set.** The operator's interactive PowerShell history shows a first attempt at the commit "Initialize PPCR research repository", then these two commands, then the same commit again:
  - `git config user.name "YOUR_GITHUB_NAME"`
  - `git config user.email "YOUR_GITHUB_EMAIL"`

  So the placeholder identity was set at repository level, on the operator's machine, with literal template values.
- **Who entered the commands is not recorded.** None of the 14 commits carries a `Co-Authored-By` trailer. This machine holds no Claude Code transcripts from before 2026-12-11. The records therefore cannot show whether the owner typed the commands, pasted them from an assistant's instructions, or had an assistant run them. They are consistent with the owner's statement.

## Later commits

All 16 commits made since then, from 2026-12-06 on, carry the owner's name, `samst`, as author:

| Commits | Dates | Committer | Trailer |
|---|---|---|---|
| 8 | 2026-12-06 to 2026-12-07 | `samst` | None |
| 2 | 2026-12-11 | `GitHub` (made in GitHub's web interface) | None |
| 6 | 2026-12-11 | `samst` (made by Claude Code) | `Co-Authored-By: Claude Opus 5.5` |

Before the first of the six, Claude set this clone's repository-level identity to `samst`, taking the email from commit `618b18f`. So the author name does not show whether the owner or an assistant made a commit. Only Claude Code's commits are marked, by their trailer.

## Conclusion

The 14 commits and the four tags were made on the owner's machine, under the owner's control. Their author name is a template placeholder, not a third party.

The history has not been rewritten, so the placeholder stays in the commits. Nothing is signed, and signed records remain outstanding.

`RepositoryAuthorshipAttestation` changes from `PENDING_OWNER` to `ATTESTED_BY_OWNER`. Every other status in `ppcr_c6b7d7b_final_report.json` is carried forward unchanged, including `ConsensusReadiness: NOT_ESTABLISHED`.
