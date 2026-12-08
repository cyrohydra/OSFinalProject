"""Multi-Level Feedback Queue.

Rules (queue 0 is the highest priority):
 1. A new process enters queue 0.
 2. The CPU runs the front process of the highest non-empty queue.
 3. Each queue has a time allotment (quantum). A process that uses all of it at one
    level is demoted one level and goes to the back of that queue. Time used is tracked
    across preemptions, so a process can't stay high by giving up the CPU just early.
 4. The bottom queue's quantum may be None, meaning FCFS: run until finished. If it has
    a quantum, the bottom queue is Round Robin.
 5. A process that arrives in queue 0 preempts a process running at a lower level. The
    preempted process goes back to the *front* of its own queue and keeps its remaining
    allotment.
 6. Optional priority boost: every `boost` time units every process moves back to
    queue 0 with a fresh allotment, so long jobs can't starve at the bottom.

Defaults: quanta (4, 8, None), no boost.
"""

from collections import deque

from .engine import EPS, add_segment, by_arrival, dispatch, normalize
from .metrics import build_result

DEFAULT_QUANTA = (4, 8, None)


def mlfq(processes, quanta=DEFAULT_QUANTA, boost=None, switch_cost=0):
    """Simulate MLFQ and return the result dict (see algorithms.py).

    quanta:      time allotment per queue, top queue first; None = FCFS (bottom only)
    boost:       every `boost` time units, move every process back to queue 0 (None = off)
    switch_cost: context-switch overhead charged when the CPU changes process

    Each process row in the result also gets "final_level", the queue it finished in.
    """
    # --- check the parameters ---
    quanta = list(quanta)
    if not quanta:
        raise ValueError("MLFQ needs at least one queue")
    if any(q is None for q in quanta[:-1]):
        raise ValueError("only the bottom queue can be FCFS (quantum None)")
    if any(q is not None and q <= 0 for q in quanta):
        raise ValueError("MLFQ quanta must be positive")
    if boost is not None and boost <= 0:
        raise ValueError("boost period must be positive")

    # --- simulation state ---
    procs = normalize(processes)
    pending, gantt = by_arrival(procs), []  # pending = not arrived yet, in arrival order
    levels = [deque() for _ in quanta]       # levels[0] is the highest-priority queue
    remaining = {p["pid"]: p["burst"] for p in procs}
    used = {p["pid"]: 0 for p in procs}     # allotment used at the current level
    final_level = {}                        # pid -> queue it was in when it finished
    time, last_pid = 0, None                # last_pid = process that last had the CPU
    next_boost = boost if boost else None   # time of the next priority boost
    bottom = len(quanta) - 1

    def admit(t):
        """Move every process that has arrived by time t into the top queue (rule 1)."""
        while pending and pending[0]["arrival"] <= t + EPS:
            p = pending.pop(0)
            levels[0].append(p)

    def do_boost():
        """Rule 6: move every waiting process to queue 0 with a fresh allotment, keeping
        their relative order (higher queues first)."""
        everyone = [p for q in levels for p in q]
        for q in levels:
            q.clear()
        for p in everyone:
            used[p["pid"]] = 0
            levels[0].append(p)

    # Event-driven loop: each pass runs one process until the next thing that could
    # change the decision (quantum used up, job done, arrival that preempts, or a boost).
    while pending or any(levels):
        admit(time)
        if next_boost is not None:          # apply any boost that is due
            while next_boost <= time + EPS:
                do_boost()
                next_boost += boost
        if not any(levels):                 # nothing ready: CPU idles until next arrival
            nxt = pending[0]["arrival"]
            add_segment(gantt, None, time, nxt, kind="idle")
            time, last_pid = nxt, None
            continue

        # Rule 2: take the front process of the highest non-empty queue.
        lvl = next(i for i, q in enumerate(levels) if q)
        p = levels[lvl].popleft()
        pid = p["pid"]
        time = dispatch(gantt, pid, last_pid, time, switch_cost)
        last_pid = pid

        # How long it may run: what is left of its allotment at this level (rule 3),
        # cut short by an arrival (rule 5) or a boost (rule 6).
        q = quanta[lvl]
        run = remaining[pid] if q is None else min(remaining[pid], q - used[pid])
        if lvl > 0 and pending:             # a new arrival will preempt a lower level
            run = min(run, max(pending[0]["arrival"] - time, 0))
        if next_boost is not None:
            run = min(run, max(next_boost - time, 0))
        if run <= EPS:                      # something happened during the switch
            levels[lvl].appendleft(p)
            continue

        add_segment(gantt, pid, time, time + run, level=lvl)
        time += run
        remaining[pid] -= run
        used[pid] += run
        admit(time)

        # Decide where the process goes next.
        if remaining[pid] <= EPS:           # finished
            final_level[pid] = lvl
        elif q is not None and used[pid] >= q - EPS:   # used its whole allotment: demote
            new = min(lvl + 1, bottom)
            used[pid] = 0
            levels[new].append(p)
        else:                               # preempted by an arrival or a boost
            levels[lvl].appendleft(p)

    # Attach each process's final queue to the per-process rows.
    result = build_result("MLFQ", procs, gantt, {"quanta": quanta, "boost": boost,
                                                 "switch_cost": switch_cost})
    for row in result["processes"]:
        row["final_level"] = final_level[row["pid"]]
    return result
