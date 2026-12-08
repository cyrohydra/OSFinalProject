"""Shortest Job First (preemptive and non-preemptive).

Non-preemptive SJF picks the ready process with the shortest burst and runs it to
completion. Preemptive SJF (Shortest Remaining Time First) re-checks whenever a process
arrives and switches if the newcomer needs less time than the running process has left.
"""

from .engine import run_selection
from .metrics import build_result


def sjf(processes, preemptive=False, switch_cost=0):
    """Simulate SJF and return the result dict. The key is the remaining burst time;
    for the non-preemptive version that is always the full burst, because a process is
    chosen only before it has started."""
    procs, gantt = run_selection(processes, key=lambda p, rem: rem,
                                 preemptive=preemptive, switch_cost=switch_cost)
    name = "SJF-P" if preemptive else "SJF-NP"
    return build_result(name, procs, gantt, {"switch_cost": switch_cost})


def srtf(processes, switch_cost=0):
    """Preemptive SJF."""
    return sjf(processes, preemptive=True, switch_cost=switch_cost)
