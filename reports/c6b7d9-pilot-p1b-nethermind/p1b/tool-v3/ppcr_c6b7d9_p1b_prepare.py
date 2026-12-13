"""C6B7D9 pilot P1B: set up the P1B folder on the data drive, with every file checked as it enters (IC6).

1. client: P1's unpacked Nethermind 2.3.0 windows-x64 client is used where it is (so that Windows meets the same
   program path as in P1), after a check of every file: the folder must hold exactly the files of P1's client
   inventory, each with its size and SHA-256, and its tree hash must equal P1's (sha256 over the sorted lines
   "<relative path>\\0<sha256>\\n"). P1's release verification must be PASS_RELEASE_VERIFIED.
2. inputs: P1's genuine archives and checksum file, its trusted accumulators, its crafted controls nc1 to nc5 and
   NC5's chain specification are copied, each checked against the P1 record that made it (prepare, craft, cf10),
   and the genuine archives also against C6B7D8's pins.
3. expected: P1's expected values (ppcr_c6b7d9_pilot_expected.json), checked against P1's published SHA256SUMS.
4. N6: ppcr_c6b7d9_p1b_craft_n6.py (from this tool folder) makes inputs/nc6-receipt.
5. specs: the 12 runs of plan section 5 and 6 and their query-only follow-ups. Every spec uses P1's last option
   set (revision 3: the client's own offline options, kept although containment no longer relies on them),
   the real containment gate, the launcher's T2 folder and a 60 GB data folder cap.
6. manifests (SHA-256 of every client, input, spec and expected file) and the runner's config.

Usage: python -I ppcr_c6b7d9_p1b_prepare.py --root D:\\PPCR_C6B7D9_P1B --p1-root D:\\PPCR_C6B7D9_PILOT
           --p1-records PPCR_C6B7D9\\pilot\\run --p1-package STAGED_P1_FOLDER --pins nimbus-frozen.json --out NEW_DIR
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
KNOWN = ["5.9.17.229", "2a01:4f8:160:91c1::10", "2607:f2d8:1:3c::4"]   # P1 revision 3's lookup-service addresses
GB = 10 ** 9
DATA_CAP, TOTAL_CAP, MIN_FREE = 60 * GB, 150 * GB, 160 * GB
ARENA_64MIB = "67108864"
CHAINSPEC = "foundation-homestead-at-block-1.json"
NAMES = ["P1B-C0", "P1B-N1", "P1B-N2", "P1B-N3", "P1B-N4", "P1B-N5", "P1B-N6",
         "P1B-RF1a", "P1B-RF1b", "P1B-RF1c", "P1B-RF2", "P1B-RF2r"]
FOLLOWUPS = ["P1B-C0q", "P1B-N1q", "P1B-N2q", "P1B-N3q", "P1B-N4q", "P1B-N5q", "P1B-N6q", "P1B-RF2q"]
REV3_BASE = ["--config", "mainnet_archive", "--data-dir", None, "--Init.DiscoveryEnabled", "false",
             "--Init.PeerManagerEnabled", "false", "--Init.WebSocketsEnabled", "false", "--Network.MaxActivePeers", "0",
             "--Network.EnableExternalIpResolution", "false", "--Network.ExternalIp", "127.0.0.1",
             "--Network.ExternalIpV4", "127.0.0.1", "--Network.ExternalIpV6", "::1", "--Network.LocalIp", "127.0.0.1",
             "--Network.P2PPort", "30399", "--Network.DiscoveryPort", "30399", "--EthStats.Enabled", "false",
             "--HealthChecks.Enabled", "false", "--Sync.FastSync", "false", "--Sync.SnapSync", "false",
             "--JsonRpc.Enabled", "true", "--JsonRpc.Host", "127.0.0.1", "--JsonRpc.Port", "18545"]


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tree_hash(inv):
    return hashlib.sha256("".join("%s\0%s\n" % (x["path"], x["sha256"]) for x in sorted(inv, key=lambda x: x["path"]))
                          .encode()).hexdigest()


def manifest(base, sub=None):
    files = {}
    top = os.path.join(base, sub) if sub else base
    for root, _, fs in os.walk(top):
        for f in sorted(fs):
            p = os.path.join(root, f)
            files[os.path.relpath(p, base).replace("\\", "/")] = {"bytes": os.path.getsize(p), "sha256": sha_file(p)}
    return files


def main():
    ap = argparse.ArgumentParser()
    for x in ("--root", "--p1-root", "--p1-records", "--p1-package", "--pins", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    checks, failures = {}, []

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))
        return ok

    root = os.path.abspath(a.root)
    os.makedirs(root, exist_ok=False)
    os.makedirs(a.out, exist_ok=False)
    rec = {"Stage": "C6B7D9 pilot P1B (Nethermind), preparation", "Root": root,
           "Tools": {f: sha_file(os.path.join(HERE, f)) for f in sorted(os.listdir(HERE)) if f.endswith((".py", ".txt"))}}

    # 1. Client, checked where it is.
    release = json.load(open(os.path.join(a.p1_records, "release-verify", "ppcr_c6b7d9_pilot_release.json"), encoding="utf-8"))
    p1_inv = json.load(open(os.path.join(a.p1_records, "client", "ppcr_c6b7d9_pilot_client_inventory.json"), encoding="utf-8"))
    check("client:releaseVerified", release["Status"] == "PASS_RELEASE_VERIFIED")
    client = os.path.join(a.p1_root, "client")
    inv = []
    for r, _, fs in os.walk(client):
        for f in sorted(fs):
            p = os.path.join(r, f)
            inv.append({"path": os.path.relpath(p, client).replace("\\", "/"), "bytes": os.path.getsize(p),
                        "sha256": sha_file(p)})
    want = {x["path"]: (x["bytes"], x["sha256"]) for x in p1_inv["Inventory"]}
    got = {x["path"]: (x["bytes"], x["sha256"]) for x in inv}
    check("client:filesEqualP1Inventory", got == want, sorted(set(got) ^ set(want))[:5] or
          [k for k in got if got[k] != want.get(k)][:5])
    check("client:treeHashEqualsP1", tree_hash(inv) == p1_inv["TreeSha256"])
    check("client:zipOfP1", p1_inv["Zip"]["sha256"] == release["Files"]["zip"]["sha256"])
    exe = os.path.join(client, "nethermind.exe")
    rec["Client"] = {"folder": client, "files": len(inv), "treeSha256": tree_hash(inv), "zip": p1_inv["Zip"],
                     "nethermindExe": got.get("nethermind.exe"), "use": "in place, P1's folder"}

    # 2. Inputs.
    prep = json.load(open(os.path.join(a.p1_records, "prepare", "ppcr_c6b7d9_pilot_prepare.json"), encoding="utf-8"))
    craft = json.load(open(os.path.join(a.p1_records, "craft", "ppcr_c6b7d9_pilot_craft.json"), encoding="utf-8"))
    cf10 = json.load(open(os.path.join(a.p1_records, "cf10", "ppcr_c6b7d9_pilot_variant.json"), encoding="utf-8"))
    pins = json.load(open(a.pins, encoding="utf-8"))["pins"]
    src_in, dst_in = os.path.join(a.p1_root, "inputs"), os.path.join(root, "inputs")

    def copy_checked(src, dst, size, digest, label):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        return check(label, os.path.getsize(dst) == size and sha_file(dst) == digest, os.path.basename(dst))

    for x in prep["Outputs"]["inputs/genuine/*.era1"]:
        e = x["epoch"]
        copy_checked(os.path.join(src_in, "genuine", x["file"]), os.path.join(dst_in, "genuine", x["file"]),
                     x["bytes"], x["sha256"], "genuine:%d" % e)
        check("genuinePin:%d" % e, x["sha256"] == pins[e][2] and x["bytes"] == pins[e][1])
    for rel in ("inputs/genuine/checksums.txt", "inputs/trusted/accumulators.txt"):
        o = prep["Outputs"][rel]
        copy_checked(os.path.join(a.p1_root, *rel.split("/")), os.path.join(root, *rel.split("/")), o["bytes"],
                     o["sha256"], rel)
    for folder, info in craft["Folders"].items():
        for f in info["files"]:
            copy_checked(os.path.join(src_in, folder, f["file"]), os.path.join(dst_in, folder, f["file"]), f["bytes"],
                         f["sha256"], "%s/%s" % (folder, f["file"]))
    check("craft:P1Passed", craft["Status"] == "PASS_CRAFTED")
    v = cf10["Variant"]
    src_cs = os.path.join(a.p1_root, "chainspec", CHAINSPEC)
    copy_checked(src_cs, os.path.join(root, "chainspec", CHAINSPEC), os.path.getsize(src_cs), v["sha256"], "chainspec")

    # 3. Expected values, against P1's published package.
    sums = {}
    for line in open(os.path.join(a.p1_package, "SHA256SUMS.txt"), encoding="utf-8"):
        if line.strip():
            h, p = line.rstrip("\n").split("  ", 1)
            sums[p] = h
    rel_exp = [p for p in sums if p.endswith("prepare/ppcr_c6b7d9_pilot_expected.json")]
    check("expected:inPackage", len(rel_exp) == 1, rel_exp)
    exp_src = os.path.join(a.p1_records, "prepare", "ppcr_c6b7d9_pilot_expected.json")
    exp_dst = os.path.join(root, "expected", "ppcr_c6b7d9_pilot_expected.json")
    os.makedirs(os.path.dirname(exp_dst))
    shutil.copyfile(exp_src, exp_dst)
    check("expected:hash", bool(rel_exp) and sha_file(exp_dst) == sums[rel_exp[0]])

    # 4. N6.
    n6_out = os.path.join(a.out, "craft-n6")
    os.makedirs(n6_out)
    p = subprocess.run([sys.executable, "-I", os.path.join(HERE, "ppcr_c6b7d9_p1b_craft_n6.py"), "--source",
                        os.path.join(dst_in, "genuine"), "--pins", a.pins, "--dest", os.path.join(dst_in, "nc6-receipt"),
                        "--out", os.path.join(n6_out, "ppcr_c6b7d9_p1b_craft_n6.json")], capture_output=True)
    for nm, data in (("stdout", p.stdout), ("stderr", p.stderr)):
        with open(os.path.join(n6_out, "craft_%s.txt" % nm), "xb") as f:
            f.write(data)
    with open(os.path.join(n6_out, "craft_exit.txt"), "x") as f:
        f.write("exit=%d\n" % p.returncode)
    check("n6:crafted", p.returncode == 0, p.stdout.decode("utf-8", "replace")[-300:])

    # 5. Specs.
    specs_dir = os.path.join(root, "specs")
    os.makedirs(specs_dir)
    D = lambda *x: os.path.join(root, *x)  # noqa: E731
    trusted = ["--Era.TrustedAccumulatorFile", D("inputs", "trusted", "accumulators.txt")]
    cs = ["--Init.ChainSpecPath", D("chainspec", CHAINSPEC)]
    arena = ["--FlatDb.ArenaFileSizeBytes", ARENA_64MIB]

    def era(folder, to=8191):
        return ["--Era.ImportDirectory", D("inputs", folder), "--Era.From", "1", "--Era.To", str(to)]

    main_check = [{"name": "main", "checkpoints": [0, 8191], "proofsAt": [8191]}]
    observe = [{"name": "observe", "checkpoints": [0, 8191], "proofsAt": [], "informational": True}]
    observe6 = [{"name": "observe", "checkpoints": [0, 8191, 49151], "proofsAt": [], "informational": True}]
    table = {  # name: (data folder, extra options, target, stable, startup, checks, note)
        "P1B-C0": ("c0", era("genuine"), 8191, 120, 1800, main_check, "Positive control: genuine archive 0, no trusted accumulators."),
        "P1B-N1": ("n1", era("nc1-checksum"), 8191, 90, 1800, observe, "Crafted state root, genuine checksum line: the checksum check should reject it."),
        "P1B-N2": ("n2", era("nc2-trusted") + trusted, 8191, 90, 1800, observe, "Crafted state root, matching checksum line, trusted accumulators: the accumulator should not be trusted."),
        "P1B-N3": ("n3", era("nc3-seal"), 8191, 90, 1800, observe, "Crafted nonce of block 8,191, matching checksum line: shows whether the import checks seals."),
        "P1B-N4": ("n4", era("nc4-stateroot"), 8191, 90, 1800, observe, "Crafted state root of block 8,191, matching checksum line: block 8,191 should fail after execution."),
        "P1B-N5": ("n5", era("nc5-rule") + trusted + cs, 8191, 90, 1800, observe, "Genuine archive 0 with Homestead moved to block 1: block 1 should fail its difficulty."),
        "P1B-N6": ("n6", era("nc6-receipt", 49151) + trusted, 49151, 120, 3000, observe6, "Archives 0-4 genuine, archive 5 with block 46,147's receipt altered (cumulative gas 21,001), matching checksum line, trusted accumulators."),
        "P1B-RF1a": ("c0", [], 8191, 60, 600, main_check, "RF1: first restart of P1B-C0's database, no import."),
        "P1B-RF1b": ("c0", [], 8191, 60, 600, main_check, "RF1: second restart of P1B-C0's database, no import."),
        "P1B-RF1c": ("c0", [], 8191, 60, 600, main_check, "RF1: third restart of P1B-C0's database, no import."),
        "P1B-RF2": ("rf2", era("genuine") + arena, 8191, 120, 1800, main_check, "RF2: import of genuine archive 0 with 64 MiB arena files."),
        "P1B-RF2r": ("rf2", arena, 8191, 60, 600, main_check, "RF2: restart of P1B-RF2's database with 64 MiB arena files, no import."),
    }
    for q in FOLLOWUPS:
        run = q[:-1]
        ddir, extra = table[run][0], table[run][1]
        keep = [x for x in (cs if "--Init.ChainSpecPath" in extra else []) + (arena if "--FlatDb.ArenaFileSizeBytes" in extra else [])]
        table[q] = (ddir, keep, table[run][2], 60, 600, observe6 if run == "P1B-N6" else observe,
                    "Query-only restart after %s." % run)
    spec_files = {}
    for name, (ddir, extra, target, stable, startup, chks, note) in table.items():
        args = list(REV3_BASE)
        args[args.index(None)] = D("db", ddir)
        spec = {"name": name, "note": note, "exe": exe, "args": args + extra, "runDir": D("runs", name),
                "dataDir": D("db", ddir), "rpcUrl": "http://127.0.0.1:18545", "expected": exp_dst, "target": target,
                "stableSeconds": stable, "startupSeconds": startup, "timeoutSeconds": 3600, "stopTimeoutSeconds": 300,
                "checks": chks, "bundleExtractDir": D("dotnet-extract"), "gate": "required", "dataDirCapBytes": DATA_CAP}
        with open(os.path.join(specs_dir, name + ".json"), "x", encoding="utf-8", newline="\n") as f:
            json.dump(spec, f, indent=1)
            f.write("\n")
        spec_files[name] = sha_file(os.path.join(specs_dir, name + ".json"))
    rev3 = json.load(open(os.path.join(a.p1_root, "specs-rev3", "P1-N2q.json"), encoding="utf-8"))["args"]
    rev3_base = list(rev3)
    rev3_base[rev3_base.index("--data-dir") + 1] = None
    check("specs:baseEqualsP1Rev3", rev3_base == REV3_BASE, [x for x in rev3_base if x not in REV3_BASE])

    # 6. Manifests and the runner's config.
    man_dir = os.path.join(root, "manifests")
    os.makedirs(man_dir)
    mans = {}
    for key, base, sub in (("client", client, None), ("inputs", root, "inputs"), ("specs", specs_dir, None),
                           ("expected", os.path.join(root, "expected"), None)):
        files = manifest(base, sub)
        if key == "inputs":
            files.update(manifest(root, "chainspec"))
        path = os.path.join(man_dir, "%s.json" % key)
        with open(path, "x", encoding="utf-8", newline="\n") as f:
            json.dump({"base": base, "files": files}, f, indent=1)
            f.write("\n")
        mans[key] = {"path": path, "base": base, "files": len(files), "sha256": sha_file(path)}
    cfg = {"root": root, "client": exe, "specs": specs_dir, "runs": D("runs"), "logs": D("logs"), "dbRoot": D("db"),
           "runnerDir": D("runner"), "bundleExtractDir": D("dotnet-extract"), "names": NAMES, "followups": FOLLOWUPS,
           "netwatchKnown": KNOWN, "totalCapBytes": TOTAL_CAP, "maxRuns": 12, "maxFollowups": 9,
           "minFreeBytes": MIN_FREE, "expectedMinutes": "55 to 70",
           "manifests": {k: {"path": v["path"], "base": v["base"]} for k, v in mans.items()}}
    cfg_path = os.path.join(root, "runner_config.json")
    with open(cfg_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(cfg, f, indent=1)
        f.write("\n")
    rec.update(Manifests=mans, Specs=spec_files, RunnerConfig={"path": cfg_path, "sha256": sha_file(cfg_path)},
               Names=NAMES, Followups=FOLLOWUPS, Checks=checks, Failures=failures,
               FinishedUTC=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               Status="PASS_PREPARED" if not failures else "FAIL")
    with open(os.path.join(a.out, "ppcr_c6b7d9_p1b_prepare.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "failures:", len(failures))
    for x in failures:
        print("  ", x)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
