"""Test ppcr_c6b7d9_pilot_release.py offline, before the Nethermind release is downloaded.

- gpg_check on the geth 1.17.10 installer, its signature and the Windows builder key that C6B7D7A verified:
  a good signature passes; the same signature over another file fails; a different expected fingerprint fails.
- fingerprint_in finds the fingerprint across HTML tags and spacing, and not when one character differs.
- zip_check and extract: a safe zip unpacks with an inventory; entries with "..", an absolute path or a
  drive letter are reported, and extract refuses them.
- cf10 on a sample chain specification shaped like a Parity-style spec: correct values pass; a changed
  Homestead block, a dropped DAO account and a changed reward are each reported.
- variant changes only the block-0 reward, and refuses a spec whose block-0 reward is not 5 ETH.

Usage: python -I ppcr_c6b7d9_pilot_release_test.py --gpg GPG --installer EXE --asc EXE.asc --key KEY.asc
                                                  --baseline ppcr_c6b7d9_baseline.json --dao-go dao.go --out DIR
"""
import argparse
import json
import os
import sys
import types
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ppcr_c6b7d9_pilot_release as REL  # noqa: E402

GETH_FPR = "C4B32BB1F6034241A9E650A19417309ED2A67EAC"
GETH_UID = "Go Ethereum Windows Builder <geth-ci@ethereum.org>"
CHECKS, FAILURES = {}, []


def check(name, ok, detail=None):
    CHECKS[name] = bool(ok)
    if not ok:
        FAILURES.append(name if detail is None else "%s: %s" % (name, detail))


def sample_spec(dao_accounts, refund):
    return {"name": "Foundation", "engine": {"Ethash": {"params": {
        "minimumDifficulty": "0x20000", "blockReward": {"0x0": "0x4563918244f40000", "0x42ae50": "0x29a2241af62c0000",
                                                       "0x6f1580": "0x1bc16d674ec80000"},
        "homesteadTransition": "0x118c30", "daoHardforkTransition": "0x1d4c00", "daoHardforkBeneficiary": refund,
        "daoHardforkAccounts": dao_accounts, "eip100bTransition": "0x42ae50",
        "difficultyBombDelays": {"0x42ae50": "0x2dc6c0", "0x6f1580": "0x1e8480"}}}},
        "params": {"eip150Transition": "0x259518", "eip155Transition": "0x28d138", "eip160Transition": "0x28d138",
                   "eip161abcTransition": "0x28d138", "eip161dTransition": "0x28d138", "maxCodeSize": "0x6000",
                   "maxCodeSizeTransition": "0x28d138", "eip140Transition": "0x42ae50", "eip211Transition": "0x42ae50",
                   "eip214Transition": "0x42ae50", "eip658Transition": "0x42ae50", "eip145Transition": "0x6f1580"}}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--gpg", "--installer", "--asc", "--key", "--baseline", "--dao-go", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=False)

    g = REL.gpg_check(a.gpg, a.key, a.asc, a.installer, GETH_FPR, GETH_UID)
    check("gpgGoodSignature", all(g["checks"].values()), g["checks"])
    g2 = REL.gpg_check(a.gpg, a.key, a.asc, a.key, GETH_FPR, GETH_UID)
    check("gpgRejectsOtherFile", not g2["checks"]["goodSignature"] and not g2["checks"]["gpgExit0"], g2["checks"])
    g3 = REL.gpg_check(a.gpg, a.key, a.asc, a.installer, REL.FPR, GETH_UID)
    check("gpgRejectsOtherFingerprint", not g3["checks"]["signedByPublishedKey"]
          and not g3["checks"]["exactlyOneKeyImported"])

    spaced = "<p>signed with <code>AD12 7976 5093 C675</code> 9CD8  A400 24A7 7461\n6F1E 617E</p>"
    check("fingerprintFoundAcrossTags", REL.fingerprint_in(spaced))
    check("fingerprintNotFoundWhenChanged", not REL.fingerprint_in(spaced.replace("617E", "617F")))

    safe = os.path.join(out, "safe.zip")
    with zipfile.ZipFile(safe, "w") as z:
        z.writestr("nethermind.exe", b"MZ test")
        z.writestr("chainspec/foundation.json", b"{}")
    entries, unsafe, _ = REL.zip_check(safe)
    check("zipSafe", not unsafe and len(entries) == 2)
    inv = REL.cmd_extract(types.SimpleNamespace(zip=safe, dest=os.path.join(out, "safe-unpacked"), out=os.path.join(out, "safe-rec")))
    check("extractInventory", inv["Files"] == 2 and inv["NethermindExe"])
    bad = os.path.join(out, "unsafe.zip")
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("ok.txt", b"x")
        z.writestr("../evil.txt", b"x")
        z.writestr("C:/evil2.txt", b"x")
    _, unsafe, _ = REL.zip_check(bad)
    check("zipUnsafeReported", sorted(unsafe) == ["../evil.txt", "C:/evil2.txt"], unsafe)
    try:
        REL.cmd_extract(types.SimpleNamespace(zip=bad, dest=os.path.join(out, "bad-unpacked"), out=os.path.join(out, "bad-rec")))
        check("extractRefusesUnsafe", False)
    except SystemExit:
        check("extractRefusesUnsafe", not os.path.exists(os.path.join(out, "evil.txt")))

    refund, drain = REL.dao_go(a.dao_go)
    check("daoGoParsed", refund == "0xbf4ed7b27f1d666546e30d74d50d173d20bca754" and len(drain) == 116, len(drain))
    cases = {"good": (sample_spec(drain, refund), []),
             "homestead": (None, ["homesteadTransition"]), "dao": (None, ["dao"]), "reward": (None, ["blockReward"])}
    for name, (spec, want) in cases.items():
        if spec is None:
            spec = sample_spec(drain, refund)
            if name == "homestead":
                spec["engine"]["Ethash"]["params"]["homesteadTransition"] = "0x118c31"
            elif name == "dao":
                spec["engine"]["Ethash"]["params"]["daoHardforkAccounts"] = drain[:-1]
            else:
                spec["engine"]["Ethash"]["params"]["blockReward"]["0x0"] = "0x3782dace9d900000"
        p = os.path.join(out, "spec-%s.json" % name)
        with open(p, "x", encoding="utf-8") as f:
            json.dump(spec, f)
        rec = REL.cmd_cf10(types.SimpleNamespace(chainspec=p, baseline=a.baseline, dao_go=a.dao_go,
                                                  out=os.path.join(out, "cf10-%s" % name)))
        check("cf10:%s" % name, rec["Failures"] == want, rec["Failures"])
    v = REL.cmd_variant(types.SimpleNamespace(chainspec=os.path.join(out, "spec-good.json"),
                                              dest=os.path.join(out, "spec-variant.json"), out=os.path.join(out, "variant")))
    after = json.load(open(os.path.join(out, "spec-variant.json")))
    rest = sample_spec(drain, refund)
    rest["engine"]["Ethash"]["params"]["blockReward"]["0x0"] = hex(4 * REL.ETH)
    check("variantOnlyReward", after == rest and v["Change"]["after"] == hex(4 * REL.ETH))
    try:
        REL.cmd_variant(types.SimpleNamespace(chainspec=os.path.join(out, "spec-reward.json"),
                                              dest=os.path.join(out, "spec-variant2.json"), out=os.path.join(out, "variant2")))
        check("variantRefusesNon5Eth", False)
    except SystemExit:
        check("variantRefusesNon5Eth", not os.path.exists(os.path.join(out, "spec-variant2.json")))

    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), release-tool test", "Checks": CHECKS, "Failures": FAILURES,
           "GethSignature": {"installerSha256": REL.sha256_file(a.installer), "status": g["status"]},
           "Status": "PASS_RELEASE_TOOL_TEST" if not FAILURES else "FAIL"}
    REL.write_json(out, "ppcr_c6b7d9_pilot_release_test.json", rec)
    print(rec["Status"], "checks:", len(CHECKS), "failures:", len(FAILURES))
    for f in FAILURES:
        print("  ", f)
    return 0 if not FAILURES else 1


if __name__ == "__main__":
    sys.exit(main())
