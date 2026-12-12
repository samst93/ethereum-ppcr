"""C6B7D9 pilot P1: build the negative-control inputs from the isolated copy of archive 0.

Two crafted copies of archive 0 (blocks 0 to 8,191), each changing one field of block 8,191's header:
- "stateroot": the state root is replaced by keccak256("PPCR C6B7D9 negative control: altered state root");
- "nonce": the lowest bit of the proof-of-work nonce is flipped.
Block 8,191 is the last block of the archive, so no later block's parent link breaks. Each crafted copy is
made internally consistent: the changed header is re-encoded (as a valid snappy frame of literals), the
epoch accumulator is recomputed over the new block hash and stored, and the block index is rewritten.
Only checks that look outside the file (the checksum manifest, a trusted accumulator, the proof of work,
execution) can tell the copy from the genuine archive.

Self-checks: rebuilding the genuine archive from its parsed entries gives identical bytes; each crafted
copy parses, its stored accumulator equals the recomputed one, and it differs from the genuine archive only
in block 8,191's header and in the accumulator. Optionally, C6B7D8's Go checker (go-ethereum v1.10.26
Ethash rules) is run on each crafted copy, to show that the crafted header is invalid under consensus rules.

Input folders written under PILOT_ROOT/inputs (one archive and a one-line checksums.txt each):
  nc1-checksum   crafted "stateroot" copy, genuine checksum line   -> the checksum check should reject it
  nc2-trusted    crafted "stateroot" copy, matching checksum line  -> run with the trusted accumulators
  nc3-seal       crafted "nonce" copy, matching checksum line      -> shows whether proof of work is checked
  nc4-stateroot  crafted "stateroot" copy, matching checksum line  -> run without trusted accumulators
  nc5-rule       genuine copy, genuine checksum line               -> run with a changed block-reward rule

Usage: python -I ppcr_c6b7d9_pilot_craft.py --pilot-root DIR --pins nimbus-frozen.json --out DIR
                                            [--go-check ppcr_c6b7d8_history_check.exe]
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402

TARGET = 8191
STATE_ROOT_SEED = b"PPCR C6B7D9 negative control: altered state root"


def file_sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_new(path, data):
    with open(path, "xb") as f:
        f.write(data)
    return {"file": os.path.basename(path), "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot-root", required=True)
    ap.add_argument("--pins", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--go-check")
    a = ap.parse_args()
    failures, checks = [], {}

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))

    os.makedirs(a.out, exist_ok=True)
    pins = json.load(open(a.pins, encoding="utf-8"))["pins"]
    short, size, pin_sha = pins[0]
    name = "mainnet-00000-%s.era1" % short
    src = os.path.join(a.pilot_root, "inputs", "genuine", name)
    genuine = open(src, "rb").read()
    check("genuinePin", len(genuine) == size and hashlib.sha256(genuine).hexdigest() == pin_sha)
    era = L.read_era1(genuine)
    check("rebuildIdentity", L.build_era1(era["start"], era["blocks"], era["accumulator"]) == genuine)
    raws = [L.snappy_frame_decode(b["header_c"]) for b in era["blocks"]]
    records = [(L.keccak(r), b["td"]) for r, b in zip(raws, era["blocks"])]
    check("genuineAccumulator", L.epoch_accumulator(records) == era["accumulator"])

    variants, rec_variants = {}, {}
    for kind in ("stateroot", "nonce"):
        fields = L.rlp_decode(raws[TARGET])
        new = list(fields)
        if kind == "stateroot":
            new[3] = L.keccak(STATE_ROOT_SEED)
            field, how = "stateRoot", "replaced by keccak256(%r)" % STATE_ROOT_SEED.decode()
        else:
            new[14] = new[14][:-1] + bytes([new[14][-1] ^ 1])
            field, how = "nonce", "lowest bit flipped"
        raw = L.rlp_encode(new)
        diff = [L.HEADER_FIELDS[i] for i in range(15) if fields[i] != L.rlp_decode(raw)[i]]
        check("%s:onlyFieldChanged" % kind, diff == [field], diff)
        hc = L.snappy_frame_encode_literal(raw)
        check("%s:snappyRoundTrip" % kind, L.snappy_frame_decode(hc) == raw)
        blocks = [dict(b) for b in era["blocks"]]
        blocks[TARGET]["header_c"] = hc
        recs = list(records)
        recs[TARGET] = (L.keccak(raw), recs[TARGET][1])
        acc = L.epoch_accumulator(recs)
        data = L.build_era1(era["start"], blocks, acc)
        # Self-verification of the crafted copy with an independent re-read.
        e2 = L.read_era1(data)
        raws2 = [L.snappy_frame_decode(b["header_c"]) for b in e2["blocks"]]
        recs2 = [(L.keccak(r), b["td"]) for r, b in zip(raws2, e2["blocks"])]
        check("%s:storedAccumulatorConsistent" % kind, L.epoch_accumulator(recs2) == e2["accumulator"] == acc)
        check("%s:accumulatorDiffersFromGenuine" % kind, acc != era["accumulator"])
        same = all(e2["blocks"][i][k] == era["blocks"][i][k] for i in range(len(era["blocks"]))
                   for k in ("header_c", "body_c", "receipts_c", "td") if not (i == TARGET and k == "header_c"))
        check("%s:onlyTargetHeaderDiffers" % kind, same and raws2[TARGET] != raws[TARGET])
        check("%s:parentLinkIntact" % kind, L.rlp_decode(raws2[TARGET])[0] == records[TARGET - 1][0])
        variants[kind] = data
        rec_variants[kind] = {
            "block": TARGET, "field": field, "change": how,
            "genuineValue": L.hx(fields[3 if kind == "stateroot" else 14]),
            "craftedValue": L.hx(new[3 if kind == "stateroot" else 14]),
            "genuineBlockHash": L.hx(records[TARGET][0]), "craftedBlockHash": L.hx(recs[TARGET][0]),
            "genuineAccumulator": L.hx(era["accumulator"]), "craftedAccumulator": L.hx(acc),
            "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "headerEncoding": "snappy framed, one compressed chunk holding a single literal"}

    genuine_line = "%s %s\n" % (pin_sha, name)
    layout = {
        "nc1-checksum": (variants["stateroot"], genuine_line,
                         "crafted state root, genuine checksum line; run without trusted accumulators"),
        "nc2-trusted": (variants["stateroot"], None,
                        "crafted state root, matching checksum line; run with the trusted accumulators"),
        "nc3-seal": (variants["nonce"], None,
                     "crafted nonce, matching checksum line; run without trusted accumulators"),
        "nc4-stateroot": (variants["stateroot"], None,
                          "crafted state root, matching checksum line; run without trusted accumulators"),
        "nc5-rule": (genuine, genuine_line,
                     "genuine archive and checksum line; run with the trusted accumulators and a changed "
                     "block-reward rule"),
    }
    folders = {}
    for folder, (data, line, purpose) in layout.items():
        d = os.path.join(a.pilot_root, "inputs", folder)
        os.makedirs(d, exist_ok=False)
        line = line or "%s %s\n" % (hashlib.sha256(data).hexdigest(), name)
        folders[folder] = {"purpose": purpose, "files": [write_new(os.path.join(d, name), data),
                                                         write_new(os.path.join(d, "checksums.txt"),
                                                                   line.encode("ascii"))],
                           "checksumLine": line.strip()}

    go = {}
    if a.go_check:
        for kind in ("stateroot", "nonce"):
            d_in = os.path.join(a.out, "go-check-%s-input" % kind)
            d_out = os.path.join(a.out, "go-check-%s" % kind)
            os.makedirs(d_in, exist_ok=False)
            write_new(os.path.join(d_in, name), variants[kind])
            p = subprocess.run([a.go_check, "-era1", d_in, "-pins", a.pins, "-out", d_out, "-from", "0",
                                "-to", "0", "-workers", "4"], capture_output=True)
            shutil.rmtree(d_in)
            res = json.load(open(os.path.join(d_out, "ppcr_c6b7d8_history_result.json"), encoding="utf-8"))
            fl = res["Failures"] or []
            kinds = sorted({f["check"] for f in fl})
            header_blocks = sorted({f["block"] for f in fl if f["check"] == "header consensus rules and proof of work"})
            go[kind] = {"exitCode": p.returncode, "stdoutTail": p.stdout.decode("utf-8", "replace")[-600:],
                        "stderrTail": p.stderr.decode("utf-8", "replace")[-600:], "failures": fl,
                        "failureKinds": kinds, "blocksFailingHeaderRules": header_blocks}
            # Expected: the pin and the file name no longer match (the copy was changed), and geth v1.10.26's
            # Ethash rules reject block 8,191's header. The stored accumulator matches, so no accumulator failure.
            check("%s:goCheckerExit1" % kind, p.returncode == 1, p.returncode)
            check("%s:goCheckerFailureKinds" % kind,
                  kinds == ["archive pin", "file name", "header consensus rules and proof of work"], kinds)
            check("%s:goCheckerHeaderFailureOnlyAtTarget" % kind, header_blocks == [TARGET], header_blocks)

    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), negative-control inputs",
           "FinishedUTC": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
           "Tool": {"file": os.path.basename(__file__), "sha256": file_sha256(__file__)},
           "Genuine": {"file": name, "bytes": size, "sha256": pin_sha, "accumulator": L.hx(era["accumulator"])},
           "Variants": rec_variants, "Folders": folders, "GoChecker": go,
           "Checks": checks, "Failures": failures,
           "Status": "PASS_CRAFTED" if not failures else "FAIL"}
    write_new(os.path.join(a.out, "ppcr_c6b7d9_pilot_craft.json"), (json.dumps(rec, indent=2) + "\n").encode())
    print(rec["Status"], "failures:", len(failures))
    for f in failures:
        print("  ", f)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
