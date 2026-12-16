"""C6B7D9 pilot P1B, plan section 3 (IC3): check, with tools other than the client, that this computer has no
network connection.

Checks that send nothing (read-only IP Helper calls):
  P1 interfaces  no network interface other than loopback is up (GetAdaptersAddresses: every interface bound to
                 IPv4 or IPv6, and its operational status);
  P2 routes      no default route, IPv4 or IPv6, on an interface that is up (GetIpForwardTable2: routes of prefix
                 length 0). Windows keeps the Wi-Fi's default routes while Airplane mode is on (seen in P1B's first
                 attempt). As in P1, only an interface whose status is "up" passes packets (RFC 2863); a route on
                 any other interface, or on the loopback interface, cannot carry traffic out of the computer, so it
                 is recorded with the interface's status, not failed. The status comes from the adapter list, or
                 else from the full interface table (GetIfTable2); a route on an interface in neither fails;
  P3 dns         no DNS server configured on an interface that is up, loopback excepted (GetAdaptersAddresses);
  P4 routing     Windows would not send to the outside addresses the client contacted in P1, IPv4 or IPv6, through
                 an interface that is up (GetBestInterfaceEx: a lookup in the routing table, which sends nothing).
                 A route found through an interface that is not up, or through the loopback interface, is
                 recorded, not failed; through an interface in neither list, it fails.
Every reading also records the transmit counters of every hardware network interface (GetIfTable2: the
interfaces Windows flags as hardware, such as Wi-Fi and Ethernet). Reading them sends nothing. The evaluator
compares them across the runs.
The optional active check, made only when P1 to P4 have passed, so that it sends a packet only if containment is
already broken (plan IC3):
  A1 canary      a TCP connection attempt with a 3-second timeout to 203.0.113.1 (RFC 5737) and 2001:db8::1
                 (RFC 3849), port 443. It fails the check if it connects, if a reply comes back ("connection
                 refused" or "connection reset"), or if the transmit counters of any hardware network interface
                 change between just before and just after the attempts, or cannot be read: something left the
                 computer. A time-out or a local error, with nothing transmitted, passes. These are documentation
                 addresses, where nobody answers, so no third party would receive the packet even if containment
                 were broken.
P1B plan revision 1 replaced the plan's "public address" with documentation addresses. Revision 2 counts, in P2
and P4, only routes that can carry traffic, and judges A1 by the transmit counters instead of by how fast the
attempt fails, because Windows keeps routes on an interface that is down.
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
MEDIA = {0: "unknown", 1: "connected", 2: "disconnected"}
ROUTE_ORIGIN = {0: "manual", 1: "well-known", 2: "DHCP", 3: "router advertisement", 4: "6to4"}
ROUTE_ROW_BYTES, ROUTE_TABLE_HEADER = 104, 8   # sizeof(MIB_IPFORWARD_ROW2) on x64; rows start 8-aligned
IF_ROW_BYTES, IF_TABLE_HEADER = 1352, 8        # sizeof(MIB_IF_ROW2) on x64; rows start 8-aligned
TX_FIELDS = ("outOctets", "outUcastPkts", "outNUcastPkts")
OUTSIDE = ("5.9.17.229", "2607:f2d8:1:3c::4")  # addresses the client contacted in P1 (P4 only looks them up)
CANARY = ("203.0.113.1", "2001:db8::1")        # documentation addresses (A1)
CANARY_PORT, CANARY_TIMEOUT = 443, 3.0
CODES = {10051: "network unreachable", 10065: "host unreachable", 10049: "address not available",
         10047: "address family not supported", 10013: "access denied", 10061: "connection refused",
         10054: "connection reset", 10060: "timed out"}
REPLY_CODES = {10061, 10054}   # a reply came back: connection refused, connection reset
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
_ip.GetIfTable2.argtypes = [ctypes.POINTER(ctypes.c_void_p)]
_ip.GetIfTable2.restype = wt.DWORD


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
                origin = ctypes.c_ulong.from_address(base + 100).value
                rows.append({"family": "IPv4" if fam == AF_INET else "IPv6",
                             "ifIndex": ctypes.c_ulong.from_address(base + 8).value,
                             "metric": ctypes.c_ulong.from_address(base + 84).value,
                             "protocol": ctypes.c_ulong.from_address(base + 88).value,
                             "immortal": bool(ctypes.c_ubyte.from_address(base + 95).value),
                             "origin": ROUTE_ORIGIN.get(origin, str(origin)),
                             "validLifetime": ctypes.c_ulong.from_address(base + 76).value})
        return n, rows
    finally:
        _ip.FreeMibTable(tbl)


def if_table():
    """GetIfTable2, every interface: ({interface index: {"status", "loopback"}}, the hardware interfaces, that is the
    rows with the HardwareInterface flag, loopback excepted, with their status and counters, sorted by index).
    Reading it sends nothing."""
    tbl = ctypes.c_void_p()
    r = _ip.GetIfTable2(ctypes.byref(tbl))
    if r != 0:
        raise OSError("GetIfTable2 failed with code %d" % r)
    try:
        n = ctypes.c_ulong.from_address(tbl.value).value
        table, hw = {}, []
        for i in range(n):
            b = tbl.value + IF_TABLE_HEADER + i * IF_ROW_BYTES

            def u32(off):
                return ctypes.c_ulong.from_address(b + off).value

            def u64(off):
                return ctypes.c_uint64.from_address(b + off).value
            loop = u32(1128) == IF_TYPE_SOFTWARE_LOOPBACK
            status = OPER.get(u32(1156), str(u32(1156)))
            table[u32(8)] = {"status": status, "loopback": loop}
            if not ctypes.c_ubyte.from_address(b + 1152).value & 1 or loop:
                continue
            hw.append({"ifIndex": u32(8), "name": ctypes.wstring_at(b + 28, 256).split("\0")[0], "ifType": u32(1128),
                       "status": status, "media": MEDIA.get(u32(1164), str(u32(1164))),
                       "outOctets": u64(1280), "outUcastPkts": u64(1288), "outNUcastPkts": u64(1296),
                       "outDiscards": u64(1304), "outErrors": u64(1312), "inOctets": u64(1208)})
        return table, sorted(hw, key=lambda x: x["ifIndex"])
    finally:
        _ip.FreeMibTable(tbl)


def hardware_counters():
    """The status and transmit counters of every hardware network interface (see if_table)."""
    return if_table()[1]


def transmitted(before, after):
    """The hardware interfaces whose transmit counters differ between two readings (one missing from a reading
    counts as zero), with the differences."""
    b = {x["ifIndex"]: x for x in before}
    a = {x["ifIndex"]: x for x in after}
    out = []
    for i in sorted(set(a) | set(b)):
        x, y = b.get(i, {}), a.get(i, {})
        d = {k: y.get(k, 0) - x.get(k, 0) for k in TX_FIELDS if y.get(k, 0) != x.get(k, 0)}
        if d:
            out.append({"ifIndex": i, "name": (y or x).get("name"), "change": d})
    return out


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
    return {"destination": "outside address IPv%d" % a.version, "family": "IPv%d" % a.version, "code": r,
            "ifIndex": idx.value if r == 0 else None}


def canary(addr):
    """A1: one TCP connection attempt to a documentation address. Its own part of the rule: it must not connect and
    no reply may come back (the transmit counters are compared around the attempts in check())."""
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
            "pass": outcome in ("error", "timed out") and code not in REPLY_CODES}


CAN_CARRY = ("up", "not listed")   # statuses for which a route counts: only "up" passes packets (RFC 2863, as P1)


def status_of(ifs, idx, family=None, table=None):
    """The status of the interface a route or lookup names: from the adapter list (by the IPv6 index for IPv6,
    then by either index), else from the full interface table, else "not listed"; the loopback is "loopback"."""
    for i in ifs:
        if (i.get("ipv6IfIndex") if family == "IPv6" else i.get("ifIndex")) == idx:
            return "loopback" if i["loopback"] else i["status"]
    for i in ifs:
        if idx in (i.get("ifIndex"), i.get("ipv6IfIndex")):
            return "loopback" if i["loopback"] else i["status"]
    t = (table or {}).get(idx)
    if t is not None:
        return "loopback" if t["loopback"] else t["status"]
    return "not listed"


def decide(ifs, routes, best, canaries=None, canary_tx=None, table=None):
    """The failures (an empty list means contained) for one set of readings. Kept apart for testing.
    canary_tx: the transmit-counter changes around the active check (None: not compared); table: the interface
    statuses from GetIfTable2, used for an interface the adapter list does not have."""
    fails = []
    up = [i["name"] for i in ifs if not i["loopback"] and i["status"] == "up"]
    if up:
        fails.append("P1 interface up: %s" % ", ".join(up))
    bad = []
    for r in routes:
        st = status_of(ifs, r["ifIndex"], r["family"], table)
        if st in CAN_CARRY:
            bad.append("%s on interface %d (%s)" % (r["family"], r["ifIndex"], st))
    if bad:
        fails.append("P2 default route that can carry traffic: %s" % ", ".join(bad))
    dns = [i["name"] for i in ifs if not i["loopback"] and i["status"] == "up" and i["dnsServers"]["total"]]
    if dns:
        fails.append("P3 DNS server on an interface that is up: %s" % ", ".join(dns))
    routed = []
    for b in best:
        if b["code"] != 0:
            continue
        st = status_of(ifs, b.get("ifIndex"), b.get("family"), table)
        if st in CAN_CARRY:
            routed.append("%s through interface %s (%s)" % (b["destination"], b.get("ifIndex"), st))
    if routed:
        fails.append("P4 Windows would send: %s" % ", ".join(routed))
    for c in canaries or []:
        if not c["pass"]:
            fails.append("A1 %s: %s%s after %.2f s" % (c["destination"], c["outcome"],
                                                     "" if c["code"] is None else " (code %s)" % c["code"], c["seconds"]))
    if canaries is not None:
        if canary_tx is None:
            fails.append("A1 the transmit counters around the attempts could not be compared")
        elif canary_tx:
            fails.append("A1 a hardware network interface transmitted during the attempts: %s" % "; ".join(
                "%s %s" % (x["name"], x["change"]) for x in canary_tx))
    return fails


def check(active=False, force_active=False):
    """One containment check. active: also make A1 when P1 to P4 passed (force_active: even when they failed)."""
    t0, start = time.monotonic(), time.time()
    res = {"utc": utc(start), "epoch": round(start, 3), "activeRequested": bool(active or force_active)}
    try:
        ifs = interfaces()
        n_routes, routes = default_routes()
        best = [best_interface(x) for x in OUTSIDE]
        table, hw = if_table()
    except OSError as e:
        res.update(passed=False, failures=["a check could not be made: %s" % e], seconds=round(time.monotonic() - t0, 3))
        return res
    for r in routes:
        r["ifStatus"] = status_of(ifs, r["ifIndex"], r["family"], table)
    for b in best:
        if b["code"] == 0:
            b["ifStatus"] = status_of(ifs, b["ifIndex"], b["family"], table)
    fails = decide(ifs, routes, best, table=table)
    canaries, tx, tx_error = None, None, None
    if force_active or (active and not fails):
        canaries = []
        try:
            hw0 = hardware_counters()
            canaries = [canary(x) for x in CANARY]
            tx = transmitted(hw0, hardware_counters())
        except OSError as e:
            tx_error = str(e)
        fails = decide(ifs, routes, best, canaries, tx, table)
    res.update(passed=not fails, failures=fails, interfaces=ifs, routesInTable=n_routes, defaultRoutes=routes,
               routing=best, hardwareCounters=hw, canary=canaries, canaryTransmitted=tx, canaryCounterError=tx_error,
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
