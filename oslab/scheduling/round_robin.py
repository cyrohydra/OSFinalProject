"""Round Robin.

Ready processes wait in a FIFO queue. The front process runs for at most one time
quantum; if it is not finished it goes to the back of the queue. A process that arrives
while another is running joins the queue *before* the preempted process is put back
(the usual textbook convention).
"""

from collections import deque

from .engine import EPS, add_segment, by_arrival, dispatch, normalize
from .metrics import build_result


def round_robin(processes, quantum=4, switch_cost=0):
    """Simulate Round Robin with the given time quantum and return the result dict.

    switch_cost: context-switch overhead charged when the CPU changes process.
    """
    if quantum <= 0:
        raise ValueError("quantum must be positive")
    procs = normalize(processes)
    pending, queue, gantt = by_arrival(procs), deque(), []   # queue = FIFO ready queue
    remaining = {p["pid"]: p["burst"] for p in procs}
    time, last_pid = 0, None

    def admit(t):
        """Append every process that has arrived by time t to the back of the ready queue."""
        while pending and pending[0]["arrival"] <= t + EPS:
            queue.append(pending.pop(0))

    admit(time)
    while queue or pending:
        if not queue:                       # nothing ready: CPU idles until next arrival
            nxt = pending[0]["arrival"]
            add_segment(gantt, None, time, nxt, kind="idle")
            time, last_pid = nxt, None
            admit(time)
            continue
        # Give the front process one quantum (or less, if it finishes sooner).
        p = queue.popleft()
        pid = p["pid"]
        time = dispatch(gantt, pid, last_pid, time, switch_cost)
        admit(time)                         # arrivals during the context switch
        run = min(quantum, remaining[pid])
        add_segment(gantt, pid, time, time + run)
        time += run
        remaining[pid] -= run
        last_pid = pid
        admit(time)                         # arrivals during the slice go first
        if remaining[pid] > EPS:            # not done: back of the queue
            queue.append(p)
    return build_result("RR", procs, gantt, {"quantum": quantum, "switch_cost": switch_cost})
