# C6B7D9 RF4: the plan's rules against tool-v4

Made by `tool/ppcr_c6b7d9_rf4_trace.py`, which checks that each function exists and each test passed. The pairing is Claude's own, by reading. It is not evidence that the code is right.

| Rule | What it asks | Code | Tests | Not shown yet |
|---|---|---|---|---|
| TR1; 4.1, 4.2 | Archives 0 to 234 checked against C6B7D8's pins; accumulator file with its provenance; expected values from the archives and C5I, which must agree | `prepare:main`, `prepare:header_at`, `kit:archive_problems`, `kit:cmd_config` | `kit:archive_pins` | The session configuration is made once the tool is final. The preparation itself ran on the genuine archives (run/prepare) |
| TR2; 6 | The measurements and their intervals | `monitor:_memory_loop`, `monitor:_disk_loop`, `monitor:_gate_loop`, `sysread:folder`, `sysread:process` | `parts:windows_readings`, `runner:real parts` | 24 hours of readings beside the real node |
| TR2; 10 | Admission checks before every node start; phase D's room kept free | `monitor:admission`, `monitor:conditions`, `runner:admit` | `parts:r4_numbers`, `parts:admission_rules`, `runner:disk reserve` |  |
| TR3; 5 | The query-only run, phase D | `runner:run_node`, `query:check_node` | `runner:d1`, `runner:wrong state root` | The real node's answers |
| TR4; 5 | Phases A to E, the time rules, the final checks after a forced stop | `runner:phase_a`, `runner:phase_b`, `runner:phase_c_and_d`, `runner:phase_e` | `runner:d1`, `runner:time limit`, `runner:forced stop`, `runner:dry run` | A whole run offline: the dry run on the laptop comes first |
| TR4; 8 | A reconnection suspends RF4 | `netevents:connections`, `runner:events_since` | `parts:network_events`, `runner:reconnected` |  |
| TR5; 12; CL-6 | Approval records: the hash typed by the owner, plan, tools and configuration named, used once | `runner:approval`, `approval:main`, `kit:cmd_approvals` | `runner:approvals`, `kit:approval_records`, `kit:approvals_manifest` |  |
| TR6; 7; CL-13 | AC1 to AC6, the session verdicts and their order, RF4's verdict | `evaluate:ac1`, `evaluate:evaluate`, `evaluate:ends_wrong`, `evaluate:rf4_verdict` | `evaluate:session_verdicts`, `evaluate:bad_endings`, `evaluate:whole_verdicts` |  |
| TR6; 14; CL-12 | The estimates, the fit's checks and their flags | `evaluate:time_model`, `evaluate:estimates`, `evaluate:walk`, `evaluate:geth_record` | `evaluate:worked_example`, `evaluate:time_model_checks`, `evaluate:geth_figures`, `evaluate:least_squares`, `evaluate:squared_term` | Real measurements |
| TR6; 4.5; CL-9 | The targeting rule, and the same target computed again | `target:choose_target`, `evaluate:recompute_targets` | `parts:target_worked_example`, `parts:target_few_archives`, `parts:target_geth_edge_cases`, `parts:target_full_session_window`, `runner:rule` |  |
| TR6; 10; CL-4 | The margins: rises, overshoots, shutdown growth, budgets reached | `evaluate:margins`, `evaluate:rises`, `evaluate:overshoots` | `evaluate:margin_triggers` |  |
| 4.6 | What is recorded at every stop and resume, and its classes | `evaluate:continuity` | `evaluate:worked_example`, `runner:rule` | A real import stopped partway: never done in P1 or P1B |
| TR7; T4 | Records copied with personal data replaced; a screen that refuses the laptop's names | `collect:collect`, `stage:stage`, `stage:findings` | `kit:collector`, `kit:publishing_screen` | The laptop's computer name is not known here, so the screen cannot look for it |
| TR8 | Tests on both computers; the online checks; a dry run on the real inputs | `runner:run` | `runner:dry run` | Freeze 6 has not run on the laptop. The dry run follows kit 2 |
| TR9; 9 | Kit 1 holds nothing genuine; manifests checked on both sides | `kit:screen`, `check:check` | `kit:kit1_screen`, `kit:checker` |  |
| TR10; 9 | The setup record and the system-library check | `setup:cmd_record`, `pe:look`, `sysread:windows_state` | `kit:library_check`, `kit:power_options`, `parts:windows_state_rules` | Whether the client runs there: only the client start check can show it |
| TR11; CL-14 | Standard library only; tool-v4's own Keccak-256 | `keccak:keccak256`, `python_record:main` | `parts:keccak_vectors`, `parts:keccak_differential` |  |
| SC1; IC5; CL-1 | Containment: a failed gate check, a transmit counter or a watcher finding ends RF4 | `monitor:_gate_loop`, `runner:watcher_found`, `runner:over` | `runner:gate fails`, `runner:adapter transmits`, `runner:watcher finds`, `runner:silent watcher`, `runner:start check finds`, `parts:gate_second_reading` | The real gate beside the real node on the laptop |
| SC2; CL-7 | Disk: the thresholds, and phase D's own check repeated | `monitor:conditions`, `runner:phase_c_and_d` | `runner:disk reserve`, `parts:r4_numbers` |  |
| SC3a to SC3c; CL-8 | Memory and commit; missing readings never count as good | `monitor:conditions`, `sysread:memory` | `parts:stop_rules`, `runner:memory missing` |  |
| SC4, SC11 | The session's and the query-only run's time limits | `runner:run_node`, `node:tick` | `runner:time limit`, `runner:forced stop` | The limits at their real length |
| SC5 | No progress | `runner:run_node`, `node:_progress` | `runner:stall`, `parts:progress_lines` |  |
| SC6 | The client exits or reports an import error: the session ends | `runner:phase_c_and_d`, `node:poll` | `runner:import error`, `runner:node exits` |  |
| SC7; AC5 | Any difference in a block hash or state root | `query:check_block`, `evaluate:ends_wrong` | `runner:wrong state root`, `evaluate:session_verdicts` |  |
| SC8 | The head passes the target | `runner:run_node`, `evaluate:evaluate` | `runner:passes target` |  |
| SC9 | The computer sleeps | `monitor:_note_sleep`, `runner:power_events` | `runner:sleeps`, `runner:late start`, `parts:gate_second_reading` | A real sleep: the tests freeze the runner instead |
| SC10 | The owner stops the session | `runner:_on_ctrl_c` | `runner:owner stops`, `runner:owner stops waiting` |  |
| SC12; CL-10 | Battery power, and phase D's deadline | `monitor:mains_steady`, `runner:admit` | `runner:battery comes back`, `runner:battery brief`, `runner:battery stays`, `parts:mains_steady` |  |
| CL-11 | The client start check | `runner:start_check` | `runner:start check`, `runner:start check exit code`, `runner:start check timeout`, `runner:start check database` | Nethermind on the laptop: needs AP4 |
| T2; T5 | The .NET folder set by the launcher; failed and abrupt sessions kept and counted | `node:bundle_dir_problem`, `runner:abrupt_end`, `runner:wind_down` | `runner:closed window`, `runner:runner fault`, `runner:node refused`, `runner:stuck window` |  |
