"""First Come First Served: run processes in arrival order, each to completion."""

from .engine import run_selection
from .metrics import build_result


def fcfs(processes, switch_cost=0):
    """Simulate FCFS and return the result dict. The key is the arrival time, so the
    earliest arrival always goes next, and nothing is ever preempted."""
    procs, gantt = run_selection(processes, key=lambda p, rem: p["arrival"],
                                 preemptive=False, switch_cost=switch_cost)
    return build_result("FCFS", procs, gantt, {"switch_cost": switch_cost})
