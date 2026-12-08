"""Shared pieces of the CPU schedulers.

- normalize():      checks the process list and fills in defaults
- add_segment():    appends to a Gantt chart, merging back-to-back pieces of the same run
- run_selection():  the loop behind FCFS, SJF and Priority. Those algorithms differ only in
                    which ready process they pick next and whether a new arrival can
                    interrupt the running one, so each passes a key function and a flag.

A process is a dict: {"pid": "P1", "arrival": 0, "burst": 8, "priority": 3}.
"pid" defaults to P1, P2, ... in input order, "arrival" to 0 and "priority" to 0.
Lower priority numbers mean higher priority (the Silberschatz convention).

A Gantt segment is a dict: {"pid", "start", "end", "kind"} where kind is
"run" (a process on the CPU), "idle" (nothing ready) or "switch" (context-switch
overhead, only when switch_cost > 0). pid is None for idle and switch segments.
MLFQ segments also carry "level".
"""

EPS = 1e-9


def normalize(processes):
    """Validate the input and return a new list of process dicts (with an "index" field
    recording input order, used to break ties). Raises ValueError on bad input."""
    if not processes:
        raise ValueError("need at least one process")
    out, seen = [], set()
    for i, p in enumerate(processes):
        if not isinstance(p, dict) or "burst" not in p:
            raise ValueError(f"process #{i + 1} needs at least a burst time")
        pid = str(p.get("pid", f"P{i + 1}"))
        if pid in seen:
            raise ValueError(f"duplicate process id {pid}")
        seen.add(pid)
        arrival, burst, priority = p.get("arrival", 0), p["burst"], p.get("priority", 0)
        for name, value in (("arrival", arrival), ("burst", burst), ("priority", priority)):
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ValueError(f"{pid}: {name} must be a number")
        if arrival < 0:
            raise ValueError(f"{pid}: arrival time can't be negative")
        if burst <= 0:
            raise ValueError(f"{pid}: burst time must be positive")
        out.append({"pid": pid, "arrival": arrival, "burst": burst,
                    "priority": priority, "index": i})
    return out


def by_arrival(procs):
    """Processes in the order they arrive (input order breaks ties)."""
    return sorted(procs, key=lambda p: (p["arrival"], p["index"]))


def add_segment(gantt, pid, start, end, kind="run", level=None):
    """Append a segment, extending the previous one if it is the same run continuing."""
    if end - start <= EPS:
        return
    if gantt:
        last = gantt[-1]
        if (last["pid"] == pid and last["kind"] == kind and last.get("level") == level
                and abs(last["end"] - start) <= EPS):
            last["end"] = end
            return
    seg = {"pid": pid, "start": start, "end": end, "kind": kind}
    if level is not None:
        seg["level"] = level
    gantt.append(seg)


def dispatch(gantt, pid, last_pid, time, switch_cost):
    """Charge context-switch overhead when the CPU moves to a different process.
    Returns the new time."""
    if switch_cost and last_pid is not None and last_pid != pid:
        add_segment(gantt, None, time, time + switch_cost, kind="switch")
        return time + switch_cost
    return time


def run_selection(processes, key, preemptive, switch_cost=0):
    """Simulate a scheduler that always runs the ready process with the smallest key.

    key(process, remaining_time) -> sortable value.
    preemptive=False: the chosen process runs until it finishes.
    preemptive=True:  the choice is made again whenever a process arrives; the running
                      process keeps the CPU on a tie (no preemption for an equal key).
    Remaining ties go to the earlier arrival, then to input order.

    Returns (procs, gantt) for metrics.build_result.
    """
    procs = normalize(processes)
    pending = by_arrival(procs)            # not arrived yet
    ready, gantt = [], []
    remaining = {p["pid"]: p["burst"] for p in procs}
    time, running, last_pid = 0, None, None

    while pending or ready:
        while pending and pending[0]["arrival"] <= time + EPS:
            ready.append(pending.pop(0))
        if not ready:                      # CPU idle until the next arrival
            nxt = pending[0]["arrival"]
            add_segment(gantt, None, time, nxt, kind="idle")
            time, running, last_pid = nxt, None, None
            continue

        chosen = min(ready, key=lambda p: (key(p, remaining[p["pid"]]),
                                           p["pid"] != running,
                                           p["arrival"], p["index"]))
        pid = chosen["pid"]
        time = dispatch(gantt, pid, last_pid, time, switch_cost)

        run = remaining[pid]
        if preemptive and pending:         # stop at the next arrival and choose again
            run = min(run, max(pending[0]["arrival"] - time, 0))
        if run <= EPS:                     # arrivals during a context switch: choose again
            running = last_pid = pid
            continue
        add_segment(gantt, pid, time, time + run)
        time += run
        remaining[pid] -= run
        last_pid = pid
        if remaining[pid] <= EPS:
            ready.remove(chosen)
            running = None
        else:
            running = pid
    return procs, gantt
