"""C6B7D9 RF4, tool-v4: the readings of a whole session, phases B to E, and the stop conditions they can raise.

Three threads write every reading, successful or not, to files in the session's folder:
- gate.jsonl      the containment gate (tool-v3's ppcr_c6b7d9_p1b_gate.py, checks that send nothing) every 2 s, and the
                  transmit counters of the hardware network interfaces compared with those read when containment was
                  established. A violation that was seen is a containment failure at once, and nothing clears it (SC1,
                  IC5). A reading that could not be made is tried again 0.25 s later; if that fails too, the evidence is
                  missing (CL-1). A failure of a kind nobody has described stops the node and every later start, but
                  proves no violation (F8-06). This loop also notices a long pause between two passes (SC9);
- memory.jsonl    available memory, commit charge and limit, and, while a node runs, its working set, private bytes,
                  commit and page faults, every 2 s;
- disk.jsonl      the data folder in allocated bytes with its arena files, the free space, the power source, the
                  volume's read and write counters and the processor use, every 15 s; while a node runs also its bytes
                  and operations read and written, and its processor time (every 60 s).

conditions() returns the stop conditions of plan R4 section 11 that hold now (SC1 to SC3c, SC9 and SC12), under CL-8: a
missing reading never counts as a good one, and every sample beyond a budget is kept as a breach of that budget.
"""
import os
import threading
import time

import ppcr_c6b7d9_rf4_common as C
import ppcr_c6b7d9_rf4_sysread as S

BUDGETS = ("folderBudget", "freeFloor", "workingSetBudget", "availableKeep")
LAST_CHECK = C.LAST_CHECK


class Monitor:
    def __init__(self, out_dir, data_dir, lim, gate, transmitted, base_counters, test_readings=None):
        """gate: a function returning one gate reading; transmitted(before, after): the gate's counter comparison;
        base_counters: the counters when containment was established; test_readings: stand-ins for tests only."""
        self.lim, self.data_dir, self.gate, self.transmitted, self.base = lim, data_dir, gate, transmitted, base_counters
        self.test = test_readings or {}
        self.files = {n: C.JsonLines(os.path.join(out_dir, n + ".jsonl")) for n in ("gate", "memory", "disk")}
        self.events = C.JsonLines(os.path.join(out_dir, "events.jsonl"))
        self.lock = threading.RLock()
        self.stopped = threading.Event()
        self.node = None                # (process handle, name) while a node runs
        self.breach, self.on_breach = None, None
        self.unexplained = None          # the first gate failure of an unknown kind
        self.ok = {}                    # series -> (epoch of the last successful reading, reading)
        self.since = {}                 # condition -> epoch since which it has held without a break
        self.critical = {"available": 0, "commit": 0}
        self.breaches = []
        self.last_on_battery = None      # the last reading that showed battery power, in this session
        self.paused, self.last_pass = None, None     # the first long pause of the gate's loop (SC9); its last pass
        self.failing = {}                # series -> epoch of the first failed scheduled reading since the last good one (CL-8)
        self.node_since = None           # when the node that runs now was attached
        self.t0 = self.test_t0 = time.time()           # test_t0: from when the tests' stand-in readings are timed
        self.last_cpu = 0.0
        self.disk = None if "disk" in self.test else S.DiskCounters(data_dir)
        self.system = None
        self.threads = [threading.Thread(target=f, name=n, daemon=True) for n, f in (
            ("gate", self._gate_loop), ("memory", self._memory_loop), ("disk", self._disk_loop))]

    def start(self):
        for t in self.threads:
            t.start()

    def stop(self):
        self.stopped.set()
        for t in self.threads:
            t.join(timeout=30)
        for f in self.files.values():
            f.close()

    def event(self, kind, **detail):
        with self.lock:
            self.events.write(dict({"epoch": round(time.time(), 3), "utc": C.utc(), "event": kind}, **detail))

    def attach(self, handle, name):
        with self.lock:
            self.node, self.node_since = (handle, name), time.time()
            self.critical = {"available": 0, "commit": 0}
            self._forget_node()

    def detach(self):
        with self.lock:
            self.node = None
            self._forget_node()

    def _forget_node(self):
        """No reading of one node may stand for the next."""
        self.ok.pop("node", None)
        self.failing.pop("node", None)
        self.since.pop("workingSet", None)

    # ------------------------------------------------------------------------------------------- loops

    def _wait(self, started, every):
        self.stopped.wait(max(0.0, every - (time.monotonic() - started)))

    def _gate_once(self):
        g = self.gate()
        hw = g.get("hardwareCounters")
        moved = self.transmitted(self.base, hw) if hw is not None and self.base is not None else []
        rec = {"epoch": g.get("epoch") or round(time.time(), 3), "passed": True, "failures": list(g.get("failures") or [])}
        if not g.get("passed") and not rec["failures"]:
            rec["failures"].append("the gate failed without a reason")
        if moved:
            rec["failures"].append("transmit counters changed: %s" % "; ".join("%s %s" % (x["name"], x["change"]) for x in moved))
        if hw is None and self.base is not None:
            rec["failures"].append("the transmit counters could not be read")
        rec["counters"] = None if hw is None else [[x["ifIndex"], x["outOctets"], x["outUcastPkts"], x["outNUcastPkts"]] for x in hw]
        says = C.gate_says(rec["failures"]) if rec["failures"] else None
        rec["passed"] = {None: True, "violation": False}.get(says)
        if says == "unknown":
            rec["unexplained"] = True
        return rec["passed"], rec

    def _gate_reading(self):
        try:
            return self._gate_once()
        except Exception as e:          # a gate reading that cannot be made is missing evidence (CL-1), not a pass
            return None, {"epoch": round(time.time(), 3), "passed": None, "failures": [], "error": repr(e)}

    def _note_pause(self, now):
        """SC9. Asked by the gate's loop and by conditions(), whichever runs first afterwards. A pause is not proof of sleep:
        Windows' own log, read in phase E, can support that."""
        with self.lock:
            if self.last_pass is not None and now - self.last_pass > self.lim["sleepGapSeconds"] and self.paused is None:
                self.paused = {"fromEpoch": round(self.last_pass, 3), "toEpoch": round(now, 3)}
                self.event("paused", **self.paused)

    def _gate_judged(self, note=None):
        """One gate reading, written down and judged (I-3). Returns True, False for a violation, or None if it could not be made."""
        ok, rec = self._gate_reading()
        if note:
            rec["note"] = note
        callback = None
        if ok is False:
            rec["breach"] = True
        self.files["gate"].write(rec)
        with self.lock:
            if ok:
                self.ok["gate"] = (rec["epoch"], rec)
            elif ok is False and self.breach is None:
                self.breach = {"epoch": rec["epoch"], "utc": C.utc(rec["epoch"]), "failures": rec["failures"]}
                callback = self.on_breach or (lambda: None)
            elif rec.get("unexplained") and self.unexplained is None:
                self.unexplained = {"epoch": rec["epoch"], "utc": C.utc(rec["epoch"]), "failures": rec["failures"]}
                self.event("gateFailureUnexplained", failures=rec["failures"])
        if callback is not None:
            self.event("containmentBreach", failures=rec["failures"])
            callback()
        return ok

    def gate_now(self):
        """The gate for the last check before a start (F8-01), in the same record. Only True lets a program run. A reading that
        could not be made is tried once more; None then means that there is no such reading."""
        ok = self._gate_judged(LAST_CHECK)
        if ok is None and self.unexplained is None:
            time.sleep(0.25)
            ok = self._gate_judged(LAST_CHECK + ", again after one that could not be made")
        return ok if self.unexplained is None else None

    def power_now(self):
        """The power source at this moment, for the same check."""
        p, err = self._read("power", S.power)
        self._note_power(p, time.time())
        return p

    def memory_now(self):
        """The computer's memory and commit charge at this moment, for the same check, also recorded. None: not read."""
        t = time.time()
        mem, err = self._read("memory", S.memory)
        rec = {"epoch": round(t, 3), "memory": mem, "reason": LAST_CHECK}
        if err:
            rec["memoryError"] = err
        with self.lock:
            if mem is not None:
                self.ok["memory"] = (t, mem)
        self.files["memory"].write(rec)
        return mem

    def _gate_loop(self):
        while not self.stopped.is_set():
            m, now = time.monotonic(), time.time()
            self._note_pause(now)
            self.last_pass = now
            known = self.breach is not None
            ok = self._gate_judged()
            if ok is None:
                time.sleep(0.25)
                self._gate_judged("again, 0.25 s after a reading that could not be made")
            elif ok is False and not known:
                time.sleep(0.25)
                self._gate_judged("again, for the record only: nothing clears a violation")
            self._wait(m, self.lim["gateEvery"])

    def _scheduled(self, series, good, t):
        """Note the first failed scheduled reading of a series, and when it came back (CL-8)."""
        with self.lock:
            if good:
                if self.failing.pop(series, None) is not None:
                    self.event("readingsBack", series=series)
            elif series not in self.failing:
                self.failing[series] = t
                self.event("readingsFailing", series=series, firstFailed=round(t, 3))

    def unread_for(self, series, now):
        """For how long a series' scheduled readings have failed: since the first one that did, or, if not even a failure came
        back, since the next one was due."""
        every = self.lim["diskEvery" if series == "disk" else "memoryEvery"]
        with self.lock:
            first, last = self.failing.get(series), self.ok.get(series, (None, None))[0]
            begun = self.node_since if series == "node" else self.t0
        return max(0.0, now - (first if first is not None else (begun if last is None else last) + every))

    def _read(self, name, fn):
        """One reading through its stand-in (tests) or fn; a failure becomes a record with an error."""
        try:
            stand_in = self.test.get(name)
            return (stand_in(0.0 if self.test_t0 is None else time.time() - self.test_t0) if stand_in else fn()), None
        except Exception as e:
            return None, (repr(e) if not isinstance(e, S.ReadingError) else str(e))

    def _memory_loop(self):
        lim = self.lim
        while not self.stopped.is_set():
            m, t = time.monotonic(), time.time()
            mem, err = self._read("memory", S.memory)
            rec = {"epoch": round(t, 3), "memory": mem}
            if err:
                rec["memoryError"] = err
            with self.lock:
                node = self.node
            if node:
                p, err = self._read("process", lambda: S.process(node[0]))
                rec["node"] = p
                if err:
                    rec["nodeError"] = err
            with self.lock:
                if mem is not None:
                    self.ok["memory"] = (t, mem)
                    self._hold("available", mem["available"] < lim["availableStop"], t)
                    self._hold("commit", mem["commitShare"] > lim["commitStop"], t)
                    self.critical["available"] = self.critical["available"] + 1 if mem["available"] < lim["availableCritical"] else 0
                    self.critical["commit"] = self.critical["commit"] + 1 if mem["commitShare"] > lim["commitCritical"] else 0
                    self._budget("availableKeep", mem["available"], mem["available"] < lim["availableKeep"], t)
                if node and self.node == node:
                    self._scheduled("node", rec.get("node") is not None, t)
                if node and rec.get("node") is not None and self.node == node:
                    self.ok["node"] = (t, rec["node"])
                    self._hold("workingSet", rec["node"]["workingSet"] >= lim["workingSetStop"], t)
                    self._budget("workingSetBudget", rec["node"]["workingSet"], rec["node"]["workingSet"] > lim["workingSetBudget"], t)
            self.files["memory"].write(rec)
            self._wait(m, lim["memoryEvery"])

    def forget(self, series):
        """A reading that failed at a start's last check: an earlier good one no longer counts for the next admission."""
        with self.lock:
            self.ok.pop(series, None)

    def read_disk_now(self, reason="admission check"):
        """One fresh disk reading for an admission check, also recorded."""
        t = time.time()
        rec = {"epoch": round(t, 3), "reason": reason}
        for key, fn in (("folder", lambda: S.folder(self.data_dir)), ("free", lambda: S.free_bytes(self.data_dir))):
            rec[key], err = self._read(key, fn)
            if err:
                rec[key + "Error"] = err
        self._note_disk(rec, t)
        self.files["disk"].write(rec)
        return rec

    def _note_disk(self, rec, t):
        lim = self.lim
        with self.lock:
            if rec.get("folder") is not None and rec.get("free") is not None:
                self.ok["disk"] = (t, {"folder": rec["folder"], "free": rec["free"]})
                self._budget("folderBudget", rec["folder"]["allocated"], rec["folder"]["allocated"] > lim["folderBudget"], t)
                self._budget("freeFloor", rec["free"], rec["free"] < lim["freeFloor"], t)

    def _disk_loop(self):
        lim = self.lim
        while not self.stopped.is_set():
            m, t = time.monotonic(), time.time()
            rec = {"epoch": round(t, 3)}
            for key, fn in (("folder", lambda: S.folder(self.data_dir)), ("free", lambda: S.free_bytes(self.data_dir)),
                            ("power", S.power), ("disk", lambda: self.disk.read()), ("cpu", self._cpu)):
                rec[key], err = self._read(key, fn)
                if err:
                    rec[key + "Error"] = err
            with self.lock:
                node = self.node
            if node:
                rec["nodeIo"], err = self._read("nodeIo", lambda: S.process_io(node[0]))
                if err:
                    rec["nodeIoError"] = err
                if t - self.last_cpu >= lim["cpuEvery"]:
                    self.last_cpu = t
                    rec["nodeCpu"], err = self._read("nodeCpu", lambda: S.process_cpu(node[0]))
            self._note_disk(rec, t)
            self._scheduled("disk", rec.get("folder") is not None and rec.get("free") is not None, t)
            self._note_power(rec["power"], t)
            self.files["disk"].write(rec)
            self._wait(m, lim["diskEvery"])

    def _note_power(self, power, t):
        with self.lock:
            if power is not None:
                self.ok["power"] = (t, power)
                self._hold("battery", not power["mains"], t)
                if power["mains"]:
                    self.since.setdefault("mains", t)
                else:
                    self.since.pop("mains", None)
                    self.last_on_battery = t

    def _cpu(self):
        idle, busy = S.system_times()
        prev, self.system = self.system, (idle, busy)
        if prev is None:
            return {"share": None}
        d = (idle - prev[0]) + (busy - prev[1])
        return {"share": round((busy - prev[1]) / d, 4) if d > 0 else None}

    # ---------------------------------------------------------------------------------------- conditions

    def _hold(self, name, holds, t):
        if holds:
            self.since.setdefault(name, t)
        else:
            self.since.pop(name, None)

    def _budget(self, name, value, beyond, t):
        if beyond:
            self.breaches.append({"epoch": round(t, 3), "utc": C.utc(t), "budget": name, "limit": self.lim[name], "value": value})
            self.events.write({"epoch": round(t, 3), "utc": C.utc(t), "event": "budgetBreach", "budget": name, "value": value})

    def latest(self, series):
        with self.lock:
            return self.ok.get(series, (None, None))

    def held(self, name, now):
        with self.lock:
            s = self.since.get(name)
        return 0.0 if s is None else now - s

    def missing(self, series, now):
        t = self.latest(series)[0]
        return now - (self.t0 if t is None else t)

    def mains_steady(self, now):
        """Mains power without a break for the time plan R4 asks, by the 15-second readings."""
        t, p = self.latest("power")
        return p is not None and p["mains"] and now - t <= 3 * self.lim["diskEvery"] \
            and self.held("mains", now) >= self.lim["mainsBackSeconds"]

    def admission(self, reserve, disk_rec, now):
        """Plan R4's admission checks for a node start. Returns (admitted, details)."""
        lim, why = self.lim, []
        folder = (disk_rec.get("folder") or {}).get("allocated")
        free = disk_rec.get("free")
        need = reserve + lim["shutdownAllowance"]
        if folder is None or free is None:
            why.append("the data folder or free space could not be read")
        else:
            if folder + need > lim["folderStop"]:
                why.append("data folder %d + %d is more than %d bytes" % (folder, need, lim["folderStop"]))
            if free - need < lim["freeStop"]:
                why.append("free space %d - %d is less than %d bytes" % (free, need, lim["freeStop"]))
        disk_why = list(why)
        t, mem = self.latest("memory")
        if mem is None or now - t > 5 * lim["memoryEvery"]:
            why.append("no current memory and commit reading")
        else:
            if mem["available"] < lim["availableStop"]:
                why.append("available memory %d is less than %d bytes" % (mem["available"], lim["availableStop"]))
            if mem["commitShare"] > lim["commitStart"]:
                why.append("commit charge at %.1f%% of its limit is more than %.0f%%" % (100 * mem["commitShare"], 100 * lim["commitStart"]))
        t, pw = self.latest("power")
        if pw is None or now - t > 3 * lim["diskEvery"]:
            why.append("no current reading of the power source")
        elif not pw["mains"]:
            why.append("on battery power")
        return not why, {"folder": folder, "free": free, "reserve": reserve, "shutdownAllowance": lim["shutdownAllowance"],
                         "memory": mem, "problems": why, "diskProblems": disk_why}

    def conditions(self, now, next_reserve=None):
        """The stop conditions that hold now: [{"id", "why", "force"}]. next_reserve: while an import runs, the restart
        reserve of the query-only run that follows it, so that phase D's room is kept free (SC2)."""
        lim, out = self.lim, []

        def add(i, why, force):
            out.append({"id": i, "why": why, "force": force})

        if self.breach:
            add("SC1", "containment: %s" % "; ".join(self.breach["failures"])[:300], lim["containmentForceSeconds"])
        if self.unexplained:                             # it may be a violation, so a violation's shorter limit applies (F8-06)
            add("CL-1", "a gate failure that is not explained: %s" % "; ".join(self.unexplained["failures"])[:300], lim["containmentForceSeconds"])
        if self.missing("gate", now) > lim["missingSeconds"]:
            add("CL-1", "no gate reading for %d s: containment is not established for that time" % lim["missingSeconds"],
                lim["gracefulForceSeconds"])
        self._note_pause(now)
        if self.paused:
            add("SC9", "the readings paused for %d s: the computer slept, or was held up" % (self.paused["toEpoch"] - self.paused["fromEpoch"]), lim["gracefulForceSeconds"])
        with self.lock:
            crit = dict(self.critical)
            disk = self.ok.get("disk", (None, None))[1]
        if crit["available"] >= 2:
            add("SC3c", "available memory below %d bytes at two samples in a row" % lim["availableCritical"], lim["criticalForceSeconds"])
        if crit["commit"] >= 2:
            add("SC3c", "commit charge above %.0f%% of its limit at two samples in a row" % (100 * lim["commitCritical"]), lim["criticalForceSeconds"])
        for name, what in (("available", "available memory below %d bytes" % lim["availableStop"]),
                           ("commit", "commit charge above %.0f%% of its limit" % (100 * lim["commitStop"]))):
            if self.held(name, now) >= lim["sustainedSeconds"]:
                add("SC3b", "%s for %d s" % (what, lim["sustainedSeconds"]), lim["gracefulForceSeconds"])
        if self.missing("memory", now) > lim["missingSeconds"]:
            add("SC3b", "no memory and commit reading for %d s" % lim["missingSeconds"], lim["gracefulForceSeconds"])
        if self.held("workingSet", now) > 0 or (self.latest("node")[1] or {}).get("workingSet", 0) >= lim["workingSetStop"] and self.node:
            add("SC3a", "the node's working set reached %d bytes" % lim["workingSetStop"], lim["gracefulForceSeconds"])
        if self.node and self.unread_for("node", now) >= lim["missingSeconds"]:
            add("SC3a", "the node's memory could not be read for %d s" % lim["missingSeconds"], lim["gracefulForceSeconds"])
        if disk is not None:
            a, f = disk["folder"]["allocated"], disk["free"]
            if a >= lim["folderStop"]:
                add("SC2", "data folder at %d bytes" % a, lim["gracefulForceSeconds"])
            if f < lim["freeStop"]:
                add("SC2", "free space at %d bytes" % f, lim["gracefulForceSeconds"])
            if next_reserve is not None:
                need = next_reserve + lim["shutdownAllowance"]
                if a + need > lim["folderStop"] or f - need < lim["freeStop"]:
                    add("SC2", "phase D's room would no longer fit (data folder %d, free %d, reserve %d)" % (a, f, need),
                        lim["gracefulForceSeconds"])
        if self.unread_for("disk", now) >= lim["missingSeconds"]:
            add("SC2", "the disk readings have failed for %d s" % lim["missingSeconds"], lim["gracefulForceSeconds"])
        if self.held("battery", now) >= lim["batterySeconds"]:
            add("SC12", "on battery for %d s" % lim["batterySeconds"], lim["gracefulForceSeconds"])
        if self.missing("power", now) > lim["missingPowerSeconds"]:
            add("SC12", "the power source could not be read for %d s" % lim["missingPowerSeconds"], lim["gracefulForceSeconds"])
        return out
