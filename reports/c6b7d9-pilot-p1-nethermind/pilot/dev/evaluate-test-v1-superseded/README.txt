Evaluator test, version 1 (PASS_EVALUATOR_TEST, 19 cases; superseded before any Nethermind run).
Plan revision 1 changed the evaluator: N5 now expects an invalid-difficulty rejection (Homestead moved to
block 1), and rejection reasons are read from each run's own stdout/stderr with line-level patterns instead of
the launcher's word counts. The new version is recorded in run/evaluate-test (21 cases).
