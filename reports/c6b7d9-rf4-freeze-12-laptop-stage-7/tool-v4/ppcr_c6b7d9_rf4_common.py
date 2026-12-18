"""C6B7D9 RF4, tool-v4: the numbers of plan R4 and its clarifications in one place, and small shared helpers.

The numbers are those of plan R4 (section 10, 11, 4.5, 5) and the clarification record (CL-6 to CL-14). Nothing else
in tool-v4 defines a limit. Test mode may replace them with test values; the evaluator rejects any record made in
test mode. Standard library only.
"""
import hashlib
import json
import os
import re
import sys
import threading
import time

PLAN_SHA256 = "7b6298a60bceaea14e61bc41c8560f81222fec3df612eebb4daf38f073ae40c7"
CLARIFICATIONS_SHA256 = "d17b623f3eeefa8fedde60142bdf31f038fb0f59ece9d231f642cc308bed0ebf"
STAGE = "C6B7D9 RF4 (plan R4 with clarifications CL-6 to CL-14)"
GB, GIB = 10 ** 9, 1 << 30

LIMITS = {
    # disk (section 10, admission checks)
    "folderBudget": 120 * GB, "folderStop": 110 * GB, "freeFloor": 50 * GB, "freeStop": 60 * GB,
    "firstRestartReserve": 25 * GIB, "laterRestartReserve": GIB, "shutdownAllowance": 4 * GIB,
    # memory and commit (section 10, SC3a to SC3c)
    "workingSetBudget": 8 * GB, "workingSetStop": 7 * GB, "availableKeep": GB, "availableStop": 1_500_000_000,
    "availableCritical": 500_000_000, "commitStart": 0.80, "commitStop": 0.90, "commitCritical": 0.95,
    "sustainedSeconds": 30,
    # power (SC12, CL-10) and missing readings (CL-8)
    "batterySeconds": 60, "mainsBackSeconds": 60, "mainsWaitSeconds": 1800, "memoryWaitSeconds": 300,
    "missingSeconds": 30, "missingPowerSeconds": 60,
    # time (section 5, CL-10)
    "sessionSeconds": 24 * 3600, "totalSeconds": 60 * 3600, "minSessionSeconds": 2 * 3600, "reserveSeconds": 45 * 60,
    "phaseDBeforeLimitSeconds": 40 * 60, "queryStopSeconds": 25 * 60, "queryForceSeconds": 30 * 60,
    "startupSeconds": 30 * 60, "stallSeconds": 30 * 60,
    # forced stops (section 11, CL-8)
    "gracefulForceSeconds": 5 * 60, "criticalForceSeconds": 60, "containmentForceSeconds": 30,
    # sessions and the targeting rule (sections 4.4, 4.5, CL-9)
    "maxSessions": 4, "targetShare": 0.85, "recentArchives": 8, "minProjectedGrowth": GIB,
    "archiveEndSampleSeconds": 60,
    # sampling (section 6)
    "memoryEvery": 2.0, "gateEvery": 2.0, "diskEvery": 15.0, "cpuEvery": 60.0, "tickEvery": 1.0,
    # tool-v4's own number: a pause this long in the gate's 2-second loop counts as a sleeping computer (SC9, I-11)
    "sleepGapSeconds": 90.0,
    # client start check (CL-11)
    "probeSeconds": 300, "probeForceSeconds": 30,
    # blocks
    "blocksPerArchive": 8192, "firstArchive": 0, "lastArchive": 234, "d1Block": 1_048_575,
}
LIMIT_NOTES = {"ceilingBlock": (LIMITS["lastArchive"] + 1) * LIMITS["blocksPerArchive"] - 1}


def limits(test=None):
    """R4's limits, or in test mode R4's limits with the test values given in their place."""
    out = dict(LIMITS)
    if test:
        unknown = set(test) - set(out)
        if unknown:
            raise ValueError("unknown test limits: %s" % sorted(unknown))
        out.update(test)
    return out


def ceiling_block(lim):
    return (lim["lastArchive"] + 1) * lim["blocksPerArchive"] - 1


def archive_of(block, lim):
    return block // lim["blocksPerArchive"]


def archive_end(archive, lim):
    return (archive + 1) * lim["blocksPerArchive"] - 1


def utc(t=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def clean_hash(s):
    """A SHA-256 typed by hand: spaces, dashes and case are ignored."""
    h = re.sub(r"[\s-]", "", s or "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", h):
        raise ValueError("not a SHA-256: 64 characters 0-9 and a-f are needed, got %d" % len(h))
    return h


def grouped(h, size=8):
    return " ".join(h[i:i + size] for i in range(0, len(h), size))


HOME = os.path.expanduser("~")
HOME_FORMS = sorted({HOME, HOME.replace("\\", "/"),
                     re.sub(r"^([A-Za-z]):", lambda m: "/" + m.group(1).lower(), HOME.replace("\\", "/"))},
                    key=len, reverse=True)


def redact(x):
    """Replace the user's home folder with <home> in every string, so that records carry no personal path."""
    if isinstance(x, str):
        for form in HOME_FORMS:
            if form:
                x = re.sub(re.escape(form), "<home>", x, flags=re.I)
        return x
    if isinstance(x, (list, tuple)):
        return [redact(v) for v in x]
    if isinstance(x, dict):
        return {redact(k) if isinstance(k, str) else k: redact(v) for k, v in x.items()}
    return x


def write_json(path, obj):
    """Write a new JSON file, never over an existing one."""
    with open(path, "x", encoding="utf-8", newline="\n") as f:
        json.dump(redact(obj), f, indent=2)
        f.write("\n")


def read_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def read_sums(path):
    """{relative path: sha256} from a sha256sum-style file ("<hash>  <path>" or "<hash> *<path>")."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if line.strip():
                h, p = line[:64], line[64:].lstrip(" *")
                out[p] = h
    return out


def check_tool_pins(folder, expected_pin=None):
    """Every file of the tool folder listed in SHA256SUMS.txt checked, and no other Python file beside them."""
    path = os.path.join(folder, "SHA256SUMS.txt")
    res = {"file": "SHA256SUMS.txt", "problems": []}
    if not os.path.isfile(path):
        res["problems"].append("SHA256SUMS.txt is missing")
        return res
    res["sha256"] = sha256_file(path)
    if expected_pin is not None and res["sha256"] != expected_pin:
        res["problems"].append("SHA256SUMS.txt is not the approved one")
    sums = read_sums(path)
    res["files"] = len(sums)
    for p, h in sums.items():
        fp = os.path.join(folder, p)
        if not os.path.isfile(fp):
            res["problems"].append("missing: " + p)
        elif sha256_file(fp) != h:
            res["problems"].append("differs: " + p)
    for f in os.listdir(folder):
        if f.endswith(".py") and f not in sums:
            res["problems"].append("not listed: " + f)
    return res


LAST_CHECK = "the last check before a start"           # how gate.jsonl marks the reading that a start depends on (F8-01)

# What the gate's failures say: that a check could not be made (CL-1), or that it saw a violation (IC5).
UNMADE = ("a check could not be made", "A1 the transmit counters around the attempts could not be compared", "the transmit counters could not be read")
VIOLATIONS = ("P1 interface up", "P2 default route that can carry traffic", "P3 DNS server on an interface that is up", "P4 Windows would send",
              "A1 documentation address", "A1 a hardware network interface transmitted", "transmit counters changed")


def gate_says(failures):
    """"violation": one was observed. "unmade": the check could not be made. "unknown": a text neither list knows, or none at
    all. An unknown failure stops everything, as a violation does, but proves none: NOT_ESTABLISHED until it is explained."""
    if any(f.startswith(VIOLATIONS) for f in failures):
        return "violation"
    return "unmade" if failures and all(f.startswith(UNMADE) for f in failures) else "unknown"


def judge_gate(g, base, transmitted):
    """One gate reading against the first transmit counters (base; None: none yet). Returns (passed, failures, unexplained).
    passed: True; False if a violation was seen; None if the reading could not be made or is not explained. transmitted: the
    gate's own comparison of counters."""
    fails, hw = list(g.get("failures") or []), g.get("hardwareCounters")
    if not g.get("passed") and not fails:
        fails.append("the gate failed without a reason")           # of no known kind
    moved = transmitted(base, hw) if hw is not None and base is not None else []
    if moved:
        fails.append("transmit counters changed: %s" % "; ".join("%s %s" % (x["name"], x["change"]) for x in moved))
    if hw is None:
        fails.append("the transmit counters could not be read")
    says = gate_says(fails) if fails else None
    return {None: True, "violation": False}.get(says), fails, says == "unknown"


class JsonLines:
    """An append-only file of JSON lines, written as they come."""

    def __init__(self, path):
        self.f = open(path, "x", encoding="utf-8", newline="\n")
        self.lock = threading.Lock()                   # the main loop writes some lines between a thread's own

    def write(self, obj):
        line = json.dumps(redact(obj)) + "\n"
        with self.lock:
            self.f.write(line)
            self.f.flush()

    def close(self):
        self.f.close()


def read_jsonl(path):
    """The lines of a record file. A last line that was cut short, as by a power cut, is left out."""
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = [x for x in f.read().split("\n") if x.strip()]
    out = []
    for i, x in enumerate(lines):
        try:
            out.append(json.loads(x))
        except ValueError:
            if i < len(lines) - 1:
                raise
    return out


def python_info():
    return {"version": sys.version.split()[0], "isolated": bool(sys.flags.isolated),
            "executable": redact(sys.executable)}
