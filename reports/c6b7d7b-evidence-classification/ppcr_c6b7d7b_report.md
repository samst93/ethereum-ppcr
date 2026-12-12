# PPCR C6B7D7B: evidence classification, independence and open decisions

- **Date:** 2026-12-11
- **Written by:** Claude (Anthropic, model Opus 5.5), at the repository owner's direction.
- **Relation to C6B7D7:** a documentation addendum to C6B7D7. It records the points ChatGPT asked for after reviewing the C6B7D7 progress report:
  - mark the stream digest and the log gap as resolved, keeping their supporting files;
  - keep the original logs, and say which evidence was produced during the original runs and which was produced afterwards;
  - keep wallet storage, control flow, canonicality and third-party reproduction explicitly outstanding;
  - record the library storage policy as an open security decision;
  - in the final report, keep independent implementations, independent environments and independent third-party review apart;
  - keep `ConsensusReadiness` at `NOT_ESTABLISHED`.
- **Supersedes:** `ppcr_c6b7d7a_final_report.json` as the latest final report. No evidence file was changed. The recorder checks every file pinned by `ppcr_c6b7d7a_manifest.json` before it writes anything.

## 1. When the evidence was produced

The package holds two kinds of evidence:
- **Contemporaneous evidence** was produced by the original runs. All of it is kept unchanged.
- **Retrospective evidence** was produced afterwards, from the preserved files. It checks the earlier results again, or reconciles them with each other. It does not replace them.

| Evidence | Produced | Kind |
|---|---|---|
| C5I replay report and its run directory: import, export and dump logs, checkpoint, recovery logs (`ppcr_v24_0c5i_batch8_final_report.json`; `logs/c5i-run/` in the C6B7D7 bundle, byte-identical to the originals; the database and an 11 MB era-299 RLP file are not bundled) | November 2026, during the replay | Contemporaneous |
| C5H baseline evidence (`inputs/c5h-baseline/` in the bundle) | Before C5I | Contemporaneous |
| State dump log (`logs/c6b4/` in the bundle); C6B7B, C6B7C2C and C6B7D1 reports | 2026-12-04, by the operator's scripts | Contemporaneous |
| C6B7D3A, D3C2, D3E3 and D3G outputs | Operator console stages | Contemporaneous. D3E3's exit code −1 is a harness failure, not a test result |
| C6B7D4 integrity report and manifest | Operator | Contemporaneous |
| C6B7D6 Ethash re-verification | 2026-12-11, by Claude | Retrospective re-execution |
| Independent review: state-root recomputation and RPC cross-check | 2026-12-11, by Claude | Retrospective re-execution and reconciliation |
| C6B7D7: stream digest, log-gap reconciliation, library snapshot, installer payload, build-store listing | 2026-12-11, by Claude | Retrospective |
| C6B7D7A: installer signature | 2026-12-11, by Claude | Retrospective |

What this means for the two items now marked resolved:
- **Stream digest.** C6B7B produced the digest at the time. C6B7D7 later defined it from C6B7B's own code and reproduced it with independent code. Resolved retrospectively.
- **Import-log gap.** The original import logs still contain no lines for blocks 2,449,613 to 2,449,622, and they are kept as they are. C6B7D7 read the replay's archive database afterwards and found each of those blocks' post-states there, matching two providers. That reconciles the gap after the fact. It does not create a log of the execution. ChatGPT's register records both items as "reported resolved".

## 2. Independence

The three kinds of independence below are separate. Establishing one does not establish another.

**Independent implementations: partly established.** These results were reproduced by code that is independent of the code that first produced them:
- The state root at block 4,501,968, the account counts, the total balance and the 585-account enumeration. A second Merkle Patricia trie implementation, written from the Yellow Paper, reproduced them (independent review).
- C6B7B's account stream digest (C6B7D7).
- The library's storage root (C6B7D7).
- The Ethash seals of blocks 4,501,967 to 4,501,969. An independent Python checker and the go-ethereum v1.10.26 reference both confirmed them (C6B7D6).

Not established:
- Block execution from genesis to 4,501,968 has run in one client only, geth 1.17.10.
- No other header's proof-of-work has been checked.

Apart from the go-ethereum reference code, Claude wrote every reproduction listed above, as well as the review. They are independent of the original scripts, but not of each other.

**Independent environments: not established.** Every execution and check ran on the operator's single Windows 11 machine; the retrospective checks all used Python 3.15.2. Some inputs come from outside that machine, but they are independent data sources, not independent execution environments:
- headers from two RPC providers, at 539 checkpoints;
- the Nimbus era1 archives;
- the geth build store and geth.ethereum.org.

Research checkpoint 2 reports that the V23.5 and V23.6 proof verifiers were rerun on Linux. That rerun is a second environment for those verifiers only, and it was not re-examined here.

**Independent third-party review: not performed.** ChatGPT (OpenAI) and Claude (Anthropic) are AI assistants working at the repository owner's direction, so their reviews are not independent third-party review. No human expert or outside organisation has reviewed the evidence or the restoration specification.

## 3. Outstanding

These remain explicitly outstanding:
- **Wallet storage.** Verify the storage of the 585 wallets against their storage roots: owners, required confirmations, daily limits and pending operations.
- **Control flow.** Prove the control flow of the 925-byte wallet code.
- **Canonicality.** Establish full historical canonicality, through the Portal accumulator or proof-of-work and total difficulty for every header.
- **Third-party reproduction.** Have a third party reproduce the results on another machine.

Also open:
- a second execution client;
- the population question: 585 against the commonly cited 587, and dependents whose code differs;
- signed records;
- the owner's statement about the 14 commits authored as `YOUR_GITHUB_NAME`.

`ConsensusReadiness` remains `NOT_ESTABLISHED`.

## 4. Library storage policy: an open security decision

C6B7D7 established, as a historical fact, the library's storage at block 4,501,968. Read by the library's source layout, it holds the state left by the `initWallet` call that preceded the self-destruct: `0xae7168deb525862f4fee37d987a971b385b96952` is the only owner, and the number of required confirmations is 0.

That fact is not a policy. Which storage a restored library should have is an unresolved security decision, and it needs independent protocol and security review. The authenticated historical storage alone must not decide the policy, and nothing in this package recommends either option:
- restore the storage as it was;
- start from empty storage.

C6B7D7's report lists some consequences of each option; they are not a choice between them.

## 5. Provenance records

| Item | Status |
|---|---|
| geth 1.17.10 binary | Signature verified. It is the binary the go-ethereum Windows build server signed (C6B7D7A). |
| era1 archives | Pinned by the publisher's manifest. They are not anchored independently of the publisher. |
| Tools and scripts | Pinned by SHA-256 in `BUNDLE_INDEX.json` and the stage manifests. |
| Repository authorship | 14 commits, including all four checkpoint tags, carry the placeholder author. This waits for the owner's statement. |
| Signed commits or tags | None |

## 6. Addition to REPRODUCE.md

`ppcr_c6b7d7_REPRODUCE.md` is pinned, so it is not edited. For step 1 ("Get geth 1.17.10"), the signature can now be checked with the C6B7D7A checker:

```
python -I ppcr_c6b7d7a_geth_signature_check.py GPG_EXE INSTALLER ASC KEY PAGE_HTML OUT_DIR
```

The checker is in `ppcr_c6b7d7a_signature_evidence.zip`, together with the signature, the key and the saved downloads page.
