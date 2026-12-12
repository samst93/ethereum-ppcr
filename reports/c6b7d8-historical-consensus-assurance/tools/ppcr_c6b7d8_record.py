"""C6B7D8: record the Historical Consensus Assurance results in the review package.

Changes no existing file. It checks every file pinned by ppcr_c6b7d7c_manifest.json and the C6B7D7C
final report's manifest hash; checks that both C6B7D8 checks passed, that they read the same epochs
table and that the accumulator rerun is identical; reads the claims, acceptance criteria,
independence categories, assumptions, limitations and requirements from the report's tables (so the
report and the JSON cannot disagree) and refuses any classification outside the directive's
vocabulary; copies the report, guide, run record and results into the package; writes a
deterministic evidence zip, a manifest of the whole package, and a final report that carries
C6B7D7C's statuses forward.

Usage: python -I ppcr_c6b7d8_record.py --package DIR --d8 DIR
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys
import time
import zipfile

PREV_MANIFEST = "ppcr_c6b7d7c_manifest.json"
PREV_FINAL = "ppcr_c6b7d7c_final_report.json"
REPORT = "ppcr_c6b7d8_report.md"
REPRODUCE = "ppcr_c6b7d8_REPRODUCE.md"
RUN_RECORD = "ppcr_c6b7d8_run_record.json"
HISTORY = "ppcr_c6b7d8_history_result.json"
EPOCHS = "ppcr_c6b7d8_epochs.csv"
ROOTS = "ppcr_c6b7d8_epoch_roots.txt"
ACCUMULATOR = "ppcr_c6b7d8_accumulator_result.json"
EVIDENCE = "ppcr_c6b7d8_evidence.zip"
MANIFEST = "ppcr_c6b7d8_manifest.json"
FINAL = "ppcr_c6b7d8_final_report.json"
ZIP_TIME = (2026, 12, 12, 0, 0, 0)
EVIDENCE_DIRS = ["tool", "inputs", "portal-downloads", "run", "dev"]  # the executable is left out
VOCABULARY = ["VERIFIED", "REPORTED", "CORROBORATED", "ASSUMPTION", "OUTSTANDING", "NOT_ESTABLISHED",
              "FAILED", "BLOCKED"]
TABLES = {"K": "AssuranceKinds", "AC": "AcceptanceCriteria", "C": "Claims", "I": "Independence",
          "A": "UnsupportedAssumptions", "L": "KnownLimitations", "R": "RemainingRequirements"}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def report_tables(text):
    """Rows of every table whose first column is an ID such as C3 or AC12, keyed by the ID prefix."""
    tables, header = {}, None
    for line in text.splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells[0] == "ID":
            header = cells
            continue
        m = re.fullmatch(r"([A-Z]+)(\d+)", cells[0])
        if header and m and m.group(1) in TABLES:
            if len(cells) != len(header):
                sys.exit("table row %s has %d cells, expected %d" % (cells[0], len(cells), len(header)))
            tables.setdefault(m.group(1), []).append(dict(zip(header, cells)))
    return tables


def check_vocabulary(t):
    problems = []
    for row in t["C"]:
        if row["Classification"] not in VOCABULARY:
            problems.append("%s: %s" % (row["ID"], row["Classification"]))
    for row in t["K"]:
        for word in row["Classification"].split(";"):
            if word.strip() not in VOCABULARY:
                problems.append("%s: %s" % (row["ID"], word))
    for row in t["I"]:
        if row["Status"] not in VOCABULARY + ["PARTIAL"]:
            problems.append("%s: %s" % (row["ID"], row["Status"]))
    problems += ["%s not met" % r["ID"] for r in t["AC"] if r["Met"] != "Yes"]
    return problems


def write_zip(path, root):
    entries = []
    for top in EVIDENCE_DIRS:
        for d, _, files in os.walk(os.path.join(root, top)):
            for name in files:
                if not name.endswith(".exe"):
                    full = os.path.join(d, name)
                    entries.append((os.path.relpath(full, root).replace(os.sep, "/"), full))
    entries.sort()
    index = [{"path": rel, "bytes": os.path.getsize(full), "sha256": sha256_file(full)} for rel, full in entries]
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as z:
        for rel, full in [("EVIDENCE_INDEX.json", None)] + entries:
            info = zipfile.ZipInfo(rel, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            if full is None:
                z.writestr(info, json.dumps(index, indent=2) + "\n")
            else:
                with open(full, "rb") as f:
                    z.writestr(info, f.read())
    return len(entries)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--d8", required=True)
    a = ap.parse_args()
    J = os.path.join
    for name in (REPORT, REPRODUCE, RUN_RECORD, HISTORY, EPOCHS, ROOTS, ACCUMULATOR, EVIDENCE, MANIFEST, FINAL):
        if os.path.exists(J(a.package, name)):
            sys.exit("refusing to overwrite " + name)

    prev = load(J(a.package, PREV_MANIFEST))
    changed = [e["File"] for e in prev if sha256_file(J(a.package, e["File"])).upper() != e["SHA256"]]
    prev_final = load(J(a.package, PREV_FINAL))
    if changed or sha256_file(J(a.package, PREV_MANIFEST)).upper() != prev_final["ManifestSha256"]:
        sys.exit("pinned evidence changed: %s" % (changed or PREV_MANIFEST))

    run = J(a.d8, "run")
    history = load(J(run, "history", HISTORY))
    accumulator = load(J(run, "accumulator", ACCUMULATOR))
    record = load(J(run, RUN_RECORD))
    problems = []
    if history["Status"] != "PASS_HEADER_CHAIN_VERIFIED" or history["FailureCount"] != 0:
        problems.append("history check did not pass")
    if not accumulator["Status"].startswith("PASS"):
        problems.append("accumulator check did not pass")
    if accumulator["Files"]["epochsCsv"]["sha256"] != sha256_file(J(run, "history", EPOCHS)):
        problems.append("the accumulator check read a different epochs table")
    if sha256_file(J(run, "accumulator", ACCUMULATOR)) != sha256_file(J(run, "accumulator-rerun", ACCUMULATOR)):
        problems.append("the accumulator rerun differs")
    recorded = {c["name"]: c["exitCode"] for c in record["Commands"] if c.get("exitCodeFile")}
    if recorded != {"full run": "exit=0", "accumulator check, rerun to record the exit code": "exit=0",
                    "C5I cross-check": "exit=0"}:
        problems.append("unexpected exit codes %s" % recorded)
    crosscheck = load(J(run, "c5i-crosscheck", "ppcr_c6b7d8_c5i_crosscheck.json"))
    if crosscheck["Status"] != "PASS_C5I_ARCHIVES_ARE_THE_VERIFIED_ARCHIVES":
        problems.append("C5I cross-check did not pass")
    if history["Range"] != {"firstEpoch": 0, "lastEpoch": 549, "firstBlock": 0, "lastBlock": 4505599}:
        problems.append("unexpected range %s" % history["Range"])
    if not record["Build"]["rebuildIdentical"]:
        problems.append("rebuild differs")
    with open(J(a.d8, REPORT), encoding="utf-8") as f:
        tables = report_tables(f.read())
    missing = [k for k in TABLES if k not in tables]
    problems += ["report table %s missing" % k for k in missing]
    if not missing:
        problems += check_vocabulary(tables)
    if problems:
        sys.exit("; ".join(problems))

    for src, name in ((J(a.d8, REPORT), REPORT), (J(a.d8, REPRODUCE), REPRODUCE), (J(run, RUN_RECORD), RUN_RECORD),
                      (J(run, "history", HISTORY), HISTORY), (J(run, "history", EPOCHS), EPOCHS),
                      (J(run, "history", ROOTS), ROOTS), (J(run, "accumulator", ACCUMULATOR), ACCUMULATOR)):
        with open(src, "rb") as f, open(J(a.package, name), "xb") as g:
            g.write(f.read())
    zipped = write_zip(J(a.package, EVIDENCE), a.d8)

    rows = [{"File": n, "Bytes": os.path.getsize(J(a.package, n)), "SHA256": sha256_file(J(a.package, n)).upper()}
            for n in sorted(os.listdir(a.package)) if n not in (MANIFEST, FINAL)]
    with open(J(a.package, MANIFEST), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")

    c = history["Counts"]
    final = copy.deepcopy(prev_final)
    final.update({
        "Stage": "C6B7D8",
        "Title": "Historical Consensus Assurance",
        "TimestampUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Supersedes": PREV_FINAL,
        "Report": REPORT,
        "Reproduce": REPRODUCE,
        "RunRecord": RUN_RECORD,
        "Manifest": MANIFEST,
        "ManifestSha256": sha256_file(J(a.package, MANIFEST)).upper(),
        "EvidenceFiles": len(rows),
        "EvidenceZipEntries": zipped,
        "PreviousManifestVerification": "PASS",
        "EvidenceChanged": False,
        "Status": "PASS_WITHIN_DOCUMENTED_SCOPE",
        "ClassificationVocabulary": {
            "claims": VOCABULARY,
            "summaries": "PARTIAL summarises an independence category whose items have mixed classifications.",
            "verifiedMeans": "Checked by code published with the stage, written by an AI assistant and run on "
                             "the owner's computer, unless stated otherwise.",
            "source": "The owner's PPCR Master Research and Development Directive, received 2026-12-12.",
        },
    })
    final["HistoricalConsensusAssurance"] = {
        "HeaderChain": {
            "status": "VERIFIED",
            "range": {"firstBlock": 0, "lastBlock": 4505599, "era1Epochs": "0-549"},
            "archives": c["archives"], "archivesMatchingPins": c["archivesMatchingPins"],
            "accumulatorRootsMatching": c["accumulatorRootsMatching"], "blockIndexesValid": c["blockIndexesValid"],
            "fileNamesMatching": c["fileNamesMatching"], "blocks": c["blocks"],
            "headersVerified": c["headersVerified"], "uncles": c["uncles"], "unclesVerified": c["unclesVerified"],
            "transactionsCounted": c["transactions"], "engine": history["Engine"],
            "notChecked": "transactions roots, receipts roots, logs blooms and state transitions (C5I's geth "
                          "import, REPORTED)",
            "negativeControls": "a flipped nonce bit at block 100 and at block 4,501,968 was rejected "
                                "(invalid mix digest)",
            "snapshot": history["Snapshot"],
            "knownBlocks": history["KnownBlocks"],
        },
        "PortalAccumulatorAnchor": {
            "status": "VERIFIED_MATCH_WITH_TRUSTED_COMMITMENT",
            "epochsCompared": accumulator["EpochsCompared"], "mismatches": accumulator["MismatchCount"],
            "accumulatorEpochs": accumulator["AccumulatorEpochs"],
            "trinRoot": accumulator["TrinRoot"], "specRootComputed": accumulator["SpecRootComputed"],
            "checks": accumulator["Checks"],
            "trustAssumption": "A1: the accumulator commits to the canonical pre-merge chain. It was not derived "
                               "here; epochs 550 to 1,896 (blocks 4,505,600 to 15,537,393) are not covered.",
        },
        "C5IArchiveCrossCheck": {
            "status": "VERIFIED",
            "epochsListed": crosscheck["EpochsListed"],
            "epochsNotListedInC5IReport": crosscheck["EpochsNotListedInThisReport"],
            "checks": crosscheck["Checks"],
            "meaning": "The archives C5I's contemporaneous final report lists as replayed are the archives "
                       "verified here, and C5I ended at the snapshot's block, hash and state root.",
        },
        "AssuranceKinds": tables["K"],
        "ChangesSinceC6B7D3I": {
            "HeaderConsensusValidationAndUncleValidity": "VERIFIED for blocks 0 to 4,505,599 (one implementation)",
            "CumulativeWorkChainAuthentication": "VERIFIED for blocks 0 to 4,505,599",
            "CanonicalForkChoice": "NOT_ESTABLISHED (rests on A1)",
        },
    }
    for key in ("C", "AC", "A", "L", "R"):
        final[TABLES[key]] = tables[key]
    final["Independence"] = {
        "".join(w.capitalize() for w in re.split(r"[ -]", row["Category"])): {"id": row["ID"], "status": row["Status"],
                                           "established": row["Established"],
                                           "notEstablished": row["Not established"]}
        for row in tables["I"]}
    final["IndependenceNote"] = ("Restructured into the six categories of the owner's directive. C6B7D7C's "
                                 "IndependentImplementations, IndependentEnvironments and IndependentThirdPartyReview "
                                 "are carried into I1, I2, I5 and I6; no status was raised.")
    final["Outstanding"]["FullHistoricalCanonicality"] = {
        "status": "OUTSTANDING",
        "progress": "C6B7D8: proof of work and consensus rules of every header and uncle in blocks 0 to 4,505,599, "
                    "and epoch roots 0 to 549 equal to the Portal pre-merge accumulator.",
        "remaining": "The accumulator is a trusted commitment (A1); canonical fork choice is not established; "
                     "blocks 4,505,600 to the merge are not checked."}
    final["Outstanding"]["IndependentDerivationOfAccumulator"] = "OUTSTANDING"
    final["Outstanding"]["SecondHeaderRuleImplementationFullRange"] = "OUTSTANDING"
    final["Outstanding"]["IndependentHumanReview"] = "OUTSTANDING"
    final["EvidenceClassification"]["retrospective"].append("C6B7D8 header-chain and accumulator checks")
    final["Corrections"] = [{
        "file": "ppcr_c6b7d7_inputs_manifest.json",
        "item": "block range of the era1 archives",
        "recorded": "blocks 0-4,505,855",
        "correct": "blocks 0-4,505,599 (550 epochs of 8,192 blocks)",
        "note": "The pinned file is unchanged; this record corrects it."}]
    final["Provenance"] = {
        "era1": record["Inputs"],
        "portalFiles": {"sources": accumulator["Sources"], "files": accumulator["Files"]},
        "copiesCheckedThroughGitHubMetadata": [
            {"repository": "ethereumjs/ultralight", "commit": "76d287f9c616ab5cea8292303e423aba37511b04",
             "path": "packages/portalnetwork/test/networks/history/testData/merge_macc.bin",
             "gitBlob": "32a7aa2c3c3411343cb28d9797fa7ba8ef8d7e27", "sameAs": "Trin merge_macc.bin"},
            {"repository": "status-im/portal-mainnet", "commit": "aed1792435e2fe2b3220791dcbae1fb7018c6ed6",
             "path": "config/historical_hashes_accumulator.ssz",
             "gitBlob": "c3357a3860a15c98a51996b851ac4e6d865ba27f", "sameAs": "Portal spec test file"}],
    }
    final["Software"] = {"machine": record["Machine"], "toolchain": record["Toolchain"], "build": record["Build"],
                         "modules": history["Tool"]["modules"], "sourceSha256": record["SourceSha256"]}
    final["Execution"] = {"timing": record["Timing"], "resources": record["Resources"],
                          "commands": record["Commands"]}
    final["AIAssistance"] = ("Claude (Anthropic's Claude Code, model Opus 5.5) wrote the tools, ran them and wrote "
                             "the report at the owner's request; the owner approved each download and push. "
                             "ChatGPT (OpenAI) planned the stage and reviews it. The assistants' agreement is not "
                             "independent validation, security approval or consensus validity.")
    final["Roadmap"] = {
        "C6B7D8": {"title": "Historical Consensus Assurance", "status": "COMPLETED_WITHIN_DOCUMENTED_SCOPE"},
        "C6B7D9": {"title": "Cross-Client Reproducibility", "status": "OUTSTANDING", "next": True,
                   "assistantsCanPrepare": "client assessment, comparison framework, run plan",
                   "needs": "the owner's approval before any software installation or long computation"},
        "C6C": {"title": "Historical Storage and Authorization Assurance", "status": "OUTSTANDING",
                "assistantsCanPrepare": "the review brief", "needs": "qualified independent experts"},
        "C6D": {"title": "Evidence and Proof Specification Review", "status": "OUTSTANDING",
                "assistantsCanPrepare": "requirements, with synthetic examples only"},
        "C7": {"title": "Protocol Specification and Security Review", "status": "OUTSTANDING",
               "assistantsCanPrepare": "review preparation",
               "needs": "Ethereum protocol and security specialists and client teams"},
        "C8": {"title": "Independent External Reproducibility", "status": "OUTSTANDING",
               "assistantsCanPrepare": "evidence inventory and reproduction package",
               "needs": "independent human reviewers and a separate environment"},
        "C9": {"title": "EIP Research Submission Preparation", "status": "OUTSTANDING",
               "note": "Proposed additional milestone; no readiness claim before C7 and C8 are met."},
        "blocked": [],
    }
    with open(J(a.package, FINAL), "x", encoding="utf-8", newline="\n") as f:
        json.dump(final, f, indent=2)
        f.write("\n")
    counts = {TABLES[k]: len(v) for k, v in tables.items()}
    print(json.dumps({"Stage": final["Stage"], "Supersedes": final["Supersedes"],
                      "ManifestSha256": final["ManifestSha256"], "EvidenceFiles": final["EvidenceFiles"],
                      "EvidenceZipEntries": zipped, "TableRows": counts,
                      "ClaimClasses": {v: sum(r["Classification"] == v for r in tables["C"]) for v in VOCABULARY},
                      "ConsensusReadiness": final["ConsensusReadiness"], "Status": final["Status"]}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
