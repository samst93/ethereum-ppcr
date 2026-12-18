"""C6B7D9 RF4: which code and which test covers each rule of plan R4 and clarifications CL-6 to CL-14.

The table below was written by hand, by comparing the plan with tool-v4's code. This script checks that every function and
test it names exists, and that the tests passed in the recorded results, then writes the table as Markdown. It cannot show
that the code is right, only that the table points at something real. "Not yet" names what no test on this PC can show.

Usage: python -I ppcr_c6b7d9_rf4_trace.py --tools tool-v4 --results DIR --out-md NEW.md --out-json NEW.json
"""
import argparse
import ast
import json
import os
import sys

R, M, N, EV, K, P = "runner", "monitor", "node", "evaluate", "kit", "prepare"
# rule, what it asks, code ("file:function"), tests ("suite:name"), what is not shown yet
ROWS = [
    ("TR1; 4.1, 4.2", "Archives 0 to 234 checked against C6B7D8's pins; accumulator file with its provenance; expected values from the archives and C5I, which must agree", ["prepare:main", "prepare:header_at", "kit:archive_problems", "kit:cmd_config"], ["kit:archive_pins"], "The session configuration is made once the tool is final. The preparation itself ran on the genuine archives (run/prepare)"),
    ("TR2; 6", "The measurements and their intervals", ["monitor:_memory_loop", "monitor:_disk_loop", "monitor:_gate_loop", "sysread:folder", "sysread:process"], ["parts:windows_readings", "runner:real parts"], "24 hours of readings beside the real node"),
    ("TR2; 10", "Admission checks before every node start; phase D's room kept free", ["monitor:admission", "monitor:conditions", "runner:admit", "runner:last_check", "monitor:gate_now", "monitor:memory_now", "evaluate:unchecked_starts", "node:start"], ["parts:r4_numbers", "parts:admission_rules", "runner:disk reserve", "runner:TV4-02 gate", "runner:TV4-02 watcher", "runner:TV4-02 owner", "runner:TV4-02 power", "runner:TV4-02 query", "runner:F8-01 import", "runner:F8-01 query", "runner:F8-01 comes back", "runner:F8-02 memory", "runner:F8-02 disk", "runner:F8-02 mains", "evaluate:launch_checks"], "The instant between the last check and the program's first instruction"),
    ("TR3; 5", "The query-only run, phase D", ["runner:run_node", "query:check_node"], ["runner:d1", "runner:wrong state root"], "The real node's answers"),
    ("TR4; 5", "Phases A to E, the time rules, the final checks after a forced stop", ["runner:phase_a", "runner:phase_b", "runner:phase_c_and_d", "runner:phase_e"], ["runner:d1", "runner:time limit", "runner:forced stop", "runner:dry run"], "A whole run offline: the dry run on the laptop comes first"),
    ("TR4; 8", "A reconnection suspends RF4", ["netevents:connections", "runner:events_since"], ["parts:network_events", "runner:reconnected"], ""),
    ("TR5; 12; CL-6", "Approval records: the hash typed by the owner, plan, tools and configuration named, used once", ["runner:approval", "runner:evaluated", "approval:main", "kit:cmd_approvals"], ["runner:approvals", "runner:F9-02 named evaluation", "kit:approval_records", "kit:approvals_manifest"], ""),
    ("TR6; IC6; AC1-AC6; I-25", "Accept only complete, consistent session evidence",
     ["evaluate:lacking", "evaluate:not_on_record", "evaluate:records_manifest", "evaluate:ends_absent", "evaluate:evaluate"],
     ["runner:real parts", "evaluate:nothing_is_taken_for_granted", "evaluate:conflicting_records", "evaluate:inconsistent_progress",
      "evaluate:stale_manifest", "evaluate:missing_answer", "evaluate:unreadable_session"], "Synthetic sessions only"),
    ("TR6; 7; CL-13", "AC1 to AC6, the session verdicts and their order, RF4's verdict", ["evaluate:ac1", "evaluate:evaluate", "evaluate:ends_wrong", "evaluate:rf4_verdict"], ["evaluate:session_verdicts", "evaluate:bad_endings", "evaluate:whole_verdicts", "evaluate:full_day"], ""),
    ("TR6; 14; CL-12", "The estimates, the fit's checks and their flags", ["evaluate:time_model", "evaluate:estimates", "evaluate:walk", "evaluate:import_time", "evaluate:set_aside", "evaluate:geth_record", "evaluate:readable", "evaluate:all_estimates", "evaluate:never_collected"], ["evaluate:early_ends_count", "evaluate:every_session_reaches_the_estimates", "evaluate:worked_example", "evaluate:import_time_accounts", "evaluate:finding_sessions", "evaluate:no_time_fit", "evaluate:odd_durations_and_partial_imports", "evaluate:interrupted_sessions", "evaluate:time_model_checks", "evaluate:geth_figures", "evaluate:least_squares", "evaluate:squared_term"], "Real measurements"),
    ("TR6; 4.5; CL-9", "The targeting rule, and the same target computed again", ["target:choose_target", "evaluate:recompute_targets", "evaluate:all_targets"], ["evaluate:every_session_reaches_the_estimates", "parts:target_worked_example", "parts:target_few_archives", "parts:target_geth_edge_cases", "parts:target_full_session_window", "runner:rule"], ""),
    ("TR6; 10; CL-4", "The margins: rises, overshoots, shutdown growth, budgets reached", ["evaluate:margins", "evaluate:all_margins", "evaluate:rises", "evaluate:overshoots"], ["evaluate:margin_triggers"], ""),
    ("4.6", "What is recorded at every stop and resume, and its classes", ["evaluate:continuity", "evaluate:chain"], ["evaluate:worked_example", "evaluate:every_session_reaches_the_estimates", "runner:rule"], "A real import stopped partway: never done in P1 or P1B"),
    ("TR7; T4", "Records copied with personal data replaced; a screen that refuses the laptop's names", ["collect:collect", "stage:stage", "stage:findings"], ["kit:collector", "kit:publishing_screen"], "The laptop's computer name is not known here, so the screen cannot look for it"),
    ("TR8", "Tests on both computers; the online checks; a dry run on the real inputs", ["runner:run"], ["runner:dry run"], "Freezes 8 to 10 ran on the laptop on 2026-12-15 and freeze 12 on 2026-12-18, each with a dry run. Freeze 11 was withheld"),
    ("TR9; 9", "Kit 1 holds nothing genuine; manifests checked on both sides", ["kit:screen", "check:check"], ["kit:kit1_screen", "kit:checker"], ""),
    ("TR10; 9", "The setup record and the system-library check", ["setup:cmd_record", "pe:look", "sysread:windows_state"], ["kit:library_check", "kit:power_options", "parts:windows_state_rules"], "Whether the client runs there: only the client start check can show it"),
    ("TR11; CL-14", "Standard library only; tool-v4's own Keccak-256", ["keccak:keccak256", "python_record:main"], ["parts:keccak_vectors", "parts:keccak_differential"], ""),
    ("SC1; IC5; CL-1", "Containment: a failed gate check, a transmit counter or a watcher finding ends RF4", ["runner:phase_b", "monitor:_gate_judged", "common:gate_says", "common:judge_gate", "evaluate:wait", "runner:watcher_found", "runner:over", "runner:containment_state", "runner:suspensions", "evaluate:ac1"], ["runner:gate fails", "runner:adapter transmits", "runner:watcher finds", "runner:silent watcher", "runner:start check finds", "parts:gate_failures", "runner:TV4-03 final gate", "runner:TV4-03 final counters", "runner:TV4-03 final unmade", "parts:known_gate_texts", "parts:unknown_failures", "runner:F8-06 unknown failure", "runner:F8-03 review pause", "runner:F8-03 start check", "runner:F9-01 clean", "runner:F9-01 interface", "runner:F9-01 interface, probe", "runner:F9-01 counters", "runner:F9-01 counters, probe", "runner:F9-01 full check", "runner:F9-01 unknown", "runner:F9-01 unmade", "runner:F9-01 closed window", "runner:F9-01 closed window, probe", "runner:not offline", "runner:cannot check", "evaluate:wait_records"], "The real gate beside the real node on the laptop"),
    ("SC2; CL-7", "Disk: the thresholds, and phase D's own check repeated", ["monitor:conditions", "runner:phase_c_and_d"], ["runner:disk reserve", "parts:r4_numbers"], ""),
    ("SC3a to SC3c; CL-8", "Memory and commit; missing readings never count as good", ["monitor:conditions", "monitor:unread_for", "sysread:memory"], ["parts:stop_rules", "runner:memory missing", "parts:missing_disk", "parts:node_memory_missing", "runner:TV4-08 node unreadable"], ""),
    ("SC4, SC11", "The session's and the query-only run's time limits", ["runner:run_node", "node:tick"], ["runner:time limit", "runner:forced stop", "parts:day_of_readings"], "The limits at their real length"),
    ("SC5", "No progress", ["runner:run_node", "node:_progress"], ["runner:stall", "parts:progress_lines"], ""),
    ("SC6", "The client exits or reports an import error: the session ends", ["runner:phase_c_and_d", "node:poll"], ["runner:import error", "runner:node exits"], ""),
    ("SC7; AC5", "Any difference in a block hash or state root", ["query:check_block", "evaluate:ends_wrong"], ["runner:wrong state root", "evaluate:session_verdicts"], ""),
    ("SC8", "The head passes the target", ["runner:run_node", "runner:phase_c_and_d", "evaluate:judge"], ["runner:passes target", "runner:TV4-05 query overshoot", "evaluate:overshoot_after_a_stop"], ""),
    ("SC9", "The computer sleeps", ["monitor:_note_pause", "runner:power_events", "evaluate:judge"], ["runner:sleeps", "runner:late start"], "A real sleep: the tests freeze the runner instead"),
    ("SC10", "The owner stops the session", ["runner:_on_ctrl_c"], ["runner:owner stops", "runner:owner stops waiting"], ""),
    ("SC12; CL-10", "Battery power, and phase D's deadline", ["monitor:mains_steady", "runner:admit"], ["runner:battery comes back", "runner:battery brief", "runner:battery stays", "parts:mains_steady", "runner:TV4-02 deadline"], ""),
    ("AC3; CL-11; TR6", "The client runs from the files P1's bundle manifest lists: looked at before and after every run, and judged again by the evaluator",
     ["bundle:load", "bundle:listing", "bundle:compare", "runner:program_files", "evaluate:program_files", "evaluate:judge"],
     ["parts:private_keystore", "parts:program_files", "runner:F10-01 whole", "runner:F10-01 before", "runner:F10-01 dry run", "runner:F10-01 start check, changed", "runner:F10-01 start check, extra", "runner:F10-01 changed after",
      "runner:F10-01 missing after", "runner:F10-01 extra after", "runner:F10-01 folder after", "runner:F10-01 unreadable after", "runner:F10-01 unlisted after", "runner:F10-01 not looked at",
      "runner:F10-01 forced stop", "evaluate:no_evidence_for_the_files", "evaluate:files_in_ac3"], "The 596 files on the laptop: not yet looked at"),
    ("CL-11", "The client start check, and no session before it has passed", ["runner:start_check", "runner:start_check_problem"], ["runner:TV4-01 start check first", "runner:TV4-02 probe", "runner:F8-01 probe", "runner:F8-Q4 changed tools", "runner:start check", "runner:start check exit code", "runner:start check timeout", "runner:start check database"], "Nethermind on the laptop: needs AP4"),
    ("T2; T5; 4.5", "The .NET folder set by the launcher; the node ends with the runner; failed and abrupt sessions kept and counted; the next block follows the head", ["node:bundle_dir_problem", "node:let_run", "runner:abrupt_end", "runner:wind_down", "runner:session_checks"], ["runner:TV4-11 job object", "runner:TV4-06 crash", "runner:TV4-10 first block", "runner:fault deadline", "runner:closed window", "runner:runner fault", "runner:node refused", "runner:stuck window"], ""),
]
TESTS = {"parts": "tests", "kit": "tests", "runner": "cases", "evaluate": "tests"}


def functions(path):
    with open(path, encoding="utf-8") as f:
        return {n.name for n in ast.walk(ast.parse(f.read())) if isinstance(n, ast.FunctionDef)}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--tools", "--results", "--out-md", "--out-json"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    have, passed, bad, used = {}, {}, [], set()
    for s, key in TESTS.items():
        with open(os.path.join(a.results, s + "_test.json"), encoding="utf-8") as f:
            passed[s] = {x["name"]: x["passed"] for x in json.load(f)[key]}
    for rule, _, code, tests, _ in ROWS:
        for c in code:
            f, name = c.split(":")
            if f not in have:
                have[f] = functions(os.path.join(a.tools, "ppcr_c6b7d9_rf4_%s.py" % f))
            if name not in have[f]:
                bad.append("%s: no function %s" % (rule, c))
        for t in tests:
            s, name = t.split(":")
            used.add((s, name))
            if not passed[s].get(name):
                bad.append("%s: no passed test %s" % (rule, t))
    unused = sorted("%s:%s" % (s, n) for s in passed for n in passed[s] if (s, n) not in used)
    rec = {"Stage": "C6B7D9 RF4: plan R4 and CL-6 to CL-14 against tool-v4", "Rows": [dict(zip(("rule", "asks", "code", "tests", "notYet"), r)) for r in ROWS],
           "Functions": sum(len(r[2]) for r in ROWS), "TestsNamed": len(used), "TestsNotNamed": unused, "RulesWithoutATest": [r[0] for r in ROWS if not r[3]], "Problems": bad,
           "Status": "PASS_ALL_NAMES_EXIST" if not bad else "FAIL"}
    with open(a.out_json, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=1)
        f.write("\n")
    with open(a.out_md, "x", encoding="utf-8", newline="\n") as f:
        f.write("# C6B7D9 RF4: the plan's rules against tool-v4\n\nMade by `tool/ppcr_c6b7d9_rf4_trace.py`, which checks that each function exists and each test passed. "
                "The pairing is Claude's own, by reading. It is not evidence that the code is right.\n\n"
                "| Rule | What it asks | Code | Tests | Not shown yet |\n|---|---|---|---|---|\n")
        for rule, asks, code, tests, todo in ROWS:
            f.write("| %s | %s | %s | %s | %s |\n" % (rule, asks, ", ".join("`%s`" % c for c in code), ", ".join("`%s`" % t for t in tests) or "**none**", todo))
    print(rec["Status"], "| rules", len(ROWS), "| tests named", len(used), "| not named:", unused, "| no test:", rec["RulesWithoutATest"])
    for b in bad:
        print("  ", b)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
