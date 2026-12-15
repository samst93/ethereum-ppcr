"""C6B7D9 RF4, tool-v4: record the unpacked embeddable Python (TR11, AP9) and check it against its zip.

Checks the zip's size and SHA-256 against the values AP9 approved, every unpacked file against the zip's own bytes,
and that the folder holds nothing else. Records each file's SHA-256, the import-path file (python315._pth), the
interpreter's version and flags, and its sys.path. Standard library only: on the laptop it runs under the unpacked
Python itself.

Usage: python.exe ppcr_c6b7d9_rf4_python_record.py --zip ZIP --dir UNPACKED_DIR --out NEW_FILE.json
"""
import argparse
import hashlib
import json
import os
import sys
import time
import zipfile

APPROVED = {"file": "python-3.15.3-embed-amd64.zip", "bytes": 13724207,
            "sha256": "7a81e95e5d28752c0a22b3eb6511738ce22749c78d58785bcd41678477b1be50",
            "url": "https://www.python.org/ftp/python/3.15.3/python-3.15.3-embed-amd64.zip", "version": "3.15.3"}


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    for x in ("--zip", "--dir", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    problems = []
    size, digest = os.path.getsize(a.zip), sha(a.zip)
    if size != APPROVED["bytes"] or digest != APPROVED["sha256"]:
        problems.append("the zip is not the approved one")
    files = []
    with zipfile.ZipFile(a.zip) as z:
        names = [i for i in z.infolist() if not i.is_dir()]
        for i in names:
            if os.path.isabs(i.filename) or ".." in i.filename.replace("\\", "/").split("/"):
                problems.append("unsafe name in the zip: " + i.filename)
        inside = {i.filename.replace("\\", "/"): hashlib.sha256(z.read(i)).hexdigest() for i in names}
    root = os.path.abspath(a.dir)
    seen = set()
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            if rel.startswith("__pycache__/") or "/__pycache__/" in rel:
                continue
            seen.add(rel)
            h = sha(p)
            if rel not in inside:
                problems.append("not from the zip: " + rel)
            elif inside[rel] != h:
                problems.append("differs from the zip: " + rel)
            files.append({"file": rel, "bytes": os.path.getsize(p), "sha256": h})
    for m in sorted(set(inside) - seen):
        problems.append("missing from the folder: " + m)
    pth = [f for f in os.listdir(root) if f.endswith("._pth")]
    pth_text = {f: open(os.path.join(root, f), encoding="utf-8").read() for f in pth}
    files.sort(key=lambda x: x["file"])
    rec = {
        "Stage": "C6B7D9 RF4: the embeddable Python, as unpacked",
        "RecordedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "Tool": {"file": os.path.basename(__file__), "sha256": sha(os.path.abspath(__file__))},
        "Approved": APPROVED,
        "Zip": {"bytes": size, "sha256": digest},
        "Folder": {"files": len(files), "manifestSha256": hashlib.sha256(
            "".join("%s  %s\n" % (x["sha256"], x["file"]) for x in files).encode()).hexdigest(), "list": files},
        "ImportPathFiles": pth_text,
        "Interpreter": {"version": sys.version.split()[0], "executableIsInFolder":
                        os.path.normcase(os.path.dirname(os.path.abspath(sys.executable))) == os.path.normcase(root),
                        "isolated": bool(sys.flags.isolated), "noUserSite": bool(sys.flags.no_user_site),
                        "sysPathEntriesInsideFolder": sum(os.path.normcase(os.path.abspath(p)).startswith(os.path.normcase(root))
                                                          for p in sys.path if p), "sysPathEntries": len([p for p in sys.path if p])},
        "Problems": problems,
        "Status": "PASS_PYTHON_RECORDED" if not problems else "FAIL",
    }
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(json.dumps({k: rec[k] for k in ("Zip", "ImportPathFiles", "Interpreter", "Problems", "Status")}
                     | {"files": len(files), "manifestSha256": rec["Folder"]["manifestSha256"]}, indent=1))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
