"""C6B7D9 RF4, tool-v4: make the genuine inputs of kit 2 on this computer (TR1). Runs on the owner's everyday PC only;
no client and no network.

1. Sources checked first: C6B7D8's archive table and epoch roots against their published SHA-256 values, and C5I's
   per-archive record against the SHA-256 recorded in P1B's facts.
2. Archives 0 to 234: each file's size and SHA-256 against C6B7D8's table (C6B7D8's pins), copied, and the copy hashed
   again. Each archive's last header is read from the copy with tool-v4's own era1 reader: its Keccak-256 hash must equal
   C6B7D8's last block hash and, from archive 16 on, C5I's last hash; its state root C5I's. Archive 0's first header
   gives the genesis hash.
3. inputs/archives/checksums.txt and inputs/trusted/accumulators.txt, in Nethermind's "<hex> <file name>" format; each
   root from C6B7D8's table, checked against its epoch-root file, the name of its archive and, from archive 16 on,
   C5I's root. The accumulator file's provenance record (plan section 4.2) goes beside it.
4. expected/expected.json (headers, hashes and state roots at every archive end, with geth's from archive 16 on) and
   expected/geth_index.json (geth's seconds and database growth per archive, used only as ratios).
5. A manifest of every file written, with its SHA-256.

Usage: python -I ppcr_c6b7d9_rf4_prepare.py --era1 DIR --d8 DIR --c5i-record checkpoint.json --dest NEW_DIR --out NEW.json
"""
import argparse
import csv
import os
import shutil
import sys
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_lib as L  # noqa: E402

# C6B7D8's published SHA256SUMS.txt, results/history/ (reports/c6b7d8-historical-consensus-assurance/)
PINS = {"ppcr_c6b7d8_epochs.csv": "2b8d52db27ad578c2b47cc6e6653475437ff8cf50d5b3601c715c41d7f3cd32e",
        "ppcr_c6b7d8_epoch_roots.txt": "42debaf4942bffda7faea55bc0fa67c42ee4fa2aa6d78cab1ec2f8cdb8f107e2",
        "c5i-record": "4066e483ea842e668cb032dc595170596b3f584dc2b3dc5bfd638dae3a1fddb6"}
LAST = C.LIMITS["lastArchive"]
BPA = C.LIMITS["blocksPerArchive"]


def pinned(path, want):
    got = C.sha256_file(path)
    if got != want:
        raise SystemExit("%s is not the pinned file (%s)" % (os.path.basename(path), got))
    return got


def header_at(path, block):
    """One header of an era1 file, read through its block index (the last e2store entry)."""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(size - 8)
        count = int.from_bytes(f.read(8), "little")
        pos = size - (16 + 8 * count) - 8                     # the index entry's own header
        f.seek(pos)
        entry = f.read(size - pos)
        if int.from_bytes(entry[:2], "little") != L.T_INDEX or int.from_bytes(entry[2:6], "little") != 16 + 8 * count:
            raise ValueError("no block index where it should be")
        idx = entry[8:]
        start = int.from_bytes(idx[:8], "little")
        i = block - start
        if not 0 <= i < count:
            raise ValueError("block %d is not in this archive" % block)
        rel = int.from_bytes(idx[8 + 8 * i:16 + 8 * i], "little", signed=True)
        f.seek(pos + rel)
        h = f.read(8)
        if int.from_bytes(h[:2], "little") != L.T_HEADER:
            raise ValueError("the index does not point at a header")
        raw = L.snappy_frame_decode(f.read(int.from_bytes(h[2:6], "little")))
    fields = L.rlp_decode(raw)
    d = L.header_dict(fields)
    if d["number"] != block:
        raise ValueError("the header is block %d, not %d" % (d["number"], block))
    return L.hx(L.header_hash(fields)), {k: (v if k in L.INT_FIELDS else L.hx(v)) for k, v in d.items()}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--era1", "--d8", "--c5i-record", "--dest", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    for p in (a.dest, a.out):
        if os.path.exists(p):
            sys.exit("refusing to overwrite " + p)
    t0 = time.time()
    table_path = os.path.join(a.d8, "run", "history", "ppcr_c6b7d8_epochs.csv")
    roots_path = os.path.join(a.d8, "run", "history", "ppcr_c6b7d8_epoch_roots.txt")
    src = {"c6b7d8Epochs": pinned(table_path, PINS["ppcr_c6b7d8_epochs.csv"]),
           "c6b7d8EpochRoots": pinned(roots_path, PINS["ppcr_c6b7d8_epoch_roots.txt"]),
           "c5iRecord": pinned(a.c5i_record, PINS["c5i-record"])}
    with open(table_path, encoding="utf-8", newline="") as f:
        table = {int(r["epoch"]): r for r in csv.DictReader(f)}
    with open(roots_path, encoding="utf-8") as f:
        roots = {int(x.split()[0]): x.split()[1][2:] for x in f if x.strip()}
    c5i = {r["epoch"]: r for r in C.read_json(a.c5i_record)["rows"]}

    arch, trusted, exp = (os.path.join(a.dest, *p) for p in (("inputs", "archives"), ("inputs", "trusted"), ("expected",)))
    for d in (arch, trusted, exp):
        os.makedirs(d)
    ends, geth, checks, problems = [], {}, {"archives": 0, "headersAgainstC6B7D8": 0, "headersAgainstC5I": 0, "rootsAgainstC5I": 0}, []
    sums, acc = [], []
    total = 0
    for e in range(LAST + 1):
        r, name = table[e], table[e]["file"]
        s = os.path.join(a.era1, name)
        size, digest = int(r["bytes"]), r["sha256"]
        if os.path.getsize(s) != size or C.sha256_file(s) != digest:
            raise SystemExit("archive %d differs from C6B7D8's pin" % e)
        d = os.path.join(arch, name)
        shutil.copyfile(s, d)
        if C.sha256_file(d) != digest:
            raise SystemExit("the copy of archive %d differs" % e)
        total += size
        checks["archives"] += 1
        root = r["storedAccumulatorRoot"][2:]
        if root != r["computedAccumulatorRoot"][2:] or root != roots[e] or not name.endswith("-%s.era1" % root[:8]):
            problems.append("archive %d: its root differs between C6B7D8's records or its name" % e)
        last = C.archive_end(e, C.LIMITS)
        h, hdr = header_at(d, last)
        if h != r["lastBlockHash"]:
            problems.append("archive %d: the last header hashes to %s, not C6B7D8's value" % (e, h))
        else:
            checks["headersAgainstC6B7D8"] += 1
        g = None
        if e in c5i:
            res = c5i[e]["result"]
            g = {"hash": "0x" + res["lastHash"], "stateRoot": "0x" + res["lastStateRoot"]}
            if g["hash"] != h or g["stateRoot"] != hdr["stateRoot"]:
                problems.append("archive %d: the last header differs from geth's (C5I)" % e)
            else:
                checks["headersAgainstC5I"] += 1
            if res["accumulator"] != root:
                problems.append("archive %d: the root differs from C5I's" % e)
            else:
                checks["rootsAgainstC5I"] += 1
            im = c5i[e]["importMetrics"] or {}
            geth[str(e)] = {"seconds": im.get("seconds"), "growth": c5i[e]["databaseBytesAfter"] - c5i[e]["databaseBytesBefore"]}
        elif e >= 16:
            problems.append("archive %d: not in C5I's record" % e)
        ends.append({"archive": e, "block": last, "hash": h, "header": hdr, "geth": g})
        sums.append("%s %s\n" % (digest, name))
        acc.append("%s %s\n" % (root, name))
    gen_hash, gen = header_at(os.path.join(arch, table[0]["file"]), 0)
    if gen["parentHash"] != "0x" + "00" * 32:
        problems.append("block 0 has a parent")
    with open(os.path.join(arch, "checksums.txt"), "x", encoding="utf-8", newline="\n") as f:
        f.writelines(sums)
    acc_path = os.path.join(trusted, "accumulators.txt")
    with open(acc_path, "x", encoding="utf-8", newline="\n") as f:
        f.writelines(acc)
    C.write_json(os.path.join(trusted, "accumulators_provenance.json"), {
        "Stage": C.STAGE, "File": "accumulators.txt", "Sha256": C.sha256_file(acc_path), "Archives": [0, LAST],
        "Format": "<accumulator root> <era1 file name>, one line per archive (Nethermind's --Era.TrustedAccumulatorFile)",
        "Roots": "C6B7D8's verified roots, checked against its epoch-root file and each file's name; from archive 16 on "
                 "also against the roots C5I computed (consistency, not authenticity)",
        "Trust": "These roots are an external, trusted commitment (the Portal pre-merge accumulator). This project has not "
                 "derived it independently (DEF-07, OUTSTANDING).",
        "Sources": src, "RecordedUTC": C.utc()})
    C.write_json(os.path.join(exp, "expected.json"), {
        "Stage": C.STAGE, "BlocksPerArchive": BPA, "Genesis": {"block": 0, "hash": gen_hash}, "ArchiveEnds": ends, "Sources": src})
    C.write_json(os.path.join(exp, "geth_index.json"), {
        "Stage": C.STAGE, "Use": "ratios between archives only; no rate from this record is used on the laptop (CL-9)",
        "archives": geth, "Sources": {"c5iRecord": src["c5iRecord"]}})
    files = {}
    for d, _, fs in os.walk(a.dest):
        for f in fs:
            p = os.path.join(d, f)
            files[os.path.relpath(p, a.dest).replace("\\", "/")] = {"bytes": os.path.getsize(p), "sha256": C.sha256_file(p)}
    res = {"Stage": C.STAGE + ", inputs of kit 2", "Tool": {"file": os.path.basename(__file__), "sha256": C.sha256_file(os.path.abspath(__file__))},
           "RecordedUTC": C.utc(), "Sources": src, "Archives": [0, LAST], "ArchiveBytes": total, "Blocks": [0, C.ceiling_block(C.LIMITS)],
           "Checks": checks, "Files": files, "Problems": problems, "Seconds": round(time.time() - t0, 1),
           "Status": "PASS_PREPARED" if not problems else "FAIL"}
    C.write_json(a.out, res)
    print(res["Status"], checks, "bytes", total, "problems", len(problems), "seconds", res["Seconds"])
    for p in problems[:10]:
        print("  ", p)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
