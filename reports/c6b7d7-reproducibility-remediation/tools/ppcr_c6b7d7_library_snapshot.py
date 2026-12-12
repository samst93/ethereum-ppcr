"""C6B7D7: the WalletLibrary account at block 4,501,968, for the values the restoration spec leaves as TBD.

1. Finds the library's account line in the state dump whose state root the 2026-12-11 independent review
   recomputed, checks keccak256(code) == codeHash, and writes the runtime code as hex.
2. Reads the library's storage at the same block from the replay's archive database with geth's read-only
   dump, then rebuilds the storage trie from those slots with independent code (Yellow Paper, appendix D).
   If the rebuilt root equals the account's storageRoot, which the verified state root commits to, the slot
   list is complete and every value is exact.

Usage: python -I ppcr_c6b7d7_library_snapshot.py GETH_EXE DATADIR DUMP_JSONL OUT_DIR
"""
import hashlib
import json
import os
import re
import subprocess
import sys

from Crypto.Hash import keccak

LIBRARY = "0x863df6bfa4469f3ead0be8f9f2aae51c91a907b4"
BLOCK = 4501968
BLOCK_HASH = "0xfa31f3dc57eddd5e481406b66b92d0968a6cec8f27bb459db9b8e97a5731ac91"
STATE_ROOT = "0xb1f01f4c02cf90ffb4011de01da52c6681255654c8767f5b999c65fe1a61a53b"


def keccak256(data):
    return keccak.new(digest_bits=256, data=data).digest()


def h2b(s):
    return bytes.fromhex(s[2:] if s.startswith(("0x", "0X")) else s)


def rlp_bytes(b):
    if len(b) == 1 and b[0] < 0x80:
        return b
    if len(b) < 56:
        return bytes([0x80 + len(b)]) + b
    ln = len(b).to_bytes((len(b).bit_length() + 7) // 8, "big")
    return bytes([0xB7 + len(ln)]) + ln + b


def rlp_list(payload):
    if len(payload) < 56:
        return bytes([0xC0 + len(payload)]) + payload
    ln = len(payload).to_bytes((len(payload).bit_length() + 7) // 8, "big")
    return bytes([0xF7 + len(ln)]) + ln + payload


def nibbles(b):
    out = []
    for x in b:
        out += [x >> 4, x & 15]
    return out


def hex_prefix(nibs, leaf):
    flag = 2 if leaf else 0
    if len(nibs) % 2:
        head, rest = bytes([(flag + 1) << 4 | nibs[0]]), nibs[1:]
    else:
        head, rest = bytes([flag << 4]), nibs
    return head + bytes(rest[i] << 4 | rest[i + 1] for i in range(0, len(rest), 2))


def ref(node):
    return node if len(node) < 32 else rlp_bytes(keccak256(node))


def build(pairs, d):
    if len(pairs) == 1:
        path, value = pairs[0]
        return rlp_list(rlp_bytes(hex_prefix(path[d:], True)) + rlp_bytes(value))
    n = 0
    while all(p[0][d + n] == pairs[0][0][d + n] for p in pairs):
        n += 1
    if n:
        return rlp_list(rlp_bytes(hex_prefix(pairs[0][0][d:d + n], False)) + ref(build(pairs, d + n)))
    children = []
    for i in range(16):
        sub = [p for p in pairs if p[0][d] == i]
        children.append(ref(build(sub, d + 1)) if sub else b"\x80")
    return rlp_list(b"".join(children) + b"\x80")


def trie_root(kv):
    if not kv:
        return keccak256(b"\x80")
    return keccak256(build(sorted((nibbles(k), v) for k, v in kv), 0))


def db_listing(root):
    rows = []
    for dirpath, _, files in os.walk(root):
        for name in files:
            p = os.path.join(dirpath, name)
            st = os.stat(p)
            rows.append((os.path.relpath(p, root).replace("\\", "/"), st.st_size, st.st_mtime_ns))
    return {r[0]: r[1:] for r in rows}


def main():
    geth, datadir, dump, out_dir = sys.argv[1:5]
    os.makedirs(out_dir, exist_ok=True)
    key_hex = "0x" + keccak256(h2b(LIBRARY)).hex()
    needle = ('"key":"%s"' % key_hex).encode()
    row = None
    with open(dump, "rb") as f:
        dump_root = json.loads(f.readline())["root"].lower()
        for line in f:
            if needle in line:
                row = json.loads(line)
                break
    code = h2b(row.get("code") or "0x")
    code_hash_ok = "0x" + keccak256(code).hex() == row["codeHash"].lower()
    runtime_file = "ppcr_c6b7d7_wallet_library_runtime_4501968.hex"
    with open(os.path.join(out_dir, runtime_file), "w", encoding="ascii", newline="\n") as f:
        f.write("0x" + code.hex() + "\n")

    chaindata = os.path.join(datadir, "geth", "chaindata")
    before = db_listing(chaindata)
    cmd = [geth, "--datadir", datadir, "--state.scheme", "hash", "--gcmode", "archive", "--maxpeers", "0",
           "--nodiscover", "--ipcdisable", "--http=false", "--ws=false", "--cache.preimages",
           "dump", "--start", LIBRARY, "--limit", "1", str(BLOCK)]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("GETH_")}
    p = subprocess.run(cmd, capture_output=True, env=env, timeout=900)
    after = db_listing(chaindata)
    stdout, stderr = p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace")
    with open(os.path.join(out_dir, "geth_dump_library_4501968.jsonl"), "w", encoding="utf-8", newline="\n") as f:
        f.write(stdout)
    with open(os.path.join(out_dir, "geth_dump_library_4501968.log"), "w", encoding="utf-8", newline="\n") as f:
        f.write(stderr)
    lines = stdout.splitlines()
    geth_root = json.loads(lines[0])["root"].lower()
    acct = json.loads(lines[1])
    m = re.search(r"State dump configured\s+block=([\d,]+)\s+hash=(0x[0-9a-fA-F]{64})", stderr)
    storage = acct.get("storage") or {}
    kv = [(keccak256(h2b(k).rjust(32, b"\0")), rlp_bytes(h2b(v).lstrip(b"\0"))) for k, v in storage.items()]
    rebuilt = "0x" + trie_root(kv).hex()
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    lock_only = all(k.rsplit("/", 1)[-1] == "LOCK" and (before.get(k) or (0,))[0] == 0
                    and (after.get(k) or (0,))[0] == 0 for k in changed)
    checks = {
        "dumpStateRootIsVerifiedRoot": dump_root == STATE_ROOT,
        "dumpAddressMatches": row["address"].lower() == LIBRARY,
        "codeKeccakEqualsCodeHash": code_hash_ok,
        "gethExitCode0": p.returncode == 0,
        "gethBlockAndHash": bool(m) and int(m.group(1).replace(",", "")) == BLOCK and m.group(2).lower() == BLOCK_HASH,
        "gethStateRootMatches": geth_root == STATE_ROOT,
        "gethAccountIsLibrary": acct.get("address", "").lower() == LIBRARY and acct.get("key", "").lower() == key_hex,
        "gethAccountFieldsEqualDump": all(str(acct.get(f)).lower() == str(row.get(f)).lower()
                                          for f in ("nonce", "balance", "root", "codeHash", "code")),
        "rebuiltStorageRootMatches": rebuilt == row["root"].lower(),
        "databaseDataUnchanged": lock_only,
    }
    slots = sorted(({"slot": k.lower(), "value": "0x" + v.lower()} for k, v in storage.items()),
                   key=lambda s: int(s["slot"], 16))
    report = {
        "stage": "C6B7D7",
        "check": "WalletLibrary account at block 4,501,968: runtime code and storage",
        "library": LIBRARY,
        "block": BLOCK,
        "blockHash": BLOCK_HASH,
        "stateRoot": STATE_ROOT,
        "account": {"key": key_hex, "nonce": row["nonce"], "balanceWei": str(row["balance"]),
                    "codeHash": row["codeHash"].lower(), "storageRoot": row["root"].lower()},
        "runtimeCode": {"bytes": len(code), "keccak256": "0x" + keccak256(code).hex(),
                        "sha256": hashlib.sha256(code).hexdigest(), "file": runtime_file},
        "storage": {"slotCount": len(slots), "rebuiltStorageRoot": rebuilt, "slots": slots,
                    "source": "geth dump --start <library> --limit 1 4501968 against the replay archive database "
                              "(read-only); slot keys are geth's stored preimages"},
        "databaseFilesChanged": changed,
        "checks": checks,
        "checkerSha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
    }
    report["status"] = "PASS_LIBRARY_SNAPSHOT_VERIFIED" if all(checks.values()) else "FAIL"
    with open(os.path.join(out_dir, "ppcr_c6b7d7_library_snapshot_result.json"), "w", encoding="utf-8",
              newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "storage"}, indent=2))
    for s in slots:
        print(s["slot"], s["value"])
    return 0 if report["status"].startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
