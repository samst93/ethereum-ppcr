"""C6B7D9 pilot P1: CF10 for the chain configuration that Nethermind 2.3.0 actually ships, and the NC5 variant.

Nethermind 2.3.0 ships its mainnet chain specification inside nethermind.exe, as the bundled file
chainspec/foundation.json (also an identical resource of Nethermind.Config.dll), in go-ethereum's genesis
format: a "config" object with fork blocks, the genesis header fields and an "alloc" object. Block rewards and
the DAO account list are not in that format: the client's code supplies them. (The pilot's earlier cf10 and
variant commands in ppcr_c6b7d9_pilot_release.py assumed the older Parity-style format and are not used.)

  compare  compares, against go-ethereum v1.10.26's own source:
    - fork blocks, chain id and terminal total difficulty with params.MainnetChainConfig;
    - genesis nonce, extra data, gas limit, difficulty, timestamp, mix hash and coinbase with
      core.DefaultGenesisBlock, and every one of the allocation's accounts and balances with mainnetAllocData;
    - the genesis state root, rebuilt here from Nethermind's allocation, and the genesis hash recomputed from
      Nethermind's header fields, with the known mainnet values;
    - the DAO refund contract and drain list with the string literals in Nethermind.Blockchain.dll (binary
      content only: which code uses them is not shown here);
  variant  writes the NC5 chain specification: Homestead moved from block 1,150,000 to block 1, nothing else.

Usage: python -I ppcr_c6b7d9_pilot_cf10.py compare --chainspec foundation.json --geth DIR --blockchain-dll DLL --out DIR
       python -I ppcr_c6b7d9_pilot_cf10.py variant --chainspec foundation.json --dest NEW.json --out DIR
"""
import argparse
import hashlib
import json
import os
import re
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_lib as L  # noqa: E402
import ppcr_c6b7d9_pilot_selftest as ST  # noqa: E402
import ppcr_c6b7d9_pilot_bundle as B  # noqa: E402

GENESIS_HASH = "0xd4e56740f876aef8c010b86a40d5f56745a118d0906a34e69aec8c0db1cb8fa3"
GENESIS_ROOT = "0xd7f8974fb5ac78d9ac099b9ad5018bedc2ce0a72dad1827a1709da30580f0544"
FORK_KEYS = {"ChainID": "chainId", "HomesteadBlock": "homesteadBlock", "DAOForkBlock": "daoForkBlock",
             "EIP150Block": "eip150Block", "EIP155Block": "eip155Block", "EIP158Block": "eip158Block",
             "ByzantiumBlock": "byzantiumBlock", "ConstantinopleBlock": "constantinopleBlock",
             "PetersburgBlock": "petersburgBlock", "IstanbulBlock": "istanbulBlock",
             "MuirGlacierBlock": "muirGlacierBlock", "BerlinBlock": "berlinBlock", "LondonBlock": "londonBlock",
             "ArrowGlacierBlock": "arrowGlacierBlock", "GrayGlacierBlock": "grayGlacierBlock"}


def sha(path):
    return {"file": os.path.basename(path), "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()}


def as_int(v):
    if isinstance(v, int):
        return v
    return int(v, 16) if str(v).lower().startswith("0x") else int(v)


def geth_mainnet_config(path):
    text = open(path, encoding="utf-8").read()
    body = text[text.index("MainnetChainConfig = &ChainConfig{"):]
    body = body[:body.index("\n\t}\n")]
    out = {k: int(v.replace("_", "")) for k, v in re.findall(r"^\s*(\w+):\s*big\.NewInt\(([\d_]+)\)", body, re.M)}
    out["DAOForkSupport"] = re.search(r"^\s*DAOForkSupport:\s*(true|false)", body, re.M).group(1) == "true"
    ttd = re.search(r'MainnetTerminalTotalDifficulty, _ = new\(big\.Int\)\.SetString\("([\d_]+)", 0\)', text).group(1)
    out["TerminalTotalDifficulty"] = int(ttd.replace("_", ""))
    out["Ethash"] = "new(EthashConfig)" in body
    return out


def geth_default_genesis(path):
    text = open(path, encoding="utf-8").read()
    body = text[text.index("func DefaultGenesisBlock() *Genesis {"):]
    body = body[:body.index("\n}\n")]
    return {"nonce": int(re.search(r"Nonce:\s*(\d+)", body).group(1)),
            "extraData": re.search(r'ExtraData:\s*hexutil\.MustDecode\("(0x[0-9a-fA-F]*)"\)', body).group(1).lower(),
            "gasLimit": int(re.search(r"GasLimit:\s*(\d+)", body).group(1)),
            "difficulty": int(re.search(r"Difficulty:\s*big\.NewInt\((\d+)\)", body).group(1)),
            "allocSource": re.search(r"Alloc:\s*decodePrealloc\((\w+)\)", body).group(1)}


def user_strings(dll_bytes):
    """All strings of a .NET assembly's #US heap, in heap order."""
    d = dll_bytes
    clr_rva, at = B.pe_sections(d)
    clr = at(clr_rva)
    md = at(struct.unpack_from("<I", d, clr + 8)[0])
    vlen = struct.unpack_from("<I", d, md + 12)[0]
    p = md + 16 + vlen + 2
    n = struct.unpack_from("<H", d, p)[0]
    p += 2
    streams = {}
    for _ in range(n):
        off, size = struct.unpack_from("<II", d, p)
        p += 8
        e = d.index(b"\0", p)
        streams[d[p:e].decode()] = (md + off, size)
        p = (e + 4) & ~3
    start, size = streams["#US"]
    out, q, end = [], start + 1, start + size
    while q < end:
        b0 = d[q]
        if b0 & 0x80 == 0:
            ln, q = b0, q + 1
        elif b0 & 0xC0 == 0x80:
            ln, q = ((b0 & 0x3F) << 8) | d[q + 1], q + 2
        else:
            ln, q = ((b0 & 0x1F) << 24) | (d[q + 1] << 16) | (d[q + 2] << 8) | d[q + 3], q + 4
        if ln == 0:
            continue
        out.append(d[q:q + ln - 1].decode("utf-16-le", "replace"))
        q += ln
    return out


def compare(a):
    spec = json.loads(open(a.chainspec, encoding="utf-8-sig").read())
    cfg = spec["config"]
    g = a.geth
    gcfg = geth_mainnet_config(os.path.join(g, "params", "config.go"))
    ggen = geth_default_genesis(os.path.join(g, "core", "genesis.go"))
    refund, drain = dao_go(os.path.join(g, "params", "dao.go"))
    checks, failures = {}, []

    def check(name, ok, detail=None):
        checks[name] = bool(ok)
        if not ok:
            failures.append(name if detail is None else "%s: %s" % (name, detail))

    forks = []
    for gk, nk in FORK_KEYS.items():
        want, got = gcfg.get(gk), cfg.get(nk)
        ok = want is not None and got is not None and as_int(got) == want
        forks.append({"geth": gk, "nethermind": nk, "gethValue": want, "nethermindValue": got, "match": ok})
        check("fork:%s" % nk, ok, (want, got))
    ttd_ok = as_int(cfg.get("terminalTotalDifficulty", "0x0")) == gcfg["TerminalTotalDifficulty"]
    check("terminalTotalDifficulty", ttd_ok, (gcfg["TerminalTotalDifficulty"], cfg.get("terminalTotalDifficulty")))
    extra_keys = sorted(k for k in cfg if k not in FORK_KEYS.values() and k != "terminalTotalDifficulty")
    gen = {"nonce": as_int(spec["nonce"]), "extraData": spec["extraData"].lower(), "gasLimit": as_int(spec["gasLimit"]),
           "difficulty": as_int(spec["difficulty"]), "timestamp": as_int(spec["timestamp"]),
           "mixhash": spec["mixhash"].lower(), "coinbase": spec["coinbase"].lower()}
    for k in ("nonce", "extraData", "gasLimit", "difficulty"):
        check("genesis:%s" % k, gen[k] == ggen[k], (ggen[k], gen[k]))
    check("genesis:timestamp", gen["timestamp"] == 0)
    check("genesis:mixhash", gen["mixhash"] == "0x" + "00" * 32)
    check("genesis:coinbase", gen["coinbase"] == "0x" + "00" * 20)
    nm_alloc, other_fields = {}, []
    for addr, acct in spec["alloc"].items():
        a20 = L.unhex(addr if addr.startswith("0x") else "0x" + addr)
        nm_alloc[a20] = as_int(acct["balance"])
        if set(acct) - {"balance"}:
            other_fields.append(addr)
    geth_alloc = dict(ST.genesis_alloc(os.path.join(g, "core", "genesis_alloc.go")))
    diff_addrs = sorted(L.hx(x) for x in set(nm_alloc) ^ set(geth_alloc))
    diff_bal = sorted(L.hx(x) for x in set(nm_alloc) & set(geth_alloc) if nm_alloc[x] != geth_alloc[x])
    check("alloc:sameAccounts", not diff_addrs, diff_addrs[:5])
    check("alloc:sameBalances", not diff_bal, diff_bal[:5])
    check("alloc:balancesOnly", not other_fields, other_fields[:5])
    root, _ = L.trie_build({L.keccak(k): ST.account_value(v) for k, v in nm_alloc.items()})
    check("genesis:stateRootRebuilt", L.hx(root) == GENESIS_ROOT, L.hx(root))
    hdr = {"parentHash": "0x" + "00" * 32, "sha3Uncles": L.hx(L.keccak(L.rlp_encode([]))), "miner": gen["coinbase"],
           "stateRoot": L.hx(root), "transactionsRoot": L.hx(L.EMPTY_TRIE_ROOT), "receiptsRoot": L.hx(L.EMPTY_TRIE_ROOT),
           "logsBloom": "0x" + "00" * 256, "difficulty": hex(gen["difficulty"]), "number": "0x0",
           "gasLimit": hex(gen["gasLimit"]), "gasUsed": "0x0", "timestamp": hex(gen["timestamp"]),
           "extraData": gen["extraData"], "mixHash": gen["mixhash"], "nonce": "0x%016x" % gen["nonce"]}
    ghash = L.hx(L.keccak(L.rlp_encode(L.header_fields_from_rpc(hdr))))
    check("genesis:hashRecomputed", ghash == GENESIS_HASH, ghash)
    dll = open(a.blockchain_dll, "rb").read()
    strings = user_strings(dll)
    addr_rx = re.compile(r"^(0x)?[0-9a-fA-F]{40}$")  # the refund contract is written without 0x
    addrs = ["0x" + s.lower()[-40:] for s in strings if addr_rx.match(s)]
    dao = {"gethRefundContract": refund, "gethDrainListLength": len(drain), "addressLiteralsInDll": len(addrs)}
    if refund in addrs:
        i = addrs.index(refund)
        run = addrs[i + 1:i + 1 + len(drain)]
        dao.update(refundIndex=i, followingMatchesDrainListInOrder=run == drain,
                   drainListAllPresent=set(drain) <= set(addrs),
                   nextLiteralAfterList=addrs[i + 1 + len(drain)] if len(addrs) > i + 1 + len(drain) else None)
        check("dao:refundContractInDll", True)
        check("dao:drainListInOrderAfterRefund", run == drain, "%d of %d" % (sum(1 for x, y in zip(run, drain) if x == y), len(drain)))
    else:
        check("dao:refundContractInDll", False)
    dao["note"] = ("go-ethereum sets DAOForkSupport=%s; the shipped file has daoForkBlock but no daoForkSupport key. "
                   "Which way the client applies the DAO rule is not shown by this comparison (outside the pilot's "
                   "blocks)." % gcfg["DAOForkSupport"])
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), CF10 against go-ethereum v1.10.26 (geth genesis format)",
           "Tool": sha(__file__), "Chainspec": sha(a.chainspec), "BlockchainDll": sha(a.blockchain_dll),
           "Geth": {f: sha(os.path.join(g, *f.split("/"))) for f in
                    ("params/config.go", "core/genesis.go", "core/genesis_alloc.go", "params/dao.go")},
           "ChainspecName": spec.get("name"), "Forks": forks,
           "TerminalTotalDifficulty": {"geth": str(gcfg["TerminalTotalDifficulty"]), "nethermind": cfg.get("terminalTotalDifficulty")},
           "NotComparedConfigKeys": {"keys": extra_keys, "why": "not in go-ethereum v1.10.26's MainnetChainConfig (later forks and client-specific settings)"},
           "GethOnly": {"DAOForkSupport": gcfg["DAOForkSupport"], "EIP150Hash": "not consensus-relevant", "Ethash": gcfg["Ethash"]},
           "Genesis": {"nethermind": gen, "geth": ggen, "accounts": len(nm_alloc), "stateRoot": L.hx(root), "hash": ghash},
           "Dao": dao, "NotInFormat": ["block rewards (from the client's fork rules; Frontier's 5 ETH is exercised by executing blocks 1-131,071)",
                                       "difficulty-bomb delays (client fork rules)"],
           "Checks": checks, "Failures": failures, "Status": "PASS_CF10" if not failures else "FAIL"}
    os.makedirs(a.out, exist_ok=False)
    with open(os.path.join(a.out, "ppcr_c6b7d9_pilot_cf10.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    return rec


def dao_go(path):
    text = open(path, encoding="utf-8").read()
    refund = re.search(r'DAORefundContract\s*=\s*common\.HexToAddress\("(0x[0-9a-fA-F]{40})"\)', text).group(1).lower()
    body = text[text.index("func DAODrainList()"):]
    body = body[:body.index("\n}\n")]
    return refund, [x.lower() for x in re.findall(r'HexToAddress\("(0x[0-9a-fA-F]{40})"\)', body)]


def variant(a):
    raw = open(a.chainspec, "rb").read()
    spec = json.loads(raw.decode("utf-8-sig"))
    before = spec["config"]["homesteadBlock"]
    if as_int(before) != 1150000:
        raise SystemExit("homesteadBlock is %r, not 1,150,000" % before)
    new = json.loads(raw.decode("utf-8-sig"))
    new["config"]["homesteadBlock"] = 1
    data = json.dumps(new, indent=2).encode("utf-8")
    back = json.loads(data)
    diffs = []

    def walk(x, y, path):
        if isinstance(x, dict) and isinstance(y, dict):
            for k in set(x) | set(y):
                walk(x.get(k), y.get(k), path + "/" + k)
        elif isinstance(x, list) and isinstance(y, list) and len(x) == len(y):
            for i, (u, v) in enumerate(zip(x, y)):
                walk(u, v, "%s[%d]" % (path, i))
        elif x != y:
            diffs.append(path)
    walk(spec, back, "")
    if diffs != ["/config/homesteadBlock"]:
        raise SystemExit("unexpected differences: %s" % diffs[:5])
    with open(a.dest, "xb") as f:
        f.write(data)
    parent = 17179869184  # the genesis difficulty; block 1's timestamp is 1,438,269,988
    frontier = parent - parent // 2048
    homestead = parent + parent // 2048 * max(1 - (1438269988 - 0) // 10, -99)
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), chain specification for control NC5",
           "Tool": sha(__file__), "Source": sha(a.chainspec), "Variant": sha(a.dest),
           "Change": {"key": "config.homesteadBlock", "before": before, "after": 1}, "Differences": diffs,
           "Expectation": {"block1DifficultyFrontier": frontier, "block1DifficultyHomestead": homestead,
                           "block1ActualDifficulty": 17171480576,
                           "why": "Under Homestead's rule (EIP-2) block 1 would need difficulty %d; the real block 1 has "
                                  "17,171,480,576 (Frontier's rule), so a client applying the configured schedule must "
                                  "reject block 1 in header validation." % homestead},
           "Note": "Re-serialised JSON; the only semantic change is config.homesteadBlock. The genesis is unchanged."}
    assert frontier == 17171480576
    with open(os.path.join(a.out, "ppcr_c6b7d9_pilot_variant.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    return rec


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compare")
    for x in ("--chainspec", "--geth", "--blockchain-dll", "--out"):
        c.add_argument(x, required=True)
    v = sub.add_parser("variant")
    for x in ("--chainspec", "--dest", "--out"):
        v.add_argument(x, required=True)
    a = ap.parse_args()
    rec = compare(a) if a.cmd == "compare" else variant(a)
    print(rec.get("Status", "DONE"), "failures:", len(rec.get("Failures", [])))
    for f in rec.get("Failures", []):
        print("  ", f)
    return 0 if not rec.get("Failures") else 1


if __name__ == "__main__":
    sys.exit(main())
