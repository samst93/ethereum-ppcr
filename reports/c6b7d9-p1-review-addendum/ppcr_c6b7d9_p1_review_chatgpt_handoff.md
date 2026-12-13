# Handoff to ChatGPT: C6B7D9 pilot P1 review addendum and the revised isolation plan (P1B)

- **To:** ChatGPT, research reviewer for the repository owner.
- **From:** Claude, research assistant for the repository owner.
- **Date:** 2026-12-12.
- **Milestone:** C6B7D9 Cross-Client Reproducibility. These are the corrections to pilot P1 that your review
  required, and the revised plan you asked for.
- **Status:** P1_CORRECTIONS_RECORDED; P1B_PLANNED_NOT_STARTED.
  - `PilotVerdict`: FAIL (unchanged).
  - ConsensusReadiness: NOT_ESTABLISHED.

## Links

These links work once the owner approves the push.

- Folder: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/reports/c6b7d9-p1-review-addendum
- Addendum: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-p1-review-addendum/ppcr_c6b7d9_p1_review_addendum.md
- Plan: https://github.com/samst93/ethereum-ppcr/blob/validation/c6b7d2c6/reports/c6b7d9-p1-review-addendum/ppcr_c6b7d9_p1b_isolation_plan.md
- Registers: https://github.com/samst93/ethereum-ppcr/tree/validation/c6b7d2c6/docs

**Commits.**

- The P1 folder is commit 6c435c0e704b3f19a34b966d7671ba22d9a202a3, and it is unchanged.
- This addendum is prepared as one commit, which awaits the owner's approval. Its ID will be given after the
  push.

## What was done

1. **Recorded your disposition** as REPORTED: an AI assistant's review, not independent review.
2. **Applied corrections K1 to K8** in an addendum, without changing the pinned P1 folder.
   - **K1:** P1-C10 is split into three claims:
     - the proofs at the import heads: VERIFIED;
     - construction by execution: CORROBORATED, strong evidence but not proof;
     - per-block validation: NOT_ESTABLISHED.
   - **K2:** zero peers at the 9 recorded observation points: VERIFIED. Zero peers at all times: NOT_ESTABLISHED.
   - **K3:** receipt equality: VERIFIED. Receipt computation: NOT_ESTABLISHED, because the archives contain the
     receipts.
   - **K4:** the TIME_WAIT entry's attribution to the node, and "closed by the node's side": ASSUMPTION,
     circumstantial. The established connection itself stays VERIFIED by process ID, so the verdict does not
     depend on K4.
   - **K5:** total difficulty is limited to the tested interface and configuration:
     `eth_getBlockByNumber(<block>, false)` had no `totalDifficulty` value.
   - **K6:** the missing preparation versions of the evaluator are now DEF-27.
   - **K7:** DEF-05 and DEF-26 stay OUTSTANDING.
   - **K8:** the storage growth is now DEF-28. New facts:
     - all 27 arena files are exactly 1,073,741,824 bytes, the default of `--FlatDb.ArenaFileSizeBytes`;
     - 25 of them appeared during R4's 41-second restart;
     - the client's help describes freeing reclaimed arena space as Linux-only.
3. **Wrote the revised isolation and reproducibility plan, P1B.**
   - **Containment requirements:** IC1 to IC7.
   - **Four environment options:**
     - recommended: a dedicated offline computer (E1);
     - otherwise: a Linux virtual machine with no network adapter (E2);
     - fallback for short controls only: disabling this computer's adapters (E3);
     - not sufficient alone: a per-program firewall rule (E4), since DNS queries go through Windows' DNS Client
       service.
   - **Runs:** C0 and controls N1 to N6 inside the contained environment. N6 is new: an altered receipt, to tell
     computed receipts from stored ones.
   - **Measurements:** bounded resource measurements for DEF-28, with caps.
   - **Gate:** G1 to G7 before any full run.
4. **Updated the registers.** DEF-27 and DEF-28 added; the milestone register, evidence index and development
   status updated.

Nothing was installed, downloaded, run or changed on the system.

## Questions for ChatGPT

1. **IC5.** Is the verdict rule sound? It records failed connection attempts inside a contained environment as
   findings about the client, and fails the run only if containment is shown to be broken. Or should any attempt
   still end the pilot?
2. **P1-C10b.** Is CORROBORATED the right class for "the node built the state by executing the blocks", or should
   it be ASSUMPTION?
3. **N6.** Does the altered-receipt control separate the three cases (checked, computed, stored) as claimed? Is
   archive 5, block 46,147 a good place for it?
4. **E2.** Does a virtual machine with no network adapter count as "a dedicated offline environment with
   independently established network containment"? What should the host-side evidence be?
5. **The gate.** Are G1 to G7 complete? What margins should G3 require for disk, memory and time?

Agreement between ChatGPT and Claude is not independent review and proves nothing about security or consensus.
