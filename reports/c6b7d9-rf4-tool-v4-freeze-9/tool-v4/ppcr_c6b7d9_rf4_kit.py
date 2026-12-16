"""C6B7D9 RF4, tool-v4: the transfer kits and the configuration, made on this computer (TR9, plan R4 section 9).

  forbidden  the list kit 1 is screened against: the SHA-256 of every genuine file (all 550 archives, kit 2's inputs,
             P1's client files and zip) and every genuine value (accumulator roots, block hashes and state roots at
             archive ends, the genesis hash);
  kit1       copies the files of kit 1 into a new folder, writes KIT1_MANIFEST.json, and refuses the kit if the screen
             finds a genuine file, a genuine value, or personal data;
  config     writes kit 2's manifests and the configuration for the laptop, with the time it was shown to be offline;
  approvals  writes the manifest the approval records travel with (CL-6), and refuses a folder that holds anything else.

Usage: python -I ppcr_c6b7d9_rf4_kit.py forbidden --kit2 DIR --client-inventory INV.json --client-zip ZIP --d8 DIR
           --c5i-record checkpoint.json --out NEW.json
       python -I ppcr_c6b7d9_rf4_kit.py kit1 --tools TOOL_DIR --python-zip ZIP --needed NEEDED.json --steps STEPS.txt
           --forbidden FORBIDDEN.json --dest NEW_DIR
       python -I ppcr_c6b7d9_rf4_kit.py config --kit2 DIR --client-inventory INV.json --client-zip ZIP
           --d8 DIR --python-record RECORD.json --offline-since UTC [--root C:\\PPCR_C6B7D9_RF4]
       python -I ppcr_c6b7d9_rf4_kit.py approvals --dir DIR --out NEW_MANIFEST.json
"""
import argparse
import csv
import json
import os
import shutil
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_p1b_collect as V3  # noqa: E402
import ppcr_c6b7d9_rf4_common as C  # noqa: E402

ROOT = r"C:\PPCR_C6B7D9_RF4"
NETWATCH_KNOWN = ["5.9.17.229", "2a01:4f8:160:91c1::10", "2607:f2d8:1:3c::4"]
OPTIONS = ["--config", "mainnet_archive", "--data-dir", "{data}", "--Init.DiscoveryEnabled", "false",      # P1B revision 3's
           "--Init.PeerManagerEnabled", "false", "--Init.WebSocketsEnabled", "false", "--Network.MaxActivePeers", "0",
           "--Network.EnableExternalIpResolution", "false", "--Network.ExternalIp", "127.0.0.1",
           "--Network.ExternalIpV4", "127.0.0.1", "--Network.ExternalIpV6", "::1", "--Network.LocalIp", "127.0.0.1",
           "--Network.P2PPort", "30399", "--Network.DiscoveryPort", "30399", "--EthStats.Enabled", "false",
           "--HealthChecks.Enabled", "false", "--Sync.FastSync", "false", "--Sync.SnapSync", "false",
           "--JsonRpc.Enabled", "true", "--JsonRpc.Host", "127.0.0.1", "--JsonRpc.Port", "18545"]


def files_of(d):
    out = {}
    for r, _, fs in os.walk(d):
        for f in fs:
            p = os.path.join(r, f)
            out[os.path.relpath(p, d).replace("\\", "/")] = {"bytes": os.path.getsize(p), "sha256": C.sha256_file(p)}
    return out


def cmd_forbidden(a):
    hashes, values = {}, {}
    for rel, x in files_of(a.kit2).items():
        hashes[x["sha256"]] = "kit 2: " + rel
    for x in C.read_json(a.client_inventory)["Inventory"]:
        hashes[x["sha256"]] = "client: " + x["path"]
    hashes[C.sha256_file(a.client_zip)] = "client zip"
    with open(os.path.join(a.d8, "run", "history", "ppcr_c6b7d8_epochs.csv"), encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            hashes[r["sha256"]] = "archive " + r["epoch"]
            values[r["storedAccumulatorRoot"][2:]] = "accumulator root of archive " + r["epoch"]
            values[r["lastBlockHash"][2:]] = "last block hash of archive " + r["epoch"]
    for r in C.read_json(a.c5i_record)["rows"]:
        values[r["result"]["lastStateRoot"]] = "state root at the end of archive %d" % r["epoch"]
        values[r["result"]["lastHash"]] = "last block hash of archive %d" % r["epoch"]
    exp = C.read_json(os.path.join(a.kit2, "expected", "expected.json"))
    values[exp["Genesis"]["hash"][2:]] = "genesis hash"
    for e in exp["ArchiveEnds"]:
        values[e["header"]["stateRoot"][2:]] = "state root at the end of archive %d" % e["archive"]
    C.write_json(a.out, {"Stage": C.STAGE, "RecordedUTC": C.utc(), "Hashes": hashes, "Values": values})
    print("files %d, values %d" % (len(hashes), len(values)))
    return 0


def screen(files, base, forb):
    """Problems of kit 1's files: genuine files, genuine values in their bytes, personal data in their text."""
    bad, pats = [], V3.personal_patterns()
    values = [bytes.fromhex(v) for v in forb["Values"]]
    texts = [v.encode() for v in forb["Values"]] + [v.upper().encode() for v in forb["Values"]]
    for rel, x in files.items():
        if x["sha256"] in forb["Hashes"]:
            bad.append("%s is %s" % (rel, forb["Hashes"][x["sha256"]]))
            continue
        with open(os.path.join(base, rel), "rb") as f:
            b = f.read()
        for v, t in zip(values, forb["Values"]):
            if v in b:
                bad.append("%s holds the %s" % (rel, forb["Values"][t]))
        for t in texts:
            if t in b:
                bad.append("%s holds the %s" % (rel, forb["Values"][t.decode().lower()]))
        if rel.endswith((".py", ".txt", ".json", ".md")):
            txt = b.decode("utf-8", "replace")
            for rx, tag in pats:
                hits = [m for m in rx.findall(txt) if not (rx is V3.EMAIL and m.lower().endswith(V3.VENDOR_DOMAINS))]
                if hits:
                    bad.append("%s holds personal data (%s)" % (rel, tag))
    return sorted(set(bad))


def cmd_kit1(a):
    forb = C.read_json(a.forbidden)
    os.makedirs(os.path.join(a.dest, "tool-v4"), exist_ok=False)
    for f in sorted(os.listdir(a.tools)):
        if os.path.isfile(os.path.join(a.tools, f)):
            shutil.copyfile(os.path.join(a.tools, f), os.path.join(a.dest, "tool-v4", f))
    for src, name in ((a.python_zip, os.path.basename(a.python_zip)), (a.needed, "libs_needed.json"), (a.steps, "KIT1_STEPS.txt")):
        shutil.copyfile(src, os.path.join(a.dest, name))
    files = files_of(a.dest)
    bad = screen(files, a.dest, forb)
    m = {"Stage": C.STAGE, "Kit": 1, "MadeUTC": C.utc(), "Root": ROOT, "files": files,
         "Screen": {"genuineFilesChecked": len(forb["Hashes"]), "genuineValuesChecked": len(forb["Values"]),
                    "problems": bad, "status": "PASS" if not bad else "REFUSED"}}
    C.write_json(os.path.join(a.dest, "KIT1_MANIFEST.json"), m)
    print("%s: %d files, %d problems" % (m["Screen"]["status"], len(files), len(bad)))
    for b in bad[:20]:
        print("  " + b)
    for n in ("KIT1_MANIFEST.json", os.path.join("tool-v4", "ppcr_c6b7d9_rf4_check.py"), os.path.basename(a.python_zip)):
        print("%s  %s" % (C.grouped(C.sha256_file(os.path.join(a.dest, n))), n))
    return 0 if not bad else 1


def archive_problems(files, pins):
    """AC2: archives 0 to the last one, each with C6B7D8's SHA-256. files: kit 2's inputs; pins: {archive: sha256}."""
    got = {int(os.path.basename(p).split("-")[1]): x["sha256"] for p, x in files.items() if p.endswith(".era1")}
    want = range(C.LIMITS["firstArchive"], C.LIMITS["lastArchive"] + 1)
    return ["archive %d is missing" % k for k in want if k not in got] + ["archive %d is not wanted" % k for k in got if k not in want] \
        + ["archive %d differs from C6B7D8's pin" % k for k in want if k in got and got[k] != pins.get(k)]


def cmd_config(a):
    root, kit = a.root, a.kit2
    with open(os.path.join(a.d8, "run", "history", "ppcr_c6b7d8_epochs.csv"), encoding="utf-8", newline="") as f:
        pins = {int(r["epoch"]): r["sha256"] for r in csv.DictReader(f)}
    bad = archive_problems(files_of(os.path.join(kit, "inputs")), pins)
    if bad:
        raise SystemExit("kit 2's archives: %s" % "; ".join(bad[:5]))
    man = os.path.join(kit, "manifests")
    os.makedirs(man, exist_ok=False)
    os.makedirs(os.path.join(kit, "config"), exist_ok=False)
    zipname = os.path.basename(a.client_zip)
    shutil.copyfile(a.client_zip, os.path.join(kit, zipname))
    if C.sha256_file(os.path.join(kit, zipname)) != C.read_json(a.client_inventory)["Zip"]["sha256"]:
        raise SystemExit("the client zip is not P1's verified zip")
    inv = C.read_json(a.client_inventory)["Inventory"]
    py = C.read_json(a.python_record)["Folder"]["list"]
    parts = {"inputs": (os.path.join(root, "inputs"), files_of(os.path.join(kit, "inputs"))),
             "expected": (os.path.join(root, "expected"), files_of(os.path.join(kit, "expected"))),
             "client": (os.path.join(root, "client"), {x["path"]: {"bytes": x["bytes"], "sha256": x["sha256"]} for x in inv}),
             "python": (os.path.join(root, "python"), {x["file"]: {"bytes": x["bytes"], "sha256": x["sha256"]} for x in py})}
    manifests = {}
    for k, (base, files) in parts.items():
        p = os.path.join(man, k + ".json")
        C.write_json(p, {"Stage": C.STAGE, "What": k, "files": files})
        manifests[k] = {"path": os.path.join(root, "manifests", k + ".json"), "base": base, "sha256": C.sha256_file(p)}
    data = os.path.join(root, "data")
    base = [x.replace("{data}", data) for x in OPTIONS]
    cfg = {
        "Stage": C.STAGE, "root": root, "client": os.path.join(root, "client", "nethermind.exe"),
        "clientZip": zipname, "bundleExtractDir": os.path.join(root, "dotnet-extract"), "dataDir": data,
        "rpcUrl": "http://127.0.0.1:18545", "sessionsDir": os.path.join(root, "sessions"), "approvalsDir": os.path.join(root, "approvals"),
        "ledger": os.path.join(root, "rf4_ledger.jsonl"), "expected": os.path.join(root, "expected", "expected.json"),
        "gethIndex": os.path.join(root, "expected", "geth_index.json"), "offlineSince": a.offline_since, "netwatchKnown": NETWATCH_KNOWN,
        "importArgs": base + ["--Era.ImportDirectory", os.path.join(root, "inputs", "archives"), "--Era.TrustedAccumulatorFile",
                              os.path.join(root, "inputs", "trusted", "accumulators.txt"), "--Era.From", "{first}", "--Era.To", "{last}"],
        "queryArgs": base, "manifests": manifests}
    p = os.path.join(kit, "config", "rf4_config.json")
    C.write_json(p, cfg)
    m = os.path.join(kit, "KIT2_MANIFEST.json")
    C.write_json(m, {"Stage": C.STAGE, "Kit": 2, "MadeUTC": C.utc(), "Root": root, "files": files_of(kit)})
    print("configuration %s" % C.grouped(C.sha256_file(p)))
    print("KIT2_MANIFEST.json %s" % C.grouped(C.sha256_file(m)))
    return 0


def cmd_approvals(a):
    files = files_of(a.dir)
    other = [f for f in files if not f.endswith(".json") or C.read_json(os.path.join(a.dir, f)).get("Type") != "C6B7D9 RF4 approval record"]
    if other or not files:
        raise SystemExit("only approval records may travel this way (CL-6): %s" % (", ".join(other) or "the folder is empty"))
    C.write_json(a.out, {"Stage": C.STAGE, "Kit": "approval records (CL-6)", "MadeUTC": C.utc(), "files": files})
    for f in sorted(files):
        print("%s  %s" % (C.grouped(files[f]["sha256"]), f))
    print("%s  %s" % (C.grouped(C.sha256_file(a.out)), os.path.basename(a.out)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("forbidden")
    for x in ("--kit2", "--client-inventory", "--client-zip", "--d8", "--c5i-record", "--out"):
        s.add_argument(x, required=True)
    s = sub.add_parser("kit1")
    for x in ("--tools", "--python-zip", "--needed", "--steps", "--forbidden", "--dest"):
        s.add_argument(x, required=True)
    s = sub.add_parser("config")
    for x in ("--kit2", "--client-inventory", "--client-zip", "--d8", "--python-record", "--offline-since"):
        s.add_argument(x, required=True)
    s.add_argument("--root", default=ROOT)
    s = sub.add_parser("approvals")
    for x in ("--dir", "--out"):
        s.add_argument(x, required=True)
    a = ap.parse_args()
    return {"forbidden": cmd_forbidden, "kit1": cmd_kit1, "config": cmd_config, "approvals": cmd_approvals}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
