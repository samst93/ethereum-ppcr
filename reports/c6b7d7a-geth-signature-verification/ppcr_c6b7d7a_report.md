# PPCR C6B7D7A: geth installer signature verified

- **Date:** 2026-12-11
- **Run by:** Claude (Anthropic, model Opus 5.5), at the repository owner's request.
- **Relation to C6B7D7:** an addendum. It closes the one item C6B7D7 left open for geth binary provenance: the PGP signature.
- **Supersedes:** `ppcr_c6b7d7_final_report.json` as the review package's latest final report. The earlier files are unchanged.
- **Result:** `PASS_SIGNATURE_VERIFIED`. The checker exited with code 0.

## What this establishes

The geth.exe that ran the replay and every state dump is the binary the go-ethereum Windows build server signed for release 1.17.10, commit `1df30b18`.

The chain of evidence has three links:
1. The replay's `geth.exe` (SHA-256 `42098940…6cbf`, the hash the C5I report pins) is byte-identical to file 3 of the installer's payload. C6B7D7 established this.
2. The installer `geth-windows-amd64-1.17.10-1df30b18.exe` (76,495,840 bytes, SHA-256 `c60a49dad2514b89032a012799a9085eb6b7768529ff7a9710b75487183a8528`) carries a good signature from the key below.
3. That key is the one whose fingerprint geth.ethereum.org publishes for its Windows build server.

## The check

**Signature.** The file is `geth-windows-amd64-1.17.10-1df30b18.exe.asc` (800 bytes, SHA-256 `bebc4c300b45e96b01b1aea936a29b37dbc50b7b2434490d09e3a37103f3dcdb`). It was downloaded from the official build store, `https://gethstore.blob.core.windows.net/builds/`.

**Key.** The key is "Go Ethereum Windows Builder <geth-ci@ethereum.org>":
- RSA, 4,096 bits;
- created 2016-11-07, with no expiry;
- fingerprint `C4B3 2BB1 F603 4241 A9E6  50A1 9417 309E D2A6 7EAC`.

It was downloaded from keyserver.ubuntu.com through the link on `https://geth.ethereum.org/downloads`. That page lists the same fingerprint for its Windows builder. The page was saved on 2026-12-11 (SHA-256 `2b94971ca20f17b849beeb7be5bba8a004508d08b93c99b61677d13b3d30fba2`).

**Verification.** `ppcr_c6b7d7a_geth_signature_check.py` ran gpg 2.4.9 (from Git for Windows) with a new, temporary keyring, which it deleted afterwards. It checked that:
- exactly one key was imported, and its fingerprint is the published one;
- gpg reported `GOODSIG` and `VALIDSIG`, with no error status;
- the primary-key fingerprint of the signing key is the published one.

The signature was made on 2026-10-23 at 13:47:41 UTC, as a binary-document signature with SHA-256. The build store lists the installer as last modified 3 seconds later, at 13:47:44 UTC.

## Limits

- **Trust in the key.** The key is trusted because geth.ethereum.org publishes its fingerprint over HTTPS. gpg's warning that the key "is not certified with a trusted signature" says only that no web of trust vouches for it here. The key carries 3 third-party certifications, which were not checked because their keys were not imported.
- **Signed is not reproducible.** A signed release binary is not a reproducible build. Rebuilding geth from commit `1df30b18` and comparing the result would be a further, separate check.
- **First attempt.** The first run failed before any verification took place. Git for Windows' gpg read the Windows-style `--homedir` path as a relative path, so it found no keyring. The checker now converts that path, runs gpg with `TZ=UTC`, and replaces the temporary path with `<temporary home>` in its log. The failed attempt is kept outside the evidence.

## Files

| File | Content |
|---|---|
| `ppcr_c6b7d7a_geth_signature_result.json` | Inputs, published and imported key, signature details, the checks, and the status |
| `ppcr_c6b7d7a_signature_evidence.zip` | The signature, the public key, the saved downloads page, gpg's log, and the checker script |
| `ppcr_c6b7d7a_manifest.json` | The SHA-256 of every file in the package, except itself and the final report |
| `ppcr_c6b7d7a_final_report.json` | The package status. It supersedes C6B7D7's final report. |
