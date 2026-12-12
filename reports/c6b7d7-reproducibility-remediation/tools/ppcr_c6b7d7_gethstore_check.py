"""C6B7D7: compare the local geth installer with the official geth build store's listing.

The geth download page serves its Windows builds from the Azure container
https://gethstore.blob.core.windows.net/builds. The container's public listing gives each build's size and
Content-MD5. This check fetches the listing for the 1.17.10-1df30b18 Windows builds, keeps the XML as
evidence, and compares the local installer's size and MD5 with the official entry. It downloads no build
and does not verify the PGP signature (.asc), which needs the signature file and the builder's key.

Usage: python -I ppcr_c6b7d7_gethstore_check.py INSTALLER_EXE OUT_DIR
"""
import base64
import hashlib
import json
import os
import re
import sys
import time
import urllib.request

LISTING = ("https://gethstore.blob.core.windows.net/builds?restype=container&comp=list"
           "&prefix=geth-windows-amd64-1.17.10-1df30b18")
NAME = "geth-windows-amd64-1.17.10-1df30b18.exe"


def main():
    installer, out_dir = sys.argv[1:3]
    os.makedirs(out_dir, exist_ok=True)
    req = urllib.request.Request(LISTING, headers={"User-Agent": "ppcr-review/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        xml_bytes = r.read()
    listing_file = "ppcr_c6b7d7_gethstore_listing.xml"
    with open(os.path.join(out_dir, listing_file), "wb") as f:
        f.write(xml_bytes)
    xml = xml_bytes.decode("utf-8-sig")
    entries = {}
    for blob in re.findall(r"<Blob>.*?</Blob>", xml, re.S):
        def field(tag):
            m = re.search(r"<%s>(.*?)</%s>" % (tag, tag), blob, re.S)
            return m.group(1) if m else None
        entries[field("Name")] = {"bytes": int(field("Content-Length")), "contentMd5": field("Content-MD5"),
                                  "lastModified": field("Last-Modified")}
    data = open(installer, "rb").read()
    md5 = base64.b64encode(hashlib.md5(data).digest()).decode()
    official = entries.get(NAME) or {}
    report = {
        "stage": "C6B7D7",
        "check": "Local geth installer versus the official geth build store listing",
        "listingUrl": LISTING,
        "queriedAtUtc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "listingFile": listing_file,
        "listingSha256": hashlib.sha256(xml_bytes).hexdigest(),
        "officialEntries": entries,
        "localInstaller": {"name": os.path.basename(installer), "bytes": len(data), "md5Base64": md5,
                           "sha256": hashlib.sha256(data).hexdigest()},
        "nameMatches": os.path.basename(installer) == NAME,
        "sizeMatches": official.get("bytes") == len(data),
        "md5Matches": official.get("contentMd5") == md5,
        "pgpSignatureVerified": False,
        "note": ("Size and Content-MD5 are compared with the official listing. The PGP signature (.asc) is not "
                 "verified here; that needs the .asc file and the geth Windows builder's public key."),
        "checkerSha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest(),
    }
    ok = report["nameMatches"] and report["sizeMatches"] and report["md5Matches"]
    report["status"] = "PASS_INSTALLER_MATCHES_OFFICIAL_LISTING" if ok else "FAIL"
    with open(os.path.join(out_dir, "ppcr_c6b7d7_gethstore_result.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
