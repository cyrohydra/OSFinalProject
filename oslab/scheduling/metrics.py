"""Waiting time, turnaround time, response time, throughput, CPU utilization.

Per process (computed from the Gantt chart):
    completion  = time the process finishes
    turnaround  = completion - arrival
    waiting     = turnaround - burst          (time spent ready but not running)
    response    = first time on the CPU - arrival

For the whole run, measured from the first arrival to the last completion (the span):
    throughput       = processes finished / span
    cpu_utilization  = time spent running processes / span  (idle and switch time excluded)
    context_switches = times the CPU moved from one process to a different one
"""


def _r(x):
    """Round to 2 decimals for display."""
    return round(x, 2)


def per_process(procs, gantt):
    """One row of timing results per process, read off the Gantt chart."""
    first, done = {}, {}                    # pid -> first time on CPU / last time on CPU
    for seg in gantt:
        if seg["kind"] != "run":
            continue
        first.setdefault(seg["pid"], seg["start"])
        done[seg["pid"]] = seg["end"]
    rows = []
    for p in procs:
        completion = done[p["pid"]]
        turnaround = completion - p["arrival"]
        rows.append({"pid": p["pid"], "arrival": p["arrival"], "burst": p["burst"],
                     "priority": p["priority"], "start": first[p["pid"]],
                     "completion": _r(completion), "turnaround": _r(turnaround),
                     "waiting": _r(turnaround - p["burst"]),
                     "response": _r(first[p["pid"]] - p["arrival"])})
    return rows


def summarize(rows, gantt):
    """Averages and whole-run metrics from the per-process rows and the Gantt chart."""
    n = len(rows)
    span = max(r["completion"] for r in rows) - min(r["arrival"] for r in rows)
    busy = sum(s["end"] - s["start"] for s in gantt if s["kind"] == "run")
    # A context switch is any time consecutive CPU segments belong to different processes
    # (an MLFQ process continuing in a lower queue is the same process, not a switch).
    order = [s["pid"] for s in gantt if s["kind"] == "run"]
    switches = sum(1 for a, b in zip(order, order[1:]) if a != b)
    return {"avg_waiting": _r(sum(r["waiting"] for r in rows) / n),
            "avg_turnaround": _r(sum(r["turnaround"] for r in rows) / n),
            "avg_response": _r(sum(r["response"] for r in rows) / n),
            "max_waiting": max(r["waiting"] for r in rows),
            "throughput": round(n / span, 4) if span else 0.0,
            "cpu_utilization": _r(busy / span) if span else 1.0,
            "makespan": _r(max(r["completion"] for r in rows)),
            "context_switches": switches}


def build_result(name, procs, gantt, params=None):
    """The dict every scheduling algorithm returns."""
    rows = per_process(procs, gantt)
    return {"algorithm": name, "params": params or {}, "gantt": gantt,
            "processes": rows, "metrics": summarize(rows, gantt)}
