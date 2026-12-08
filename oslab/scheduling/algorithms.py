"""Registry of the CPU scheduling algorithms, and compare() to run one workload
through all of them.

Every algorithm returns a dict (see metrics.build_result):
    {"algorithm": "SJF-P",
     "params":    {"quantum": 4, ...},
     "gantt":     [{"pid", "start", "end", "kind"[, "level"]}, ...],
     "processes": [{"pid", "arrival", "burst", "priority", "start", "completion",
                    "turnaround", "waiting", "response"}, ...],
     "metrics":   {"avg_waiting", "avg_turnaround", "avg_response", "max_waiting",
                   "throughput", "cpu_utilization", "makespan", "context_switches"}}
"""

from .fcfs import fcfs
from .mlfq import DEFAULT_QUANTA, mlfq
from .priority import priority
from .round_robin import round_robin
from .sjf import sjf

# Registry key -> function taking (processes, **options). Each wrapper passes on only
# the options its algorithm uses, so compare() can hand every algorithm the same options.
ALGORITHMS = {
    "fcfs": lambda procs, **o: fcfs(procs, switch_cost=o.get("switch_cost", 0)),
    "sjf-np": lambda procs, **o: sjf(procs, False, o.get("switch_cost", 0)),
    "sjf-p": lambda procs, **o: sjf(procs, True, o.get("switch_cost", 0)),
    "prio-np": lambda procs, **o: priority(procs, False, o.get("switch_cost", 0)),
    "prio-p": lambda procs, **o: priority(procs, True, o.get("switch_cost", 0)),
    "rr": lambda procs, **o: round_robin(procs, o.get("quantum", 4), o.get("switch_cost", 0)),
    "mlfq": lambda procs, **o: mlfq(procs, o.get("mlfq_quanta", DEFAULT_QUANTA),
                                    o.get("boost"), o.get("switch_cost", 0)),
}

# One-line explanation per algorithm, shown by the CLI and the Streamlit page.
DESCRIPTIONS = {
    "FCFS": "runs processes in arrival order, each to completion.",
    "SJF-NP": "picks the shortest burst among ready processes and runs it to completion.",
    "SJF-P": "(SRTF) always runs the process with the least time left; arrivals can preempt.",
    "PRIO-NP": "picks the highest priority (lowest number) ready process, runs to completion.",
    "PRIO-P": "always runs the highest priority ready process; arrivals can preempt.",
    "RR": "gives each ready process one time quantum in turn.",
    "MLFQ": "starts processes in the top queue and demotes those that use their full quantum.",
}


def run(name, processes, **options):
    """Run one algorithm by registry key. options: quantum, mlfq_quanta, boost, switch_cost."""
    return ALGORITHMS[name](processes, **options)


def compare(processes, **options):
    """Run the SAME workload through every algorithm (fair comparison)."""
    return [fn(processes, **options) for fn in ALGORITHMS.values()]
