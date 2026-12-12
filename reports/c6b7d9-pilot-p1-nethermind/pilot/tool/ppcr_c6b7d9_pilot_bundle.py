"""C6B7D9 pilot P1: read the .NET single-file bundle inside nethermind.exe, without running it.

Nethermind 2.3.0 ships as one executable: a .NET apphost followed by a bundle of 596 files (format 6.0). The
mainnet chain specification is an embedded resource of one bundled assembly, so CF10 has to read it out of
the binary that actually runs. This tool:
  list     writes the bundle manifest (path, type, offset, size, compressed size) as JSON;
  extract  writes the named bundled files, decompressed (raw deflate when compressed), into a new folder;
  resources  lists the manifest resources of an extracted assembly (ECMA-335 metadata, read here), and
           writes those whose names match a pattern into a new folder, each byte for byte.

Bundle layout (dotnet/runtime, Microsoft.NET.HostModel.Bundle): the apphost holds the bundle header offset
in the 8 bytes before the 32-byte bundle signature. Header: major, minor (uint32), file count (int32), bundle
id (string), deps.json and runtimeconfig.json offset/size (int64 each), flags (uint64). Each file entry:
offset, size, compressed size (int64; 0 = stored), type (byte), relative path (string). Strings are UTF-8
with a 7-bit-encoded length prefix.

Usage: python -I ppcr_c6b7d9_pilot_bundle.py list --exe EXE --out MANIFEST.json
       python -I ppcr_c6b7d9_pilot_bundle.py extract --exe EXE --names A.dll,B.dll --dest NEW_DIR
       python -I ppcr_c6b7d9_pilot_bundle.py resources --dll A.dll --pattern REGEX --dest NEW_DIR --out LIST.json
"""
import argparse
import hashlib
import json
import mmap
import os
import re
import struct
import sys
import zlib

SIGNATURE = bytes([0x8b, 0x12, 0x02, 0xb9, 0x6a, 0x61, 0x20, 0x38, 0x72, 0x7b, 0x93, 0x02, 0x14, 0xd7, 0xa0, 0x32,
                   0x13, 0xf5, 0xb9, 0xe6, 0xef, 0xae, 0x33, 0x18, 0xee, 0x3b, 0x2d, 0xce, 0x24, 0xb3, 0x6a, 0xae])
TYPES = {0: "unknown", 1: "assembly", 2: "native", 3: "deps.json", 4: "runtimeconfig.json", 5: "symbols"}


class Reader:
    def __init__(self, buf, pos):
        self.b, self.p = buf, pos

    def take(self, fmt):
        v = struct.unpack_from("<" + fmt, self.b, self.p)
        self.p += struct.calcsize("<" + fmt)
        return v if len(v) > 1 else v[0]

    def string(self):
        n, shift = 0, 0
        while True:
            c = self.b[self.p]
            self.p += 1
            n |= (c & 0x7f) << shift
            shift += 7
            if not c & 0x80:
                break
        s = bytes(self.b[self.p:self.p + n]).decode("utf-8")
        self.p += n
        return s


def manifest(m):
    # The signature can occur more than once (an unfilled placeholder holds offset 0). Exactly one occurrence
    # must point at a header inside the file with a format the reader handles.
    found, i = [], m.find(SIGNATURE)
    while i != -1:
        if i >= 8:
            off = struct.unpack_from("<q", m, i - 8)[0]
            if 0 < off < len(m) - 12 and struct.unpack_from("<I", m, off)[0] >= 6:
                found.append((i, off))
        i = m.find(SIGNATURE, i + 1)
    if len(found) != 1:
        raise SystemExit("expected exactly one bundle signature with a valid header offset, found %d" % len(found))
    i, hdr = found[0]
    r = Reader(m, hdr)
    major, minor, count = r.take("I"), r.take("I"), r.take("i")
    if major < 6:
        raise SystemExit("bundle format %d.%d not handled" % (major, minor))
    bundle_id = r.string()
    deps = r.take("qq")
    rcfg = r.take("qq")
    flags = r.take("Q")
    files = []
    for _ in range(count):
        off, size, csize = r.take("qqq")
        typ = r.take("B")
        files.append({"path": r.string(), "type": TYPES.get(typ, typ), "offset": off, "size": size, "compressedSize": csize})
    return {"signatureOffset": i, "headerOffset": hdr, "version": "%d.%d" % (major, minor), "bundleId": bundle_id,
            "depsJson": list(deps), "runtimeConfigJson": list(rcfg), "flags": flags, "fileCount": count, "files": files}


def file_bytes(m, e):
    raw = m[e["offset"]:e["offset"] + (e["compressedSize"] or e["size"])]
    data = zlib.decompress(raw, -15) if e["compressedSize"] else bytes(raw)
    if len(data) != e["size"]:
        raise SystemExit("%s: %d bytes after decompression, manifest says %d" % (e["path"], len(data), e["size"]))
    return data


# --- minimal ECMA-335 reader: enough to list ManifestResource rows and their data ---------------------------
CODED = {  # coded index: (tag bits, tables)
    "TypeDefOrRef": (2, [2, 1, 27]), "HasConstant": (2, [4, 8, 23]),
    "HasCustomAttribute": (5, [6, 4, 1, 2, 8, 9, 10, 0, 14, 23, 20, 17, 26, 27, 32, 35, 38, 39, 40, 42, 44, 43]),
    "HasFieldMarshal": (1, [4, 8]), "HasDeclSecurity": (2, [2, 6, 32]), "MemberRefParent": (3, [2, 1, 26, 6, 27]),
    "HasSemantics": (1, [20, 23]), "MethodDefOrRef": (1, [6, 10]), "MemberForwarded": (1, [4, 6]),
    "Implementation": (2, [38, 35, 39]), "CustomAttributeType": (3, [None, None, 6, 10, None]),
    "ResolutionScope": (2, [0, 26, 35, 1]), "TypeOrMethodDef": (1, [2, 6]),
}
# column kinds: 2/4 fixed bytes, "s" string heap, "g" guid heap, "b" blob heap, ("t", n) table index, coded name
SCHEMA = {
    0x00: [2, "s", "g", "g", "g"], 0x01: ["ResolutionScope", "s", "s"],
    0x02: [4, "s", "s", "TypeDefOrRef", ("t", 0x04), ("t", 0x06)], 0x03: [("t", 0x04)], 0x04: [2, "s", "b"],
    0x05: [("t", 0x06)], 0x06: [4, 2, 2, "s", "b", ("t", 0x08)], 0x07: [("t", 0x08)], 0x08: [2, 2, "s"],
    0x09: [("t", 0x02), "TypeDefOrRef"], 0x0A: ["MemberRefParent", "s", "b"], 0x0B: [2, "HasConstant", "b"],
    0x0C: ["HasCustomAttribute", "CustomAttributeType", "b"], 0x0D: ["HasFieldMarshal", "b"],
    0x0E: [2, "HasDeclSecurity", "b"], 0x0F: [2, 4, ("t", 0x02)], 0x10: [4, ("t", 0x04)], 0x11: ["b"],
    0x12: [("t", 0x02), ("t", 0x14)], 0x13: [("t", 0x14)], 0x14: [2, "s", "TypeDefOrRef"],
    0x15: [("t", 0x02), ("t", 0x17)], 0x16: [("t", 0x17)], 0x17: [2, "s", "b"],
    0x18: [2, ("t", 0x06), "HasSemantics"], 0x19: [("t", 0x02), "MethodDefOrRef", "MethodDefOrRef"],
    0x1A: ["s"], 0x1B: ["b"], 0x1C: [2, "MemberForwarded", "s", ("t", 0x1A)], 0x1D: [4, ("t", 0x04)],
    0x1E: [4, 4], 0x1F: [4], 0x20: [4, 2, 2, 2, 2, 4, "b", "s", "s"], 0x21: [4], 0x22: [4, 4, 4],
    0x23: [2, 2, 2, 2, 4, "b", "s", "s", "b"], 0x24: [4, ("t", 0x23)], 0x25: [4, 4, 4, ("t", 0x23)],
    0x26: [4, "s", "b"], 0x27: [4, 4, "s", "s", "Implementation"], 0x28: [4, 4, "s", "Implementation"],
}


def pe_sections(d):
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    if d[pe:pe + 4] != b"PE\0\0":
        raise SystemExit("not a PE file")
    nsec, opt_size = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
    opt = pe + 24
    magic = struct.unpack_from("<H", d, opt)[0]
    dd = opt + (96 if magic == 0x10b else 112)
    clr_rva = struct.unpack_from("<I", d, dd + 14 * 8)[0]
    secs = []
    for k in range(nsec):
        s = opt + opt_size + 40 * k
        vsize, va, rsize, rptr = struct.unpack_from("<IIII", d, s + 8)
        secs.append((va, max(vsize, rsize), rptr))

    def at(rva):
        for va, size, ptr in secs:
            if va <= rva < va + size:
                return rva - va + ptr
        raise SystemExit("RVA %#x not in any section" % rva)
    return clr_rva, at


def manifest_resources(d):
    clr_rva, at = pe_sections(d)
    clr = at(clr_rva)
    md_rva, _ = struct.unpack_from("<II", d, clr + 8)
    res_rva, res_size = struct.unpack_from("<II", d, clr + 24)
    md = at(md_rva)
    if d[md:md + 4] != b"BSJB":
        raise SystemExit("no metadata root")
    vlen = struct.unpack_from("<I", d, md + 12)[0]
    p = md + 16 + vlen + 2
    nstreams = struct.unpack_from("<H", d, p)[0]
    p += 2
    streams = {}
    for _ in range(nstreams):
        off, size = struct.unpack_from("<II", d, p)
        p += 8
        e = d.index(b"\0", p)
        name = d[p:e].decode()
        p = (e + 4) & ~3
        streams[name] = (md + off, size)
    t0 = streams.get("#~", streams.get("#-"))[0]
    heap_sizes = d[t0 + 6]
    valid = struct.unpack_from("<Q", d, t0 + 8)[0]
    p = t0 + 24
    rows = {}
    for t in range(64):
        if valid >> t & 1:
            rows[t] = struct.unpack_from("<I", d, p)[0]
            p += 4
    if valid >> 0x29 & 0x3 or any(t > 0x28 and t not in (0x29, 0x2A, 0x2B, 0x2C) for t in rows):
        pass  # tables after ManifestResource do not affect its position
    sidx = 4 if heap_sizes & 1 else 2
    gidx = 4 if heap_sizes & 2 else 2
    bidx = 4 if heap_sizes & 4 else 2

    def size_of(kind):
        if kind in (2, 4):
            return kind
        if kind == "s":
            return sidx
        if kind == "g":
            return gidx
        if kind == "b":
            return bidx
        if isinstance(kind, tuple):
            return 2 if rows.get(kind[1], 0) < 1 << 16 else 4
        bits, tables = CODED[kind]
        n = max(rows.get(t, 0) for t in tables if t is not None)
        return 2 if n < 1 << (16 - bits) else 4

    for t in range(0x28):
        if t in rows:
            p += rows[t] * sum(size_of(k) for k in SCHEMA[t])
    s0 = streams["#Strings"][0]
    res = at(res_rva)
    out = []
    for _ in range(rows.get(0x28, 0)):
        vals = []
        for k in SCHEMA[0x28]:
            n = size_of(k)
            vals.append(struct.unpack_from("<H" if n == 2 else "<I", d, p)[0])
            p += n
        offset, flags, name_i, impl = vals
        name = d[s0 + name_i:d.index(b"\0", s0 + name_i)].decode("utf-8")
        entry = {"name": name, "offset": offset, "flags": flags, "implementation": impl}
        if impl == 0:
            n = struct.unpack_from("<I", d, res + offset)[0]
            if offset + 4 + n > res_size:
                raise SystemExit("resource %s runs past the resources section" % name)
            entry["data"] = bytes(d[res + offset + 4:res + offset + 4 + n])
        out.append(entry)
    return out


def check_extract(a):
    """Compare the folder the .NET host unpacked the bundle into with the bundle manifest, file by file."""
    man = json.load(open(a.manifest, encoding="utf-8"))
    want = {e["path"].replace("\\", "/"): e["sha256"] for e in man["files"]}
    got = {}
    for root, _, files in os.walk(a.dir):
        for f in files:
            full = os.path.join(root, f)
            got[os.path.relpath(full, a.dir).replace("\\", "/")] = hashlib.sha256(open(full, "rb").read()).hexdigest()
    mismatch = sorted(k for k in set(want) & set(got) if want[k] != got[k])
    missing = sorted(set(want) - set(got))
    extra = sorted(set(got) - set(want))
    rec = {"Stage": "C6B7D9 pilot P1 (Nethermind), unpacked bundle against the bundle manifest",
           "ManifestFiles": len(want), "UnpackedFiles": len(got), "Matching": len(set(want) & set(got)) - len(mismatch),
           "Mismatched": mismatch, "MissingFromUnpacked": missing, "NotInManifest": extra,
           "Status": "PASS_UNPACKED_MATCHES" if not (mismatch or missing or extra) else "FAIL"}
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(rec, f, indent=2)
        f.write("\n")
    print(rec["Status"], "manifest", len(want), "unpacked", len(got), "mismatched", len(mismatch),
          "missing", len(missing), "extra", len(extra))
    return 0 if rec["Status"].startswith("PASS") else 1


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("list")
    a1.add_argument("--exe", required=True)
    a1.add_argument("--out", required=True)
    a2 = sub.add_parser("extract")
    for x in ("--exe", "--names", "--dest"):
        a2.add_argument(x, required=True)
    a3 = sub.add_parser("resources")
    for x in ("--dll", "--pattern", "--dest", "--out"):
        a3.add_argument(x, required=True)
    a4 = sub.add_parser("check-extract")
    for x in ("--manifest", "--dir", "--out"):
        a4.add_argument(x, required=True)
    a = ap.parse_args()
    if a.cmd == "check-extract":
        return check_extract(a)
    if a.cmd in ("list", "extract"):
        f = open(a.exe, "rb")
        m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        man = manifest(m)
    if a.cmd == "list":
        for e in man["files"]:
            e["sha256"] = hashlib.sha256(file_bytes(m, e)).hexdigest()
        man["exe"] = {"file": os.path.basename(a.exe), "sha256": hashlib.sha256(m).hexdigest()}
        with open(a.out, "x", encoding="utf-8", newline="\n") as f2:
            json.dump(man, f2, indent=2)
            f2.write("\n")
        comp = sum(1 for e in man["files"] if e["compressedSize"])
        print("bundle %s: %d files, %d compressed" % (man["version"], man["fileCount"], comp))
    elif a.cmd == "extract":
        os.makedirs(a.dest, exist_ok=False)
        want = a.names.split(",")
        by = {e["path"]: e for e in man["files"]}
        for n in want:
            data = file_bytes(m, by[n])
            with open(os.path.join(a.dest, os.path.basename(n)), "xb") as f2:
                f2.write(data)
            print(n, len(data), hashlib.sha256(data).hexdigest())
    else:
        d = open(a.dll, "rb").read()
        res = manifest_resources(d)
        os.makedirs(a.dest, exist_ok=False)
        rx = re.compile(a.pattern)
        listing = []
        for r in res:
            row = {k: v for k, v in r.items() if k != "data"}
            if "data" in r:
                row.update(bytes=len(r["data"]), sha256=hashlib.sha256(r["data"]).hexdigest(),
                           head=r["data"][:8].hex())
                if rx.search(r["name"]):
                    fname = re.sub(r"[\\/:]", "__", r["name"])  # resource names can hold "/"; keep one folder
                    with open(os.path.join(a.dest, fname), "xb") as f2:
                        f2.write(r["data"])
                    row["written"] = fname
            listing.append(row)
        rec = {"assembly": {"file": os.path.basename(a.dll), "sha256": hashlib.sha256(d).hexdigest()},
               "resources": listing}
        with open(a.out, "x", encoding="utf-8", newline="\n") as f2:
            json.dump(rec, f2, indent=2)
            f2.write("\n")
        print("%d resources, %d written" % (len(listing), sum(1 for r in listing if r.get("written"))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
