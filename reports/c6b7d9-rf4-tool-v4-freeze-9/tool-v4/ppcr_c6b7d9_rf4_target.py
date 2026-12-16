"""C6B7D9 RF4, tool-v4: the target of a session (plan R4 section 4.5, clarification CL-9).

Until decision point D1 is reached, the target is D1. After it, the targeting rule sets the target from the previous
session's own measurements on this computer, geth's C5I record being used only as ratios. The same inputs always give
the same target: the runner records the inputs and the result, and the evaluator calls choose_target() again.

An interpretation, I-1, where CL-9 is silent: the data folder grows by whole arena files of 1 GiB, so the 8 archives
before the last 8 may show no growth at all. The slowing factor of growth is then taken as 1 (the base growth is
still the larger of the two means), and the record says so.
"""
import ppcr_c6b7d9_rf4_common as C


class Undefined(Exception):
    """The rule cannot be applied; no session starts by itself (CL-9)."""


def mean(xs):
    return sum(xs) / len(xs)


def archive_times(run, lim):
    """{archive: seconds} for the archives the previous import run completed whole, leaving out the first archive end it
    reached, and any whose two ends do not give a time above zero: that is no measurement. run: the import run's record
    (firstBlock, archiveEnds)."""
    ends = {int(k): v["t"] for k, v in run["archiveEnds"].items()}
    order = sorted(ends)
    out = {}
    for prev, cur in zip(order, order[1:]):
        if cur != prev + 1 or cur * lim["blocksPerArchive"] < run["firstBlock"]:
            continue
        if ends[cur] is None or ends[prev] is None or ends[cur] <= ends[prev]:
            continue
        out[cur] = ends[cur] - ends[prev]
    return out


def archive_sizes(run, disk_samples, lim):
    """{archive: allocated bytes at its end}: the first disk sample at or after the archive's end, within 60 s (CL-9).
    disk_samples: [(epoch, allocated bytes)] in time order, successful readings only."""
    out, i = {}, 0
    for k in sorted(int(x) for x in run["archiveEnds"]):
        t = run["archiveEnds"][str(k)]["t"] if str(k) in run["archiveEnds"] else run["archiveEnds"][k]["t"]
        if t is None:
            continue
        while i < len(disk_samples) and disk_samples[i][0] < t:
            i += 1
        if i < len(disk_samples) and disk_samples[i][0] - t <= lim["archiveEndSampleSeconds"]:
            out[k] = disk_samples[i][1]
    return out


def base_and_slowing(values, recent, what):
    """The larger of the two means (the last 8 and all), the slowing factor, and how each came about."""
    vals = [v for _, v in values]
    k = min(recent, len(vals))
    last = mean(vals[-k:])
    base = max(last, mean(vals))
    if len(vals) < 2 * recent:
        return base, 1.0, "1: fewer than %d archives" % (2 * recent)
    before = mean(vals[-2 * recent:-recent])
    if before == 0:
        return base, 1.0, "1 (I-1): no %s in the 8 archives before the last 8" % what
    f = last / before
    return base, max(1.0, f), "last 8 / 8 before = %.4f%s" % (f, "" if f >= 1 else ", so 1")


def heavier(archive, archives, table, what):
    """Geth's value for a coming archive over geth's mean for the last archives used. Negative counts as zero."""
    vals = [table.get(str(a), {}).get(what) for a in archives]
    coming = table.get(str(archive), {}).get(what)
    if coming is None or any(v is None for v in vals):
        raise Undefined("geth's %s is missing for archive %d or one of %s" % (what, archive, archives))
    d = mean(vals)
    if d <= 0:
        raise Undefined("geth's mean %s over archives %s is not positive" % (what, archives))
    return max(0.0, coming) / d


def choose_target(prev_run, disk_samples, geth, lim, limit_seconds, head, folder, free, reserve_d, ap6):
    """Everything the rule used, and its result: {"status": "TARGET" | "NO_ROOM" | "UNDEFINED" | "NEEDS_AP6", ...}.
    prev_run: the previous session's import run; geth: {"16": {"seconds", "growth"}, ...}; limit_seconds: L; head: the
    previous head; folder, free: the data folder's allocated bytes and the free bytes at this session's start."""
    ceiling = C.ceiling_block(lim)
    res = {"head": head, "limitSeconds": limit_seconds, "folder": folder, "free": free, "restartReserveD": reserve_d}
    if head < lim["d1Block"]:
        return dict(res, status="TARGET", by="D1", target=lim["d1Block"])
    if not ap6:
        return dict(res, status="NEEDS_AP6", why="block %d is past decision point D1" % head)
    if head >= ceiling:
        return dict(res, status="NO_ROOM", why="the ceiling block is reached")
    recent = lim["recentArchives"]
    try:
        if prev_run is None:
            raise Undefined("there is no previous import run to measure from")
        times = sorted(archive_times(prev_run, lim).items())
        sizes = archive_sizes(prev_run, disk_samples, lim)
        growths = [(k, max(0, sizes[k] - sizes[k - 1])) for k in sorted(sizes) if k - 1 in sizes
                   and k in dict(times)]
        res.update(archivesWithTimes=len(times), archivesWithGrowth=len(growths))
        if len(times) < 2 or len(growths) < 2:
            raise Undefined("fewer than 2 archives with a time and a growth")
        bt, st, st_how = base_and_slowing(times, recent, "time")
        bg, sg, sg_how = base_and_slowing(growths, recent, "growth")
        last_t = [k for k, _ in times[-min(recent, len(times)):]]
        last_g = [k for k, _ in growths[-min(recent, len(growths)):]]
        res.update(baseSeconds=round(bt, 3), slowing=round(st, 4), slowingHow=st_how, baseGrowth=round(bg),
                   growthSlowing=round(sg, 4), growthSlowingHow=sg_how, recentForTimes=last_t, recentForGrowth=last_g)
        window = lim["targetShare"] * (limit_seconds - lim["reserveSeconds"])
        need = reserve_d + lim["shutdownAllowance"]
        seconds = growth = 0.0
        best, steps = None, []
        for k in range(C.archive_of(head + 1, lim), lim["lastArchive"] + 1):
            ft = heavier(k, last_t, geth, "seconds")
            fg = heavier(k, last_g, geth, "growth")
            seconds += bt * max(st, ft)
            growth += bg * max(sg, fg)
            g = max(growth, lim["minProjectedGrowth"])
            fits = seconds <= window and folder + g + need <= lim["folderStop"] and free - g - need >= lim["freeStop"]
            steps.append([k, round(seconds, 1), round(g), fits])
            if not fits:
                break
            best = k
        res.update(windowSeconds=window, steps=steps)
    except Undefined as e:
        return dict(res, status="UNDEFINED", why=str(e))
    if best is None:
        return dict(res, status="NO_ROOM", why="not even the next archive fits the time and the disk limits")
    return dict(res, status="TARGET", by="targeting rule", target=C.archive_end(best, lim), archive=best)
