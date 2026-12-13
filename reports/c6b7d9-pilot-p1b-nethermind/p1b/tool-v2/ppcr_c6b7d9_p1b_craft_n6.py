"""C6B7D9 pilot P1B: build control N6's input, archive 5 with one receipt of block 46,147 altered.

Block 46,147 holds mainnet's first transaction. Its one receipt has cumulative gas 21,000. The crafted copy of
archive 5 (blocks 40,960 to 49,151) changes that receipt's cumulative gas to 21,001 and nothing else. The headers
are unchanged, and so are the block hashes and the epoch accumulator. The crafted file therefore passes a checksum
line made for it and the trusted accumulators. Only a check of the receipts against the header's receipts root,
or the node's own execution, can tell it from the genuine archive.

Self-checks (this stage's own code, the pilot library; C6B7D8's Go checker does not check receipts roots):
- genuine archive 5 matches its pin and rebuilds byte for byte from its parsed entries;
- the genuine receipts of block 46,147 give the header's receipts root, and re-encode byte for byte;
- the altered receipt differs from the genuine one only in its cumulative gas, and the altered receipts give
  a different receipts root;
- the crafted file parses; its stored accumulator equals the genuine one and the one recomputed from its headers
  and total difficulties; it differs from the genuine file only in block 46,147's receipts entry.

Writes DEST (a new folder): genuine archives 0 to 4 (copied, each checked against its pin), the crafted archive 5,
and checksums.txt with the genuine lines for archives 0 to 4 and a line made for the crafted file, in the
exporter's format ("<sha256> <file name>").

Usage: python -I ppcr_c6b7d9_p1b_craft_n6.py --source GENUINE_DIR --pins nimbus-frozen.json --dest NEW_DIR --out RECORD.json
"""
import argparse
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402

EPOCH, BLOCK, TX_INDEX = 5, 46147, 0
GENUINE_GAS, ALTERED_GAS = 21000, 21001


def sha(data):
    return hashlib.sha256(data).hexdigest()


def list_of_raw(items):
    """RLP list whose items are already encoded (the inverse of L.rlp_list_raw)."""
    payload = b"".join(items)
    return L._prefix(len(payload), 0xC0) + payload


def main():
    ap = argparse.ArgumentParser()
    for x in ("--source", "--pins", "--dest", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    checks, failures = {}, []

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))
        return ok

    pins = json.load(open(a.pins, encoding="utf-8"))["pins"]
    names = {e: "mainnet-%05d-%s.era1" % (e, pins[e][0]) for e in range(EPOCH + 1)}
    genuine = {}
    for e in range(EPOCH + 1):
        data = open(os.path.join(a.source, names[e]), "rb").read()
        check("pin:%d" % e, len(data) == pins[e][1] and sha(data) == pins[e][2])
        genuine[e] = data
    era = L.read_era1(genuine[EPOCH])
    check("rebuildIdentity", L.build_era1(era["start"], era["blocks"], era["accumulator"]) == genuine[EPOCH])
    k = BLOCK - era["start"]
    blk = era["blocks"][k]
    header = L.header_dict(L.rlp_decode(L.snappy_frame_decode(blk["header_c"])))
    check("blockNumber", header["number"] == BLOCK, header["number"])
    outer = L.snappy_frame_decode(blk["receipts_c"])
    receipts = L.rlp_list_raw(outer)
    check("outerReencodes", list_of_raw(receipts) == outer)
    check("oneReceipt", len(receipts) == 1, len(receipts))
    check("genuineReceiptsRoot", L.ordered_trie_root(receipts) == header["receiptsRoot"])
    fields = L.rlp_decode(receipts[TX_INDEX])
    check("receiptReencodes", L.rlp_encode(fields) == receipts[TX_INDEX])
    check("receiptHasFourFields", len(fields) == 4, len(fields))
    check("genuineGas", L.bytes_to_int(fields[1]) == GENUINE_GAS, L.bytes_to_int(fields[1]))
    new_fields = list(fields)
    new_fields[1] = L.int_to_bytes(ALTERED_GAS)
    new_receipt = L.rlp_encode(new_fields)
    back = L.rlp_decode(new_receipt)
    check("onlyGasChanged", [i for i in range(4) if back[i] != fields[i]] == [1])
    new_receipts = list(receipts)
    new_receipts[TX_INDEX] = new_receipt
    new_root = L.ordered_trie_root(new_receipts)
    check("alteredRootDiffers", new_root != header["receiptsRoot"])
    rc = L.snappy_frame_encode_literal(list_of_raw(new_receipts))
    check("snappyRoundTrip", L.snappy_frame_decode(rc) == list_of_raw(new_receipts))
    blocks = [dict(b) for b in era["blocks"]]
    blocks[k]["receipts_c"] = rc
    crafted = L.build_era1(era["start"], blocks, era["accumulator"])
    e2 = L.read_era1(crafted)
    raws = [L.snappy_frame_decode(b["header_c"]) for b in e2["blocks"]]
    recomputed = L.epoch_accumulator([(L.keccak(r), b["td"]) for r, b in zip(raws, e2["blocks"])])
    check("accumulatorUnchanged", e2["accumulator"] == era["accumulator"] == recomputed)
    check("fileNameStillMatches", names[EPOCH].split("-")[2][:8] == e2["accumulator"].hex()[:8])
    diff = [(i, key) for i in range(len(era["blocks"])) for key in ("header_c", "body_c", "receipts_c", "td")
            if e2["blocks"][i][key] != era["blocks"][i][key]]
    check("onlyTargetReceiptsDiffer", diff == [(k, "receipts_c")], diff[:5])
    served = L.rlp_decode(L.rlp_list_raw(L.snappy_frame_decode(e2["blocks"][k]["receipts_c"]))[TX_INDEX])
    check("craftedGasReadsBack", L.bytes_to_int(served[1]) == ALTERED_GAS)

    os.makedirs(a.dest, exist_ok=False)
    files, lines = [], []
    for e in range(EPOCH + 1):
        data = crafted if e == EPOCH else genuine[e]
        with open(os.path.join(a.dest, names[e]), "xb") as f:
            f.write(data)
        files.append({"file": names[e], "bytes": len(data), "sha256": sha(data),
                      "kind": "crafted" if e == EPOCH else "genuine copy"})
        lines.append("%s %s\n" % (sha(data), names[e]))
    sums = "".join(lines).encode("ascii")
    with open(os.path.join(a.dest, "checksums.txt"), "xb") as f:
        f.write(sums)
    files.append({"file": "checksums.txt", "bytes": len(sums), "sha256": sha(sums),
                  "kind": "genuine lines for archives 0-4, a line made for the crafted archive 5"})
    rec = {"Stage": "C6B7D9 pilot P1B (Nethermind), control N6 input",
           "FinishedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "Tool": {"file": os.path.basename(__file__), "sha256": sha(open(__file__, "rb").read())},
           "Block": BLOCK, "TransactionIndex": TX_INDEX, "Field": "cumulativeGasUsed",
           "GenuineValue": GENUINE_GAS, "CraftedValue": ALTERED_GAS,
           "HeaderReceiptsRoot": L.hx(header["receiptsRoot"]), "CraftedReceiptsRoot": L.hx(new_root),
           "BlockHash": L.hx(L.keccak(raws[k])), "Accumulator": L.hx(era["accumulator"]),
           "GenuineArchive": {"file": names[EPOCH], "bytes": len(genuine[EPOCH]), "sha256": sha(genuine[EPOCH])},
           "CraftedArchive": {"file": names[EPOCH], "bytes": len(crafted), "sha256": sha(crafted)},
           "ReceiptsEncoding": "snappy framed, one compressed chunk holding a single literal",
           "Folder": files, "Checks": checks, "Failures": failures,
           "Status": "PASS_CRAFTED" if not failures else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "failures:", len(failures))
    for x in failures:
        print("  ", x)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
