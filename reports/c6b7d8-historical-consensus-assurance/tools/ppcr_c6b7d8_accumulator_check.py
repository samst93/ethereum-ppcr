"""C6B7D8: compare the era1 epoch roots with the Portal network's pre-merge accumulator.

Two published copies of the frozen pre-merge accumulator are decoded and hashed here with an
SSZ implementation written for this check (SHA-256 only, no SSZ library):

  * Trin (Ethereum Foundation, Rust): merge_macc.bin, a container with one field,
    historical_epochs: List[Bytes32, 131072]. Trin pins its root as DEFAULT_PRE_MERGE_ACC_HASH in
    constants.rs and checks it in test_pre_merge_accumulator (header_validator.rs).
  * Portal spec test vectors: historical_hashes_accumulator.ssz, the spec's
    HistoricalHashesAccumulator(historical_epochs: List[Bytes32, 2048],
    current_epoch: List[HeaderRecord, 8192]). Nimbus ships an identical copy.

The script checks Trin's root against Trin's constant, checks that both copies hold the same epoch
roots, and checks every epoch in the C6B7D8 verifier's CSV: its stored and recomputed accumulator
roots must agree with each other and with the accumulator's entry for that epoch.

Usage: python -I ppcr_c6b7d8_accumulator_check.py TRIN_ACC TRIN_CONSTANTS TRIN_TEST SPEC_ACC EPOCHS_CSV OUT_JSON
Exit status: 0 on PASS, 1 on FAIL.
"""
import csv
import hashlib
import json
import os
import re
import sys

SOURCES = {
    "trinAccumulator": "https://github.com/ethereum/trin/blob/30aeef83a32ed30e747141137f0b89e1f7da8cbe/"
                       "crates/validation/src/assets/merge_macc.bin",
    "trinConstants": "https://github.com/ethereum/trin/blob/30aeef83a32ed30e747141137f0b89e1f7da8cbe/"
                     "crates/validation/src/constants.rs",
    "trinTest": "https://github.com/ethereum/trin/blob/30aeef83a32ed30e747141137f0b89e1f7da8cbe/"
                "crates/validation/src/header_validator.rs",
    "specAccumulator": "https://github.com/ethereum/portal-spec-tests/blob/938744a83d4f85dcdcf9bac12b798e15f2eac2b1/"
                       "tests/mainnet/history/accumulator/historical_hashes_accumulator.ssz",
}
PRE_MERGE_EPOCHS = 1897  # ceil(15537394 / 8192): blocks 0 to 15,537,393, the last proof-of-work block


def sha256(b):
    return hashlib.sha256(b).digest()


def merkleize(chunks, limit):
    """SSZ merkleize: pad to the limit (a power of two) with zero chunks and hash pairwise."""
    depth = (limit - 1).bit_length()
    zero = [bytes(32)]
    for _ in range(depth):
        zero.append(sha256(zero[-1] + zero[-1]))
    layer = list(chunks)
    for d in range(depth):
        if len(layer) % 2:
            layer.append(zero[d])
        layer = [sha256(layer[i] + layer[i + 1]) for i in range(0, len(layer), 2)]
    return layer[0] if layer else zero[depth]


def list_root(chunks, limit):
    """hash_tree_root of an SSZ list: merkleize, then mix in the length."""
    return sha256(merkleize(chunks, limit) + len(chunks).to_bytes(32, "little"))


def file_info(path, data):
    return {"file": os.path.basename(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "gitBlob": hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()}


def split32(b):
    if len(b) % 32:
        raise ValueError("list length is not a multiple of 32")
    return [b[i:i + 32] for i in range(0, len(b), 32)]


def main():
    if len(sys.argv) != 7:
        sys.exit(__doc__)
    trin_path, const_path, test_path, spec_path, csv_path, out_path = sys.argv[1:]
    if os.path.exists(out_path):
        sys.exit("refusing to overwrite " + out_path)
    checks, notes = {}, []

    trin = open(trin_path, "rb").read()
    const_src = open(const_path, "rb").read().decode("utf-8")
    test_src = open(test_path, "rb").read().decode("utf-8")
    spec = open(spec_path, "rb").read()

    # Trin: Container(historical_epochs: List[Bytes32, 131072]); one variable field, so one offset.
    off = int.from_bytes(trin[:4], "little")
    checks["trinOffsetValid"] = off == 4
    trin_roots = split32(trin[off:])
    trin_root = list_root(trin_roots, 131072)  # a one-field container's root is its field's root
    m = re.search(r'DEFAULT_PRE_MERGE_ACC_HASH: B256 =\s*b256!\("0x([0-9a-f]{64})"\)', const_src)
    trin_const = m.group(1) if m else None
    checks["trinConstantFound"] = trin_const is not None
    checks["trinRootMatchesConstant"] = trin_const == trin_root.hex()
    checks["trinTestChecksConstant"] = re.search(
        r"fn test_pre_merge_accumulator\(\)\s*\{\s*assert_eq!\(\s*PreMergeAccumulator::default\(\)\."
        r"tree_hash_root\(\),\s*DEFAULT_PRE_MERGE_ACC_HASH", test_src) is not None

    # Spec: Container(historical_epochs: List[Bytes32, 2048], current_epoch: List[HeaderRecord, 8192]).
    off1, off2 = int.from_bytes(spec[:4], "little"), int.from_bytes(spec[4:8], "little")
    checks["specOffsetsValid"] = off1 == 8 and off1 <= off2 <= len(spec) and (len(spec) - off2) % 64 == 0
    spec_roots = split32(spec[off1:off2])
    current = spec[off2:]
    records = [sha256(current[i:i + 64]) for i in range(0, len(current), 64)]
    spec_root = sha256(list_root(spec_roots, 2048) + list_root(records, 8192))
    checks["specCurrentEpochEmpty"] = len(current) == 0

    checks["bothCopiesHold1897Epochs"] = len(trin_roots) == len(spec_roots) == PRE_MERGE_EPOCHS
    checks["copiesIdentical"] = trin_roots == spec_roots

    # Era1 epochs: the verifier's stored and recomputed roots against the accumulator.
    compared, mismatches = 0, []
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    epochs = [int(r["epoch"]) for r in rows]
    checks["epochsContiguousFromZero"] = epochs == list(range(len(epochs)))
    for r in rows:
        ep = int(r["epoch"])
        stored, computed = r["storedAccumulatorRoot"].lower(), r["computedAccumulatorRoot"].lower()
        portal = "0x" + spec_roots[ep].hex() if ep < len(spec_roots) else None
        compared += 1
        if not (stored == computed == portal and r["accumulatorMatch"] == "true"):
            mismatches.append({"epoch": ep, "stored": stored, "computed": computed, "accumulator": portal})
    checks["allEpochsMatchAccumulator"] = compared > 0 and not mismatches

    status = "PASS_EPOCHS_MATCH_PORTAL_ACCUMULATOR" if all(checks.values()) else "FAIL"
    if compared and compared < PRE_MERGE_EPOCHS:
        notes.append("Epochs %d to %d (blocks %d to %d) are compared; the accumulator's other %d epochs are "
                     "not covered by these archives." % (epochs[0], epochs[-1], epochs[0] * 8192,
                                                        (epochs[-1] + 1) * 8192 - 1, PRE_MERGE_EPOCHS - compared))
    result = {
        "Stage": "C6B7D8",
        "Check": "ERA1_EPOCH_ROOTS_AGAINST_PORTAL_PRE_MERGE_ACCUMULATOR",
        "Status": status,
        "Sources": SOURCES,
        "Files": {"trinAccumulator": file_info(trin_path, trin), "trinConstants": file_info(const_path, const_src.encode()),
                  "trinTest": file_info(test_path, test_src.encode()), "specAccumulator": file_info(spec_path, spec),
                  "epochsCsv": file_info(csv_path, open(csv_path, "rb").read())},
        "TrinRoot": {"computed": "0x" + trin_root.hex(), "pinnedConstant": "0x" + trin_const if trin_const else None},
        "SpecRootComputed": "0x" + spec_root.hex(),
        "AccumulatorEpochs": len(spec_roots),
        "EpochsCompared": compared,
        "Mismatches": mismatches[:50],
        "MismatchCount": len(mismatches),
        "Checks": checks,
        "Notes": notes,
        "ToolSha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
    }
    with open(out_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k: result[k] for k in ("Status", "TrinRoot", "AccumulatorEpochs", "EpochsCompared",
                                             "MismatchCount", "Checks")}, indent=2))
    return 0 if status.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
