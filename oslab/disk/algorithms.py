"""Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.

Every algorithm returns a dict (easy to print, plot, or dump to JSON):
    {"algorithm": str,
     "path":     [head positions, starting with the initial head],
     "total":    total head movement (sum of seek distances),
     "average":  total / number of requests,
     "max_wait": worst-case wait (head movement before the LAST request is served),
     "avg_wait": average wait over all requests,
     "steps":    [{"from", "to", "distance", "moved_so_far", "kind"}, ...]}

"kind" of a step is "request" (a real request is served), "edge" (SCAN / C-SCAN
travel to the disk edge, nothing served) or "jump" (C-SCAN / C-LOOK return jump).

Wait = how far the head has travelled from the start until that request is served.
It is the fairness metric: FCFS/SSTF can leave one request waiting a long time,
SCAN-based algorithms put a bound on it (at most about two sweeps of the disk).

Used by oslab/disk/cli.py:
    python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53
"""


def _result(name, path, n_requests, jumps=(), edges=(), count_jump=True):
    """Build the result dict.

    jumps = path indexes reached by a return jump (C-SCAN / C-LOOK); the jump
            distance is counted only if count_jump.
    edges = path indexes that are not requests (disk edge, or cylinder 0 after a jump).
    """
    total, steps, waits = 0, [], []
    for i in range(1, len(path)):
        distance = abs(path[i] - path[i - 1])
        if i in jumps:
            kind = "jump"
            if not count_jump:
                distance = 0
        elif i in edges:
            kind = "edge"
        else:
            kind = "request"
        total += distance
        steps.append({"from": path[i - 1], "to": path[i], "distance": distance,
                      "moved_so_far": total, "kind": kind})
        if kind == "request" or (kind == "jump" and i not in edges):
            waits.append(total)          # a C-LOOK jump lands ON a request
    avg = total / n_requests if n_requests else 0.0
    return {"algorithm": name, "path": path, "total": total, "average": round(avg, 2),
            "max_wait": max(waits, default=0),
            "avg_wait": round(sum(waits) / len(waits), 2) if waits else 0.0,
            "steps": steps}


def fcfs(requests, head, **_):
    """Serve requests in the order they arrived."""
    return _result("FCFS", [head] + list(requests), len(requests))


def sstf(requests, head, **_):
    """Always serve the pending request closest to the head."""
    pending, path, cur = list(requests), [head], head
    while pending:
        nxt = min(pending, key=lambda r: abs(r - cur))  # ties: first in queue
        pending.remove(nxt)
        path.append(nxt)
        cur = nxt
    return _result("SSTF", path, len(requests))


def _sweep_up(kind, requests, head, end_cyl):
    """Head moving toward higher cylinders.

    Returns (path, jumps, edges): see _result for what jumps and edges mean.
    """
    ahead = sorted(r for r in requests if r >= head)
    behind = sorted(r for r in requests if r < head)
    path, jumps, edges = [head] + ahead, set(), set()

    if kind == "scan":      # go to the disk edge, reverse, serve the rest
        if path[-1] != end_cyl:
            edges.add(len(path))
            path.append(end_cyl)
        path += sorted(behind, reverse=True)
    elif kind == "look":    # go only as far as the last request, reverse
        path += sorted(behind, reverse=True)
    elif kind == "cscan":   # go to the edge, jump to 0, sweep up again
        if path[-1] != end_cyl:
            edges.add(len(path))
            path.append(end_cyl)
        if behind:
            jumps.add(len(path))
            if behind[0] == 0:
                behind = behind[1:]     # the jump lands on a real request at 0
            else:
                edges.add(len(path))    # landing on 0 serves nothing
            path.append(0)
            path += behind
    elif kind == "clook":   # go to last request, jump to lowest, sweep up
        if behind:
            jumps.add(len(path))
            path += behind
    return path, jumps, edges


def _scan_family(kind, label, requests, head, cylinders, direction, count_jump):
    end = cylinders - 1
    if direction == "up":
        path, jumps, edges = _sweep_up(kind, requests, head, end)
    else:  # mirror the disk, run the "up" version, mirror back
        mirrored = [end - r for r in requests]
        path, jumps, edges = _sweep_up(kind, mirrored, end - head, end)
        path = [end - p for p in path]
    return _result(label, path, len(requests), jumps, edges, count_jump)


def scan(requests, head, cylinders=200, direction="up", count_jump=True):
    """Elevator: sweep to the disk edge, then reverse."""
    return _scan_family("scan", "SCAN", requests, head, cylinders, direction, count_jump)


def cscan(requests, head, cylinders=200, direction="up", count_jump=True):
    """Circular SCAN: sweep to the edge, jump back to the other edge, sweep the same way."""
    return _scan_family("cscan", "C-SCAN", requests, head, cylinders, direction, count_jump)


def look(requests, head, cylinders=200, direction="up", count_jump=True):
    """Like SCAN, but reverse at the last request instead of the disk edge."""
    return _scan_family("look", "LOOK", requests, head, cylinders, direction, count_jump)


def clook(requests, head, cylinders=200, direction="up", count_jump=True):
    """Like C-SCAN, but only go as far as the last request and jump to the lowest one."""
    return _scan_family("clook", "C-LOOK", requests, head, cylinders, direction, count_jump)


ALGORITHMS = {"fcfs": fcfs, "sstf": sstf, "scan": scan,
              "cscan": cscan, "look": look, "clook": clook}


def compare(requests, head, cylinders=200, direction="up", count_jump=True):
    """Run the SAME input through every algorithm (fair comparison)."""
    return [fn(requests, head, cylinders=cylinders, direction=direction,
               count_jump=count_jump) for fn in ALGORITHMS.values()]
