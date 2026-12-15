"""C6B7D9 RF4, tool-v4: the system-library check (TR10, plan R4 section 9). Preliminary evidence only (challenge 5).

Reads import tables of Windows program files (PE): the libraries a file names in its import and delay-import tables.
- "needed" (on this computer): the native files of Nethermind's unpacked bundle, and the libraries they name that are not
  part of the bundle itself. The result holds names only.
- "look" (on the laptop): for each name, the file Windows would load from its system folder, whether it is a 64-bit file,
  its version, and in turn the libraries it names. Names of API sets (api-ms-win-..., ext-ms-...) are Windows' own virtual
  names and are listed as such.

What it cannot see: libraries loaded while a program runs, including some .NET loads by name, and whether a version that
is present is the right one. A library found by name is not evidence that Nethermind works.

Usage: python -I ppcr_c6b7d9_rf4_pe.py needed --bundle DIR --out NEW.json
       python -I ppcr_c6b7d9_rf4_pe.py look --needed NEEDED.json --out NEW.json
"""
import argparse
import ctypes
import json
import os
import struct
import sys
from ctypes import wintypes as w

API_SET = ("api-ms-", "ext-ms-")


class NotPE(Exception):
    pass


def read_pe(path):
    """(machine, is 64-bit, is .NET code, imported library names) of a PE file."""
    with open(path, "rb") as f:
        b = f.read()
    if len(b) < 64 or b[:2] != b"MZ":
        raise NotPE("no MZ header")
    off = struct.unpack_from("<I", b, 0x3C)[0]
    if b[off:off + 4] != b"PE\0\0":
        raise NotPE("no PE header")
    machine, nsec = struct.unpack_from("<HH", b, off + 4)
    opt_size = struct.unpack_from("<H", b, off + 20)[0]
    opt = off + 24
    magic = struct.unpack_from("<H", b, opt)[0]
    is64 = magic == 0x20B
    ddir = opt + (112 if is64 else 96)
    n_dir = struct.unpack_from("<I", b, opt + (108 if is64 else 92))[0]
    dirs = [struct.unpack_from("<II", b, ddir + 8 * i) if i < n_dir else (0, 0) for i in range(16)]
    secs = [struct.unpack_from("<8sIIII", b, opt + opt_size + 40 * i) for i in range(nsec)]

    def at(rva):
        for _, vsize, va, rsize, raw in secs:
            if va <= rva < va + max(vsize, rsize):
                return rva - va + raw
        raise NotPE("address outside every section")

    def name(rva):
        p = at(rva)
        return b[p:b.index(b"\0", p)].decode("ascii", "replace").lower()
    libs = []
    if dirs[1][0]:
        p = at(dirs[1][0])
        while True:
            e = struct.unpack_from("<IIIII", b, p)
            if not any(e):
                break
            libs.append(name(e[3]))
            p += 20
    if dirs[13][0]:
        p = at(dirs[13][0])
        while True:
            e = struct.unpack_from("<IIIIIIII", b, p)
            if not any(e):
                break
            libs.append(name(e[1]))
            p += 32
    return machine, is64, bool(dirs[14][0]), sorted(set(libs))


def file_version(path):
    v = ctypes.WinDLL("version")
    size = v.GetFileVersionInfoSizeW(path, None)
    if not size:
        return None
    buf = ctypes.create_string_buffer(size)
    if not v.GetFileVersionInfoW(path, 0, size, buf):
        return None
    ptr, n = ctypes.c_void_p(), w.UINT()
    if not v.VerQueryValueW(buf, "\\", ctypes.byref(ptr), ctypes.byref(n)) or not n.value:
        return None
    f = (ctypes.c_uint32 * 13).from_address(ptr.value)
    return "%d.%d.%d.%d" % (f[2] >> 16, f[2] & 0xFFFF, f[3] >> 16, f[3] & 0xFFFF)


def needed(bundle):
    own = {f.lower() for _, _, fs in os.walk(bundle) for f in fs}
    native, libs, other = [], {}, 0
    for d, _, fs in os.walk(bundle):
        for f in fs:
            p = os.path.join(d, f)
            try:
                machine, is64, managed, imp = read_pe(p)
            except NotPE:
                other += 1
                continue
            if managed:
                continue
            rel = os.path.relpath(p, bundle).replace("\\", "/")
            native.append({"file": rel, "machine": "0x%04x" % machine, "x64": is64 and machine == 0x8664, "imports": len(imp)})
            for n in imp:
                if n not in own:
                    libs.setdefault(n, []).append(rel)
    return {"nativeFiles": native, "notProgramFiles": other,
            "libraries": [{"name": n, "apiSet": n.startswith(API_SET), "neededBy": sorted(set(v))[:10]} for n, v in sorted(libs.items())]}


def look(names, system=None):
    system = system or os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32")
    seen, queue, out, missing = {}, list(names), [], []
    direct = set(names)
    while queue:
        n = queue.pop(0)
        if n in seen:
            continue
        seen[n] = True
        if n.startswith(API_SET):
            continue
        p = os.path.join(system, n)
        row = {"name": n, "direct": n in direct, "found": os.path.isfile(p)}
        if row["found"]:
            try:
                machine, is64, _, imp = read_pe(p)
                row.update(x64=is64 and machine == 0x8664, version=file_version(p))
                queue += [x for x in imp if x not in seen]
            except (NotPE, OSError, ValueError, struct.error) as e:
                row["error"] = repr(e)
        else:
            missing.append(n)
        out.append(row)
    return {"directNames": len(direct), "files": out, "apiSets": sorted(x for x in seen if x.startswith(API_SET)), "missing": missing,
            "notX64": [r["name"] for r in out if r.get("found") and not r.get("x64")],
            "evidence": "preliminary: names, versions and architecture only. It does not show that Nethermind works here."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("needed", "look"))
    ap.add_argument("--bundle")
    ap.add_argument("--needed")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    if os.path.exists(a.out):
        sys.exit("refusing to overwrite " + a.out)
    if a.what == "needed":
        res = needed(a.bundle)
        line = "%d native files name %d libraries outside the bundle" % (len(res["nativeFiles"]), len(res["libraries"]))
    else:
        with open(a.needed, encoding="utf-8") as f:
            res = look([x["name"] for x in json.load(f)["libraries"]])
        line = "%d files looked at, %d missing, %d not 64-bit" % (len(res["files"]), len(res["missing"]), len(res["notX64"]))
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
