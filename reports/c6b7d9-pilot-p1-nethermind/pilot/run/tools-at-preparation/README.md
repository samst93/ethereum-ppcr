# Preparation-time tool versions

The preparation manifest (`pilot/PREPARATION_MANIFEST.sha256`) pins every pilot tool as prepared. Three tools were
changed later, each change recorded in a plan revision:

| Tool | Pinned at preparation | Changed by | Preparation version kept |
|---|---|---|---|
| `ppcr_c6b7d9_pilot_specs.py` | ea32cba37b921a66c62b1430041f3c52b46bda21d199f2a8776ab7b2a43e34f5 | Revision 2 (startup limits), revision 3 (`derive3`) | Yes, in this folder. Recovered afterwards; see below |
| `ppcr_c6b7d9_pilot_evaluate.py` | c478ae133377f9ddbbe50b828528f780610ecfbeeb159708779afc72c541cef8 | Revision 1 (rejection reasons read from each run's output), revision 3 (two verdicts, watcher findings) | No. Not recovered |
| `ppcr_c6b7d9_pilot_evaluate_test.py` | 09628b34c033ad6fa3ee76bc5afde4709426a328d4ac63fd5f06bd9861ed9bb2 | Revision 1 (19 cases to 21), revision 3 (29 cases) | No. Not recovered |

**How the specs tool was recovered.**

- The session transcripts record the assistant's Write and Edit calls on the pilot's files.
- A script replayed the calls on these three files in the transcripts' order, and hashed the text after each one.
- After one of the calls, the specs tool's bytes hash to the pinned value, so the copy here is byte-exact. Its hash
  is in `SHA256SUMS.txt`.
- The two evaluator files cannot be rebuilt this way: some of their changes were not made through those calls.
- The transcripts themselves stay on the owner's computer.

**What depends on the missing versions:** nothing that ran a node.

- The evaluator only reads records after the runs.
- The version used for the evaluation at stop record 1 is kept in `pilot/run/tools-at-stop1`.
- The final version is in `pilot/tool`.
- The specs that the runs used are in the node records, as each run's `spec.json`.
