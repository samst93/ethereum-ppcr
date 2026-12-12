"""C6B7D9 pilot P1: download the five approved files, each into a new, empty folder, and record how.

Approved by the repository owner in chat on 2026-12-12 ("Approve both"): the Nethermind 2.3.0 Windows zip,
SHA256SUMS and SHA256SUMS.asc from Nethermind's GitHub release 2.3.0; Nethermind's public signing key from
keyserver.ubuntu.com; and the Nethermind installation docs page from docs.nethermind.io.

- HTTPS only, redirects included (--proto =https --proto-redir =https), TLS 1.2 or later, size caps.
- Each file goes into a new folder of its own; an existing folder or file is refused.
- The record keeps the HTTP status, redirect count, final host and path, size, SHA-256 and timing. The query
  strings of redirect URLs (short-lived signed download links) are left out of the record.
- Nothing downloaded is opened or run here.

Usage: python -I ppcr_c6b7d9_pilot_download.py --curl CURL.EXE --dest DOWNLOADS_DIR --out RECORD_DIR
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time

REL = "https://github.com/NethermindEth/nethermind/releases/download/2.3.0/"
FILES = [  # folder, file name, URL, expected bytes (None if not fixed), size cap
    ("zip", "nethermind-2.3.0-8b187c8c-windows-x64.zip", REL + "nethermind-2.3.0-8b187c8c-windows-x64.zip",
     115362953, 120000000),
    ("sums", "SHA256SUMS", REL + "SHA256SUMS", 646, 100000),
    ("asc", "SHA256SUMS.asc", REL + "SHA256SUMS.asc", 833, 100000),
    ("key", "nethermind-signing-key-AD1279765093C6759CD8A40024A774616F1E617E.asc",
     "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0xad1279765093c6759cd8a40024a774616f1e617e", None, 1000000),
    ("docs", "installing-nethermind.html", "https://docs.nethermind.io/get-started/installing-nethermind/", None, 5000000),
]


def utc(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def strip_query(url):
    return re.sub(r"\?.*$", "?<query omitted>", url) if "?" in url and "keyserver.ubuntu.com" not in url else url


def main():
    ap = argparse.ArgumentParser()
    for x in ("--curl", "--dest", "--out"):
        ap.add_argument(x, required=True)
    a = ap.parse_args()
    os.makedirs(a.dest, exist_ok=False)
    os.makedirs(a.out, exist_ok=False)
    version = subprocess.run([a.curl, "--version"], capture_output=True).stdout.decode("utf-8", "replace").splitlines()
    rows, failures = [], []
    for sub, name, url, want, cap in FILES:
        folder = os.path.join(a.dest, sub)
        os.makedirs(folder, exist_ok=False)
        path = os.path.join(folder, name)
        fd, hdr = tempfile.mkstemp(prefix="ppcr-hdr-")
        os.close(fd)
        cmd = [a.curl, "--proto", "=https", "--proto-redir", "=https", "--tlsv1.2", "--location", "--fail",
               "--silent", "--show-error", "--max-filesize", str(cap), "--max-time", "1800",
               "--dump-header", hdr, "--output", path,
               "--write-out", "%{http_code} %{num_redirects} %{url_effective}", url]
        t0 = time.time()
        p = subprocess.run(cmd, capture_output=True)
        t1 = time.time()
        headers = open(hdr, encoding="latin-1").read()
        os.remove(hdr)
        headers = re.sub(r"(?im)^(location:\s*https?://[^?\s]+)\?\S+", r"\1?<query omitted>", headers)
        with open(os.path.join(a.out, "headers-%s.txt" % sub), "x", encoding="utf-8", newline="\n") as f:
            f.write(headers.replace("\r\n", "\n"))
        out = p.stdout.decode("utf-8", "replace").split(" ", 2)
        row = {"folder": sub, "file": name, "url": url, "curlExitCode": p.returncode,
               "curlStderr": p.stderr.decode("utf-8", "replace").strip(),
               "httpCode": out[0] if out else None, "redirects": int(out[1]) if len(out) > 1 and out[1].isdigit() else None,
               "finalUrl": strip_query(out[2]) if len(out) > 2 else None,
               "startedUTC": utc(t0), "seconds": round(t1 - t0, 2)}
        if os.path.exists(path):
            b = open(path, "rb").read()
            row.update(bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
        if p.returncode != 0 or row.get("httpCode") != "200" or "bytes" not in row:
            failures.append("%s: curl exit %s, HTTP %s" % (sub, p.returncode, row.get("httpCode")))
        elif want is not None and row["bytes"] != want:
            failures.append("%s: %d bytes, expected %d" % (sub, row["bytes"], want))
        row["expectedBytes"] = want
        rows.append(row)
        print(sub, row.get("httpCode"), row.get("bytes"), row.get("sha256"), row["seconds"], "s", flush=True)
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), approved downloads",
           "Approval": "repository owner, in chat, 2026-12-12: 'Approve both' (the five downloads, and running Nethermind offline)",
           "Tool": {"file": os.path.basename(__file__), "sha256": hashlib.sha256(open(__file__, "rb").read()).hexdigest()},
           "Curl": {"file": os.path.basename(a.curl), "version": version[:2]},
           "Destination": "a new folder per file under the pilot's downloads folder (data drive)",
           "Files": rows, "TotalBytes": sum(r.get("bytes", 0) for r in rows),
           "Failures": failures, "Status": "PASS_DOWNLOADED" if not failures else "FAIL"}
    with open(os.path.join(a.out, "ppcr_c6b7d9_pilot_download.json"), "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "total bytes:", rec["TotalBytes"], "failures:", failures)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
