"""C6B7D7: is the geth.exe used by the replay byte-identical to the geth.exe inside the official-looking
installer kept in Downloads? (Neither file carries an Authenticode signature, and 7-Zip is not installed.)

The geth Windows installer is an NSIS installer with solid LZMA compression. After the NSIS first header
(flags, 0xDEADBEEF, "NullsoftInst", header length, data length) come 5 LZMA property bytes and one raw LZMA
stream. Decompressed, the stream is a sequence of blocks, each a 4-byte little-endian length followed by
that many bytes: first the installer script header, then each installed file.

This proves only that the installed binary came from this installer. Whether the installer itself is the
official release still needs the publisher's signature or checksum.

Usage: python -I ppcr_c6b7d7_geth_installer_check.py INSTALLER_EXE INSTALLED_GETH_EXE OUT_JSON
"""
import hashlib
import json
import lzma
import sys


def main():
    installer_path, installed_path, out_path = sys.argv[1:4]
    data = open(installer_path, "rb").read()
    installed = open(installed_path, "rb").read()
    sig = data.find(b"\xef\xbe\xad\xdeNullsoftInst")
    start = sig - 4                                   # first header begins with 4 flag bytes
    header_len = int.from_bytes(data[sig + 16:sig + 20], "little")
    data_len = int.from_bytes(data[sig + 20:sig + 24], "little")
    props = data[start + 28:start + 33]
    d = props[0]
    lc, lp, pb = d % 9, (d // 9) % 5, d // 45
    dict_size = int.from_bytes(props[1:5], "little")
    dec = lzma.LZMADecompressor(format=lzma.FORMAT_RAW,
                                filters=[{"id": lzma.FILTER_LZMA1, "dict_size": dict_size, "lc": lc, "lp": lp, "pb": pb}])
    stream, pos, end, note = bytearray(), start + 33, start + data_len, "stream decoded to the end of the NSIS data"
    try:
        while pos < end and not dec.eof:
            stream += dec.decompress(data[pos:min(pos + (1 << 20), end)])
            pos += 1 << 20
    except lzma.LZMAError as ex:                      # raw LZMA without an end marker can stop with an error at the tail
        note = f"decoder stopped at input offset {pos}: {ex}"
    blocks, i = [], 0
    while i + 4 <= len(stream):
        n = int.from_bytes(stream[i:i + 4], "little")
        if n == 0 or i + 4 + n > len(stream):
            break
        body = bytes(stream[i + 4:i + 4 + n])
        blocks.append({"index": len(blocks), "bytes": n, "sha256": hashlib.sha256(body).hexdigest(),
                       "startsWithMZ": body[:2] == b"MZ"})
        i += 4 + n
    installed_sha = hashlib.sha256(installed).hexdigest()
    match = [b["index"] for b in blocks if b["sha256"] == installed_sha]
    report = {
        "stage": "C6B7D7",
        "check": "Installed geth.exe versus the geth.exe inside the local NSIS installer",
        "installer": installer_path.replace("\\", "/").rsplit("/", 1)[-1],
        "installerBytes": len(data),
        "installerSha256": hashlib.sha256(data).hexdigest(),
        "installedGethBytes": len(installed),
        "installedGethSha256": installed_sha,
        "nsis": {"firstHeaderOffset": start, "headerBytes": header_len, "dataBytes": data_len,
                 "lzma": {"lc": lc, "lp": lp, "pb": pb, "dictSize": dict_size}, "decodedBytes": len(stream),
                 "decoderNote": note, "blocksParsed": len(blocks), "parsedBytes": i},
        "blocks": blocks,
        "matchingBlocks": match,
        "checkerSha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
        "status": "PASS_INSTALLED_BINARY_IN_INSTALLER" if match else "FAIL",
        "scope": "Shows the installed binary came from this installer file. It does not authenticate the installer.",
    }
    with open(out_path, "w", encoding="utf-8", newline="\n") as out:
        json.dump(report, out, indent=2)
        out.write("\n")
    print(json.dumps({k: v for k, v in report.items() if k != "blocks"}, indent=2))
    for b in blocks:
        print(b)
    return 0 if report["status"].startswith("PASS") else 1


if __name__ == "__main__":
    sys.exit(main())
