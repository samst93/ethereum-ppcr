# Deviation in run P1-N1-a2: the bundle was unpacked into the user's temporary folder

- **Found:** 2026-12-12, after the last run, by searching the user's AppData and temporary folders for Nethermind-
  or .NET-named folders created since the first run.
- **Operator error:** plan revision 1 has every Nethermind process run with `DOTNET_BUNDLE_EXTRACT_BASE_DIR`
  pointing at `D:\PPCR_C6B7D9_PILOT\dotnet-extract`.
  - The launcher passes on the environment of the command that starts it, and does not set this variable itself.
  - The six earlier runs were started with it set. Their launch records list it under `DotnetEnvironmentPresent`.
  - The corrective sequence was started without it. P1-N1-a2's record lists none.
- **Result:** the .NET host unpacked the bundle into its default folder, `%TEMP%\.net\nethermind\1cQcSG76FcIB`,
  outside the pilot's folders: 597 files, about 245 MB, created at 21:14:26 to 21:14:28 UTC. The node's own log
  shows it loading files from there.
- **Check, in this folder:** the bundle tool's existing `check-extract`, against the bundle manifest.
  - **Its status is FAIL,** because one file is not in the manifest: `log.txt` (5,277 bytes). It is the node's
    own startup log ("Nethermind is starting up"), written into the folder it runs from.
  - **All 596 manifest files are present and equal:** 0 mismatched, 0 missing. The code that ran in P1-N1-a2 is
    therefore the verified release, as in the other runs.
- **Effect on the pilot's findings:** none on the network finding, which does not depend on where the bundle was
  unpacked.
- **The folder is left in place.** It holds nothing other than these files, and only Nethermind uses it. Removing
  it is the owner's decision.
