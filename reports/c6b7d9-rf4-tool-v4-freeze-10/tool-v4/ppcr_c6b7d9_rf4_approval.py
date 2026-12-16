"""C6B7D9 RF4, tool-v4: write an approval record in the form the runner checks (TR5, CL-6), from the owner's own words.

Used on the PC where Claude works, after the owner's message and never before it. The record names the plan and the
clarification record, tool-v4's pin, the configuration by SHA-256 and, for AP5, one session and its target. It prints the
record's SHA-256 in groups of 8, for the owner to type on the laptop.

Usage: python -I ppcr_c6b7d9_rf4_approval.py --kind AP4|AP5|AP6 --tool-sums HASH --config rf4_config.json
           --words "THE OWNER'S WORDS" --given UTC --out NEW.json [--session N --target D1|rule] [--ap6 HASH]
           [--first-block N] [--session-evaluation FILE] [--compatibility-assessment FILE]
           [--events-evaluated-until UTC --evaluation FILE]

--session-evaluation: Claude's written evaluation of what came before, as JSON: {"Type": "C6B7D9 RF4 evaluation record", "Runs":
[{"folder", "recordSha256" (null if it left no record), "reason"}], "Decision": what it supports}. It counts only for the runs it
names (F9-02). It is needed after a session or a start check whose containment evidence is not whole, and for --first-block
after a session that did not read the head. If the head is known, only its next block is accepted. --compatibility-assessment: Claude's written assessment, once a node has run, of whether the
client start check still holds for tools or a configuration that changed since. --events-evaluated-until and --evaluation, after a suspension
for a reconnection (plan section 8): both only once Claude has evaluated the case in writing.
"""
import argparse
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_rf4_common as C  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=("AP4", "AP5", "AP6"), required=True)
    for x in ("--tool-sums", "--config", "--words", "--given", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--session", type=int)
    ap.add_argument("--target", choices=("D1", "rule"))
    ap.add_argument("--ap6")
    ap.add_argument("--first-block", type=int)
    ap.add_argument("--session-evaluation")
    ap.add_argument("--compatibility-assessment")
    ap.add_argument("--events-evaluated-until")
    ap.add_argument("--evaluation")
    a = ap.parse_args()
    if a.kind == "AP5" and (a.session is None or a.target is None):
        ap.error("AP5 is for one session: --session and --target")
    if a.target == "rule" and not a.ap6:
        ap.error("a session past D1 needs the AP6 record's SHA-256: --ap6")
    if bool(a.events_evaluated_until) != bool(a.evaluation):
        ap.error("an evaluation of the network logs needs both its time and its written record")
    if not a.words.strip():
        ap.error("the owner's own words are needed")
    ev = C.read_json(a.session_evaluation) if a.session_evaluation else {}
    runs = ev.get("Runs") or []
    if a.session_evaluation and (ev.get("Type") != "C6B7D9 RF4 evaluation record" or not str(ev.get("Decision") or "").strip() or not runs
                                 or any(not x.get("folder") or not x.get("reason") or "recordSha256" not in x for x in runs)):
        ap.error("the evaluation must name each run by its folder and its record's SHA-256, with the reason, and the decision it supports")
    rec = {"Type": "C6B7D9 RF4 approval record", "Approval": a.kind, "Session": a.session, "Target": a.target,
           "PlanSha256": C.PLAN_SHA256, "ClarificationsSha256": C.CLARIFICATIONS_SHA256, "ToolSumsSha256": C.clean_hash(a.tool_sums),
           "ConfigSha256": C.sha256_file(a.config), "Ap6Sha256": C.clean_hash(a.ap6) if a.ap6 else None, "FirstBlock": a.first_block,
           "SessionEvaluationSha256": C.sha256_file(a.session_evaluation) if a.session_evaluation else None,
           "EvaluatedRuns": [{k: x[k] for k in ("folder", "recordSha256", "reason")} for x in runs] or None,
           "CompatibilityAssessmentSha256": C.sha256_file(a.compatibility_assessment) if a.compatibility_assessment else None,
           "EventsEvaluated": {"untilUTC": a.events_evaluated_until, "recordSha256": C.sha256_file(a.evaluation)} if a.evaluation else None,
           "OwnerWords": a.words.strip(), "GivenUTC": a.given, "RecordedUTC": C.utc(),
           "Covers": {"AP4": "tool-v4's pin, the configuration and the client start check", "AP6": "going past decision point D1",
                      "AP5": "session %s only; used once" % a.session}[a.kind],
           "WrittenBy": "Claude, from the repository owner's own message in chat"}
    C.write_json(a.out, rec)
    print("%s  %s" % (C.grouped(C.sha256_file(a.out)), os.path.basename(a.out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
