"""C6B7D9 pilot P1: verify the Nethermind 2.3.0 release before first use, unpack it, and compare its mainnet
chain specification with go-ethereum v1.10.26 (CF10).

  verify   --gpg GPG --zip ZIP --sums SHA256SUMS --asc SHA256SUMS.asc --key KEY.asc
           --release-json RELEASE_API.json --docs DOCS.html --out DIR
      Passes only if:
      - the release notes (GitHub API metadata) and the docs page both publish fingerprint AD12...617E;
      - with a new, temporary gpg home (no existing keyring read or changed), exactly one key is imported, its
        fingerprint is the published one and its user ID is "Nethermind <devops@nethermind.io>";
      - gpg reports a good signature on SHA256SUMS (GOODSIG, VALIDSIG) by that primary key, with no problem;
      - SHA256SUMS lists the zip with the zip's SHA-256, and the GitHub API's size and digest agree for all three;
      - every zip entry is a plain relative path (no drive, no absolute path, no "..").
  extract  --zip ZIP --dest NEW_DIR --out DIR      unpack into a new folder and write an inventory of every file
  cf10     --chainspec foundation.json --baseline ppcr_c6b7d9_baseline.json --dao-go params/dao.go --out DIR
  variant  --chainspec foundation.json --dest NEW.json --out DIR
      the copy for control nc5: the Frontier block reward (block 0) changed from 5 ETH to 4 ETH, nothing else.
"""
import argparse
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
import zipfile

FPR = "AD1279765093C6759CD8A40024A774616F1E617E"
UID = "Nethermind <devops@nethermind.io>"
ZIP_NAME = "nethermind-2.3.0-8b187c8c-windows-x64.zip"
PROBLEMS = ("BADSIG", "ERRSIG", "EXPSIG", "EXPKEYSIG", "REVKEYSIG", "NO_PUBKEY", "NODATA")
ETH = 10 ** 18


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def describe(path):
    return {"file": os.path.basename(path), "bytes": os.path.getsize(path), "sha256": sha256_file(path)}


def write_json(out_dir, name, obj):
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, name), "x", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def fingerprint_in(text):
    flat = re.sub(r"[\s`]", "", html.unescape(re.sub(r"<[^>]+>", " ", text))).upper()
    return FPR in flat


def homedir_arg(gpg_exe, path):
    """Git for Windows ships an MSYS2 gpg, which reads "C:/x" in --homedir as a relative path. Give it /c/x."""
    if os.sep + "usr" + os.sep + "bin" + os.sep in os.path.normpath(gpg_exe).lower():
        return re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), path.replace("\\", "/"))
    return path


def cmd_verify(a):
    checks, failures = {}, []

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))

    rel = json.load(open(a.release_json, encoding="utf-8"))
    assets = {x["name"]: x for x in rel.get("assets", [])}
    check("releaseTag", rel.get("tag_name") == "2.3.0", rel.get("tag_name"))
    check("fingerprintInReleaseNotes", fingerprint_in(rel.get("body") or ""))
    check("fingerprintOnDocsPage", fingerprint_in(open(a.docs, encoding="utf-8", errors="replace").read()))
    files = {"zip": a.zip, "sums": a.sums, "asc": a.asc}
    desc = {k: describe(p) for k, p in files.items()}
    for k, d in desc.items():
        x = assets.get(d["file"])
        check("githubAsset:%s" % k, x is not None and x["size"] == d["bytes"] and x.get("digest") == "sha256:" + d["sha256"],
              x and (x["size"], x.get("digest")))
    sums = {}
    for line in open(a.sums, encoding="ascii"):
        if line.strip():
            h, n = line.split()
            sums[n.lstrip("*")] = h.lower()
    check("sha256sumsListsZip", sums.get(ZIP_NAME) == desc["zip"]["sha256"], sums.get(ZIP_NAME))
    g = gpg_check(a.gpg, a.key, a.asc, a.sums, FPR, UID)
    for k, ok in g["checks"].items():
        check(k, ok, g["detail"].get(k))
    entries, unsafe, total = zip_check(a.zip)
    check("safeZipPaths", not unsafe, unsafe[:5])
    check("zipHasNethermindExe", any(e.replace("\\", "/").split("/")[-1].lower() == "nethermind.exe" for e in entries))
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), release verification", "FinishedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "Tool": {"file": os.path.basename(__file__), "sha256": sha256_file(__file__)}, "GpgVersion": g["version"],
           "Keyring": "new temporary home directory, deleted afterwards; no existing keyring read or changed",
           "Files": dict(desc, key=describe(a.key), releaseJson=describe(a.release_json), docs=describe(a.docs)),
           "PublishedFingerprint": FPR, "ImportedKeys": g["imported"], "KeyUserIds": g["uids"],
           "Signature": {"validsig": g["validsig"], "primaryKeyFingerprint": g["primary"]},
           "GpgStatus": g["status"], "Problems": g["problems"], "Sha256Sums": sums,
           "Zip": {"entries": len(entries), "uncompressedBytes": total},
           "Attestation": "not checked: GitHub's build-provenance attestation needs the gh CLI, which is not installed",
           "TrustNote": "The key is trusted because GitHub's release notes and docs.nethermind.io publish its fingerprint over HTTPS.",
           "Checks": checks, "Failures": failures, "Status": "PASS_RELEASE_VERIFIED" if not failures else "FAIL"}
    write_json(a.out, "ppcr_c6b7d9_pilot_release.json", rec)
    write_json(a.out, "ppcr_c6b7d9_pilot_gpg_log.json", g["log"])
    return rec


def gpg_check(gpg_exe, key, asc, data, fpr, uid):
    """Verify a detached signature with a new, temporary gpg home. Returns checks, details and the gpg log."""
    home = tempfile.mkdtemp(prefix="ppcr-gpg-")
    log = []

    def gpg(args):
        cmd = [gpg_exe, "--homedir", homedir_arg(gpg_exe, home), "--batch", "--no-tty", "--no-autostart",
               "--no-permission-warning", "--status-fd", "1"] + args
        p = subprocess.run(cmd, capture_output=True, env=dict(os.environ, TZ="UTC"))
        out, err = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
        for form in (homedir_arg(gpg_exe, home), home.replace("\\", "/"), home):
            err = err.replace(form, "<temporary home>")
        log.append({"args": ["gpg", "--homedir", "<temporary>"] + [os.path.basename(x) if os.path.exists(x) else x
                                                                 for x in args],
                    "exitCode": p.returncode, "status": out.splitlines(), "stderr": err.splitlines()})
        return p.returncode, out

    try:
        version = subprocess.run([gpg_exe, "--version"], capture_output=True).stdout.decode().splitlines()[0]
        _, imp = gpg(["--import", key.replace("\\", "/")])
        imported = sorted({l.split()[3] for l in imp.splitlines() if l.startswith("[GNUPG:] IMPORT_OK")})
        _, listing = gpg(["--with-colons", "--fixed-list-mode", "--list-keys"])
        uids = [l.split(":")[9] for l in listing.splitlines() if l.startswith("uid:")]
        verify_exit, ver = gpg(["--verify", asc.replace("\\", "/"), data.replace("\\", "/")])
    finally:
        shutil.rmtree(home, ignore_errors=True)
    status = [l[len("[GNUPG:] "):] for l in ver.splitlines() if l.startswith("[GNUPG:] ")]
    validsig = [s.split() for s in status if s.startswith("VALIDSIG ")]
    problems = [s for s in status if s.split()[0] in PROBLEMS]
    primary = (validsig[0][10] if len(validsig[0]) > 10 else validsig[0][1]) if validsig else None
    checks = {"exactlyOneKeyImported": imported == [fpr], "keyUserId": uid in uids, "gpgExit0": verify_exit == 0,
              "goodSignature": any(s.startswith("GOODSIG ") for s in status) and bool(validsig),
              "signedByPublishedKey": primary == fpr, "noSignatureProblems": not problems}
    detail = {"exactlyOneKeyImported": imported, "keyUserId": uids, "gpgExit0": verify_exit,
              "signedByPublishedKey": primary, "noSignatureProblems": problems}
    return {"checks": checks, "detail": detail, "version": version, "imported": imported, "uids": uids,
            "status": status, "validsig": validsig[0] if validsig else None, "primary": primary,
            "problems": problems, "log": log}


def zip_check(path):
    entries, unsafe = [], []
    with zipfile.ZipFile(path) as z:
        for i in z.infolist():
            entries.append(i.filename)
            if (i.filename.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", i.filename)
                    or ".." in re.split(r"[\\/]", i.filename)):
                unsafe.append(i.filename)
        total = sum(i.file_size for i in z.infolist())
    return entries, unsafe, total


def cmd_extract(a):
    os.makedirs(a.dest, exist_ok=False)
    dest = os.path.realpath(a.dest)
    inv = []
    with zipfile.ZipFile(a.zip) as z:
        for i in z.infolist():
            target = os.path.realpath(os.path.join(dest, i.filename))
            if not target.startswith(dest + os.sep):
                raise SystemExit("unsafe zip entry: %r" % i.filename)
            if i.is_dir():
                os.makedirs(target, exist_ok=True)
                continue
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with z.open(i) as src, open(target, "xb") as dst:
                shutil.copyfileobj(src, dst, 1 << 20)
    for root, _, files in os.walk(dest):
        for f in files:
            p = os.path.join(root, f)
            inv.append({"path": os.path.relpath(p, dest).replace("\\", "/"), "bytes": os.path.getsize(p), "sha256": sha256_file(p)})
    inv.sort(key=lambda x: x["path"])
    tree = hashlib.sha256("".join("%s\0%s\n" % (x["path"], x["sha256"]) for x in inv).encode()).hexdigest()
    exe = [x for x in inv if x["path"].split("/")[-1].lower() == "nethermind.exe"]
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), unpacked client", "Zip": describe(a.zip), "Files": len(inv),
           "Bytes": sum(x["bytes"] for x in inv), "TreeSha256": tree,
           "TreeHashDefinition": "sha256 over the sorted lines '<relative path>\\0<sha256>\\n'",
           "NethermindExe": exe, "Inventory": inv}
    write_json(a.out, "ppcr_c6b7d9_pilot_client_inventory.json", rec)
    return rec


def as_int(v):
    if isinstance(v, int):
        return v
    if isinstance(v, str):
        return int(v, 16) if v.lower().startswith("0x") else int(v)
    raise ValueError(v)


def find_keys(obj, keys, path="", out=None):
    out = {} if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items():
            p = path + "/" + k
            if k in keys:
                out.setdefault(k, []).append((p, v))
            find_keys(v, keys, p, out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            find_keys(v, keys, "%s[%d]" % (path, i), out)
    return out


def dao_go(path):
    text = open(path, encoding="utf-8").read()
    refund = re.search(r'DAORefundContract\s*=\s*common\.HexToAddress\("(0x[0-9a-fA-F]{40})"\)', text).group(1).lower()
    body = text[text.index("func DAODrainList()"):]
    body = body[:body.index("\n}\n")]
    drain = [x.lower() for x in re.findall(r'HexToAddress\("(0x[0-9a-fA-F]{40})"\)', body)]
    return refund, drain


def cmd_cf10(a):
    spec = json.load(open(a.chainspec, encoding="utf-8-sig"))
    base = json.load(open(a.baseline, encoding="utf-8"))
    forks = base["ForkConfiguration"]
    refund, drain = dao_go(a.dao_go)
    want = {"homesteadTransition": 1150000, "daoHardforkTransition": 1920000, "eip150Transition": 2463000,
            "eip155Transition": 2675000, "eip160Transition": 2675000, "eip161abcTransition": 2675000,
            "eip161dTransition": 2675000, "maxCodeSizeTransition": 2675000, "eip140Transition": 4370000,
            "eip211Transition": 4370000, "eip214Transition": 4370000, "eip658Transition": 4370000,
            "eip100bTransition": 4370000}
    found = find_keys(spec, set(want) | {"daoHardforkBeneficiary", "daoHardforkAccounts", "blockReward",
                                         "difficultyBombDelays", "maxCodeSize", "eip145Transition"})
    rows, failures = [], []
    for k, v in want.items():
        vals = sorted({as_int(x) for _, x in found.get(k, [])})
        ok = vals == [v]
        rows.append({"key": k, "chainspec": vals, "expected": v, "match": ok})
        if not ok:
            failures.append(k)
    benef = sorted({x.lower() for _, x in found.get("daoHardforkBeneficiary", [])})
    accounts = [x.lower() for _, lst in found.get("daoHardforkAccounts", []) for x in lst]
    dao = {"beneficiary": benef, "gethRefundContract": refund, "beneficiaryMatch": benef == [refund],
           "accounts": len(accounts), "gethDrainList": len(drain), "accountsMatch": sorted(accounts) == sorted(drain)}
    if not (dao["beneficiaryMatch"] and dao["accountsMatch"]):
        failures.append("dao")
    rewards = {}
    for _, r in found.get("blockReward", []):
        if isinstance(r, dict):
            rewards.update({as_int(k): as_int(v) for k, v in r.items()})
        else:
            rewards[0] = as_int(r)
    reward_ok = rewards.get(0) == 5 * ETH and rewards.get(4370000) == 3 * ETH
    if not reward_ok:
        failures.append("blockReward")
    bombs = {}
    for _, b in found.get("difficultyBombDelays", []):
        bombs.update({as_int(k): as_int(v) for k, v in b.items()})
    bomb_ok = bombs.get(4370000) == 3000000
    if not bomb_ok:
        failures.append("difficultyBombDelays")
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), CF10 consensus configuration",
           "Chainspec": describe(a.chainspec), "GethForks": forks, "GethDao": describe(a.dao_go),
           "Transitions": rows, "Dao": dao,
           "BlockReward": {str(k): str(v) for k, v in sorted(rewards.items())}, "BlockRewardMatch": reward_ok,
           "DifficultyBombDelays": {str(k): v for k, v in sorted(bombs.items())}, "BombDelayMatch": bomb_ok,
           "OutsideRange": {"eip145Transition (Constantinople)": [as_int(x) for _, x in found.get("eip145Transition", [])]},
           "Note": "Special cases handled in code rather than in the chain specification (the RIPEMD-160 touch at "
                   "block 2,675,119) lie outside the pilot's blocks 0 to 131,071 and are not compared here.",
           "Failures": failures, "Status": "PASS_CF10" if not failures else "FAIL"}
    write_json(a.out, "ppcr_c6b7d9_pilot_cf10.json", rec)
    return rec


def cmd_variant(a):
    raw = open(a.chainspec, "rb").read()
    spec = json.loads(raw.decode("utf-8-sig"))
    found = find_keys(spec, {"blockReward"})
    if len(found.get("blockReward", [])) != 1:
        raise SystemExit("expected exactly one blockReward, found %d" % len(found.get("blockReward", [])))
    path, reward = found["blockReward"][0]
    node = spec
    for part in path.strip("/").split("/")[:-1]:
        node = node[part]
    if isinstance(reward, dict):
        keys = [k for k in reward if as_int(k) == 0]
        if len(keys) != 1 or as_int(reward[keys[0]]) != 5 * ETH:
            raise SystemExit("the block-0 reward is not 5 ETH")
        before = reward[keys[0]]
        reward[keys[0]] = hex(4 * ETH)
    else:
        if as_int(reward) != 5 * ETH:
            raise SystemExit("the reward is not 5 ETH")
        before = reward
        node["blockReward"] = hex(4 * ETH)
    data = json.dumps(spec, indent=2).encode("utf-8")
    with open(a.dest, "xb") as f:
        f.write(data)
    check_back = find_keys(json.loads(data), {"blockReward"})["blockReward"][0][1]
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), chain specification for control nc5",
           "Source": describe(a.chainspec), "Variant": describe(a.dest), "Path": path,
           "Change": {"block": 0, "before": before, "after": hex(4 * ETH)}, "BlockRewardAfter": check_back,
           "Note": "Re-serialised JSON; the only semantic change is the block-0 reward. The genesis is unchanged."}
    write_json(a.out, "ppcr_c6b7d9_pilot_variant.json", rec)
    return rec


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify")
    for x in ("--gpg", "--zip", "--sums", "--asc", "--key", "--release-json", "--docs", "--out"):
        v.add_argument(x, required=True)
    e = sub.add_parser("extract")
    for x in ("--zip", "--dest", "--out"):
        e.add_argument(x, required=True)
    c = sub.add_parser("cf10")
    for x in ("--chainspec", "--baseline", "--dao-go", "--out"):
        c.add_argument(x, required=True)
    r = sub.add_parser("variant")
    for x in ("--chainspec", "--dest", "--out"):
        r.add_argument(x, required=True)
    a = ap.parse_args()
    rec = {"verify": cmd_verify, "extract": cmd_extract, "cf10": cmd_cf10, "variant": cmd_variant}[a.cmd](a)
    status = rec.get("Status", "DONE")
    print(status, "failures:", len(rec.get("Failures", [])))
    for f in rec.get("Failures", []):
        print("  ", f)
    return 0 if not rec.get("Failures") else 1


if __name__ == "__main__":
    sys.exit(main())
