"""C6B7D7B: add the evidence classification and the final report that separates kinds of independence.

Changes no existing file. It first checks every file pinned by ppcr_c6b7d7a_manifest.json, then copies the
C6B7D7B report into the package, writes a manifest of the whole package, and writes the final report.

Usage: python -I ppcr_c6b7d7b_record.py --package DIR --d7 DIR
"""
import argparse
import hashlib
import json
import os
import sys
import time

MANIFEST = "ppcr_c6b7d7b_manifest.json"
FINAL = "ppcr_c6b7d7b_final_report.json"
REPORT = "ppcr_c6b7d7b_report.md"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--package", required=True)
    ap.add_argument("--d7", required=True)
    a = ap.parse_args()
    J = os.path.join
    for name in (MANIFEST, FINAL, REPORT):
        if os.path.exists(J(a.package, name)):
            sys.exit("refusing to overwrite " + name)
    prev = load(J(a.package, "ppcr_c6b7d7a_manifest.json"))
    changed = [e["File"] for e in prev if sha256_file(J(a.package, e["File"])).upper() != e["SHA256"]]
    prev_final = load(J(a.package, "ppcr_c6b7d7a_final_report.json"))
    final_ok = sha256_file(J(a.package, "ppcr_c6b7d7a_manifest.json")).upper() == prev_final["ManifestSha256"]
    if changed or not final_ok:
        sys.exit("pinned evidence changed: %s" % (changed or "ppcr_c6b7d7a_manifest.json"))
    with open(J(a.d7, REPORT), "rb") as f, open(J(a.package, REPORT), "wb") as g:
        g.write(f.read())
    rows = [{"File": n, "Bytes": os.path.getsize(J(a.package, n)), "SHA256": sha256_file(J(a.package, n)).upper()}
            for n in sorted(os.listdir(a.package)) if n not in (MANIFEST, FINAL)]
    with open(J(a.package, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")
    final = {
        "Stage": "C6B7D7B",
        "TimestampUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Supersedes": "ppcr_c6b7d7a_final_report.json",
        "Report": REPORT,
        "Manifest": MANIFEST,
        "ManifestSha256": sha256_file(J(a.package, MANIFEST)).upper(),
        "EvidenceFiles": len(rows),
        "PreviousManifestVerification": "PASS",
        "EvidenceChanged": False,
        "Resolved": {
            "AccountRlpStreamDigest": {
                "status": "RESOLVED",
                "basis": "Defined from C6B7B's own code and reproduced retrospectively with independent code (C6B7D7).",
                "externalRegister": "reported resolved"},
            "ImportLogGap": {
                "status": "RECONCILED_RETROSPECTIVELY",
                "contemporaneousLogs": "Unchanged. Blocks 2,449,613-2,449,622 remain absent from the import logs.",
                "basis": "The replay's archive database holds each block's post-state, matching Tenderly and dRPC (C6B7D7).",
                "externalRegister": "reported resolved"},
            "GethBinaryProvenance": "SIGNATURE_VERIFIED (C6B7D7A)",
            "LibraryCodeAndStorageAt4501968": "VERIFIED (C6B7D7)",
            "PackageCompleteness": "BUNDLED_OR_REFERENCED_WITH_PINS (C6B7D7)",
        },
        "EvidenceClassification": {
            "contemporaneous": ["C5I replay report and run logs", "C5H baseline evidence", "C6B4 dump log",
                                "C6B7B, C6B7C2C and C6B7D1 reports", "C6B7D3 console outputs",
                                "C6B7D4 integrity report"],
            "retrospective": ["C6B7D6 Ethash re-verification", "Independent review (state root, RPC cross-check)",
                              "C6B7D7 checks", "C6B7D7A signature check"],
            "rule": "Retrospective evidence re-checks or reconciles contemporaneous evidence; it does not replace it."},
        "Independence": {
            "IndependentImplementations": {
                "status": "PARTIAL",
                "established": [
                    "State root at block 4,501,968, account counts, total balance and the 585-account enumeration "
                    "(second trie implementation, independent review)",
                    "C6B7B account stream digest (C6B7D7)",
                    "Library storage root (C6B7D7)",
                    "Ethash seals of blocks 4,501,967-4,501,969 (independent checker and go-ethereum v1.10.26, C6B7D6)"],
                "notEstablished": ["Block execution from genesis to 4,501,968: one client (geth 1.17.10)",
                                   "Proof-of-work of every other header"],
                "note": "Apart from the go-ethereum v1.10.26 reference, Claude wrote all the reproductions and the "
                        "review: independent of the original scripts, not of each other."},
            "IndependentEnvironments": {
                "status": "NOT_ESTABLISHED",
                "note": "Every execution and check ran on the operator's single Windows 11 machine; the retrospective "
                        "checks used Python 3.15.2. "
                        "RPC providers, the Nimbus archives and the geth build store are independent data sources, "
                        "not independent execution environments. Research checkpoint 2 reports a Linux rerun of the "
                        "V23.5/V23.6 proof verifiers only (not re-examined here)."},
            "IndependentThirdPartyReview": {
                "status": "NOT_PERFORMED",
                "note": "ChatGPT and Claude are AI assistants working at the owner's direction; no human expert or "
                        "outside organisation has reviewed the evidence or the specification."},
        },
        "Outstanding": {
            "WalletStorageVerification": "OUTSTANDING",
            "ControlFlowSemantics": "OUTSTANDING",
            "FullHistoricalCanonicality": "OUTSTANDING",
            "ThirdPartyReproduction": "OUTSTANDING",
            "SecondExecutionClient": "OUTSTANDING",
            "PopulationCompleteness": "OUTSTANDING",
            "SignedRecords": "OUTSTANDING",
            "RepositoryAuthorshipAttestation": "PENDING_OWNER",
        },
        "SecurityDecisions": {
            "LibraryStoragePolicy": {
                "status": "UNRESOLVED",
                "requires": "Independent protocol and security review",
                "constraint": "Do not select a restoration policy solely from the authenticated historical storage.",
                "historicalFact": "At block 4,501,968 the library's storage, read by its source layout, holds the "
                                  "state left by initWallet: "
                                  "0xae7168deb525862f4fee37d987a971b385b96952 is the only owner and the required "
                                  "confirmations are 0 (C6B7D7)."}},
        "ConsensusReadiness": "NOT_ESTABLISHED",
        "Status": "DOCUMENTATION_REMEDIATION_PASS",
    }
    with open(J(a.package, FINAL), "w", encoding="utf-8", newline="\n") as f:
        json.dump(final, f, indent=2)
        f.write("\n")
    print(json.dumps({k: final[k] for k in ("Stage", "Supersedes", "ManifestSha256", "EvidenceFiles",
                                             "PreviousManifestVerification", "ConsensusReadiness", "Status")}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
