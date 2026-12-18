"""C6B7D9 RF4, tool-v4: the client's own files, as they are on the disk (plan R4, AC3; CL-11; ChatGPT's finding F10-01).

nethermind.exe is a single file. At its first start .NET unpacks 596 files from it into RF4's own folder, and the program runs
from those, then and at every later start. AC3 asks that they equal P1's bundle manifest. The list of them stands beside this file
(ppcr_c6b7d9_rf4_bundle_files.json); its SHA-256 is fixed below, and it names the executable and the folder it belongs to.

The rules, fixed before session 1 (note I-24):
- MATCH: every expected file is there with its size and SHA-256, and nothing else is, except Nethermind's own startup log;
- DIFFERENT: an expected file, or the executable, is another one, or is missing although everything could be read;
- NOT_ESTABLISHED: a folder could not be listed, a file could not be read, the list is not the fixed one, or something is there
  that nobody expected: a file, a folder or a link. That proves no change of an expected file, but it is never accepted;
- ABSENT: nothing has been unpacked yet. Only before the first start, in the client start check or a dry run;
- the one addition allowed is LOG, a plain file directly in the program's folder. Nethermind wrote it in every run of P1 and P1B,
  and nothing else ever. It is recorded with its size and SHA-256, and never read further;
- the client's own folder, from the zip, may also contain an empty top-level keystore/ (IC7).

Nothing here writes to, repairs or deletes a file it looks at.

Usage, to look only: python -I ppcr_c6b7d9_rf4_bundle.py --extract-dir DIR --client nethermind.exe --out NEW.json
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_rf4_common as C  # noqa: E402

MANIFEST = os.path.join(HERE, "ppcr_c6b7d9_rf4_bundle_files.json")
MANIFEST_SHA256 = "6154e1dd577ef34ad60fb2d70bbaff04b2bd7b4f66b2efe2fe4d5a98c3788e7c"
LOG = "log.txt"
REPARSE_POINT = 0x400


def load(path=MANIFEST, sha256=MANIFEST_SHA256):
    """The list of expected files. Any other file than the fixed one is refused."""
    if C.sha256_file(path) != sha256:
        raise ValueError("the list of the program's files is not the approved one")
    return C.read_json(path)


def listing(base, hashes=True, client_root=False):
    """Everything under a folder: {"files": {path: {"bytes", "sha256"}}, "dirs", "others", "errors"}. Links and junctions are
    listed under "others" and never followed. A folder that cannot be listed, or a file that cannot be read, is an error: it
    never looks like a folder with nothing more in it."""
    out = {"files": {}, "dirs": [], "others": [], "errors": []}

    def scan(folder, rel):
        try:
            with os.scandir(folder) as it:
                entries = sorted(it, key=lambda e: e.name)
        except OSError as e:
            if rel or not isinstance(e, FileNotFoundError):              # a base folder that is not there is simply absent
                out["errors"].append("%s: could not be listed (%s)" % (rel or ".", type(e).__name__))
            return
        for e in entries:
            r = "%s/%s" % (rel, e.name) if rel else e.name
            try:
                st = e.stat(follow_symlinks=False)
                if getattr(st, "st_file_attributes", 0) & REPARSE_POINT or e.is_symlink():
                    out["others"].append(r)
                elif e.is_dir(follow_symlinks=False):
                    out["dirs"].append(r)
                    if client_root and not rel and r.casefold() == "keystore":
                        # Count direct entries only. Never record their names or touch their data.
                        with os.scandir(e.path) as children:
                            out["keystoreEntries"] = sum(1 for _ in children)
                    else:
                        scan(e.path, r)
                elif e.is_file(follow_symlinks=False):
                    out["files"][r] = {"bytes": st.st_size, "sha256": C.sha256_file(e.path) if hashes else None}
                else:
                    out["others"].append(r)
            except OSError as x:
                out["errors"].append("%s: could not be read (%s)" % (r, type(x).__name__))
    scan(base, "")
    return out


def compare(found, manifest, executable, client=None):
    """Judge a listing of the extraction folder by the rules above. executable: the SHA-256 of nethermind.exe as it is now;
    client: {"names", "expected", "errors"} of the folder the zip was unpacked to, or None in tests without one."""
    top = "/".join(manifest["Folder"].split("/")[1:])                    # the configuration names the first folder itself
    want = {("%s/%s" % (top, k)).lower(): (k, v) for k, v in manifest["files"].items()}
    folders = {"/".join(k.split("/")[:i]) for k in want for i in range(1, k.count("/") + 1)}
    have = {k.lower(): v for k, v in found["files"].items()}
    log = ("%s/%s" % (top, LOG)).lower()
    errors = list(found["errors"]) + list((client or {}).get("errors") or [])
    different = [k for p, (k, v) in sorted(want.items()) if p in have and have[p] != {"bytes": v["bytes"], "sha256": v["sha256"]}]
    missing = [k for p, (k, v) in sorted(want.items()) if p not in have]
    unexpected = sorted([k for k in found["files"] if k.lower() not in want and k.lower() != log] + [k + "/" for k in found["dirs"] if k.lower() not in folders]
                        + ["%s (a link)" % k for k in found["others"]])
    if client is not None:
        known = {x.lower() for x in client["expected"]}
        for x in client["names"]:
            if x.lower() == "keystore/":
                count = client.get("keystoreEntries")
                if type(count) is not int or count != 0:
                    unexpected.append("client/keystore/ (not shown empty)")
            elif x.lower() not in known:
                unexpected.append("client/" + x)
        if "keystoreEntries" in client and sum(x.lower() == "keystore/" for x in client["names"]) != 1:
            errors.append("inconsistent keystore count")
    exe = executable == manifest["Executable"]
    absent = not (found["files"] or found["dirs"] or found["others"] or errors)
    why = (["nethermind.exe is another file than the one the list belongs to"] if not exe else []) + ["changed: %s" % k for k in different] \
        + ([] if absent else ["missing: %s" % k for k in missing]) + errors + ["unexpected: %s" % k for k in unexpected]
    status = "DIFFERENT" if not exe or different or (missing and not errors and not absent) else "ABSENT" if absent and not unexpected else \
        "NOT_ESTABLISHED" if errors or unexpected or missing else "MATCH"
    return {"status": status, "expected": len(want), "found": len(found["files"]), "different": different, "missing": [] if absent else missing, "unexpected": unexpected, "errors": errors,
            "log": have.get(log), "executable": executable, "why": why[:20]}


def look(extract_dir, client, manifest, client_files=None):
    """Look at the disk once. Returns (the judgement, what was found)."""
    side = None
    if client_files is not None:
        x = listing(os.path.dirname(client), hashes=False, client_root=True)
        side = {"names": sorted(x["files"]) + [p + " (link or special file)" for p in sorted(x["others"])], "expected": sorted(k.replace("\\", "/") for k in client_files), "errors": ["client/" + e for e in x["errors"]]}
        known = {"/".join(k.split("/")[:i]) for k in side["expected"] for i in range(1, k.count("/") + 1)}
        if "keystoreEntries" in x:
            side["keystoreEntries"] = x["keystoreEntries"]
        side["names"] += [d + "/" for d in x["dirs"] if d not in known]
    found = listing(extract_dir)
    return compare(found, manifest, C.sha256_file(client), side), {"extractDir": found, "client": side}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--extract-dir", "--client", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--config")
    a = ap.parse_args()
    files = None
    if a.config:
        item = C.read_json(a.config)["manifests"]["client"]
        if C.sha256_file(item["path"]) != item["sha256"]:
            ap.error("client inventory pin mismatch")
        files = list(C.read_json(item["path"])["files"])
    res, found = look(a.extract_dir, a.client, load(), files)
    C.write_json(a.out, {"Stage": C.STAGE + ", the client's unpacked files", "RecordedUTC": C.utc(), "Manifest": MANIFEST_SHA256, "Result": res, "Found": found})
    print("%s: %d files expected, %d found%s" % (res["status"], res["expected"], res["found"], ", Nethermind's log among them" if res["log"] else ""))
    for w in res["why"]:
        print("  " + w)
    return 0 if res["status"] == "MATCH" else 1


if __name__ == "__main__":
    sys.exit(main())
