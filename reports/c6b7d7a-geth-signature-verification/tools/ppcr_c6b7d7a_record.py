"""C6B7D7A: add the geth signature check to the external review package.

Adds files to the package and never changes an existing one. The evidence zip is deterministic: its entries
are sorted and carry a fixed timestamp.

Usage: python -I ppcr_c6b7d7a_record.py --package DIR --d7 DIR --downloads-dir DIR
  --d7 is the C6B7D7 work folder: the report, checker and run-d7a outputs.
  --downloads-dir holds asc/, key/ and page/, the files fetched for this check.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import zipfile

STAMP = (2026, 12, 11, 0, 0, 0)
ZIP = "ppcr_c6b7d7a_signature_evidence.zip"
MANIFEST = "ppcr_c6b7d7a_manifest.json"
FINAL = "ppcr_c6b7d7a_final_report.json"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def load(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def main():
    ap = argparse.ArgumentParser()
    for n in ("package", "d7", "downloads-dir"):
        ap.add_argument("--" + n, required=True)
    a = ap.parse_args()
    J = os.path.join
    run = J(a.d7, "run-d7a")
    result = load(J(run, "ppcr_c6b7d7a_geth_signature_result.json"))
    if not result["status"].startswith("PASS"):
        sys.exit("signature check did not pass")
    for name in (ZIP, MANIFEST, FINAL, "ppcr_c6b7d7a_report.md", "ppcr_c6b7d7a_geth_signature_result.json"):
        if os.path.exists(J(a.package, name)):
            sys.exit("refusing to overwrite " + name)

    entries = sorted([
        ("signature/geth-windows-amd64-1.17.10-1df30b18.exe.asc",
         J(a.downloads_dir, "asc", "geth-windows-amd64-1.17.10-1df30b18.exe.asc")),
        ("key/windows-builder-0x9417309ED2A67EAC.asc", J(a.downloads_dir, "key", "windows-builder-0x9417309ED2A67EAC.asc")),
        ("page/geth.ethereum.org-downloads-2026-12-11.html", J(a.downloads_dir, "page", "downloads.html")),
        ("results/ppcr_c6b7d7a_gpg_log.json", J(run, "ppcr_c6b7d7a_gpg_log.json")),
        ("tools/ppcr_c6b7d7a_geth_signature_check.py", J(a.d7, "ppcr_c6b7d7a_geth_signature_check.py")),
        ("tools/ppcr_c6b7d7a_record.py", J(a.d7, "ppcr_c6b7d7a_record.py")),
    ])
    index = []
    with zipfile.ZipFile(J(a.package, ZIP), "w") as z:
        for zpath, src in entries:
            data = open(src, "rb").read()
            index.append({"path": zpath, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
            info = zipfile.ZipInfo(zpath, date_time=STAMP)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data, compresslevel=9)
        info = zipfile.ZipInfo("INDEX.json", date_time=STAMP)
        info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
        z.writestr(info, (json.dumps({"stage": "C6B7D7A", "entries": index}, indent=2) + "\n").encode(),
                   compresslevel=9)
    for name in ("ppcr_c6b7d7a_report.md",):
        with open(J(a.d7, name), "rb") as f, open(J(a.package, name), "wb") as g:
            g.write(f.read())
    with open(J(run, "ppcr_c6b7d7a_geth_signature_result.json"), "rb") as f, \
            open(J(a.package, "ppcr_c6b7d7a_geth_signature_result.json"), "wb") as g:
        g.write(f.read())

    d7_manifest = load(J(a.package, "ppcr_c6b7d7_manifest.json"))
    d7_ok = all(sha256_file(J(a.package, e["File"])).upper() == e["SHA256"] for e in d7_manifest)
    d7_final = load(J(a.package, "ppcr_c6b7d7_final_report.json"))
    d7_final_ok = sha256_file(J(a.package, "ppcr_c6b7d7_manifest.json")).upper() == d7_final["ManifestSha256"]
    rows = [{"File": n, "Bytes": os.path.getsize(J(a.package, n)), "SHA256": sha256_file(J(a.package, n)).upper()}
            for n in sorted(os.listdir(a.package)) if n not in (MANIFEST, FINAL)]
    write_json(J(a.package, MANIFEST), rows)
    final = dict(d7_final)
    final.update({
        "Stage": "C6B7D7A",
        "TimestampUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Supersedes": "ppcr_c6b7d7_final_report.json",
        "Report": "ppcr_c6b7d7a_report.md",
        "Manifest": MANIFEST,
        "ManifestSha256": sha256_file(J(a.package, MANIFEST)).upper(),
        "EvidenceFiles": len(rows),
        "PreviousManifestVerification": "PASS" if d7_ok and d7_final_ok else "FAIL",
        "SignatureEvidence": ZIP,
        "SignatureEvidenceSha256": sha256_file(J(a.package, ZIP)).upper(),
        "GethSignatureCheck": {"status": result["status"], "signingKeyFingerprint":
                               result["signature"]["primaryKeyFingerprint"],
                               "signatureCreatedUtc": result["signature"]["created"]},
        "GethBinaryProvenance": "SIGNATURE_VERIFIED",
    })
    final["Status"] = "REPRODUCIBILITY_REMEDIATION_PASS" if final["PreviousManifestVerification"] == "PASS" else "FAIL"
    write_json(J(a.package, FINAL), final)
    print(json.dumps(final, indent=2))
    return 0 if final["Status"].endswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
