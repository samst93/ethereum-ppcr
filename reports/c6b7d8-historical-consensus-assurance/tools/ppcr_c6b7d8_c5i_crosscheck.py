"""C6B7D8: check that the archives C5I replayed are the archives C6B7D8 verified.

C5I's contemporaneous final report lists, for each epoch it records, the archive's SHA-256 and the
accumulator root stored in the archive, and the number, hash and state root of its last block. This
script compares them with the pinned list, with the epoch roots that C6B7D8 recomputed from the
headers, and with the snapshot block that the C6B7D8 verifier read.

Usage: python -I ppcr_c6b7d8_c5i_crosscheck.py C5I_FINAL_REPORT PINS EPOCH_ROOTS HISTORY_RESULT OUT_JSON
Exit status: 0 on PASS, 1 on FAIL.
"""
import hashlib
import json
import os
import sys


def hex_norm(value):
    value = value.lower()
    return value[2:] if value.startswith("0x") else value


def main():
    if len(sys.argv) != 6:
        sys.exit(__doc__)
    c5i_path, pins_path, roots_path, history_path, out_path = sys.argv[1:]
    if os.path.exists(out_path):
        sys.exit("refusing to overwrite " + out_path)
    raw = {p: open(p, "rb").read() for p in (c5i_path, pins_path, roots_path, history_path)}
    c5i = json.loads(raw[c5i_path].decode("utf-8-sig"))
    pins = json.loads(raw[pins_path].decode("utf-8"))["pins"]
    roots = {int(n): r for n, r in (line.split() for line in raw[roots_path].decode("utf-8").splitlines())}
    snapshot = json.loads(raw[history_path].decode("utf-8"))["Snapshot"]

    listed, mismatches = [], []
    for entry in c5i["epochs"]:
        n, r = entry["epoch"], entry["result"]
        listed.append(n)
        sha_ok = hex_norm(r["archiveSha256"]) == hex_norm(pins[n][2])
        root_ok = n in roots and hex_norm(r["accumulator"]) == hex_norm(roots[n])
        if not (sha_ok and root_ok):
            mismatches.append({"epoch": n, "archiveSha256MatchesPin": sha_ok, "accumulatorMatchesC6B7D8": root_ok})
    checks = {
        "epochsListedAreDistinct": len(listed) == len(set(listed)),
        "listedArchivesMatchPinsAndRoots": bool(listed) and not mismatches,
        "lastBlockIsSnapshotBlock": c5i["lastBlock"] == snapshot["block"],
        "lastHashMatchesSnapshot": hex_norm(c5i["lastHash"]) == hex_norm(snapshot["hash"]),
        "lastStateRootMatchesSnapshot": hex_norm(c5i["lastStateRoot"]) == hex_norm(snapshot["stateRoot"]),
    }
    status = "PASS_C5I_ARCHIVES_ARE_THE_VERIFIED_ARCHIVES" if all(checks.values()) else "FAIL"
    result = {
        "Stage": "C6B7D8",
        "Check": "C5I_RECORDED_ARCHIVES_AGAINST_C6B7D8",
        "Status": status,
        "Inputs": {os.path.basename(p): hashlib.sha256(b).hexdigest() for p, b in raw.items()},
        "C5IReport": {k: c5i.get(k) for k in ("stage", "status", "lastBlock", "lastHash", "lastStateRoot",
                                              "powSealValidation", "canonicality", "stateRootValidation")},
        "EpochsListed": {"count": len(listed), "first": min(listed), "last": max(listed)},
        "EpochsNotListedInThisReport": sorted(set(range(max(listed) + 1)) - set(listed)),
        "Mismatches": mismatches,
        "Checks": checks,
        "ToolSha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
    }
    with open(out_path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k: result[k] for k in ("Status", "EpochsListed", "EpochsNotListedInThisReport", "Checks")},
                     indent=2))
    return 0 if status.startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
