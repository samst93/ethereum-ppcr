"""C6B7D7: assemble the reproducibility bundle, the inputs manifest, the new package manifest and the final
report for the external review package.

It adds files to the package and never changes an existing one. The bundle zip is deterministic: entries are
sorted and carry a fixed timestamp, so the same source files always give the same zip bytes. Every bundled
file is checked against the pins that already exist for it (report hashes, SHA256SUMS files, script
constants), and BUNDLE_INDEX.json inside the zip records which pin each file matched.

Usage: python -I ppcr_c6b7d7_build_bundle.py --package DIR --c5i DIR --evidence DIR --downloads DIR
           --review DIR --d7 DIR --era1 DIR --dump FILE --installer FILE --geth FILE
"""
import argparse
import hashlib
import json
import os
import re
import sys
import time
import zipfile

STAMP = (2026, 12, 11, 0, 0, 0)
BUNDLE = "ppcr_c6b7d7_reproducibility_bundle.zip"
DOCS = ["ppcr_c6b7d7_REPRODUCE.md", "ppcr_c6b7d7_report.md"]
MANIFEST = "ppcr_c6b7d7_manifest.json"
FINAL = "ppcr_c6b7d7_final_report.json"
INPUTS = "ppcr_c6b7d7_inputs_manifest.json"


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def load_json(path):
    with open(path, encoding="utf-8-sig") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    for n in ("package", "c5i", "evidence", "downloads", "review", "d7", "era1", "dump", "installer", "geth"):
        ap.add_argument("--" + n, required=True)
    a = ap.parse_args()
    J = os.path.join
    run299 = J(a.c5i, "validation-recovery-299")
    c5i_report = load_json(J(a.package, "ppcr_v24_0c5i_batch8_final_report.json"))
    ctx = c5i_report["context"]

    # Pins that already exist, by SHA-256.
    pins = {}

    def pin(h, label):
        pins.setdefault(h.lower(), []).append(label)

    for line in open(J(a.c5i, "SHA256SUMS.txt"), encoding="utf-8"):
        if line.strip():
            h, name = line.split()
            pin(h, "C5I SHA256SUMS.txt: " + name)
    for name, h in ctx["sourceSha256"].items():
        pin(h, "C5I report context.sourceSha256." + name)
    pin(ctx["exeSha256"], "C5I report context.exeSha256")
    pin(ctx["manifestSha256"], "C5I report context.manifestSha256")
    pin(ctx["referenceSha256"], "C5I report context.referenceSha256")
    for line in open(J(a.evidence, "SHA256SUMS.csv"), encoding="utf-8-sig").read().splitlines()[1:]:
        name, h = [x.strip('"') for x in line.split(",")]
        pin(h, "C6B7 evidence SHA256SUMS.csv: " + name)
    d1 = load_json(J(a.package, "ppcr_c6b7d1_report_20261204-194506.json"))
    pin(d1["candidateInventorySha256"], "D1 report candidateInventorySha256")
    for src, names in ((J(a.c5i, "replay.py"), ("H", "H2", "H3")), (J(a.c5i, "bulk.py"), ("H4",))):
        text = open(src, encoding="utf-8").read()
        for n in names:
            m = re.search(r"\b%s\s*=\s*'([0-9a-f]{64})'" % n, text)
            if m:
                pin(m.group(1), "C5I %s constant %s (C5H baseline evidence)" % (os.path.basename(src), n))
    for line in open(J(a.review, "SHA256SUMS.txt"), encoding="utf-8") if os.path.exists(J(a.review, "SHA256SUMS.txt")) else []:
        if line.strip():
            h, name = line.split(None, 1)
            pin(h, "Review SHA256SUMS.txt: " + name.strip().lstrip("*"))

    entries = []  # (zip path, source path, note)

    def add(zpath, src, note=""):
        entries.append((zpath, src, note))

    c5i_files = [l.split()[1] for l in open(J(a.c5i, "SHA256SUMS.txt"), encoding="utf-8") if l.strip()]
    for name in c5i_files + ["SHA256SUMS.txt", "ppcr_era_c5i_local.exe", "nimbus-frozen.json", "ppcr_c5i_b2_retry.py"]:
        add("tools/c5i/" + name, J(a.c5i, name))
    for name in ("ppcr_c6b5_scanner.py", "ppcr_c6b7b_verify.py", "ppcr_c6b7c2_streaming_trie.py",
                 "ppcr_c6b7c2c_full_root.py", "SHA256SUMS.csv"):
        add("tools/c6b7/" + name, J(a.evidence, name))
    add("tools/c6b7/ppcr_c6b7d1_coverage.py", J(a.downloads, "ppcr_c6b7d1_coverage.py"),
        "No report records this script's hash.")
    for name in ("ppcr_c6b5_candidates_20261204-161350.json", "ppcr_c6b5_report_20261204-161350.json",
                 "ppcr_c6b6_reconciliation.json"):
        add("inputs/c6b5/" + name, J(a.evidence, name))
    for name in ("ppcr_v24_0c5h_report.json", "ppcr_v24_0c5h3_report.json", "ppcr_v24_0c5h4_report.json",
                 "PPCR_V24_0C5H2_EVIDENCE.zip"):
        add("inputs/c5h-baseline/" + name, J(a.downloads, name))
    for name in ("ppcr_state_root_recompute.py", "ppcr_replay_rpc_crosscheck.py"):
        add("tools/review-2026-12-11/" + name, J(a.review, name))
    for name in ("ppcr_state_root_recompute_result.json", "ppcr_state_root_recompute_summary.json",
                 "ppcr_replay_rpc_crosscheck_result.json", "ppcr_independent_review_2026-12-11.md"):
        add("results/review-2026-12-11/" + name, J(a.review, name))
    for name in sorted(os.listdir(a.d7)):
        if name.endswith(".py"):
            add("tools/c6b7d7/" + name, J(a.d7, name))
    run_dir = J(a.d7, "run")
    for dirpath, _, files in os.walk(run_dir):
        for name in files:
            p = J(dirpath, name)
            add("results/c6b7d7/" + os.path.relpath(p, run_dir).replace("\\", "/"), p)
    for name in sorted(os.listdir(run299)):
        p = J(run299, name)
        if os.path.isfile(p) and name != "epoch-299-authenticated.rlp":
            add("logs/c5i-run/" + name, p)
    add("logs/c6b4/ppcr_c6b4_full_state.log", J(a.downloads, "ppcr_c6b4_full_state.log"),
        "stderr of the geth dump that produced ppcr_c6b4_full_state.jsonl")

    entries.sort()
    index, zip_path = [], J(a.package, BUNDLE)
    if os.path.exists(zip_path):
        sys.exit("refusing to overwrite " + zip_path)
    package_hashes = {n: sha256_file(J(a.package, n)) for n in os.listdir(a.package)}
    with zipfile.ZipFile(zip_path, "w") as z:
        for zpath, src, note in entries:
            data = open(src, "rb").read()
            h = hashlib.sha256(data).hexdigest()
            same = sorted(n for n, ph in package_hashes.items() if ph == h)
            index.append({"path": zpath, "bytes": len(data), "sha256": h, "pinnedBy": pins.get(h, []),
                          "identicalToPackageFile": same, "note": note})
            info = zipfile.ZipInfo(zpath, date_time=STAMP)
            info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
            z.writestr(info, data, compresslevel=9)
        idx = {"stage": "C6B7D7", "files": len(index), "entries": index,
               "notBundled": {
                   "logs/c5i-run/epoch-299-authenticated.rlp": "11,002,358 bytes of chain data, regenerable from era 299",
                   "validation-recovery-299/isolated-db": "the 352 GB geth archive database; regenerate by replay",
                   "PPCR_V24_0C5I/validation": "an earlier run directory (61 GB) superseded by validation-recovery-299",
                   "c5i_tests_*.exe": "Go test binaries"}}
        info = zipfile.ZipInfo("BUNDLE_INDEX.json", date_time=STAMP)
        info.compress_type, info.external_attr = zipfile.ZIP_DEFLATED, 0o644 << 16
        z.writestr(info, (json.dumps(idx, indent=2) + "\n").encode(), compresslevel=9)

    run = load_json(J(run_dir, "ppcr_c6b7d7_run_record.json"))
    digest = load_json(J(run_dir, "ppcr_c6b7d7_stream_digest_result.json"))
    store = load_json(J(run_dir, "gethstore", "ppcr_c6b7d7_gethstore_result.json"))
    frozen = load_json(J(a.c5i, "nimbus-frozen.json"))
    era_names = sorted(n for n in os.listdir(a.era1) if n.endswith(".era1"))
    inputs = {
        "stage": "C6B7D7",
        "purpose": "Inputs too large for the package, with their pins and how to obtain them.",
        "inputs": [
            {"role": "era1 history archives, epochs 0-549 (blocks 0-4,505,855)",
             "files": len(frozen["pins"]), "bytes": sum(p[1] for p in frozen["pins"]),
             "pins": "tools/c5i/nimbus-frozen.json in the bundle: [short hash, bytes, SHA-256] per epoch",
             "pinsFileSha256": ctx["manifestSha256"],
             "source": frozen["source"],
             "retrieval": "Download mainnet-NNNNN-<short hash>.era1 for N = 0..549 from the source, or any "
                          "mirror, and check each file's size and SHA-256 against nimbus-frozen.json.",
             "localCopies": len(era_names),
             "localCheck": "All 534 replayed epochs matched nimbus-frozen.json and checksums.txt "
                           "(independent review, 2026-12-11)."},
            {"role": "state dump at block 4,501,968 (one JSON line per account, no storage)",
             "name": os.path.basename(a.dump), "bytes": os.path.getsize(a.dump),
             "sha256": digest["inputSha256"],
             "producedBy": "geth --datadir <replay db> --state.scheme hash dump --nostorage 4501968 > "
                           "ppcr_c6b4_full_state.jsonl (stderr: logs/c6b4/ppcr_c6b4_full_state.log)",
             "note": "Byte equality needs the same geth version; the state root and the account data do not."},
            {"role": "geth archive database after replay (hash scheme, archive mode)",
             "bytes": "about 352 GiB", "producedBy": "the C5I replay (REPRODUCE.md, step 3)",
             "headBlock": c5i_report["lastBlock"], "headHash": "0x" + c5i_report["lastHash"],
             "headStateRoot": "0x" + c5i_report["lastStateRoot"]},
            {"role": "geth 1.17.10 Windows installer",
             "name": store["localInstaller"]["name"], "bytes": store["localInstaller"]["bytes"],
             "sha256": store["localInstaller"]["sha256"], "md5Base64": store["localInstaller"]["md5Base64"],
             "source": "https://gethstore.blob.core.windows.net/builds/" + store["localInstaller"]["name"],
             "signature": "https://gethstore.blob.core.windows.net/builds/" + store["localInstaller"]["name"] + ".asc"},
            {"role": "geth.exe used by the replay and all dumps", "bytes": os.path.getsize(a.geth),
             "sha256": sha256_file(a.geth), "pinnedBy": "C5I report context.gethSha256",
             "origin": "file 3 of the installer's NSIS payload (results/c6b7d7/ppcr_c6b7d7_geth_installer_result.json)"},
            {"role": "go-ethereum source for v1.17.10", "repository": "https://github.com/ethereum/go-ethereum",
             "commit": "1df30b18d9ed35ee9d28ffd4648442c2204554ad"},
            {"role": "Ethash reference (go-ethereum v1.10.26, still verifies seals)",
             "repository": "https://github.com/ethereum/go-ethereum",
             "commit": "e5eb32acee19cc9fca6a03b10283b7484246b15a"},
            {"role": "Python environment for the checkers", "python": run["python"],
             "packages": {"pycryptodome": "3.24.1", "rlp": "5.0.0", "eth-hash": "0.8.0", "trie": "4.0.0"},
             "note": "The independent checkers (review and C6B7D7) need only pycryptodome. The C6B7 scripts "
                     "also use rlp, eth-hash and trie."},
            {"role": "public JSON-RPC providers used for header cross-checks",
             "endpoints": ["https://gateway.tenderly.co/public/mainnet", "https://eth.drpc.org"]},
        ],
    }
    write_json(J(a.package, INPUTS), inputs)
    for name in DOCS:
        with open(J(a.d7, name), "rb") as f:
            data = f.read()
        with open(J(a.package, name), "wb") as f:
            f.write(data)

    d6 = load_json(J(a.package, "ppcr_c6b7d6_manifest.json"))
    d6_ok = all(sha256_file(J(a.package, e["File"])).upper() == e["SHA256"].upper() for e in d6)
    rows = [{"File": n, "Bytes": os.path.getsize(J(a.package, n)), "SHA256": sha256_file(J(a.package, n)).upper()}
            for n in sorted(os.listdir(a.package)) if n not in (MANIFEST, FINAL)]
    write_json(J(a.package, MANIFEST), rows)
    final = {
        "Stage": "C6B7D7",
        "TimestampUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Supersedes": "ppcr_c6b7d6_final_report.json",
        "Report": "ppcr_c6b7d7_report.md",
        "Manifest": MANIFEST,
        "ManifestSha256": sha256_file(J(a.package, MANIFEST)).upper(),
        "EvidenceFiles": len(rows),
        "PreviousManifestVerification": "PASS" if d6_ok else "FAIL",
        "Bundle": BUNDLE,
        "BundleSha256": sha256_file(zip_path).upper(),
        "BundleFiles": len(index) + 1,
        "BundleFilesMatchingAnExistingPin": sum(1 for e in index if e["pinnedBy"]),
        "ChecksRun": {r["check"]: {"exitCode": r["exitCode"], "status": r["resultStatus"]} for r in run["checks"]},
        "RunRecordStatus": run["status"],
        "AccountRlpStreamDigest": "DEFINED_AND_REPRODUCED",
        "ImportLogGap": "CLOSED_BY_DATABASE_EVIDENCE",
        "GethBinaryProvenance": "OFFICIAL_LISTING_MATCH_SIGNATURE_NOT_VERIFIED",
        "LibraryCodeAndStorageAt4501968": "VERIFIED",
        "PackageCompleteness": "BUNDLED_OR_REFERENCED_WITH_PINS",
        "IndependentStateRoot": "PASS (review 2026-12-11)",
        "IndependentEthash": "PASS (3 headers, C6B7D6)",
        "FullChainCanonicality": "NOT_ESTABLISHED",
        "ExternalReproducibility": "OUTSTANDING",
        "WalletStorageVerification": "NOT_PERFORMED",
        "ControlFlowSemantics": "NOT_PROVEN",
        "PopulationCompleteness": "NOT_ESTABLISHED",
        "ConsensusReadiness": "NOT_ESTABLISHED",
        "Status": "REPRODUCIBILITY_REMEDIATION_PASS" if d6_ok and run["status"].startswith("PASS") else "FAIL",
    }
    write_json(J(a.package, FINAL), final)
    print(json.dumps(final, indent=2))
    return 0 if final["Status"].endswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
