"""C6B7D9 pilot P1: stage files for the repository, byte for byte, into a new folder outside the clone.

The list file has one entry per line: "SOURCE" or "SOURCE -> DEST", both relative (SOURCE to --src, DEST to
--dest); blank lines and lines starting with # are ignored. Every staged file is scanned for personal data with
the same patterns as ppcr_c6b7d9_pilot_collect.py (home folder, user name, computer name, e-mail addresses other
than the client vendor's). A file with any finding is not staged and the run fails: redacted copies must come from
the collect tool, never from here. The folder gets SHA256SUMS.txt (sorted, "<sha256>  <path>") and a
.gitattributes of "* -text" so that Git keeps the bytes unchanged.

Usage: python -I ppcr_c6b7d9_pilot_stage.py --src DIR --list FILE --dest NEW_DIR --out RECORD.json
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ppcr_c6b7d9_pilot_collect as C  # noqa: E402


def findings(data, pats, nets=()):
    text = data.decode("utf-8", "replace")
    hits = {}
    _, n6 = C.redact_own_ipv6(text, nets)
    if n6:
        hits["<own-ipv6>"] = n6
    for rx, tag in pats:
        for m in rx.finditer(text):
            if rx is C.EMAIL and m.group(0).lower().endswith(C.VENDOR_DOMAINS):
                continue
            hits[tag] = hits.get(tag, 0) + 1
    if C.NOTICE in text:
        guarded = {}
        C.guard_node_key_notice(text, guarded)
        if guarded.get("<redacted>"):
            hits["node-key notice with content"] = guarded["<redacted>"]
    return hits


def main():
    ap = argparse.ArgumentParser()
    for x in ("--src", "--list", "--dest", "--out"):
        ap.add_argument(x, required=True)
    ap.add_argument("--own-from", nargs="*", help="raw launch records whose connection entries name the computer's own addresses")
    a = ap.parse_args()
    pats = C.personal_patterns()
    nets = C.own_ipv6_networks([open(x, encoding="utf-8", errors="replace").read() for x in (a.own_from or [])])
    entries = []
    for line in open(a.list, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        src, _, dst = line.partition(" -> ")
        entries.append((src.strip(), (dst or src).strip()))
    os.makedirs(a.dest, exist_ok=False)
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), files staged for the repository",
           "Tool": {"file": os.path.basename(__file__), "sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()},
           "Files": [], "Refused": [], "Missing": []}
    sums = []
    for src, dst in entries:
        p = os.path.join(a.src, src)
        if not os.path.isfile(p):
            rec["Missing"].append(src)
            continue
        data = open(p, "rb").read()
        hits = findings(data, pats, nets)
        if hits:
            rec["Refused"].append({"source": src, "findings": hits})
            continue
        q = os.path.join(a.dest, dst)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "xb") as f:
            f.write(data)
        h = hashlib.sha256(data).hexdigest()
        rec["Files"].append({"source": src, "dest": dst.replace("\\", "/"), "bytes": len(data), "sha256": h})
        sums.append((dst.replace("\\", "/"), h))
    with open(os.path.join(a.dest, ".gitattributes"), "x", encoding="utf-8", newline="\n") as f:
        f.write("* -text\n")
    with open(os.path.join(a.dest, "SHA256SUMS.txt"), "x", encoding="utf-8", newline="\n") as f:
        for d, h in sorted(sums):
            f.write("%s  %s\n" % (h, d))
    rec["Status"] = "PASS_STAGED" if not (rec["Refused"] or rec["Missing"]) else "FAIL"
    rec["Count"] = len(rec["Files"])
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "staged", rec["Count"], "refused", len(rec["Refused"]), "missing", len(rec["Missing"]))
    for r in rec["Refused"]:
        print("  refused:", r["source"], r["findings"])
    for m in rec["Missing"]:
        print("  missing:", m)
    return 0 if rec["Status"] == "PASS_STAGED" else 1


if __name__ == "__main__":
    sys.exit(main())
