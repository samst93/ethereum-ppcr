"""Make RF4 plan revision R2 from R1 by exact, asserted replacements. Usage: python -I make_r2.py <R1 file> <R2 file>"""
import sys

src, dst = sys.argv[1], sys.argv[2]
s = open(src, "rb").read().decode("utf-8")


def rep(old, new):
    global s
    n = s.count(old)
    assert n == 1, ("expected exactly one match", n, old[:90])
    s = s.replace(old, new)


# Header.
rep("""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R1

- **Date:** 2026-12-13.
- **Status:** REVISED (R1). NOT APPROVED. NOT STARTED.
  - R1 replaces the original plan for any execution.
  - The original plan stays as published: `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit
    030a1cf, SHA-256 09852b3d…430b.
  - Nothing in R1 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.""",
"""# C6B7D9 RF4: plan for a bounded resource assessment of Nethermind 2.3.0, revision R2

- **Date:** 2026-12-13.
- **Status:** REVISED (R2). NOT APPROVED. NOT STARTED.
  - R2 replaces the original plan and revision R1 for any execution.
  - Both stay as published:
    - the original plan, `reports/c6b7d9-p1b-review-addendum/ppcr_c6b7d9_rf4_plan.md`, in commit 030a1cf, SHA-256
      09852b3d…430b;
    - R1, `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_plan_r1.md`, in commit e7c58bc, SHA-256 0869d188…eaed.
  - Nothing in R2 runs until the owner's approvals are recorded (section 12).
  - No tool for it has been written.""")
rep("""- **Why R1 exists:** ChatGPT accepted the original plan on condition of a documented revision (2026-12-13).
  `ppcr_c6b7d9_rf4_revision_1.md` lists each required change and where R1 makes it.""",
"""- **Why R2 exists:** ChatGPT found that R1 makes the six required changes at the documentation level. It pointed out
  three remaining inconsistencies and several qualifications (2026-12-13).
  - `ppcr_c6b7d9_rf4_revision_2.md` lists each, and where R2 deals with it.
  - R1's own changes are listed in `reports/c6b7d9-rf4-plan-revision-1/ppcr_c6b7d9_rf4_revision_1.md`.""")

# Section 2.
rep("R1 keeps three kinds of numbers apart, and labels every number in its records and report with its kind.",
    "R2 keeps three kinds of numbers apart, and labels every number in its records and report with its kind.")
rep("| **Extrapolation** | A planning estimate for ranges or runs RF4 does not cover, made by the formulas in section 14 | ASSUMPTION: exploratory, and not a validated upper bound |",
    "| **Extrapolation** | A planning estimate, or a high planning scenario, for ranges or runs RF4 does not cover, made by the formulas in section 14 | ASSUMPTION: exploratory. Neither a validated nor a statistical upper bound |")

# Section 4.2.
rep("""  (DEF-07). That it is correct is an ASSUMPTION, and it stays one.""",
    """  (DEF-07). That it is correct is an ASSUMPTION of the experiment, and it stays one. DEF-07 stays OUTSTANDING.""")
rep("**How R1's file is made (TR1).**", "**How the file is made (TR1).**")

# Section 4.5.
rep("""- The growth at every restart is measured and reported (section 6).

**Targets.**""",
"""- The growth at every restart is measured and reported (section 6).

**Why every session keeps its query-only run.** ChatGPT suggested, as an efficiency, that sessions after the first
could query the node inside a completed import run and save a restart. R2 keeps the query-only run in every session:

- the saving would be about a minute a session: P1B's restarts reached RPC in 13 to 62 seconds;
- each query-only run also shows that the database reopens after a clean shutdown, before the next session depends
  on it;
- one path is simpler to test than two.

The evidence collected is the same either way. A later revision may adopt the change if RF4's session times show
that it matters.

**Targets.**""")

# Section 4.6.
rep("| Every block between was executed exactly once, in order | NOT_ESTABLISHED. Neither a successful restart nor equal state roots at archive ends establish it |",
    "| Every block between was executed exactly once, in order | NOT_ESTABLISHED. Neither a successful restart nor equal state roots at archive ends establish it. It stays NOT_ESTABLISHED unless qualified independent review supports a stronger claim |")

# Section 5.
rep("""- At 8 hours, anything still running is force-stopped.""",
"""- At 8 hours, any node still running is force-stopped. The runner then still makes the final checks of phase E.

**Ending the computation is not completing the session.**

- A session's evidence is complete only when phase D's queries (the head and every AC5 check) and phase E's final
  gate reading and input checks are done (AC6).
- A forced stop ends the computation. If it comes before the evidence is complete, the session is INCOMPLETE. It is
  never MEASURED or MEASURED_TO_CAP (section 7).""")

# Section 6.
rep("| The node's working set, private bytes and commit | Every 2 s, including start-up and shutdown | C, D |",
    "| The node's working set, private bytes, commit and page-fault count | Every 2 s, including start-up and shutdown | C, D |")
rep("| The computer's available physical memory | Every 2 s | B to E |",
    "| The computer's available physical memory, and its commit charge and commit limit | Every 2 s | B to E |")
rep("""**Overheads are reported separately and included in every total.** For each session:""",
"""**Memory pressure is reported in full.** The working set alone does not show every form of memory pressure. The
report gives, side by side:

- the sampled peaks of the node's working set, private bytes and commit;
- the computer's lowest available memory and highest commit charge.

**Not measured.**

- Paging to disk, processor throttling and the state of the storage caches are not measured.
- The page-fault count includes faults served from memory, so it shows paging only indirectly.
- These are limitations of every RF4 figure (section 9).

**Overheads are reported separately and included in every total.** For each session:""")
rep("Section 14 uses them in P2's estimates.", "Section 14 uses them in P2's estimates, and counts each second once.")

# Section 7.
rep("| AC6 | **Completeness:** <ul><li>no gap longer than 5 minutes in the progress lines or in any resource series, in any phase;</li><li>every phase event recorded;</li><li>sleep and resume events recorded</li></ul> |",
    "| AC6 | **Completeness:** <ul><li>no gap longer than 5 minutes in the progress lines or in any resource series, in any phase;</li><li>every phase event recorded;</li><li>sleep and resume events recorded;</li><li>the evidence collection completed: phase D's queries (the head and every AC5 check), and phase E's final gate reading and input checks</li></ul> |")
rep("""| VALIDITY_FAILED | AC5 failed. This is a finding: RF4 pauses |
| INVALID | AC1, AC2, AC3 or AC4 failed. If AC1 failed, RF4 ends under IC5 |
| NOT_RUN | |

**RF4's verdict:**""",
"""| VALIDITY_FAILED | AC5 failed. This is a finding: RF4 pauses |
| INCOMPLETE | AC6 failed: a gap in the records, a missing phase event, or evidence collection not completed, for example after a forced stop. The measurements are kept and labelled. Archives or intervals that span a gap are left out of the estimates, and the report lists them |
| INVALID | AC1, AC2, AC3 or AC4 failed. If AC1 failed, RF4 ends under IC5 |
| NOT_RUN | |

**The verdict depends on the evidence collected, not on how the computation ended.**

- When more than one verdict applies, the first in this order is given: INVALID, IMPORT_REJECTED, VALIDITY_FAILED,
  INCOMPLETE, MEASURED_TO_CAP, MEASURED.
- If the final gate reading is missing, containment for the end of the session is NOT_ESTABLISHED, and the session
  is INCOMPLETE. It is not a containment failure unless a check actually failed.

**RF4's verdict:**""")
rep("| PARTIAL | At least session 1 was measured, but RF4 stopped before the ceiling: at D1, or at the session or time limit |",
    "| PARTIAL | At least session 1 was MEASURED or MEASURED_TO_CAP, but RF4 stopped before the ceiling, at D1 or at the session or time limit, or a session ended INCOMPLETE |")

# Section 9.
rep("| The session structure | The number of restarts and their overheads depend on the session length P2 uses |",
    "| Throttling, caching and paging | A hot processor may slow down. Disk and Windows caches change speed between runs. Paging slows a computer that is short of memory. RF4 does not measure throttling or cache state, and sees paging only indirectly (section 6). These vary between sessions even in one environment |\n| The session structure | The number of restarts and their overheads depend on the session length P2 uses |")

# Section 10.
rep("""- The forced stops and the free-space floor are the last protections. If any budget is exceeded, the report says
  so, with the sampled values.

## 11. Stop conditions""",
"""- The forced stops and the free-space floor are the last protections. If any budget is exceeded, the report says
  so, with the sampled values.

**The margins are reassessed from RF4's own observations.** After each session, the evaluation reports:

- the largest rise between two consecutive samples, for the data folder and for the node's working set;
- how far each stop went past its threshold, if one was reached.

If a rise is more than half of its margin, or a stop went past its budget, Claude proposes new thresholds in a new
revision. It needs the owner's approval before the next session. No tool changes a threshold while it runs.

## 11. Stop conditions""")

# Section 11.
rep("| SC3 | **Memory:** a memory threshold in section 10 is passed | Graceful stop | C, D |",
    "| SC3a | **The node's memory:** its working set passes 7 GB | Graceful stop | C, D |\n| SC3b | **The computer's memory:** available physical memory below 1.5 GB for 30 s | In phase B, the node is not started and the session ends. In C and D, graceful stop. In E, recorded | B to E |")

# Section 12.
rep("| AP1 | **This revision, R1,** by its SHA-256 | Any tool-v4 work |",
    "| AP1 | **This revision, R2,** by its SHA-256 | Any tool-v4 work |")

# Section 13.
rep("<li>applies the time rules in section 5;</li>",
    "<li>applies the time rules in section 5;</li><li>makes phase E's final checks even after a forced stop of the node;</li>")
rep("| TR6 | **The evaluator:** <ul><li>AC1 to AC6 and the verdicts;</li><li>overheads per phase;</li><li>the formulas in section 14;</li><li>the three kinds of numbers, labelled as section 2 requires.</li></ul>It is fixed before session 1 |",
    "| TR6 | **The evaluator:** <ul><li>AC1 to AC6 and the verdicts, including INCOMPLETE and the order of verdicts;</li><li>overheads per phase, counting each second once;</li><li>the formulas in section 14, with the checks on the fit and their flags;</li><li>the three kinds of numbers, labelled as section 2 requires;</li><li>the margin reassessment in section 10.</li></ul>It is fixed before session 1 |")

# Section 14, replaced whole.
head, rest = s.split("## 14. From measurements to P2's planning estimates\n", 1)
_, tail = rest.split("## 15. Records, outputs and plan versions\n", 1)
s14 = """## 14. From measurements to P2's planning estimates

These formulas are fixed now, as rule T3 requires.

- **The measured inputs are VERIFIED,** within their sampling.
- **The estimates are exploratory planning estimates, classified ASSUMPTION.** They are not validated upper bounds.
  In particular, they assume that Nethermind's cost follows geth's in ranges RF4 does not reach, such as the 2016
  attack blocks.
- **The high figures are planning scenarios,** not statistical upper bounds.
- **P2's plan sets its own operational limits and stop conditions,** because these estimates are not bounds.

**Notation.** e is an archive, 0 to 549. K is the last archive RF4 completes.

- **t_N(e):** Nethermind's import seconds for archive e, from its progress lines. Each import run's first archive is
  left out of the fits, because it may include warm-up. It stays in the measured totals.
- **t_G(e):** geth's import seconds for archive e, from C5I's record.
  - Epoch 299 takes the mean of epochs 298 and 300.
  - Archives 0 to 15 take epoch 16's value.
- **d_N(e):** Nethermind's data folder, in bytes on disk, after archive e. It is net of the arena files restarts add,
  which are counted in O below.
- **d_G(e):** geth's database bytes after archive e, from C5I's record.

**Every second of a session is counted once.** The phase events (section 6) divide each session's time into two
parts that do not overlap:

- **Import time:** from each import run's first progress line to its last.
- **Overhead:** everything else from the start of phase B to FINISHED. It includes:
  - the containment wait;
  - the import run's start-up and shutdown;
  - the whole query-only run, with its own start-up and shutdown;
  - the final checks.
- **v** is one session's overhead, defined this way. v_max is the largest seen. No start-up or shutdown is counted
  both in v and in a separate term.

**Time.**

1. Fit t_N(e) = a + b × t_G(e) by least squares, over the measured archives from 16 to K.
2. Import, central: T_import,c is the sum, over all 550 archives, of a + b × t_G(e).
3. Import, high planning scenario: T_import,h is the same sum with b_h in place of b, where b_h = max(b + 2 × SE(b),
   1).
4. Sessions: S = T_import ÷ w, rounded up, where w is the import window per session that P2's plan would use.
5. In all:
   - T_c = T_import,c + S_c × v (the mean v);
   - T_h = T_import,h + S_h × v_max.
6. Also reported: the floor 550 × a, the fit's residuals, and how much of geth's time lies beyond K.

**The fit is checked before it is used.** A least-squares fit to light blocks may predict heavy ones badly. The
evaluator flags the model if any of these hold, and reports the flag beside every estimate built on it:

- a or b is negative, or any predicted t_N(e) is zero or negative;
- a straight line fitted to the residuals, against t_G(e) or against e, has a slope more than twice its standard
  error;
- the fit explains little of the variation (R² below 0.5);
- the largest t_G(e) beyond K is more than 10 times the largest within the fit. This is far extrapolation, and the
  factor is reported. In geth's record, the slowest epoch took 3,811 seconds, against at most 97 seconds before
  block 1,925,120. So this flag is expected to be raised.

**A flagged model is never accepted silently.**

- Its estimates are reported with the flag, never as if they were reliable.
- Beside them, the evaluator reports a simpler model: the ratio of t_N to t_G over the measured range, applied to
  geth's remaining time.

**Disk.**

1. Ratio: r(e) = d_N(e) ÷ d_G(e), for archives from 63 to K. From there on, geth's database is at least 2.79 GB.
2. O is the restart allowance: 25 arena files for the first restart, 1 for allocation granularity, plus the measured
   growth per later restart times S.
3. Central: D_c = r(K) × d_G(549) + O.
4. High planning scenario: D_h = 1.25 × the largest r(e) × d_G(549) + O.
5. The evaluator flags the ratio if a straight line fitted to r(e) over the last 32 measured archives has a slope more
   than twice its standard error.

**Memory.**

1. M_c is the highest sampled working set in any phase of any session.
2. High planning scenario: M_h = max(2 × M_c, 5.44 GB), where 5.44 GB is geth's peak.
3. The same is done for the node's private bytes and commit, and for the computer's commit charge. They are reported
   beside the working set (section 6).

**How each estimate is reported:**

- its inputs, which are measurements;
- its formula, and any flag;
- the environment its inputs were measured in, and section 9's transfer limits where they apply;
- what it cannot capture.

"""
s = head + s14 + "## 15. Records, outputs and plan versions\n" + tail

# Section 15.
rep("- The original plan (030a1cf) and R1 stay as published.",
    "- The original plan (030a1cf), R1 (e7c58bc) and R2 stay as published.")
rep("- Any further change is a new revision file (R2, R3 and so on), never an edit of a published one.",
    "- Any further change is a new revision file (R3 and so on), never an edit of a published one.")

assert "R1 keeps" not in s and "This revision, R1" not in s and "high planning estimate" not in s
with open(dst, "x", encoding="utf-8", newline="\n") as f:
    f.write(s)
print("R2 written:", dst, len(s.encode("utf-8")), "bytes")
