"""C6B7D9 RF4, tool-v4: the small checker for files moved by USB stick (IC6, TR9). It needs no other tool file, so it
can itself be checked first with Windows' Get-FileHash.

Every file the manifest lists must be under the folder with the same size and SHA-256. Files the manifest does not list
are reported too, except inside the folders given with --ignore (for example python, once it is unpacked) and the files of other kits
given with --known, which are checked against those kits' manifests as well.

Usage: python -I ppcr_c6b7d9_rf4_check.py --manifest MANIFEST.json --root FOLDER [--ignore DIR ...]
           [--known MANIFEST.json ...] [--out NEW.json]
"""
import argparse
import hashlib
import json
import os
import sys
import time


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stop(error):
    raise error                          # a folder that cannot be listed must not look like one with nothing more in it


def check(manifest, root, ignore=(), known=()):
    want = {}
    for m in [manifest] + list(known):
        with open(m, encoding="utf-8") as f:
            want.update(json.load(f)["files"])
    root = os.path.abspath(root)
    skip = [os.path.normcase(os.path.join(root, d)) for d in ignore]
    problems, seen = [], set()
    own = {os.path.normcase(os.path.abspath(m)) for m in [manifest] + list(known)}
    for rel, w in sorted(want.items()):
        p = os.path.join(root, rel.replace("/", os.sep))
        seen.add(os.path.normcase(p))
        if not os.path.isfile(p):
            problems.append("missing: " + rel)
        elif os.path.getsize(p) != w["bytes"] or sha(p) != w["sha256"]:
            problems.append("differs: " + rel)
    for d, dirs, files in os.walk(root, onerror=stop):
        dirs[:] = [x for x in dirs if os.path.normcase(os.path.join(d, x)) not in skip]
        for f in files:
            p = os.path.join(d, f)
            if os.path.normcase(p) not in seen and os.path.normcase(p) not in own:
                problems.append("not in the manifest: " + os.path.relpath(p, root).replace("\\", "/"))
    return {"manifest": os.path.basename(manifest), "manifestSha256": sha(manifest), "files": len(want),
            "checkedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "problems": problems,
            "status": "PASS" if not problems else "FAIL"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--root", required=True)
    ap.add_argument("--ignore", nargs="*", default=[])
    ap.add_argument("--known", nargs="*", default=[])
    ap.add_argument("--out")
    a = ap.parse_args()
    res = check(a.manifest, a.root, a.ignore, a.known)
    print("%s: %d files checked, %d problems" % (res["status"], res["files"], len(res["problems"])))
    for p in res["problems"][:30]:
        print("  " + p)
    if a.out:
        with open(a.out, "x", encoding="utf-8", newline="\n") as f:
            json.dump(res, f, indent=2)
            f.write("\n")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
