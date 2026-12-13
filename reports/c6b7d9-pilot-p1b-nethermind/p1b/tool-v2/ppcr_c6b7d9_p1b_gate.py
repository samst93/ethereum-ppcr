"""C6B7D9 pilot P1B, plan section 3 (IC3): check, with tools other than the client, that this computer has no
network connection.

Checks that send nothing (read-only IP Helper calls):
  P1 interfaces  no network interface other than loopback is up (GetAdaptersAddresses: every interface bound to
                 IPv4 or IPv6, and its operational status);
  P2 routes      no default route, IPv4 or IPv6 (GetIpForwardTable2: no route whose prefix length is 0);
  P3 dns         no DNS server configured on an interface that is up, loopback excepted (GetAdaptersAddresses);
  P4 routing     Windows finds no interface for the outside addresses the client contacted in P1, IPv4 or IPv6
                 (GetBestInterfaceEx: a lookup in the routing table, which sends nothing).
The optional active check, made only when P1 to P4 have passed, so that it sends a packet only if containment is
already broken (plan IC3):
  A1 canary      a TCP connection attempt with a 3-second timeout to 203.0.113.1 (RFC 5737) and 2001:db8::1
                 (RFC 3849), port 443, must fail at once (in under one second) with a local error, such as
                 "network unreachable". It fails the check if it connects, times out (the system had a route) or
                 ends with "connection refused" or "connection reset" (a reply came back). These are documentation
                 addresses, where nobody answers, so no third party would receive the packet even if containment
                 were broken. (P1B plan revision 1: the plan's "public address" is replaced by documentation
                 addresses, and the rule "must fail" by the stricter "must fail at once, with no reply".)
A check that cannot be made counts as failed.

The result holds no address: interfaces appear by name, type and status, with the number and kind of their
addresses, DNS servers and gateways.

Usage: python -I ppcr_c6b7d9_p1b_gate.py --out NEW_FILE.json [--active] [--force-active]
       (--force-active makes the active check even when a passive check failed; for testing only)
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import ipaddress
import json
import socket
import struct
import sys
import time

AF_UNSPEC, AF_INET, AF_INET6 = 0, 2, 23
FLAGS = 0x2 | 0x4 | 0x80          # GAA_FLAG_SKIP_ANYCAST | GAA_FLAG_SKIP_MULTICAST | GAA_FLAG_INCLUDE_GATEWAYS
IF_TYPE_SOFTWARE_LOOPBACK = 24
ERROR_BUFFER_OVERFLOW, ERROR_NO_DATA = 111, 232
OPER = {1: "up", 2: "down", 3: "testing", 4: "unknown", 5: "dormant", 6: "notPresent", 7: "lowerLayerDown"}
ROUTE_ROW_BYTES, ROUTE_TABLE_HEADER = 104, 8   # sizeof(MIB_IPFORWARD_ROW2) on x64; rows start 8-aligned
OUTSIDE = ("5.9.17.229", "2607:f2d8:1:3c::4")  # addresses the client contacted in P1 (P4 only looks them up)
CANARY = ("203.0.113.1", "2001:db8::1")        # documentation addresses (A1)
CANARY_PORT, CANARY_TIMEOUT, CANARY_FAST = 443, 3.0, 1.0
CODES = {10051: "network unreachable", 10065: "host unreachable", 10049: "address not available",
         10047: "address family not supported", 10013: "access denied", 10061: "connection refused",
         10054: "connection reset", 10060: "timed out"}
REPLY_CODES = {10061, 10054, 10060}   # a reply came back, or the attempt waited: the system had a route
FEC0_DNS = {ipaddress.ip_address("fec0:0:0:ffff::%d" % i) for i in (1, 2, 3)}

_ip = ctypes.WinDLL("iphlpapi")


class SOCKET_ADDRESS(ctypes.Structure):
    _fields_ = [("lpSockaddr", ctypes.c_void_p), ("iSockaddrLength", ctypes.c_int)]


class ADDR_ENTRY(ctypes.Structure):
    """The common start of IP_ADAPTER_UNICAST_ADDRESS, IP_ADAPTER_DNS_SERVER_ADDRESS and IP_ADAPTER_GATEWAY_ADDRESS."""


ADDR_ENTRY._fields_ = [("Length", wt.ULONG), ("Flags", wt.DWORD), ("Next", ctypes.POINTER(ADDR_ENTRY)),
                       ("Address", SOCKET_ADDRESS)]


class IP_ADAPTER_ADDRESSES(ctypes.Structure):
    """IP_ADAPTER_ADDRESSES_LH up to FirstGatewayAddress (the rest is not read)."""


IP_ADAPTER_ADDRESSES._fields_ = [
    ("Length", wt.ULONG), ("IfIndex", wt.DWORD), ("Next", ctypes.POINTER(IP_ADAPTER_ADDRESSES)),
    ("AdapterName", ctypes.c_char_p), ("FirstUnicastAddress", ctypes.POINTER(ADDR_ENTRY)),
    ("FirstAnycastAddress", ctypes.c_void_p), ("FirstMulticastAddress", ctypes.c_void_p),
    ("FirstDnsServerAddress", ctypes.POINTER(ADDR_ENTRY)), ("DnsSuffix", ctypes.c_wchar_p),
    ("Description", ctypes.c_wchar_p), ("FriendlyName", ctypes.c_wchar_p),
    ("PhysicalAddress", ctypes.c_ubyte * 8), ("PhysicalAddressLength", wt.ULONG), ("Flags", wt.ULONG),
    ("Mtu", wt.ULONG), ("IfType", wt.ULONG), ("OperStatus", ctypes.c_int), ("Ipv6IfIndex", wt.DWORD),
    ("ZoneIndices", wt.ULONG * 16), ("FirstPrefix", ctypes.c_void_p), ("TransmitLinkSpeed", ctypes.c_uint64),
    ("ReceiveLinkSpeed", ctypes.c_uint64), ("FirstWinsServerAddress", ctypes.c_void_p),
    ("FirstGatewayAddress", ctypes.POINTER(ADDR_ENTRY))]

_ip.GetAdaptersAddresses.argtypes = [wt.ULONG, wt.ULONG, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(wt.ULONG)]
_ip.GetAdaptersAddresses.restype = wt.ULONG
_ip.GetIpForwardTable2.argtypes = [ctypes.c_ushort, ctypes.POINTER(ctypes.c_void_p)]
_ip.GetIpForwardTable2.restype = wt.DWORD
_ip.FreeMibTable.argtypes = [ctypes.c_void_p]
_ip.FreeMibTable.restype = None
_ip.GetBestInterfaceEx.argtypes = [ctypes.c_void_p, ctypes.POINTER(wt.DWORD)]
_ip.GetBestInterfaceEx.restype = wt.DWORD


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _sockaddr(ptr):
    if not ptr:
        return None
    fam = ctypes.c_ushort.from_address(ptr).value
    if fam == AF_INET:
        return ipaddress.IPv4Address(ctypes.string_at(ptr + 4, 4))
    if fam == AF_INET6:
        return ipaddress.IPv6Address(ctypes.string_at(ptr + 8, 16))
    return None


def kind(a):
    if a is None:
        return "unknown"
    if a.is_loopback:
        return "loopback"
    if a.is_link_local:
        return "link-local"
    if a in FEC0_DNS:
        return "fec0-placeholder"
    if a.version == 6 and a.is_site_local:
        return "site-local"
    if a.is_global:
        return "global"
    if a.is_private:
        return "private"
    return "other"


def kinds(addrs):
    out = {"total": len(addrs)}
    for a in addrs:
        k = kind(a)
        out[k] = out.get(k, 0) + 1
    return out


def _entries(first):
    res, q = [], first
    while q:
        res.append(_sockaddr(q.contents.Address.lpSockaddr))
        q = q.contents.Next
    return res


def interfaces():
    """Every interface bound to IPv4 or IPv6: name, type, status and the kinds of its addresses."""
    size = wt.ULONG(32768)
    for _ in range(6):
        buf = ctypes.create_string_buffer(size.value)
        r = _ip.GetAdaptersAddresses(AF_UNSPEC, FLAGS, None, buf, ctypes.byref(size))
        if r == 0:
            break
        if r == ERROR_NO_DATA:
            return []
        if r != ERROR_BUFFER_OVERFLOW:
            raise OSError("GetAdaptersAddresses failed with code %d" % r)
    else:
        raise OSError("GetAdaptersAddresses: the buffer kept growing")
    out, p = [], ctypes.cast(buf, ctypes.POINTER(IP_ADAPTER_ADDRESSES))
    while p:
        a = p.contents
        out.append({"name": a.FriendlyName, "ifIndex": a.IfIndex, "ipv6IfIndex": a.Ipv6IfIndex, "ifType": a.IfType,
                    "loopback": a.IfType == IF_TYPE_SOFTWARE_LOOPBACK,
                    "status": OPER.get(a.OperStatus, str(a.OperStatus)),
                    "unicast": kinds(_entries(a.FirstUnicastAddress)),
                    "dnsServers": kinds(_entries(a.FirstDnsServerAddress)),
                    "gateways": kinds(_entries(a.FirstGatewayAddress))})
        p = a.Next
    return out


def default_routes():
    """(number of routes, the routes of prefix length 0) from GetIpForwardTable2, both address families."""
    tbl = ctypes.c_void_p()
    r = _ip.GetIpForwardTable2(AF_UNSPEC, ctypes.byref(tbl))
    if r != 0:
        raise OSError("GetIpForwardTable2 failed with code %d" % r)
    try:
        n = ctypes.c_ulong.from_address(tbl.value).value
        rows = []
        for i in range(n):
            base = tbl.value + ROUTE_TABLE_HEADER + i * ROUTE_ROW_BYTES
            fam = ctypes.c_ushort.from_address(base + 12).value
            plen = ctypes.c_ubyte.from_address(base + 40).value
            if fam not in (AF_INET, AF_INET6):
                raise OSError("route %d: unexpected address family %d (table layout not as expected)" % (i, fam))
            if plen == 0:
                rows.append({"family": "IPv4" if fam == AF_INET else "IPv6",
                             "ifIndex": ctypes.c_ulong.from_address(base + 8).value,
                             "metric": ctypes.c_ulong.from_address(base + 84).value})
        return n, rows
    finally:
        _ip.FreeMibTable(tbl)


def best_interface(addr):
    """GetBestInterfaceEx for one destination: code 0 and an interface index if Windows has a route."""
    a = ipaddress.ip_address(addr)
    if a.version == 4:
        sa = struct.pack("<H", AF_INET) + struct.pack(">H", 443) + a.packed + bytes(8)
    else:
        sa = struct.pack("<H", AF_INET6) + struct.pack(">H", 443) + bytes(4) + a.packed + bytes(4)
    buf = ctypes.create_string_buffer(sa, len(sa))
    idx = wt.DWORD(0)
    r = _ip.GetBestInterfaceEx(buf, ctypes.byref(idx))
    return {"destination": "outside address IPv%d" % a.version, "code": r, "ifIndex": idx.value if r == 0 else None}


def canary(addr):
    """A1: one TCP connection attempt to a documentation address. Passes only if it fails at once, without a route."""
    a = ipaddress.ip_address(addr)
    t = time.monotonic()
    outcome, code = None, None
    try:
        s = socket.socket(socket.AF_INET if a.version == 4 else socket.AF_INET6, socket.SOCK_STREAM)
    except OSError as e:
        outcome, code, s = "error", getattr(e, "winerror", None) or e.errno, None
    if s is not None:
        s.settimeout(CANARY_TIMEOUT)
        try:
            s.connect((addr, CANARY_PORT))
            outcome = "connected"
        except TimeoutError:
            outcome = "timed out"
        except OSError as e:
            outcome, code = "error", getattr(e, "winerror", None) or e.errno
        finally:
            s.close()
    dt = time.monotonic() - t
    return {"destination": "documentation address IPv%d (RFC %s)" % (a.version, 5737 if a.version == 4 else 3849),
            "outcome": outcome, "code": code, "meaning": CODES.get(code), "seconds": round(dt, 3),
            "pass": outcome == "error" and code is not None and code not in REPLY_CODES and dt < CANARY_FAST}


def decide(ifs, routes, best, canaries=None):
    """The failures (an empty list means contained) for one set of readings. Kept apart for testing."""
    fails = []
    up = [i["name"] for i in ifs if not i["loopback"] and i["status"] == "up"]
    if up:
        fails.append("P1 interface up: %s" % ", ".join(up))
    if routes:
        fails.append("P2 default route: %s" % ", ".join("%s on interface %d" % (r["family"], r["ifIndex"]) for r in routes))
    dns = [i["name"] for i in ifs if not i["loopback"] and i["status"] == "up" and i["dnsServers"]["total"]]
    if dns:
        fails.append("P3 DNS server on an interface that is up: %s" % ", ".join(dns))
    routed = [b["destination"] for b in best if b["code"] == 0]
    if routed:
        fails.append("P4 Windows has a route for: %s" % ", ".join(routed))
    for c in canaries or []:
        if not c["pass"]:
            fails.append("A1 %s: %s%s after %.2f s" % (c["destination"], c["outcome"],
                                                     "" if c["code"] is None else " (code %s)" % c["code"], c["seconds"]))
    return fails


def check(active=False, force_active=False):
    """One containment check. active: also make A1 when P1 to P4 passed (force_active: even when they failed)."""
    t0, start = time.monotonic(), time.time()
    res = {"utc": utc(start), "epoch": round(start, 3), "activeRequested": bool(active or force_active)}
    try:
        ifs = interfaces()
        n_routes, routes = default_routes()
        best = [best_interface(x) for x in OUTSIDE]
    except OSError as e:
        res.update(passed=False, failures=["a check could not be made: %s" % e], seconds=round(time.monotonic() - t0, 3))
        return res
    fails = decide(ifs, routes, best)
    canaries = None
    if force_active or (active and not fails):
        canaries = [canary(x) for x in CANARY]
        fails = decide(ifs, routes, best, canaries)
    res.update(passed=not fails, failures=fails, interfaces=ifs, routesInTable=n_routes, defaultRoutes=routes,
               routing=best, canary=canaries,
               canaryNote=None if canaries is not None else
               ("not requested" if not active else "not made, because a check that sends nothing failed"),
               seconds=round(time.monotonic() - t0, 3))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--active", action="store_true")
    ap.add_argument("--force-active", action="store_true")
    a = ap.parse_args()
    res = check(a.active, a.force_active)
    res["Tool"] = "ppcr_c6b7d9_p1b_gate.py"
    with open(a.out, "x", encoding="utf-8", newline="\n") as f:
        json.dump(res, f, indent=2)
        f.write("\n")
    print("CONTAINED" if res["passed"] else "NOT_CONTAINED")
    for x in res["failures"]:
        print("  ", x)
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
