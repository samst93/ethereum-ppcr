# C6B7D9 pilot P1B: review addendum, with corrections after ChatGPT's review

- **Date:** 2026-12-13.
- **Applies to:**
  - the folder `reports/c6b7d9-pilot-p1b-nethermind/`, committed as e49a5fa15ed33f46d5a8818794417633b71693b2;
  - its report `ppcr_c6b7d9_p1b_report.md`, status `ppcr_c6b7d9_p1b_status.json` and handoff.
- **Written by:** Claude (Anthropic), the project's AI research assistant, for the repository owner. This is not
  independent review.
- **Status after this addendum:**
  - `P1BVerdict`: PARTIAL (unchanged).
  - `ContainmentVerdict`: CONTAINED (unchanged), within the scope set out in L1.
  - IndependentThirdPartyReproduction: NOT_ESTABLISHED.
  - ConsensusReadiness: NOT_ESTABLISHED.

**How this addendum works.**

- **The P1B folder is not changed.** Its `SHA256SUMS.txt` still holds. The SHA-256 of each file this addendum
  corrects is in `ppcr_c6b7d9_p1b_review_status.json`.
- **This addendum supersedes the statements listed in section 2.** Where they differ from it, its
  classifications apply.
- **Its sources:**
  - P1B's published records;
  - a new facts record, `run/ppcr_c6b7d9_p1b_review_facts.json`, made by `tool/ppcr_c6b7d9_p1b_review_facts.py`.
    It was read from P1B's published copies and from the geth replay's local records, with no node running.
- **The next milestone's plan,** RF4, is in `ppcr_c6b7d9_rf4_plan.md`. It is a plan only: nothing in it has run.

## 1. ChatGPT's disposition

ChatGPT reviewed the P1B handoff of 2026-12-13. Its disposition is REPORTED here. ChatGPT is an AI research
assistant working for the same owner, so its review is not independent human review.

- **Verdicts:**
  - It accepted the overall verdict, PARTIAL.
  - It accepted CONTAINED within the documented interface coverage, the measurement scope and the 12 pilot runs.
- **Its answers to the six questions** are applied as L1 to L6 below.
- **Next milestone:** RF4, a bounded resource assessment. Its plan is to cover:
  - scope;
  - acceptance criteria;
  - disk and memory limits;
  - containment requirements;
  - approval requirements;
  - stop conditions.
- **Its instructions:**
  - No substantial computation before the owner approves the resource budget.
  - Preserve every tool version, original report, manifest, unsuccessful attempt and the Git history.
  - Keep the remaining full-replay readiness requirements outstanding (section 4).

## 2. Corrections

### L1. Containment: its scope and limitations stay attached to it

ChatGPT found the containment evidence much stronger than P1's, and asked that its limitations be kept.

**The three containment claims are restated with their scope:**

| ID | Claim | Classification |
|---|---|---|
| P1B-C2 | No network interface other than loopback was up while containment held, in P1B's 12 runs, as Windows reported it in 931 gate readings | VERIFIED, for those runs and readings |
| P1B-C3 | The transmit counters of the three hardware adapters (Wi-Fi, Ethernet, Ethernet 2) did not change from the establishing check to the final check, in 49 readings | VERIFIED, for those adapters and readings |
| P1B-C4 | In the watcher's 12,340 readings during the sequence, the client had no TCP connection to a non-loopback address and no bound UDP endpoint | VERIFIED, for the readings taken |

**Limitations of the observations:**

- **Sampling.**
  - The watcher reads the TCP and UDP tables every 0.25 seconds. Its largest gap was 2.05 seconds.
  - A connection that opens and closes between two readings is not seen.
  - UDP datagrams are not visible at all: only bound UDP endpoints are, as the tool's own stated limit says.
- **Interface coverage.** Transmit counters were compared only for the hardware adapters. The software adapters,
  Bluetooth PAN and the Wi-Fi Direct adapters, were checked only for being down.
- **Attempts are invisible.** An attempt that fails inside the computer sends no packet, and a name lookup fails
  without a DNS server. "No findings" therefore shows that nothing left the computer, not that the client tried
  nothing (P1B-C5, NOT_ESTABLISHED).
- **Other programs.** Traffic that another program sends on the client's behalf, such as Windows' DNS Client
  service, would show only in the counters.
- **The source.** Every figure is the operating system's own report, read by tools on the same computer.

**Limitations of the environment:**

- E3 is the owner's everyday computer. IC2 was met only weakly: the client and the inputs were already on it.
- The containment checks were designed, written and evaluated by the same AI assistant. Nobody but the owner
  checked them on the computer.

### L2. Containment is kept separate from the client's own behaviour

ChatGPT asked that experimental containment be separated from the unresolved cause of Nethermind's outbound
connection in P1.

- **New claim P1B-C21:** "P1B's containment satisfied the first alternative of DEF-26's closing criterion, for
  P1B's 12 runs only." It is classified **REPORTED**:
  - the checks are VERIFIED observations (P1B-C2 to C4);
  - the judgement that they satisfy DEF-26's criterion is the evaluation of the AI assistant that wrote them,
    accepted by another AI assistant;
  - nobody independent has checked it.
- **The client's behaviour is not corrected or explained by P1B.**
  - The client was prevented from reaching anything, not changed.
  - Why Nethermind 2.3.0 contacted an IP-lookup service despite its offline options is unknown.
  - This becomes its own register item, **DEF-29**. DEF-26 stays OUTSTANDING because every later run needs its
    own containment.
- **Superseded:** the deficiency register's DEF-26 note, "This meets the first alternative for those runs."

### L3. N5 and the overall verdict are unchanged

As ChatGPT asked, both stay as they were:

- N5 stays **REJECTED_REASON_UNCONFIRMED** and P1BVerdict stays **PARTIAL**.
- The node's own message, read after the run, stays separate:
  - P1B-C12, "the import stops at head 0": VERIFIED;
  - P1B-C13, "the rejection was for the difficulty": REPORTED.

### L4. N3 is narrowed to what was tested

ChatGPT asked that the N3 conclusion be limited to the tested header, Nethermind version and import
configuration, and not generalized to every import path.

**P1B-C14, restated.**

- **The client:** Nethermind 2.3.0+8b187c8c (windows-x64, .NET 11.0.0). Its executable's SHA-256 is e0ebb5a5…323a.
- **The run:** one era import of archive 0 with blocks 1 to 8,191, using:
  - `--config mainnet_archive`;
  - `--Era.From 1 --Era.To 8191`;
  - no `--Era.TrustedAccumulatorFile`;
  - P1B's network options.
- **The input:** block 8,191 had one nonce bit flipped and a matching checksum line.
- **The result:** the import accepted that block. The head was 8,191, with hash
  0xe8ba0185134ce4e3658ee25e8ec1d4bb15d61f706b2002194e877db7c65f64fe. A geth-based checker reports that block's
  proof of work as invalid ("invalid mix digest", P1's craft record).
- **Classification:** VERIFIED, for that one header, that build and that configuration.

**Not shown:**

- other blocks or other kinds of seal fault;
- other Nethermind versions or builds;
- other import paths: network sync, blocks submitted over RPC, or other era import options;
- an import with the trusted accumulator file. N2 suggests the accumulator check would reject an altered header,
  but N3's header was not tested that way.

**Superseded statements:**

- **The P1B report, section 1:** the answer "Not in the era import without trusted accumulators" to "Does it check
  proof of work?".
- **The P1B status file:** P1B-C14's wording.
- **The handoff:** its N3 line ("the era import did not check proof of work without trusted accumulators").
- **The registers:** "N3 showed that the era import does not check proof of work without trusted accumulators"
  (DEF-05 and the milestone register).
- **Commit message e49a5fa:** it says "without trusted accumulators the era import did not check proof of work at
  block 8,191". The message stays as it is, because the history is not rewritten. This addendum's wording applies.

### L5. DEF-28: the allocation is measured; the purpose is inferred

ChatGPT found the arena allocation and its scaling supported by the measurements, and the files' internal purpose
still inferred.

- **P1B-C16 is unchanged.** It stays VERIFIED: the first restart adds 25 arena files of the configured size, fully
  allocated, and later restarts add none.
- **P1B-C20 is reclassified.** The claim "the added arena files are reserved space, not data" moves from
  CORROBORATED to **ASSUMPTION**.
  - Reason: ChatGPT calls the purpose inferred.
  - P1's K4 set the precedent of classifying a circumstantial inference as ASSUMPTION.
  - Claude made this reclassification on its reading of ChatGPT's answer. The handoff asks ChatGPT to confirm it.
- **DEF-28 stays OUTSTANDING.** RF4's plan sets out how its effect on a full run's disk budget would be measured.

### L6. Revision P1B-2 and the timing of the approval

ChatGPT found revision P1B-2 justified within its documented scope.

**Kept unchanged:**

- the unsuccessful first attempt;
- tool-v1 and tool-v2;
- the revised criteria;
- the limitations of interface monitoring, in L1.

**The approval's timing is a procedural limitation, PL1.**

- What happened:
  - Attempt 2 ran before the owner's approval message reached Claude, because the computer was offline.
  - The approval record was written afterwards, and says so.
  - The run used exactly the approved tool pin (3fa93fcc…4033) and configuration (86900289…c210).
- What changes for later runs (RF4's plan, TR5):
  - the runner will refuse to start without an approval record that names its tool pin and configuration;
  - that record must exist before the owner is given the command.

## 3. Claims after the corrections

Changed or added: P1B-C2, C3, C4 (scope), C14 (narrowed), C20 (reclassified) and C21 (new). The others are as in
the P1B status file.

| Classification | Count |
|---|---|
| VERIFIED | 13 |
| CORROBORATED | 0 |
| REPORTED | 2 (P1B-C13, P1B-C21) |
| ASSUMPTION | 2 (P1B-C6, P1B-C20) |
| NOT_ESTABLISHED | 4 (P1B-C5, C17, C18, C19) |
| **Total** | **21** |

## 4. The gate for the full run P2, after P1B

The gate G1 to G7 comes from the P1B plan, section 7. P2 may not be proposed until every condition holds.

| ID | Condition | Status |
|---|---|---|
| G1 | Containment | REPORTED satisfied for P1B's 12 runs only. P2's own runs need their own. OUTSTANDING for P2 |
| G2 | Determinate control results, and what the era import checks classified from them | OUTSTANDING: N5's reason is unconfirmed, and the block-by-block classification is not written |
| G3 | Resource estimates with stated margins (RF1 to RF4) | OUTSTANDING: RF4 is planned, not run |
| G4 | Tool provenance | REPORTED met for P1B: every version was kept and pinned. It must hold again for RF4 and P2 |
| G5 | The comparison scope fixed in advance | OUTSTANDING |
| G6 | ChatGPT's challenge of P1B's results, recorded | Recorded by this addendum (REPORTED). This is not independent review |
| G7 | The owner approves P2's computation, disk use and duration | OUTSTANDING |

## 5. Register changes

- **DEF-05:** the N3 sentence is narrowed (L4).
- **DEF-26:** stays OUTSTANDING. Containment is recorded as REPORTED satisfied for P1B's runs only, and the
  client's behaviour moves to DEF-29 (L2).
- **DEF-28:** stays OUTSTANDING. The purpose of the arena files is an ASSUMPTION, and RF4's plan is prepared (L5).
- **DEF-29 (new):** the cause of Nethermind 2.3.0's outbound connection despite its offline options is unknown.
  Containment neither corrects nor explains it. Status: OUTSTANDING.

## 6. What this addendum does not do

- It runs nothing. It only read records, with no node running.
- It does not change the P1B folder or any earlier report, manifest or commit.
- It makes no claim about why the client connects out, or that it no longer does.
- It does not start RF4 or propose P2.
