"""C6B7D9 RF4, tool-v4: copy records that came back from the laptop, with personal data replaced (T4, TR7).

Uses tool-v3's collector unchanged (home folder, user and computer names of this computer, e-mail addresses, the node-key
notice, own IPv6 networks, and key files never read, IC7), and adds the laptop's home folder, user name and computer
name, given here as parameters and not kept in the record.

Usage: python -I ppcr_c6b7d9_rf4_collect.py --src DIR --dest NEW_DIR --laptop-home HOME --laptop-user USER
           --laptop-computer NAME
"""
import argparse
import hashlib
import json
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_collect as V3  # noqa: E402


def laptop_patterns(home, user, computer):
    forms = {home, home.replace("\\", "/"), re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), home.replace("\\", "/")),
             home.replace("\\", "\\\\")} if home else set()
    pats = [(re.compile(re.escape(f), re.I), "<laptop-home>") for f in sorted(forms, key=len, reverse=True)]
    for v, tag in sorted(((user, "<laptop-user>"), (computer, "<laptop-computer>")), key=lambda x: -len(x[0] or "")):
        if v and len(v) >= 3:
            pats.append((re.compile(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(v), re.I), tag))
    return pats


def collect(src, dest, home, user, computer):
    own = V3.personal_patterns()
    mail = [p for p in own if p[0] is V3.EMAIL]           # first, so that a name inside an address goes with the address
    pats = mail + laptop_patterns(home, user, computer) + sorted((p for p in own if p[0] is not V3.EMAIL), key=lambda p: -len(p[0].pattern))
    os.makedirs(dest, exist_ok=False)
    files, skipped, nets = [], [], V3.own_ipv6_networks()
    for root, dirs, fs in os.walk(src):
        rel = os.path.relpath(root, src)
        for d in [x for x in dirs if x.lower() == "keystore"]:
            skipped.append({"in": rel.replace(os.sep, "/"), "what": "keystore folder, not entered"})
        dirs[:] = sorted(x for x in dirs if x.lower() != "keystore")
        out = os.path.normpath(os.path.join(dest, rel))
        os.makedirs(out, exist_ok=True)
        for f in sorted(fs):
            rp = os.path.normpath(os.path.join(rel, f)).replace(os.sep, "/")
            if V3.key_material(rp):
                skipped.append({"in": os.path.dirname(rp) or ".", "what": "key-material file, not read"})
                continue
            e = V3.copy_clean(os.path.join(root, f), os.path.join(out, f), pats, nets)
            e["file"] = rp
            files.append(e)
    total = {}
    for e in files:
        for t, n in e["replacements"].items():
            total[t] = total.get(t, 0) + n
    return {"Stage": "C6B7D9 RF4, records copied with personal data replaced (T4)", "Files": files, "Skipped": skipped,
            "ReplacementsTotal": total, "KeyMaterial": "IC7: keystore folders, jwt-secret, node.key*, UTC--*: not read, not copied",
            "Laptop": "its home folder, user name and computer name were replaced; they are not recorded here"}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--src", "--dest", "--laptop-home", "--laptop-user", "--laptop-computer"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    rec = collect(a.src, a.dest, a.laptop_home, a.laptop_user, a.laptop_computer)
    rec["Tool"] = {"file": os.path.basename(__file__), "sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()}
    with open(os.path.join(a.dest, "ppcr_c6b7d9_rf4_collect.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print("copied %d files; replacements %s" % (len(rec["Files"]), rec["ReplacementsTotal"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
