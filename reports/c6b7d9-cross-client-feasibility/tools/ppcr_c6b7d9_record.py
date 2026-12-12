"""PPCR C6B7D9 part 1: check the assessment and record it in the owner's review package.

Checks, before writing anything:
  - every file pinned by the C6B7D8 manifest is unchanged, and the package holds nothing else;
  - the three baseline runs passed with exit code 0, each output names the script that made it,
    and the final output holds no path from the user's profile;
  - the report's tables use the directive's vocabulary: every claim exactly one of the eight
    classes, every acceptance criterion met, every source a claim cites listed in the sources file.
Then it copies the part's files into the package (never overwriting), writes a deterministic
evidence zip, the package manifest, and the machine-readable status.

Usage: python -I ppcr_c6b7d9_record.py --d9 DIR --review-dir DIR --c5g-dir DIR
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import sys
import zipfile

CLASSES = ["VERIFIED", "REPORTED", "CORROBORATED", "ASSUMPTION", "OUTSTANDING", "NOT_ESTABLISHED", "FAILED", "BLOCKED"]
D8_MANIFEST_SHA256 = "765aa2f5ec8cfbe63ea917549d22cb33ec435b871d0590440633f863fe1821e9"
D8_FINAL_REPORT_SHA256 = "95fd1fa8d0aad67e12423efd1f26c140295c06b0aa888d898bfdf075d92c49a1"
C5G_FILES = ["ppcr_v24_0c5g_report.json", "ppcr_v24_0c5g_replay_report.json", "ppcr_v24_0c5g2_report.json"]
FIXED_TIME = (1980, 1, 1, 0, 0, 0)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path):
    with open(path, "rb") as f:
        return sha256_bytes(f.read())


def fail(message):
    print("FAIL:", message)
    sys.exit(1)


def require(ok, message):
    if not ok:
        fail(message)


def parse_tables(text):
    """Rows of the report's ID tables, keyed by prefix. A row is '| ID | cell | ... |'."""
    patterns = {"C": r"C\d+", "AC": r"AC\d+", "I": r"I\d+", "A": r"A\d+", "L": r"L\d+",
                "R": r"R\d+", "B": r"B\d+", "CF": r"CF\d+", "P": r"P\d+"}
    tables = {k: [] for k in patterns}
    for line in text.splitlines():
        if not (line.startswith("| ") and line.endswith(" |")):
            continue
        cells = [c.strip() for c in line[2:-2].split(" | ")]
        for key, pattern in patterns.items():
            if re.fullmatch(pattern, cells[0]):
                tables[key].append(cells)
    return tables


def check_sequence(rows, prefix):
    ids = [r[0] for r in rows]
    require(ids == [f"{prefix}{i}" for i in range(1, len(ids) + 1)], f"{prefix} IDs not consecutive: {ids}")


def deterministic_zip(path, root, folders):
    entries = []
    for folder in folders:
        for dirpath, _, files in os.walk(os.path.join(root, folder)):
            for name in files:
                full = os.path.join(dirpath, name)
                entries.append((os.path.relpath(full, root).replace(os.sep, "/"), full))
    entries.sort()
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for arc, full in entries:
            info = zipfile.ZipInfo(arc, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            info.create_system = 3
            with open(full, "rb") as f:
                z.writestr(info, f.read())
    return [arc for arc, _ in entries]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--d9", required=True)
    ap.add_argument("--review-dir", required=True)
    ap.add_argument("--c5g-dir", required=True)
    a = ap.parse_args()
    started = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    home = os.path.expanduser("~").lower()

    # 1. The package as C6B7D8 left it.
    d8_manifest_path = os.path.join(a.review_dir, "ppcr_c6b7d8_manifest.json")
    require(sha256_file(d8_manifest_path) == D8_MANIFEST_SHA256, "C6B7D8 manifest changed")
    require(sha256_file(os.path.join(a.review_dir, "ppcr_c6b7d8_final_report.json")) == D8_FINAL_REPORT_SHA256,
            "C6B7D8 final report changed")
    d8_rows = json.load(open(d8_manifest_path, encoding="utf-8-sig"))
    for row in d8_rows:
        p = os.path.join(a.review_dir, row["File"])
        require(os.path.isfile(p) and os.path.getsize(p) == row["Bytes"] and sha256_file(p).upper() == row["SHA256"].upper(),
                f"pinned file changed: {row['File']}")
    expected = {r["File"] for r in d8_rows} | {"ppcr_c6b7d8_manifest.json", "ppcr_c6b7d8_final_report.json"}
    present = set(os.listdir(a.review_dir))
    require(present == expected, f"package holds unexpected files: {sorted(present - expected)} missing: {sorted(expected - present)}")
    previous = {"manifest": "ppcr_c6b7d8_manifest.json", "manifestSha256": D8_MANIFEST_SHA256,
                "filesChecked": len(d8_rows), "allMatch": True,
                "finalReport": "ppcr_c6b7d8_final_report.json", "finalReportSha256": D8_FINAL_REPORT_SHA256}

    # 2. Baseline runs.
    baseline_path = os.path.join(a.d9, "run", "ppcr_c6b7d9_baseline.json")
    baseline_text = open(baseline_path, encoding="utf-8").read()
    baseline = json.loads(baseline_text)
    require(baseline["Status"] == "PASS_BASELINE_RECORDED" and not baseline["Failures"], "baseline status")
    require(open(os.path.join(a.d9, "run", "baseline_exit.txt")).read().strip() == "exit=0", "baseline exit code")
    tool_path = os.path.join(a.d9, "tool", "ppcr_c6b7d9_baseline.py")
    require(baseline["Tool"]["sha256"] == sha256_file(tool_path), "baseline tool hash")
    require(home not in baseline_text.lower() and home.replace("\\", "/") not in baseline_text.lower(),
            "final baseline output contains a profile path")
    runs = []
    for n in (1, 2):
        folder = os.path.join(a.d9, "dev", f"baseline-run{n}")
        out = json.load(open(os.path.join(folder, "ppcr_c6b7d9_baseline.json"), encoding="utf-8"))
        script = os.path.join(folder, f"ppcr_c6b7d9_baseline_run{n}.py")
        require(open(os.path.join(folder, "baseline_exit.txt")).read().strip() == "exit=0", f"run {n} exit code")
        require(out["Status"] == "PASS_BASELINE_RECORDED", f"run {n} status")
        require(out["Tool"]["sha256"] == sha256_file(script), f"run {n} script differs from the hash it recorded")
        runs.append({"run": n, "toolSha256": out["Tool"]["sha256"], "exitCode": 0, "status": out["Status"],
                     "outputSha256": sha256_file(os.path.join(folder, "ppcr_c6b7d9_baseline.json")),
                     "location": f"dev/baseline-run{n}/ (local package only)",
                     "note": ["before the C5G reports were added",
                              "before the profile-path redaction; script rebuilt and matched to its recorded hash"][n - 1]})
    runs.append({"run": 3, "toolSha256": baseline["Tool"]["sha256"], "exitCode": 0, "status": baseline["Status"],
                 "outputSha256": sha256_file(baseline_path), "location": "run/ppcr_c6b7d9_baseline.json", "note": "final"})

    # 3. Report vocabulary and sources.
    report_path = os.path.join(a.d9, "ppcr_c6b7d9_report.md")
    report = open(report_path, encoding="utf-8").read()
    t = parse_tables(report)
    for prefix in ("C", "AC", "I", "A", "L", "R", "B", "CF", "P"):
        require(t[prefix], f"no {prefix} rows")
        check_sequence(t[prefix], prefix)
    claims = [{"ID": r[0], "Claim": r[1], "Classification": r[2], "Basis": r[3]} for r in t["C"]]
    for c in claims:
        require(c["Classification"] in CLASSES, f"{c['ID']} classification {c['Classification']!r}")
    require(all(r[2] == "Yes" for r in t["AC"]), "an acceptance criterion is not met")
    for r in t["I"]:
        require(r[2] in CLASSES + ["PARTIAL"], f"{r[0]} independence status {r[2]!r}")
    for r in t["B"]:
        require(r[2] in CLASSES, f"{r[0]} blocker status {r[2]!r}")
    sources_path = os.path.join(a.d9, "ppcr_c6b7d9_sources.json")
    sources = json.load(open(sources_path, encoding="utf-8"))
    source_ids = {s["id"] for s in sources["Sources"]}
    cited = set(re.findall(r"\bS\d+\b", report))
    require(cited <= source_ids, f"report cites unknown sources: {sorted(cited - source_ids)}")
    require(home not in report.lower(), "report contains a profile path")
    counts = {k: sum(1 for c in claims if c["Classification"] == k) for k in CLASSES}

    # 4. The C5G reports, pinned from this part on.
    for name in C5G_FILES:
        require(sha256_file(os.path.join(a.c5g_dir, name)) == baseline["Inputs"][name]["sha256"],
                f"{name} differs from the baseline's record")

    # 5. Write the package files (never overwriting).
    new_files = []

    def place(src, name):
        dst = os.path.join(a.review_dir, name)
        require(not os.path.exists(dst), f"{name} already exists in the package")
        shutil.copyfile(src, dst)
        new_files.append(name)

    place(report_path, "ppcr_c6b7d9_report.md")
    place(sources_path, "ppcr_c6b7d9_sources.json")
    place(baseline_path, "ppcr_c6b7d9_baseline.json")
    for name in C5G_FILES:
        place(os.path.join(a.c5g_dir, name), name)
    zip_name = "ppcr_c6b7d9_evidence.zip"
    zip_entries = deterministic_zip(os.path.join(a.review_dir, zip_name), a.d9, ["tool", "run", "dev"])
    new_files.append(zip_name)

    manifest_rows = []
    for name in sorted(os.listdir(a.review_dir)):
        p = os.path.join(a.review_dir, name)
        manifest_rows.append({"File": name, "Bytes": os.path.getsize(p), "SHA256": sha256_file(p).upper()})
    manifest_path = os.path.join(a.review_dir, "ppcr_c6b7d9_manifest.json")
    with open(manifest_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(manifest_rows, f, indent=2)
        f.write("\n")

    b = baseline
    status = {
        "Stage": "C6B7D9 part 1",
        "Title": "Cross-client reproducibility: feasibility assessment",
        "Date": "2026-12-12",
        "Status": "FEASIBILITY_ASSESSED",
        "ReproductionStatus": "NOT_STARTED",
        "ConsensusReadiness": "NOT_ESTABLISHED",
        "ClassificationVocabulary": CLASSES,
        "ChatGPTDispositionOfC6B7D8": {
            "date": "2026-12-12",
            "decision": "Accepted as reported complete within its documented scope",
            "qualifications": [
                "Historical commitment authentication depends on the published Portal accumulator.",
                "Full-range header verification uses one reference implementation.",
                "Different Geth versions do not constitute independent execution clients.",
                "The C5I cross-check covers the 534 explicitly listed epochs; baseline evidence remains separate.",
                "Independent human review and separate-environment reproduction remain outstanding.",
                "The original execution replay was not repeated during C6B7D8."],
            "note": "An AI assistant's review for the owner; not independent review."},
        "Claims": claims, "ClaimCounts": counts,
        "AcceptanceCriteria": [{"ID": r[0], "Criterion": r[1], "Met": r[2], "Evidence": r[3]} for r in t["AC"]],
        "Independence": {"".join(w.capitalize() for w in re.split(r"[ -]", r[1])): {"ID": r[0], "Status": r[2], "Basis": r[3], "EffectOfPlan": r[4]}
                         for r in t["I"]},
        "IndependenceNote": "ChatGPT and Claude are research assistants working for the repository owner; their agreement is not independent human approval.",
        "ComparisonFramework": [{"ID": r[0], "Level": r[1], "Compared": r[2], "Reference": r[3], "PassCondition": r[4]} for r in t["CF"]],
        "Blockers": [{"ID": r[0], "Blocker": r[1], "Status": r[2], "SafeAlternative": r[3]} for r in t["B"]],
        "ProposedPlan": [{"ID": r[0], "Step": r[1], "Purpose": r[2], "Resources": r[3], "EffectOnExistingData": r[4], "Approval": r[5], "Started": False}
                         for r in t["P"]],
        "Assumptions": [{"ID": r[0], "Assumption": r[1], "ConsequenceIfWrong": r[2]} for r in t["A"]],
        "KnownLimitations": [{"ID": r[0], "Limitation": r[1]} for r in t["L"]],
        "RemainingRequirements": [{"ID": r[0], "Requirement": r[1], "Who": r[2], "Approval": r[3]} for r in t["R"]],
        "Baseline": {
            "file": "ppcr_c6b7d9_baseline.json", "sha256": sha256_file(baseline_path), "status": b["Status"], "exitCode": 0,
            "c5iGethImportHours": b["C5IBaseline"]["gethImportHours"],
            "c5iDatabaseBytesAfter": b["C5IBaseline"]["databaseBytesAfterLastEpoch"],
            "c5iPeakWorkingSetBytes": b["C5IBaseline"]["peakWorkingSetBytesMax"],
            "baselineReplayLink": [{"report": r["report"], "epochs": r["epochsListed"], "compared": r["compared"],
                                    "mismatches": len(r["mismatches"])} for r in b["BaselineReplayLink"]["reports"]],
            "replayChain": b["BaselineReplayLink"]["replayChain"],
            "pilotReferences": b["BaselineReplayLink"]["pilotReferences"],
            "forkConfiguration": b["ForkConfiguration"]},
        "Sources": {"file": "ppcr_c6b7d9_sources.json", "sha256": sha256_file(sources_path), "count": len(sources["Sources"])},
        "Execution": {"baselineRuns": runs,
                      "recordRun": "this script; its exit code is saved beside its output as record_exit.txt"},
        "Software": {"python": b["Environment"]["python"], "os": b["Environment"]["os"],
                     "gethInstalled": next(c["output"].splitlines()[1] for c in b["Environment"]["commands"] if c["command"][0] == "geth.exe"),
                     "baselineTool": {"file": "ppcr_c6b7d9_baseline.py", "sha256": b["Tool"]["sha256"]},
                     "recordTool": {"file": os.path.basename(__file__), "sha256": sha256_file(__file__)}},
        "PreviousManifestVerification": previous,
        "PackageFilesAdded": new_files,
        "EvidenceZip": {"file": zip_name, "entries": len(zip_entries)},
        "Manifest": {"file": "ppcr_c6b7d9_manifest.json", "rows": len(manifest_rows), "sha256": sha256_file(manifest_path)},
        "LatestFinalReport": "ppcr_c6b7d8_final_report.json, unchanged. This status records progress within C6B7D9 and does not supersede it.",
        "Roadmap": {
            "C6B7D8": "COMPLETED_WITHIN_DOCUMENTED_SCOPE; accepted by ChatGPT on 2026-12-12 with six qualifications",
            "C6B7D9": "IN_PROGRESS: part 1 (feasibility assessment) complete; pilot P1 awaits the owner's approval",
            "C6C": "OUTSTANDING", "C6D": "OUTSTANDING", "C7": "OUTSTANDING", "C8": "OUTSTANDING", "C9": "OUTSTANDING",
            "blockedMilestones": [],
            "blockedOptions": ["Reth on this computer (B3)"]},
        "AIAssistance": "Claude (Anthropic) read the sources through AI tools, wrote and ran the scripts, and wrote the report for the repository owner. ChatGPT reviews for the owner. Neither is an independent reviewer.",
        "StartedUTC": started,
        "FinishedUTC": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    status_path = os.path.join(a.review_dir, "ppcr_c6b7d9_status.json")
    with open(status_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(status, f, indent=2)
        f.write("\n")
    print("PASS_RECORDED", "claims", counts, "manifest rows", len(manifest_rows),
          "manifest", status["Manifest"]["sha256"], "status", sha256_file(status_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
