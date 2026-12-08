"""Priority scheduling (preemptive and non-preemptive).

Lower number = higher priority. Non-preemptive runs the chosen process to completion;
preemptive switches as soon as a higher-priority process arrives. Equal priorities are
served in arrival order.
"""

from .engine import run_selection
from .metrics import build_result


def priority(processes, preemptive=False, switch_cost=0):
    """Simulate priority scheduling and return the result dict. The key is the
    process's priority number, so the smallest number (highest priority) goes next."""
    procs, gantt = run_selection(processes, key=lambda p, rem: p["priority"],
                                 preemptive=preemptive, switch_cost=switch_cost)
    name = "PRIO-P" if preemptive else "PRIO-NP"
    return build_result(name, procs, gantt, {"switch_cost": switch_cost})
