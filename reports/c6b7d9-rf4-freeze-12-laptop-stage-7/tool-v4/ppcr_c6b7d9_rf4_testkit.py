"""C6B7D9 RF4, tool-v4: made-up test data for the tests (TR8). Nothing here is, or comes from, a genuine research input.

A synthetic chain of small archives (20 blocks each by default): every header is invented, linked to its parent, and
hashed with tool-v4's own Keccak-256. From it come the stand-in node's blocks, the expected values, geth's index, the
configuration and the approval records of a test session.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
import ppcr_c6b7d9_rf4_common as C  # noqa: E402
import ppcr_c6b7d9_rf4_lib as L  # noqa: E402

BPA, ARCHIVES, D1 = 20, 10, 99           # archives 0 to 9, blocks 0 to 199; D1 is the end of archive 4
TEST_LIMITS = {
    "blocksPerArchive": BPA, "lastArchive": ARCHIVES - 1, "d1Block": D1,
    "folderBudget": 400 << 20, "folderStop": 360 << 20, "freeFloor": 1, "freeStop": 2,
    "firstRestartReserve": 8 << 20, "laterRestartReserve": 2 << 20, "shutdownAllowance": 2 << 20,
    "workingSetBudget": 4 << 30, "workingSetStop": 3 << 30,
    "availableKeep": 1, "availableStop": 2, "availableCritical": 1, "commitStart": 0.999, "commitStop": 0.9999, "commitCritical": 0.99999,
    "sustainedSeconds": 3, "batterySeconds": 2, "mainsBackSeconds": 2, "mainsWaitSeconds": 12, "memoryWaitSeconds": 5, "missingSeconds": 4, "missingPowerSeconds": 5,
    "sessionSeconds": 60, "totalSeconds": 600, "minSessionSeconds": 20, "reserveSeconds": 20, "phaseDBeforeLimitSeconds": 12,
    "queryStopSeconds": 15, "queryForceSeconds": 20, "startupSeconds": 12, "stallSeconds": 6,
    "gracefulForceSeconds": 6, "criticalForceSeconds": 4, "containmentForceSeconds": 4, "probeSeconds": 6, "probeForceSeconds": 3,
    "recentArchives": 2, "minProjectedGrowth": 1 << 20, "archiveEndSampleSeconds": 5,
    "memoryEvery": 0.5, "gateEvery": 0.5, "diskEvery": 1.0, "cpuEvery": 2.0, "tickEvery": 0.2,
}
PLENTY = {"available": 8 << 30, "physicalTotal": 16 << 30, "commit": 1 << 30, "commitLimit": 16 << 30, "commitShare": 0.0625}


def h32(*parts):
    return "0x" + hashlib.sha256("|".join(map(str, ("rf4 test", ) + parts)).encode()).hexdigest()


def chain(n=BPA * ARCHIVES):
    """{block number: JSON-RPC block} of an invented chain of n blocks."""
    out, parent = {}, "0x" + "00" * 32
    for i in range(n):
        f = {"parentHash": parent, "sha3Uncles": h32("uncles"), "miner": "0x" + h32("miner", i)[2:42], "stateRoot": h32("state", i),
             "transactionsRoot": h32("tx", i), "receiptsRoot": h32("rc", i), "logsBloom": "0x" + "00" * 256, "difficulty": hex(1000 + i),
             "number": hex(i), "gasLimit": hex(5000), "gasUsed": hex(i), "timestamp": hex(1500000000 + 15 * i),
             "extraData": "0x" + ("%04x" % i), "mixHash": h32("mix", i), "nonce": "0x" + "%016x" % i}
        parent = f["hash"] = L.hx(L.header_hash(L.header_fields_from_rpc(f)))
        out[i] = f
    return out


def expected(blocks, geth_from=2):
    ends = []
    for a in range(ARCHIVES):
        b = blocks[C.archive_end(a, TEST_LIMITS)]
        hdr = {k: (L.qty(b[k]) if k in L.INT_FIELDS else b[k].lower()) for k in L.HEADER_FIELDS}
        ends.append({"archive": a, "block": C.archive_end(a, TEST_LIMITS), "hash": b["hash"], "header": hdr,
                     "geth": {"hash": b["hash"], "stateRoot": b["stateRoot"]} if a >= geth_from else None})
    return {"Stage": "synthetic, for tests", "BlocksPerArchive": BPA, "Genesis": {"block": 0, "hash": blocks[0]["hash"]},
            "ArchiveEnds": ends}


def geth_index(seconds=None, growth=None):
    """Made-up geth figures per archive; archive k takes k+1 seconds and grows by 1 MiB unless given."""
    out = {}
    for a in range(ARCHIVES):
        out[str(a)] = {"seconds": (seconds or {}).get(a, float(a + 1)), "growth": (growth or {}).get(a, 1 << 20)}
    return {"Stage": "synthetic, for tests", "archives": out}


def c5i_record(seconds, database):
    """A made-up record in the form of geth's C5I record, for archives 16 to 549; 299 has no import figures, as there.
    seconds, database: functions of the archive."""
    return {"Stage": "synthetic, for tests", "rows": [{"epoch": e, "importMetrics": None if e == 299 else {"seconds": seconds(e)},
                                                       "databaseBytesAfter": database(e)} for e in range(16, 550)]}


def write(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=1)
    return path


class Case:
    """One test RF4 folder: configuration, synthetic data, approvals and a port of its own."""

    def __init__(self, root, port, limits=None, readings=None, gate=None, dummy=None, net="NO_CONNECTION_FOUND", geth=None, clock=None,
                 bundle=False):
        self.root, self.port = root, port
        for d in ("approvals", "sessions", "data-home"):
            os.makedirs(os.path.join(root, d))
        blocks = chain()
        self.blocks, self.exp = blocks, expected(blocks)
        j = lambda *p: os.path.join(root, *p)  # noqa: E731
        write(j("headers.json"), blocks)
        write(j("expected.json"), self.exp)
        write(j("geth.json"), geth or geth_index())
        self.dummy_conf = {"headers": j("headers.json"), "rate": 40, "arenaBytes": 1 << 20, "restartArenas": 5}
        self.dummy_conf.update(dummy or {})
        if bundle:                                             # the stand-in's own "bundled" files, and the list of them
            files, src = {"Program.dll": "the program itself", "Native.dll": "a library", "chainspec/foundation.json": "{}"}, j("bundle-source")
            for n, text in files.items():
                os.makedirs(os.path.dirname(os.path.join(src, n)), exist_ok=True)
                with open(os.path.join(src, n), "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            self.bundle = write(j("bundle.json"), {"Stage": "synthetic, for tests", "Executable": C.sha256_file(sys.executable), "Folder": "dotnet-extract/nethermind/test0bundle0",
                                                   "files": {n: {"bytes": len(t), "sha256": hashlib.sha256(t.encode()).hexdigest()} for n, t in files.items()}})
            self.unpacked = j("dotnet", "nethermind", "test0bundle0")
            self.dummy_conf["unpack"] = src
        write(j("dummy.json"), self.dummy_conf)
        lim = dict(TEST_LIMITS)
        lim.update(limits or {})
        rd = {"memory": [[0, PLENTY]], "power": [[0, {"mains": True, "batteryPercent": 100}]]}
        rd.update(readings or {})
        node = os.path.join(HERE, "ppcr_c6b7d9_rf4_dummy_node.py")
        data = j("data-home", "data")
        base = [node, "--config", "mainnet_archive", "--data-dir", data, "--JsonRpc.Port", str(port)]
        self.cfg = {
            "root": root, "client": sys.executable, "bundleExtractDir": j("dotnet"), "dataDir": data, "rpcUrl": "http://127.0.0.1:%d" % port,
            "sessionsDir": j("sessions"), "approvalsDir": j("approvals"), "ledger": j("ledger.jsonl"), "expected": j("expected.json"),
            "gethIndex": j("geth.json"), "offlineSince": C.utc(), "netwatchKnown": [], "probeArgs": [node],
            "importArgs": base + ["--Era.ImportDirectory", j("archives"), "--Era.From", "{first}", "--Era.To", "{last}"],
            "queryArgs": base, "testLimits": lim, "testReadings": rd, "testGate": gate or {}, "testNetEvents": net, "dryRunSeconds": 2, "testClock": clock}
        if bundle:
            self.cfg["testBundle"] = {"path": self.bundle, "sha256": C.sha256_file(self.bundle)}
        self.config = write(j("config.json"), self.cfg)
        self.env = dict(os.environ, RF4_DUMMY=j("dummy.json"))

    def real_parts(self, parts, limits):
        """For the one test that runs the real watcher, readings and file checks: manifests of the test's own files."""
        j = lambda *p: os.path.join(self.root, *p)  # noqa: E731
        home = os.path.dirname(os.path.abspath(sys.executable))
        what = {"expected": (self.root, ["expected.json", "geth.json"]), "inputs": (self.root, ["headers.json"]),
                "client": (home, os.listdir(home)), "python": (home, os.listdir(home))}
        self.cfg["manifests"] = {}
        for k, (base, names) in what.items():
            files = {n: {"bytes": os.path.getsize(os.path.join(base, n)), "sha256": C.sha256_file(os.path.join(base, n))}
                     for n in names if os.path.isfile(os.path.join(base, n))}
            p = write(j("manifest-%s.json" % k), {"files": files})
            self.cfg["manifests"][k] = {"path": p, "base": base, "sha256": C.sha256_file(p)}
        self.cfg["realParts"], self.cfg["testLimits"] = parts, dict(self.cfg["testLimits"], **limits)
        self.config = write(j("config.json"), self.cfg)

    def approval(self, kind, session=None, **extra):
        rec = {"Type": "C6B7D9 RF4 approval record", "Approval": kind, "Session": session, "PlanSha256": C.PLAN_SHA256,
               "ClarificationsSha256": C.CLARIFICATIONS_SHA256, "ToolSumsSha256": getattr(self, "test_tool_pin", "0" * 64), "ConfigSha256": C.sha256_file(self.config),
               "OwnerWords": "test approval (synthetic)", "GivenUTC": C.utc(), "RecordedUTC": C.utc()}
        rec.update(extra)
        name = "ap6.json" if kind == "AP6" else "%s-%s.json" % (kind.lower(), session or "0")
        i, path = 1, os.path.join(self.root, "approvals", name)
        while os.path.exists(path) and kind != "AP6":
            i += 1
            path = os.path.join(self.root, "approvals", "%s-%d.json" % (name[:-5], i))
        write(path, rec)
        return path, C.sha256_file(path)

    def args(self, mode, approval=None, digest=None, fault=None):
        tool = ["ppcr_c6b7d9_rf4_runner.py"] if fault is None else ["ppcr_c6b7d9_rf4_patched_runner.py", fault]
        a = [sys.executable, "-I", os.path.join(getattr(self, "runner_dir", HERE), tool[0])] + tool[1:] + [mode, "--config", self.config, "--test-mode", "--no-message-box"]
        return a + (["--approval", approval, "--sha256", digest] if approval else ["--tool-sums", "0" * 64])

    def folder(self, name, *rest):
        """The latest folder of that session or check (each attempt's folder carries its start time)."""
        d = os.path.join(self.root, "sessions")
        got = sorted(x for x in os.listdir(d) if x.startswith(name + "-2"))
        return os.path.join(d, got[-1], *rest)

    def session_record(self, name):
        return C.read_json(self.folder(name, "session_record.json"))

    def ledger(self):
        p = os.path.join(self.root, "ledger.jsonl")
        return C.read_jsonl(p) if os.path.exists(p) else []
