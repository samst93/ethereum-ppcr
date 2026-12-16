"""C6B7D9 RF4, tool-v4: stage files for the repository, byte for byte, into a new folder outside the clone (T4, TR7).

As the pilot's stage tool: a file that holds personal data is refused, never changed here; redacted copies come from the
collect tool. New for RF4: the laptop's names are refused as well as this computer's. They are read from a local JSON file
{"home", "user", "computer"}; any of them may be null if it is not known. Neither the names nor the matches are printed or
recorded, only how many were found. A list may name a whole folder with a trailing slash.

Usage: python -I ppcr_c6b7d9_rf4_stage.py --src DIR --list FILE --dest NEW_DIR --laptop-names LOCAL.json --out RECORD.json
"""
import argparse
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_collect as V3  # noqa: E402
import ppcr_c6b7d9_rf4_collect as CO  # noqa: E402


def findings(data, pats, nets=()):
    """{tag: how many} of the personal data in a file's bytes."""
    text = data.decode("utf-8", "replace")
    hits = {}
    _, n6 = V3.redact_own_ipv6(text, nets)
    if n6:
        hits["<own-ipv6>"] = n6
    for rx, tag in pats:
        n = sum(1 for m in rx.finditer(text) if not (rx is V3.EMAIL and m.group(0).lower().endswith(V3.VENDOR_DOMAINS)))
        if n:
            hits[tag] = hits.get(tag, 0) + n
    guarded = {}
    V3.guard_node_key_notice(text, guarded)
    if guarded.get("<redacted>"):
        hits["node-key notice with content"] = guarded["<redacted>"]
    return hits


def entries(src, list_file):
    """[(source, destination)] from the list: "SOURCE" or "SOURCE -> DEST", one a line; a folder ends with a slash."""
    out = []
    with open(list_file, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            a, _, b = line.partition(" -> ")
            a, b = a.strip(), (b or a).strip()
            if not a.endswith("/"):
                out.append((a, b))
                continue
            for d, dirs, fs in os.walk(os.path.join(src, a)):
                dirs.sort()
                for x in sorted(fs):
                    rel = os.path.relpath(os.path.join(d, x), os.path.join(src, a)).replace("\\", "/")
                    out.append((a + rel, b + rel))
    return out


def stage(src, todo, dest, pats, nets):
    os.makedirs(dest, exist_ok=False)
    rec = {"Files": [], "Refused": [], "Missing": []}
    for a, b in todo:
        p = os.path.join(src, a)
        if not os.path.isfile(p):
            rec["Missing"].append(a)
            continue
        if V3.key_material(b):
            rec["Refused"].append({"source": a, "findings": {"key material": 1}})
            continue
        with open(p, "rb") as f:
            data = f.read()
        hits = findings(data, pats, nets)
        if hits:
            rec["Refused"].append({"source": a, "findings": hits})
            continue
        q = os.path.join(dest, b)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "xb") as f:
            f.write(data)
        rec["Files"].append({"source": a, "dest": b, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()})
    with open(os.path.join(dest, ".gitattributes"), "x", encoding="utf-8", newline="\n") as f:
        f.write("* -text\n")
    with open(os.path.join(dest, "SHA256SUMS.txt"), "x", encoding="utf-8", newline="\n") as f:
        f.writelines("%s  %s\n" % (x["sha256"], x["dest"]) for x in sorted(rec["Files"], key=lambda x: x["dest"]))
    rec["Status"] = "PASS_STAGED" if todo and not rec["Refused"] and not rec["Missing"] else "FAIL"
    rec["Count"] = len(rec["Files"])
    return rec


def main():
    ap = argparse.ArgumentParser()
    for x in ("--src", "--list", "--dest", "--laptop-names", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    with open(a.laptop_names, encoding="utf-8") as f:
        n = json.load(f)
    pats = V3.personal_patterns() + CO.laptop_patterns(n.get("home"), n.get("user"), n.get("computer"))
    rec = stage(a.src, entries(a.src, a.list), a.dest, pats, V3.own_ipv6_networks())
    with open(os.path.abspath(__file__), "rb") as f:
        rec = dict({"Stage": "C6B7D9 RF4, files staged for the repository", "Tool": {"file": os.path.basename(__file__), "sha256": hashlib.sha256(f.read()).hexdigest()},
                    "LaptopNamesScreened": sorted(k for k in ("home", "user", "computer") if n.get(k))}, **rec)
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
