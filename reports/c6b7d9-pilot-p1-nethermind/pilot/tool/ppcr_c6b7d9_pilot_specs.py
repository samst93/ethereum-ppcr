"""C6B7D9 pilot P1: write the launcher specs for every pilot run (one JSON file per run), and check the
options they use against the client's own --help output.

Every run uses Nethermind 2.3.0's built-in mainnet_archive configuration with these overrides (each option
was read in the 2.3.0 source or in its shipped configuration files; --help confirms them before any run):
- no networking: discovery and the peer manager off, no peers, no external-IP lookup (external and local IP
  given as 127.0.0.1), no WebSockets, no EthStats, no health checks; P2P ports moved to 30399;
- JSON-RPC on 127.0.0.1:18545 only;
- fast sync and snap sync off, so that the era import executes the blocks instead of only storing them;
- a data folder of its own under PILOT_ROOT\\db.

Runs (blocks 0 to 131,071, archives 0 to 15):
  P1-R1  import 1-8,191 (trusted accumulators)            -> checks at 0 and 8,191, proofs at 8,191
  P1-R2  import 8,192-49,151 into the same database        -> checks up to 49,151, proofs at 49,151
  P1-R3  import 49,152-131,071 into the same database      -> checks up to 131,071, proofs at 131,071,
                                                              receipt samples; earlier proofs informational
  P1-R4  restart without import                            -> the database kept every result
  P1-C0  import 1-8,191, no trusted accumulators (control)  -> genuine data is accepted in this mode too
  P1-N1..N5  the negative controls built by ppcr_c6b7d9_pilot_craft.py, each in a fresh database
  <run>q  query-only restart of the same database, used only if <run> exits by itself after its import

Usage: python -I ppcr_c6b7d9_pilot_specs.py write --exe NETHERMIND.EXE --pilot-root DIR --expected EXPECTED.json --out DIR
       python -I ppcr_c6b7d9_pilot_specs.py options --specs DIR --help-text HELP.txt --out RESULT.json
"""
import argparse
import json
import os
import re
import sys

PORT = 18545


def write(a):
    root = os.path.abspath(a.pilot_root)
    j = lambda *p: os.path.join(root, *p)  # noqa: E731
    trusted = j("inputs", "trusted", "accumulators.txt")
    variant = j("chainspec", "foundation-homestead-at-block-1.json")

    def base(db):
        return ["--config", "mainnet_archive", "--data-dir", j("db", db),
                "--Init.DiscoveryEnabled", "false", "--Init.PeerManagerEnabled", "false",
                "--Init.WebSocketsEnabled", "false", "--Network.MaxActivePeers", "0",
                "--Network.EnableExternalIpResolution", "false", "--Network.ExternalIp", "127.0.0.1",
                "--Network.LocalIp", "127.0.0.1", "--Network.P2PPort", "30399", "--Network.DiscoveryPort", "30399",
                "--EthStats.Enabled", "false", "--HealthChecks.Enabled", "false",
                "--Sync.FastSync", "false", "--Sync.SnapSync", "false",
                "--JsonRpc.Enabled", "true", "--JsonRpc.Host", "127.0.0.1", "--JsonRpc.Port", str(PORT)]

    def era(src, frm, to, trust=True):
        out = ["--Era.ImportDirectory", j("inputs", src), "--Era.From", str(frm), "--Era.To", str(to)]
        return out + (["--Era.TrustedAccumulatorFile", trusted] if trust else [])

    def spec(name, db, args, target, checks, stable=120, startup=1800, timeout=3600, note=""):
        return {"name": name, "note": note, "exe": os.path.abspath(a.exe), "args": base(db) + args,
                "runDir": j("runs", name), "dataDir": j("db", db), "rpcUrl": "http://127.0.0.1:%d" % PORT,
                "expected": os.path.abspath(a.expected), "target": target, "stableSeconds": stable,
                "startupSeconds": startup, "timeoutSeconds": timeout, "stopTimeoutSeconds": 300, "checks": checks}

    main_ = lambda cps, proofs: {"name": "main", "checkpoints": cps, "proofsAt": proofs}  # noqa: E731
    info = lambda cps, proofs: {"name": "historical-proofs", "checkpoints": cps, "proofsAt": proofs,  # noqa: E731
                                "informational": True}
    obs = {"name": "observe", "checkpoints": [0, 8191], "proofsAt": [], "informational": True}
    r1 = [main_([0, 8191], [8191])]
    r2 = [main_([0, 8191, 49151], [49151]), info([8191], [8191])]
    r3 = [main_([0, 8191, 49151, 131071], [131071]), info([8191, 49151], [8191, 49151])]
    # Plan revision 2 (after P1-R1, before P1-R2): Nethermind 2.3.0 starts JSON-RPC only after the era import, so
    # the launcher's startup limit, not its stall check, bounds an import. For the two multi-archive imports the
    # startup limit is raised to the plan's one-hour run cap (timeoutSeconds), which is unchanged.
    big = 3600
    runs = [
        spec("P1-R1", "pos", era("genuine", 1, 8191), 8191, r1,
             note="Import archive 0 (blocks 1-8,191) with the trusted accumulators; check 8,191."),
        spec("P1-R2", "pos", era("genuine", 8192, 49151), 49151, r2, startup=big,
             note="Import archives 1-5; check 49,151; try a proof below the head (informational)."),
        spec("P1-R3", "pos", era("genuine", 49152, 131071), 131071, r3, startup=big,
             note="Import archives 6-15; check 131,071 and the receipt samples."),
        spec("P1-R4", "pos", [], 131071, [main_([0, 8191, 49151, 131071], [131071])], startup=600,
             note="Restart with no import: the database must still hold block 131,071 and its state."),
        spec("P1-C0", "c0", era("genuine", 1, 8191, trust=False), 8191, r1,
             note="Control for N1, N3 and N4: genuine archive 0 without trusted accumulators must be accepted."),
        spec("P1-N1", "n1", era("nc1-checksum", 1, 8191, trust=False), 8191, [obs], stable=90,
             note="Crafted state root, genuine checksum line: the checksum check should reject archive 0."),
        spec("P1-N2", "n2", era("nc2-trusted", 1, 8191), 8191, [obs], stable=90,
             note="Crafted state root, matching checksum, trusted accumulators: the accumulator should not be trusted."),
        spec("P1-N3", "n3", era("nc3-seal", 1, 8191, trust=False), 8191, [obs], stable=90,
             note="Crafted nonce, consistent archive: shows whether the import checks block 8,191's proof of work."),
        spec("P1-N4", "n4", era("nc4-stateroot", 1, 8191, trust=False), 8191, [obs], stable=90,
             note="Crafted state root, consistent archive: execution should reject block 8,191."),
        spec("P1-N5", "n5", era("nc5-rule", 1, 8191) + ["--Init.ChainSpecPath", variant], 8191, [obs], stable=90,
             note="Genuine archive, Homestead moved to block 1: header validation should reject block 1 (difficulty)."),
    ]
    queries = [
        spec("P1-R1q", "pos", [], 8191, r1, stable=60, startup=600, note="Query-only restart after P1-R1."),
        spec("P1-R2q", "pos", [], 49151, r2, stable=60, startup=600, note="Query-only restart after P1-R2."),
        spec("P1-R3q", "pos", [], 131071, r3, stable=60, startup=600, note="Query-only restart after P1-R3."),
        spec("P1-C0q", "c0", [], 8191, r1, stable=60, startup=600, note="Query-only restart after P1-C0."),
    ] + [spec("P1-N%dq" % i, "n%d" % i, ["--Init.ChainSpecPath", variant] if i == 5 else [], 8191, [obs],
              stable=60, startup=600, note="Query-only restart after P1-N%d." % i) for i in range(1, 6)]
    os.makedirs(a.out, exist_ok=False)
    for s in runs + queries:
        with open(os.path.join(a.out, s["name"] + ".json"), "x", encoding="utf-8", newline="\n") as f:
            json.dump(s, f, indent=2)
            f.write("\n")
    print("wrote %d specs (%d runs, %d query-only follow-ups)" % (len(runs) + len(queries), len(runs), len(queries)))
    return 0


def options(a):
    text = open(a.help_text, encoding="utf-8", errors="replace").read()
    used = set()
    for name in sorted(os.listdir(a.specs)):
        if name.endswith(".json"):
            spec = json.load(open(os.path.join(a.specs, name), encoding="utf-8"))
            used.update(x for x in spec["args"] if x.startswith("--"))
    found = {o: bool(re.search(r"(?<![\w.-])%s(?![\w.-])" % re.escape(o), text, re.I)) for o in sorted(used)}
    missing = [o for o, ok in found.items() if not ok]
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), options used by the specs, checked against --help",
           "HelpTextBytes": len(text.encode("utf-8")), "Options": found, "Missing": missing,
           "Status": "PASS_OPTIONS" if not missing else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "options:", len(found), "missing:", missing)
    return 0 if not missing else 1


REV3_ARGS = ["--Network.ExternalIpV4", "127.0.0.1", "--Network.ExternalIpV6", "::1"]
REV3_NAMES = ["P1-N1", "P1-N2", "P1-N3", "P1-N4", "P1-N5"]


def derive3(a):
    """Plan revision 3 (after stop record 1): the remaining controls, derived from the revision-2 specs.

    Each derived spec equals its source except that REV3_ARGS follow `--Network.ExternalIp 127.0.0.1`, so that no
    external address is left for the node to look up. P1-N1 becomes P1-N1-a2 (corrective attempt 2) with its own
    run folder and a fresh database folder (db/n1-a2); attempt 1 and its database stay as they are."""
    src_dir, root = os.path.abspath(a.source), os.path.abspath(a.pilot_root)
    os.makedirs(a.out, exist_ok=False)
    made = []
    for base in REV3_NAMES:
        for name in (base, base + "q"):
            spec = json.load(open(os.path.join(src_dir, name + ".json"), encoding="utf-8"))
            args = list(spec["args"])
            i = next(k for k in range(len(args) - 1) if args[k] == "--Network.ExternalIp" and args[k + 1] == "127.0.0.1")
            args[i + 2:i + 2] = REV3_ARGS
            if base == "P1-N1":
                new = name.replace("P1-N1", "P1-N1-a2")
                db = os.path.join(root, "db", "n1-a2")
                args[args.index("--data-dir") + 1] = db
                spec.update(name=new, runDir=os.path.join(root, "runs", new), dataDir=db,
                            note="Corrective attempt 2 of %s (plan revision 3): %s" % (name, spec["note"]))
            spec["args"] = args
            with open(os.path.join(a.out, spec["name"] + ".json"), "x", encoding="utf-8", newline="\n") as f:
                json.dump(spec, f, indent=2)
                f.write("\n")
            made.append(spec["name"])
    print("wrote %d specs: %s" % (len(made), ", ".join(made)))
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d3 = sub.add_parser("derive3")
    for x in ("--source", "--pilot-root", "--out"):
        d3.add_argument(x, required=True)
    w = sub.add_parser("write")
    for x in ("--exe", "--pilot-root", "--expected", "--out"):
        w.add_argument(x, required=True)
    o = sub.add_parser("options")
    for x in ("--specs", "--help-text", "--out"):
        o.add_argument(x, required=True)
    a = ap.parse_args()
    return {"write": write, "options": options, "derive3": derive3}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
