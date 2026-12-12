"""C6B7D9 pilot P1, preparation: isolated inputs and expected values, with no client and no network.

1. Check the pinned evidence this step relies on:
   - the C6B7D9 package manifest (by its recorded SHA-256), and through it the C6B7D9 baseline record;
   - through the baseline record, C6B7D8's archive pins (nimbus-frozen.json), epoch roots and epoch table;
   - the archive host's checksums.txt, against the source hash C6B7D8 pinned in nimbus-frozen.json.
2. Copy archives 0 to 15 from the archive folder into a new folder, checking each before and after the copy.
3. Read every block of the copies with this stage's own era1 reader (ppcr_c6b7d9_pilot_lib.py, independent of
   the Go reader C6B7D8 used). Check the structure, snappy CRCs, block numbers, parent links, total
   difficulty, uncle hashes, transactions roots, receipts roots and each epoch's accumulator.
4. Write, in the format Nethermind's era exporter writes ("<hex> <file name>" per line):
   - inputs/genuine/checksums.txt: the SHA-256 of each copied archive, cross-checked with the host's file;
   - inputs/trusted/accumulators.txt: C6B7D8's epoch roots, for Era.TrustedAccumulatorFile.
5. Write the expected values for blocks 0, 8,191, 49,151 and 131,071: header fields, hash, total
   difficulty and the account addresses to request proofs for (coinbases, an absent address and, at
   131,071, senders recovered here from their signatures). Add receipt samples for CF7: the first block
   with transactions, the block with the most, and the last such block in epoch 15, with each
   transaction's hash, recovered sender and receipt (intermediate state root, cumulative gas, logs).

Nothing is overwritten: every output is created new. Usage:
  python -I ppcr_c6b7d9_pilot_prepare.py --era1-dir DIR --d8-dir DIR --review-dir DIR --pilot-root DIR --out DIR
"""
import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402

D9_MANIFEST_SHA256 = "cec21aefe1f1d2edd0514b3e4ea4a352eac61a89e3ecb74c34c1f31988b30e69"
EPOCHS = range(0, 16)
CHECKPOINTS = (0, 8191, 49151, 131071)
ABSENT_SEED = b"PPCR C6B7D9 pilot: absent-account probe"
PRECEDING_COINBASES = 4
MAX_SENDER_PROBES = 4


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def describe(path):
    return {"file": os.path.basename(path), "bytes": os.path.getsize(path), "sha256": file_sha256(path)}


def write_new(path, data):
    with open(path, "xb") as f:
        f.write(data)
    return describe(path)


def main():
    ap = argparse.ArgumentParser()
    for a in ("--era1-dir", "--d8-dir", "--review-dir", "--pilot-root", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    t0 = time.time()
    failures, checks = [], {}

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))
        return ok

    os.makedirs(a.out, exist_ok=True)
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), preparation", "StartedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ",
           time.gmtime()), "Tool": {"file": os.path.basename(__file__), "sha256": file_sha256(__file__),
           "lib": describe(os.path.join(os.path.dirname(os.path.abspath(__file__)), "ppcr_c6b7d9_pilot_lib.py"))},
           "Python": sys.version.split()[0], "Platform": platform.platform(), "Inputs": {}, "Outputs": {}}

    # 1. Pinned evidence.
    man_path = os.path.join(a.review_dir, "ppcr_c6b7d9_manifest.json")
    man_sha = file_sha256(man_path)
    check("d9ManifestHash", man_sha == D9_MANIFEST_SHA256, man_sha)
    manifest = {r["File"]: r for r in json.load(open(man_path, encoding="utf-8"))}
    rec["Inputs"]["ppcr_c6b7d9_manifest.json"] = {"sha256": man_sha, "expected": D9_MANIFEST_SHA256}
    base_path = os.path.join(a.review_dir, "ppcr_c6b7d9_baseline.json")
    base_sha = file_sha256(base_path)
    check("baselinePinned", base_sha.upper() == manifest["ppcr_c6b7d9_baseline.json"]["SHA256"], base_sha)
    baseline = json.load(open(base_path, encoding="utf-8"))
    rec["Inputs"]["ppcr_c6b7d9_baseline.json"] = {"sha256": base_sha, "pinnedBy": "ppcr_c6b7d9_manifest.json"}
    d8_files = {"nimbus-frozen.json": os.path.join(a.d8_dir, "inputs", "nimbus-frozen.json"),
                "ppcr_c6b7d8_epoch_roots.txt": os.path.join(a.d8_dir, "run", "history", "ppcr_c6b7d8_epoch_roots.txt"),
                "ppcr_c6b7d8_epochs.csv": os.path.join(a.d8_dir, "run", "history", "ppcr_c6b7d8_epochs.csv")}
    for name, path in d8_files.items():
        sha = file_sha256(path)
        check("pinned:" + name, sha == baseline["Inputs"][name]["sha256"], sha)
        rec["Inputs"][name] = {"sha256": sha, "pinnedBy": "ppcr_c6b7d9_baseline.json (Inputs)"}
    frozen = json.load(open(d8_files["nimbus-frozen.json"], encoding="utf-8"))
    pins = frozen["pins"]
    roots = {}
    for line in open(d8_files["ppcr_c6b7d8_epoch_roots.txt"], encoding="utf-8"):
        e, r = line.split()
        roots[int(e)] = L.unhex(r)
    table = {int(r["epoch"]): r for r in csv.DictReader(open(d8_files["ppcr_c6b7d8_epochs.csv"], encoding="utf-8"))}
    host_sums_path = os.path.join(a.era1_dir, "checksums.txt")
    host_sha = file_sha256(host_sums_path)
    check("hostChecksumsPinned", host_sha in frozen["sourceSha256"], host_sha)
    host_sums = [ln.strip().lower().removeprefix("0x") for ln in open(host_sums_path, encoding="utf-8")]
    rec["Inputs"]["checksums.txt (archive host)"] = {"sha256": host_sha, "lines": len(host_sums),
                                                     "pinnedBy": "nimbus-frozen.json sourceSha256"}
    refs = {r["block"]: r for r in baseline["BaselineReplayLink"]["pilotReferences"]}

    # 2. Isolated copies.
    genuine = os.path.join(a.pilot_root, "inputs", "genuine")
    trusted = os.path.join(a.pilot_root, "inputs", "trusted")
    os.makedirs(genuine, exist_ok=False)
    os.makedirs(trusted, exist_ok=False)
    names, copies = {}, []
    for e in EPOCHS:
        short, size, sha = pins[e]
        name = "mainnet-%05d-%s.era1" % (e, short)
        names[e] = name
        src = os.path.join(a.era1_dir, name)
        s_sha = file_sha256(src)
        check("sourcePin:%d" % e, os.path.getsize(src) == size and s_sha == sha, s_sha)
        dst = os.path.join(genuine, name)
        with open(src, "rb") as fi, open(dst, "xb") as fo:
            shutil.copyfileobj(fi, fo, 1 << 20)
        d = describe(dst)
        check("copyPin:%d" % e, d["bytes"] == size and d["sha256"] == sha, d["sha256"])
        copies.append(dict(d, epoch=e))

    # 3. Read and check every block.
    epochs_out, chain = [], {"hash": None, "td": 0}
    first_tx, most_tx, last_tx = None, (0,), None  # receipt samples for CF7
    want = set(CHECKPOINTS)
    keep = {}  # block -> (fields, raw header, txs raw, uncles raw, receipts raw, td)
    for e in EPOCHS:
        t = time.time()
        buf = open(os.path.join(genuine, names[e]), "rb").read()
        era = L.read_era1(buf)
        check("start:%d" % e, era["start"] == e * L.EPOCH_SIZE and era["count"] == L.EPOCH_SIZE)
        records, ntx, nunc, bad = [], 0, 0, []
        for k, blk in enumerate(era["blocks"]):
            n = era["start"] + k
            raw = L.snappy_frame_decode(blk["header_c"])
            f = L.rlp_decode(raw)
            h = L.header_dict(f)
            bh = L.keccak(raw)
            if h["number"] != n:
                bad.append("number %d" % n)
            if n == 0:
                ok_parent, ok_td = h["parentHash"] == bytes(32), blk["td"] == h["difficulty"]
            else:
                ok_parent, ok_td = h["parentHash"] == chain["hash"], blk["td"] == chain["td"] + h["difficulty"]
            if not ok_parent:
                bad.append("parent %d" % n)
            if not ok_td:
                bad.append("td %d" % n)
            body = L.rlp_list_raw(L.snappy_frame_decode(blk["body_c"]))
            if len(body) != 2:
                bad.append("body fields %d" % n)
                continue
            txs, uncles = L.rlp_list_raw(body[0]), L.rlp_list_raw(body[1])
            receipts = L.rlp_list_raw(L.snappy_frame_decode(blk["receipts_c"]))
            if L.keccak(body[1]) != h["sha3Uncles"]:
                bad.append("uncles %d" % n)
            if len(receipts) != len(txs):
                bad.append("receipt count %d" % n)
            if txs or receipts:
                if L.ordered_trie_root(txs) != h["transactionsRoot"]:
                    bad.append("txroot %d" % n)
                if L.ordered_trie_root(receipts) != h["receiptsRoot"]:
                    bad.append("receiptsroot %d" % n)
            elif h["transactionsRoot"] != L.EMPTY_TRIE_ROOT or h["receiptsRoot"] != L.EMPTY_TRIE_ROOT:
                bad.append("empty roots %d" % n)
            if txs:
                sample = (n, raw, txs, receipts)
                first_tx = first_tx or sample
                if len(txs) > most_tx[0]:
                    most_tx = (len(txs),) + sample
                if e == EPOCHS[-1]:
                    last_tx = sample
            ntx += len(txs)
            nunc += len(uncles)
            records.append((bh, blk["td"]))
            chain = {"hash": bh, "td": blk["td"]}
            if n in want or any(c - PRECEDING_COINBASES <= n < c for c in want):
                keep[n] = (f, raw, txs, uncles, receipts, blk["td"])
        acc = L.epoch_accumulator(records)
        check("blocks:%d" % e, not bad, bad[:5])
        check("accumulatorStored:%d" % e, acc == era["accumulator"], L.hx(acc))
        check("accumulatorC6B7D8:%d" % e, acc == roots[e])
        check("fileNameRoot:%d" % e, names[e].split("-")[2][:8] == acc.hex()[:8])
        row = table[e]
        check("c6b7d8Table:%d" % e, row["lastBlockHash"].lower() == L.hx(chain["hash"])
              and int(row["lastTotalDifficulty"]) == chain["td"] and int(row["transactions"]) == ntx
              and int(row["uncles"]) == nunc and int(row["blocks"]) == L.EPOCH_SIZE)
        epochs_out.append({"epoch": e, "file": names[e], "sha256": pins[e][2], "accumulator": L.hx(acc),
                           "firstBlock": era["start"], "lastBlock": era["start"] + era["count"] - 1,
                           "lastHash": L.hx(chain["hash"]), "lastTotalDifficulty": chain["td"],
                           "transactions": ntx, "uncles": nunc, "seconds": round(time.time() - t, 1)})
        print("epoch %2d checked: %d transactions, %d uncles, %.1fs" % (e, ntx, nunc, time.time() - t), flush=True)

    # 4. Checksums and trusted accumulators in Nethermind's exporter format.
    sums_lines, acc_lines = [], []
    for e in EPOCHS:
        check("hostChecksumLine:%d" % e, host_sums[e] == pins[e][2], host_sums[e])
        sums_lines.append("%s %s\n" % (pins[e][2], names[e]))
        acc_lines.append("%s %s\n" % (roots[e].hex(), names[e]))
    rec["Outputs"]["inputs/genuine/checksums.txt"] = write_new(os.path.join(genuine, "checksums.txt"),
                                                               "".join(sums_lines).encode("ascii"))
    rec["Outputs"]["inputs/trusted/accumulators.txt"] = write_new(os.path.join(trusted, "accumulators.txt"),
                                                                  "".join(acc_lines).encode("ascii"))
    rec["Outputs"]["inputs/genuine/*.era1"] = copies

    # 5. Expected values. Receipt samples first: their senders are also probed at the last checkpoint.
    samples, senders = [], []
    for why, s in (("first block with transactions", first_tx), ("most transactions in epochs 0-15", most_tx[1:]),
                   ("last block with transactions in epoch 15", last_tx)):
        n, raw, txs, receipts = s
        if n in [x["block"] for x in samples]:
            next(x for x in samples if x["block"] == n)["why"].append(why)
            continue
        entry = {"block": n, "hash": L.hx(L.keccak(raw)), "why": [why], "transactions": []}
        for t, r in zip(txs, receipts):
            tf, rf = L.rlp_decode(t), L.rlp_decode(r)
            sender = L.legacy_tx_sender(t)
            if L.hx(sender) not in senders:
                senders.append(L.hx(sender))
            entry["transactions"].append({
                "hash": L.hx(L.keccak(t)), "from": L.hx(sender), "to": L.hx(tf[3]) if tf[3] else None,
                "receipt": {"postState": L.hx(rf[0]), "cumulativeGasUsed": L.bytes_to_int(rf[1]),
                            "logs": len(rf[3])}})
        samples.append(entry)
    samples.sort(key=lambda x: x["block"])
    check("receiptSamplesArePreByzantium", all(len(L.unhex(t["receipt"]["postState"])) == 32
                                                for x in samples for t in x["transactions"]))
    absent = L.keccak(ABSENT_SEED)[12:]
    cps = []
    for c in CHECKPOINTS:
        f, raw, txs, uncles, receipts, td = keep[c]
        h = L.header_dict(f)
        entry = {"block": c, "hash": L.hx(L.keccak(raw)), "totalDifficulty": td,
                 "header": {k: (v if isinstance(v, int) else L.hx(v)) for k, v in h.items()},
                 "probes": [], "transactions": []}
        if c:
            seen = []

            def probe(addr, why):
                if addr and L.hx(addr) not in [p["address"] for p in seen]:
                    seen.append({"address": L.hx(addr), "why": why})
            probe(h["miner"], "coinbase of block %d" % c)
            for u in uncles:
                probe(L.rlp_decode(u)[2], "uncle coinbase in block %d" % c)
            for t in txs:
                to = L.rlp_decode(t)[3]
                probe(to, "transaction recipient in block %d" % c)
            for p in range(c - 1, c - 1 - PRECEDING_COINBASES, -1):
                probe(L.rlp_decode(keep[p][1])[2], "coinbase of block %d" % p)
            if c == CHECKPOINTS[-1]:
                for sd in senders[:MAX_SENDER_PROBES]:
                    probe(L.unhex(sd), "sender of a receipt-sample transaction (recovered here)")
            entry["probes"] = seen + [{"address": L.hx(absent), "why": "absent-account probe"}]
            for t, r in zip(txs, receipts):
                rf = L.rlp_decode(r)
                entry["transactions"].append({"hash": L.hx(L.keccak(t)), "receipt": {
                    "postState": L.hx(rf[0]), "cumulativeGasUsed": L.bytes_to_int(rf[1]), "logs": len(rf[3])}})
            ref = refs[c]
            check("referenceHash:%d" % c, ref["hash"] == entry["hash"])
            check("referenceTD:%d" % c, ref["totalDifficulty"] == td)
            check("reportedStateRootEqualsHeader:%d" % c, ref["stateRootRecorded"] == entry["header"]["stateRoot"])
            entry["c6b7d8"] = {"hash": ref["hash"], "totalDifficulty": ref["totalDifficulty"],
                               "classification": "VERIFIED in C6B7D8"}
            entry["reportedStateRoot"] = {"value": ref["stateRootRecorded"], "recordedBy": ref["recordedBy"],
                                          "classification": "REPORTED by the geth replay; equals the archive header"}
        cps.append(entry)
    expected = {"Stage": "C6B7D9 pilot P1 (Nethermind)", "Kind": "expected values from the pinned archives",
                "Network": "mainnet", "ChainId": 1, "GenesisHash": cps[0]["hash"],
                "Checkpoints": cps,
                "ReceiptSamples": samples,
                "AbsentProbe": {"address": L.hx(absent),
                                "derivation": "keccak256(%r)[12:]" % ABSENT_SEED.decode()},
                "Epochs": epochs_out}
    exp_path = os.path.join(a.out, "ppcr_c6b7d9_pilot_expected.json")
    rec["Outputs"]["ppcr_c6b7d9_pilot_expected.json"] = write_new(
        exp_path, (json.dumps(expected, indent=2) + "\n").encode("utf-8"))
    rec["Checks"] = checks
    rec["Failures"] = failures
    rec["Status"] = "PASS_PREPARED" if not failures else "FAIL"
    rec["Seconds"] = round(time.time() - t0, 1)
    rec["FinishedUTC"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    write_new(os.path.join(a.out, "ppcr_c6b7d9_pilot_prepare.json"), (json.dumps(rec, indent=2) + "\n").encode())
    print(rec["Status"], "failures:", len(failures))
    for x in failures[:20]:
        print("  ", x)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
