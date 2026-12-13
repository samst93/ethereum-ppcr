"""C6B7D9 pilot P1B (from pilot P1's ppcr_c6b7d9_pilot_collect.py, unchanged in what it replaces): copy the
records of P1B from the data drive into the P1B folder, with personal data replaced (T4).

For each run folder and each further folder given with --extra (copied whole, with its subfolders), every file
is scanned for:
  - the user's home folder (any slash form), user name and computer name, read from the environment at run
    time (so this script holds none of them);
  - anything shaped like an e-mail address (the vendors' public addresses are kept);
  - anything printed with or after Nethermind's node-key password notice;
  - the computer's own global IPv6 addresses (its /64 networks).
A copy goes to the destination with each finding replaced by <home>, <user>, <computer>, <email>, <redacted> or
<own-ipv6>, and the record lists, per file, how many replacements were made and the SHA-256 of both the raw and
the copied file. The raw files stay where they are (local only).

P1B changes: --probes is optional (P1B has no probes); IC7: a folder named keystore is not entered, and a file
named jwt-secret, node.key* or UTC--* is neither read nor copied; the record lists where each was skipped, without
the skipped file's name (a key file's name can hold an address); the record is named ppcr_c6b7d9_p1b_collect.json.

Usage: python -I ppcr_c6b7d9_p1b_collect.py --runs RUNS_DIR --names P1B-C0,... --dest NEW_DIR [--probes DIR]
                                            [--extra NAME=DIR ...]
"""
import argparse
import hashlib
import ipaddress
import json
import os
import re
import socket
import sys

# A real address ends in a letter-only top-level domain; this keeps enode URLs (key@127.0.0.1:port) intact.
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?![A-Za-z0-9-])")


def personal_patterns():
    home = os.path.expanduser("~")
    forms = {home, home.replace("\\", "/"), re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), home.replace("\\", "/")),
             home.replace("\\", "\\\\")}
    pats = [(re.compile(re.escape(f), re.I), "<home>") for f in sorted(forms, key=len, reverse=True)]
    for var, tag in (("USERNAME", "<user>"), ("COMPUTERNAME", "<computer>")):
        v = os.environ.get(var)
        if v and len(v) >= 3:
            pats.append((re.compile(r"(?<![A-Za-z0-9])%s(?![A-Za-z0-9])" % re.escape(v), re.I), tag))
    pats.append((EMAIL, "<email>"))
    return pats


# Public addresses of the software vendors involved are not personal data and are kept, so that copied files stay
# byte-identical where nothing personal is in them: Nethermind (the EthStats contact default in --help, its signing
# key's user ID) and go-ethereum (its Windows release-signing key's user ID, used in the release-tool test).
VENDOR_DOMAINS = ("@nethermind.io", "@ethereum.org")

# The computer's own global IPv6 addresses identify the owner's connection. They are replaced by <own-ipv6>
# wherever they fall inside one of the computer's own /64 networks, which are taken from its interface addresses
# and from the local side of connections recorded by the launcher (temporary IPv6 addresses rotate within a /64).
# Remote addresses are kept: they show what was contacted.
V6TOKEN = re.compile(r"(?<![0-9A-Za-z:.])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?![0-9A-Za-z:])")
CONN = re.compile(r"\[([0-9A-Fa-f:]+)\]:\d+ (?:->\s*)?\[[0-9A-Fa-f:]+\]:\d+")


def _global_v6(text):
    try:
        a = ipaddress.ip_address(text.split("%")[0])
    except ValueError:
        return None
    return a if a.version == 6 and a.is_global else None


def own_ipv6_networks(texts=()):
    nets = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET6):
            a = _global_v6(info[4][0])
            if a:
                nets.add(ipaddress.ip_network("%s/64" % a, strict=False))
    except OSError:
        pass
    for t in texts:
        for m in CONN.finditer(t):
            a = _global_v6(m.group(1))
            if a:
                nets.add(ipaddress.ip_network("%s/64" % a, strict=False))
    return nets


def redact_own_ipv6(text, nets):
    if not nets:
        return text, 0
    n = [0]

    def repl(m):
        a = _global_v6(m.group(0))
        if a and any(a in net for net in nets):
            n[0] += 1
            return "<own-ipv6>"
        return m.group(0)
    return V6TOKEN.sub(repl, text), n[0]


TS = re.compile(r"^(\x1b\[[0-9;]*m)*\d\d \w\w\w \d\d:\d\d:\d\d")
NOTICE = "Store this password"


def guard_node_key_notice(text, counts):
    """Nethermind generates a node key in a fresh database and prints a notice about its password. 2.3.0 prints no
    password on the console, but if anything follows the notice on its line, or the next line is not an ordinary
    timestamped log line, it is replaced."""
    lines = text.split("\n")
    for i, l in enumerate(lines):
        if NOTICE not in l:
            continue
        counts["nodeKeyNotices"] = counts.get("nodeKeyNotices", 0) + 1
        head, sep, tail = l.partition("DEV contexts.")
        if sep and re.sub(r"\x1b\[[0-9;]*m", "", tail).strip():
            lines[i] = head + sep + " <redacted>"
            counts["<redacted>"] = counts.get("<redacted>", 0) + 1
        if i + 1 < len(lines) and lines[i + 1] and not TS.match(lines[i + 1]):
            lines[i + 1] = "<redacted: line after the node-key password notice>"
            counts["<redacted>"] = counts.get("<redacted>", 0) + 1
    return "\n".join(lines)


def key_material(rel):
    """IC7: True for a path the collect must not read."""
    parts = [x.lower() for x in rel.replace("\\", "/").split("/")]
    name = parts[-1]
    return "keystore" in parts[:-1] or name == "jwt-secret" or name.startswith(("node.key", "utc--"))


def copy_clean(src, dst, pats, nets=()):
    raw = open(src, "rb").read()
    text = raw.decode("utf-8", "replace")
    counts = {}
    text = guard_node_key_notice(text, counts)
    text, n6 = redact_own_ipv6(text, nets)
    if n6:
        counts["<own-ipv6>"] = n6
    for rx, tag in pats:
        if rx is EMAIL:
            hits = [0]

            def repl(m, hits=hits):
                if m.group(0).lower().endswith(VENDOR_DOMAINS):
                    return m.group(0)
                hits[0] += 1
                return tag
            text = rx.sub(repl, text)
            n = hits[0]
        else:
            text, n = rx.subn(tag, text)
        if n:
            counts[tag] = counts.get(tag, 0) + n
    out = text.encode("utf-8")
    with open(dst, "xb") as f:
        f.write(out)
    return {"file": os.path.basename(src), "rawBytes": len(raw), "rawSha256": hashlib.sha256(raw).hexdigest(),
            "copiedBytes": len(out), "copiedSha256": hashlib.sha256(out).hexdigest(), "replacements": counts}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--runs", "--names", "--dest"):
        ap.add_argument(x, required=True)
    ap.add_argument("--probes")
    ap.add_argument("--extra", nargs="*", default=[],
                    help="NAME=DIR: a further folder, copied whole (with its subfolders) under NAME")
    a = ap.parse_args()
    pats = personal_patterns()
    os.makedirs(a.dest, exist_ok=False)
    rec = {"Stage": "C6B7D9 pilot P1B (Nethermind), records copied with personal data replaced (T4)",
           "Tool": {"file": os.path.basename(__file__), "sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()},
           "Patterns": ["home folder", "user name", "computer name", "e-mail address",
                        "anything printed with or after the node-key password notice",
                        "the computer's own global IPv6 addresses (its /64 networks)"],
           "KeyMaterial": "IC7: files in a keystore folder, jwt-secret, node.key*, UTC--*: not read, not copied",
           "Skipped": [], "Folders": {}}
    jobs = [("runs", n, os.path.join(a.runs, n)) for n in a.names.split(",") if n]
    if a.probes:
        jobs += [("probes", n, os.path.join(a.probes, n)) for n in sorted(os.listdir(a.probes))]
    recs = [open(os.path.join(src, "launch_record.json"), encoding="utf-8", errors="replace").read()
            for _, _, src in jobs if os.path.isfile(os.path.join(src, "launch_record.json"))]
    nets = own_ipv6_networks(recs)
    rec["OwnIpv6Networks"] = "%d network(s) found; not recorded" % len(nets)
    for kind, name, src in jobs:
        if not os.path.isdir(src):
            rec["Folders"]["%s/%s" % (kind, name)] = "absent"
            continue
        dst = os.path.join(a.dest, kind, name)
        os.makedirs(dst)
        files = []
        for f in sorted(os.listdir(src)):
            p = os.path.join(src, f)
            if os.path.isdir(p) and f.lower() == "keystore":
                rec["Skipped"].append({"in": "%s/%s" % (kind, name), "what": "keystore folder, not entered"})
            elif key_material(f):
                rec["Skipped"].append({"in": "%s/%s" % (kind, name), "what": "key-material file, not read"})
            elif os.path.isfile(p):
                files.append(copy_clean(p, os.path.join(dst, f), pats, nets))
        rec["Folders"]["%s/%s" % (kind, name)] = files
    for item in a.extra:
        name, _, src = item.partition("=")
        if not os.path.isdir(src):
            rec["Folders"][name] = "absent"
            continue
        files = []
        for root, dirs, fs in os.walk(src):
            rel = os.path.relpath(root, src)
            for k in [x for x in dirs if x.lower() == "keystore"]:
                rec["Skipped"].append({"in": "%s/%s" % (name, rel.replace(os.sep, "/")), "what": "keystore folder, not entered"})
            dirs[:] = sorted(x for x in dirs if x.lower() != "keystore")
            dst = os.path.normpath(os.path.join(a.dest, name, rel))
            os.makedirs(dst, exist_ok=True)
            for f in sorted(fs):
                relf = os.path.normpath(os.path.join(rel, f)).replace(os.sep, "/")
                if key_material(relf):
                    rec["Skipped"].append({"in": "%s/%s" % (name, rel.replace(os.sep, "/")), "what": "key-material file, not read"})
                    continue
                e = copy_clean(os.path.join(root, f), os.path.join(dst, f), pats, nets)
                e["file"] = relf
                files.append(e)
        rec["Folders"][name] = files
    total = {}
    for files in rec["Folders"].values():
        if isinstance(files, list):
            for x in files:
                for t, n in x["replacements"].items():
                    total[t] = total.get(t, 0) + n
    rec["ReplacementsTotal"] = total
    with open(os.path.join(a.dest, "ppcr_c6b7d9_p1b_collect.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print("collected", sum(1 for v in rec["Folders"].values() if v != "absent"), "folders; replacements:", total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
