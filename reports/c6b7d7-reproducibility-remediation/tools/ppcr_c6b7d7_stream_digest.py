"""Reproduce C6B7B's accountRlpStreamSha256 with independently written code.

Definition, taken from ppcr_c6b7b_verify.py (SHA-256 0587d40d3d6df54d1e4ef156477db1dd8e407ee29ab3c42aeb02f142ef69f543),
lines 118-192. For every account, in dump (trie-key) order, the SHA-256 input is:
  the 32-byte trie key (the dump's "key", which must equal keccak256(address)),
  then the length of the account RLP as 4 big-endian bytes,
  then the account RLP, RLP([nonce, balance, storageRoot, codeHash]).

Usage: python -I ppcr_c6b7d7_stream_digest.py DUMP_JSONL OUT_JSON EXPECTED_DIGEST
"""
import hashlib
import json
import platform
import sys
import time

import Crypto
from Crypto.Hash import keccak

DEFINITION = ("SHA-256 over, for every account in dump (trie-key) order: the 32-byte trie key, "
              "then len(account RLP) as 4 big-endian bytes, then the account RLP "
              "RLP([nonce, balance, storageRoot, codeHash]).")


def keccak256(data):
    return keccak.new(digest_bits=256, data=data).digest()


def h2b(s):
    return bytes.fromhex(s[2:] if s.startswith(("0x", "0X")) else s)


def rlp_bytes(b):
    n = len(b)
    if n == 1 and b[0] < 0x80:
        return b
    if n < 56:
        return bytes([0x80 + n]) + b
    ln = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0xB7 + len(ln)]) + ln + b


def rlp_list(payload):
    n = len(payload)
    if n < 56:
        return bytes([0xC0 + n]) + payload
    ln = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return bytes([0xF7 + len(ln)]) + ln + payload


def int_bytes(v):
    return v.to_bytes((v.bit_length() + 7) // 8, "big") if v else b""


def file_sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    dump, out_path, expected = sys.argv[1:4]
    t0 = time.time()
    file_hash, digest = hashlib.sha256(), hashlib.sha256()
    accounts = preimage_mismatches = order_violations = 0
    previous = None
    with open(dump, "rb") as f:
        first = f.readline()
        file_hash.update(first)
        for line in f:
            file_hash.update(line)
            d = json.loads(line)
            key = h2b(d["key"])
            if keccak256(h2b(d["address"])) != key:
                preimage_mismatches += 1
            if previous is not None and key <= previous:
                order_violations += 1
            previous = key
            value = rlp_list(rlp_bytes(int_bytes(int(d["nonce"]))) + rlp_bytes(int_bytes(int(d["balance"])))
                             + rlp_bytes(h2b(d["root"])) + rlp_bytes(h2b(d["codeHash"])))
            digest.update(key)
            digest.update(len(value).to_bytes(4, "big"))
            digest.update(value)
            accounts += 1
    result = digest.hexdigest()
    report = {
        "stage": "C6B7D7",
        "check": "Independent reproduction of C6B7B accountRlpStreamSha256",
        "definition": DEFINITION,
        "definitionSource": "ppcr_c6b7b_verify.py lines 118-192 (SHA-256 0587d40d3d6df54d1e4ef156477db1dd8e407ee29ab3c42aeb02f142ef69f543)",
        "input": dump.replace("\\", "/").rsplit("/", 1)[-1],
        "inputSha256": file_hash.hexdigest(),
        "accounts": accounts,
        "addressPreimageMismatches": preimage_mismatches,
        "keyOrderViolations": order_violations,
        "reproducedDigest": result,
        "expectedDigest": expected,
        "matches": result == expected,
        "status": "PASS_DIGEST_REPRODUCED" if result == expected and not preimage_mismatches and not order_violations else "FAIL",
        "checkerSha256": file_sha256(__file__),
        "pythonVersion": platform.python_version(),
        "pycryptodomeVersion": Crypto.__version__,
        "elapsedSeconds": round(time.time() - t0, 2),
    }
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    print(json.dumps(report, indent=2))
    return 0 if report["status"].startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
