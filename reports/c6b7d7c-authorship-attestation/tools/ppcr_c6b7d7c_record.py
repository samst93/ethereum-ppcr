"""C6B7D7C: record the owner's statement about the placeholder-authored commits.

Changes no existing file. It checks every file pinned by ppcr_c6b7d7b_manifest.json, copies the C6B7D7C report
into the package, writes a manifest of the whole package, and writes a final report that carries C6B7D7B's
statuses forward with the authorship item resolved.

Usage: python -I ppcr_c6b7d7c_record.py --package DIR --d7 DIR
"""
import argparse
import copy
import hashlib
import json
import os
import sys
import time

MANIFEST = "ppcr_c6b7d7c_manifest.json"
FINAL = "ppcr_c6b7d7c_final_report.json"
REPORT = "ppcr_c6b7d7c_report.md"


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
    prev = load(J(a.package, "ppcr_c6b7d7b_manifest.json"))
    changed = [e["File"] for e in prev if sha256_file(J(a.package, e["File"])).upper() != e["SHA256"]]
    prev_final = load(J(a.package, "ppcr_c6b7d7b_final_report.json"))
    if changed or sha256_file(J(a.package, "ppcr_c6b7d7b_manifest.json")).upper() != prev_final["ManifestSha256"]:
        sys.exit("pinned evidence changed: %s" % (changed or "ppcr_c6b7d7b_manifest.json"))
    with open(J(a.d7, REPORT), "rb") as f, open(J(a.package, REPORT), "wb") as g:
        g.write(f.read())
    rows = [{"File": n, "Bytes": os.path.getsize(J(a.package, n)), "SHA256": sha256_file(J(a.package, n)).upper()}
            for n in sorted(os.listdir(a.package)) if n not in (MANIFEST, FINAL)]
    with open(J(a.package, MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        json.dump(rows, f, indent=2)
        f.write("\n")
    final = copy.deepcopy(prev_final)
    final.update({
        "Stage": "C6B7D7C",
        "TimestampUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Supersedes": "ppcr_c6b7d7b_final_report.json",
        "Report": REPORT,
        "Manifest": MANIFEST,
        "ManifestSha256": sha256_file(J(a.package, MANIFEST)).upper(),
        "EvidenceFiles": len(rows),
        "PreviousManifestVerification": "PASS",
        "EvidenceChanged": False,
    })
    del final["Outstanding"]["RepositoryAuthorshipAttestation"]
    final["Resolved"]["RepositoryAuthorshipAttestation"] = {
        "status": "ATTESTED_BY_OWNER",
        "commits": 14,
        "tags": ["v0.2-research-checkpoint.1", "v0.2-research-checkpoint.2", "v0.2-research-checkpoint.2.1",
                 "v0.2-research-checkpoint.3"],
        "ownerStatement": "It was either you or I",
        "meaning": "Made by the owner, or by Claude, an AI assistant working for the owner; not by a third party.",
        "localRecords": "The operator's interactive PowerShell history shows user.name YOUR_GITHUB_NAME and "
                        "user.email YOUR_GITHUB_EMAIL set at repository level between a first attempt at the first "
                        "commit and its retry. None of the 14 commits carries a Co-Authored-By trailer. This machine "
                        "holds no Claude Code transcripts from before 2026-12-11, so the records cannot show who "
                        "entered the commands; they are consistent with the owner's statement.",
        "laterCommits": {
            "count": 16,
            "from": "2026-12-06",
            "author": "samst",
            "madeByClaudeCode": 6,
            "note": "Claude set this clone's identity to samst on 2026-12-11. The author name alone does not show "
                    "whether the owner or an assistant made a commit; Claude Code's commits carry a "
                    "Co-Authored-By: Claude Opus 5.5 trailer."},
        "historyRewritten": False,
    }
    with open(J(a.package, FINAL), "w", encoding="utf-8", newline="\n") as f:
        json.dump(final, f, indent=2)
        f.write("\n")
    print(json.dumps({k: final[k] for k in ("Stage", "Supersedes", "ManifestSha256", "EvidenceFiles",
                                             "PreviousManifestVerification", "Outstanding", "ConsensusReadiness",
                                             "Status")}, indent=2))
    print("authorship:", final["Resolved"]["RepositoryAuthorshipAttestation"]["status"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
