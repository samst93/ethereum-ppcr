"""C6B7D7A: verify the PGP signature of the geth 1.17.10 Windows installer whose payload holds the replay's geth.exe.

Inputs, all kept as evidence:
- the installer (C6B7D7 showed that the replay's geth.exe is file 3 of its payload);
- its detached signature, from https://gethstore.blob.core.windows.net/builds/<installer>.asc;
- the "Go Ethereum Windows Builder" public key, from the link on https://geth.ethereum.org/downloads
  (https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x9417309ED2A67EAC);
- the saved downloads page, which lists that key's fingerprint.

gpg runs with a new, empty home directory, so it neither reads nor changes any existing keyring. The check
passes only if all of these hold:
- exactly one key is imported;
- its fingerprint equals the fingerprint the downloads page publishes for the Windows builder;
- gpg reports a good signature (GOODSIG and VALIDSIG) whose primary-key fingerprint is that same fingerprint.

A web-of-trust warning is expected, because nothing but the downloads page vouches for the key.

Usage: python -I ppcr_c6b7d7a_geth_signature_check.py GPG_EXE INSTALLER ASC KEY PAGE_HTML OUT_DIR
"""
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

UID = "Go Ethereum Windows Builder <geth-ci@ethereum.org>"
EXPECTED_FPR = "C4B32BB1F6034241A9E650A19417309ED2A67EAC"  # as listed on the downloads page on 2026-12-11
PROBLEMS = ("BADSIG", "ERRSIG", "EXPSIG", "EXPKEYSIG", "REVKEYSIG", "NO_PUBKEY", "NODATA")


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def describe(path):
    return {"name": os.path.basename(path), "bytes": os.path.getsize(path), "sha256": sha256_file(path)}


def page_fingerprint(page):
    with open(page, encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text)))
    m = re.search(re.escape(UID) + r" ([0-9A-F]{8}) ((?:[0-9A-F]{4} ?){10})", text)
    return (m.group(1), m.group(2).replace(" ", "")) if m else (None, None)


def homedir_arg(gpg_exe, path):
    """Git for Windows ships an MSYS2 gpg, which reads "C:/x" in --homedir as a relative path. Give it /c/x."""
    if os.sep + "usr" + os.sep + "bin" + os.sep in os.path.normpath(gpg_exe).lower():
        return re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), path.replace("\\", "/"))
    return path


def utc(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(ts))) if ts and ts.isdigit() and int(ts) else None


def main():
    gpg_exe, installer, asc, key, page, out_dir = sys.argv[1:7]
    os.makedirs(out_dir, exist_ok=True)
    home = tempfile.mkdtemp(prefix="ppcr-gpg-")
    log = []

    def gpg(args):
        cmd = [gpg_exe, "--homedir", homedir_arg(gpg_exe, home), "--batch", "--no-tty", "--no-autostart",
               "--no-permission-warning", "--status-fd", "1"] + args
        p = subprocess.run(cmd, capture_output=True, env=dict(os.environ, TZ="UTC"))
        out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
        for form in (homedir_arg(gpg_exe, home), home.replace("\\", "/"), home):
            err = err.replace(form, "<temporary home>")
        log.append({"args": ["gpg", "--homedir", "<temporary>", "--batch", "--no-tty", "--no-autostart",
                             "--no-permission-warning", "--status-fd", "1"]
                            + [os.path.basename(a) if os.path.exists(a) else a for a in args],
                    "exitCode": p.returncode, "status": out.splitlines(), "stderr": err.splitlines()})
        return p.returncode, out

    try:
        version = subprocess.run([gpg_exe, "--version"], capture_output=True).stdout.decode().splitlines()[0]
        _, imp = gpg(["--import", key.replace("\\", "/")])
        imported = sorted({l.split()[3] for l in imp.splitlines() if l.startswith("[GNUPG:] IMPORT_OK")})
        _, listing = gpg(["--with-colons", "--fixed-list-mode", "--list-keys"])
        keyinfo, uids = {}, []
        for line in listing.splitlines():
            f = line.split(":")
            if f[0] == "pub":
                keyinfo = {"algorithm": f[3], "bits": f[2], "keyId": f[4], "created": utc(f[5]),
                           "expires": utc(f[6]) or "never"}
            elif f[0] == "fpr" and "fingerprint" not in keyinfo:
                keyinfo["fingerprint"] = f[9]
            elif f[0] == "uid":
                uids.append(f[9])
        verify_exit, ver = gpg(["--verify", asc.replace("\\", "/"), installer.replace("\\", "/")])
    finally:
        shutil.rmtree(home, ignore_errors=True)
    status = [l[len("[GNUPG:] "):] for l in ver.splitlines() if l.startswith("[GNUPG:] ")]
    goodsig = [s for s in status if s.startswith("GOODSIG ")]
    validsig = [s.split() for s in status if s.startswith("VALIDSIG ")]
    problems = [s for s in status if s.split()[0] in PROBLEMS]
    page_id, page_fpr = page_fingerprint(page)
    sig = {}
    if validsig:
        v = validsig[0]
        sig = {"signingKeyFingerprint": v[1], "created": utc(v[3]), "expires": utc(v[4]) or "never",
               "publicKeyAlgorithm": v[7], "hashAlgorithm": v[8], "signatureClass": v[9],
               "primaryKeyFingerprint": v[10] if len(v) > 10 else v[1]}
    checks = {
        "pageListsWindowsBuilderFingerprint": page_fpr == EXPECTED_FPR,
        "exactlyOneKeyImported": len(imported) == 1,
        "importedKeyIsPublishedKey": imported == [EXPECTED_FPR] and keyinfo.get("fingerprint") == EXPECTED_FPR,
        "importedKeyHasPublishedUserId": UID in uids,
        "gpgExitCode0": verify_exit == 0,
        "goodSignature": len(goodsig) == 1 and bool(validsig),
        "signedByPublishedKey": sig.get("primaryKeyFingerprint") == EXPECTED_FPR,
        "noSignatureProblems": not problems,
    }
    report = {
        "stage": "C6B7D7A",
        "check": "PGP signature of the geth 1.17.10 Windows installer",
        "gpgVersion": version,
        "keyring": "new temporary home directory, deleted afterwards; no existing keyring read or changed",
        "inputs": {
            "installer": describe(installer),
            "signature": dict(describe(asc), source="https://gethstore.blob.core.windows.net/builds/"
                              + os.path.basename(asc)),
            "publicKey": dict(describe(key), source="https://keyserver.ubuntu.com/pks/lookup?op=get&search="
                              "0x9417309ED2A67EAC (linked from https://geth.ethereum.org/downloads)"),
            "downloadsPage": dict(describe(page), source="https://geth.ethereum.org/downloads"),
        },
        "publishedKey": {"userId": UID, "uniqueId": page_id, "fingerprint": page_fpr},
        "importedKeys": imported,
        "key": dict(keyinfo, userIds=uids),
        "signature": sig,
        "gpgStatus": status,
        "problems": problems,
        "checks": checks,
        "trustNote": ("gpg reports that the key is not certified by a trusted signature. That is expected: the "
                      "key's authenticity rests on the fingerprint published on geth.ethereum.org over HTTPS."),
        "checkerSha256": sha256_file(__file__),
    }
    report["status"] = "PASS_SIGNATURE_VERIFIED" if all(checks.values()) else "FAIL"
    with open(os.path.join(out_dir, "ppcr_c6b7d7a_geth_signature_result.json"), "w", encoding="utf-8",
              newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    with open(os.path.join(out_dir, "ppcr_c6b7d7a_gpg_log.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(log, f, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k not in ("gpgStatus",)}, indent=2))
    return 0 if report["status"].startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
