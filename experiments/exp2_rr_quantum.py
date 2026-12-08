"""Experiment 2: Round Robin time quantum sweep.

A small quantum gives fast response but many context switches; a large quantum
cuts switches but turns RR into FCFS. This sweeps the quantum on 30 seeded random
mixes of 20 jobs (same generator as experiment 1), once with free context switches
and once with a switch cost of 0.5 time units, and compares against FCFS.

    python experiments/exp2_rr_quantum.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oslab.scheduling.fcfs import fcfs
from oslab.scheduling.plot import AXIS, GRID, INK, INK_2, SERIES, _style
from oslab.scheduling.round_robin import round_robin
from oslab.scheduling.workloads import generate

SEEDS = range(30)
QUANTA = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 25, 30]
COSTS = [0, 0.5]


def _mean(results, field):
    """Average of one metric over a list of results (one per seed)."""
    return sum(r["metrics"][field] for r in results) / len(results)


def main():
    """Sweep the quantum at each switch cost, print the tables and save the figure."""
    figures = os.path.join(ROOT, "experiments", "figures")
    os.makedirs(figures, exist_ok=True)
    workloads = [generate(n=20, seed=s) for s in SEEDS]

    # table[(switch cost, quantum or "FCFS")] = mean metrics over the 30 workloads
    table = {}
    for cost in COSTS:
        fc = [fcfs(w, switch_cost=cost) for w in workloads]
        table[(cost, "FCFS")] = {f: _mean(fc, f) for f in
                                 ("avg_turnaround", "avg_response", "context_switches",
                                  "cpu_utilization")}
        for q in QUANTA:
            rr = [round_robin(w, quantum=q, switch_cost=cost) for w in workloads]
            table[(cost, q)] = {f: _mean(rr, f) for f in table[(cost, "FCFS")]}

    for cost in COSTS:
        print(f"\nSwitch cost {cost} (mean of {len(SEEDS)} workloads of 20 jobs)")
        print(f'{"Quantum":>8}{"AvgTAT":>9}{"AvgResp":>9}{"Switches":>10}{"CPU busy":>10}')
        for q in QUANTA + ["FCFS"]:
            m = table[(cost, q)]
            print(f'{q:>8}{m["avg_turnaround"]:>9.2f}{m["avg_response"]:>9.2f}'
                  f'{m["context_switches"]:>10.1f}{m["cpu_utilization"]:>9.0%}')
        best = min(QUANTA, key=lambda q: table[(cost, q)]["avg_turnaround"])
        print(f"Lowest average turnaround: quantum {best}")

    # Left panel: times (solid = turnaround, dotted = response). Right panel: switches.
    # Separate panels because the two measures have different units.
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.8))
    styles = {0: ("-", "no switch cost"), 0.5: ("-", "switch cost 0.5")}
    for i, cost in enumerate(COSTS):
        ax1.plot(QUANTA, [table[(cost, q)]["avg_turnaround"] for q in QUANTA],
                 color=SERIES[i], lw=2, marker="o", ms=4, label=f"turnaround, {styles[cost][1]}")
        ax1.plot(QUANTA, [table[(cost, q)]["avg_response"] for q in QUANTA],
                 color=SERIES[i], lw=2, ls=(0, (1, 1.5)), marker="o", ms=4,
                 label=f"response, {styles[cost][1]}")
    fcfs_tat = table[(0, "FCFS")]["avg_turnaround"]
    ax1.axhline(fcfs_tat, color=AXIS, lw=1.2, label="FCFS turnaround (= RR, huge quantum)")
    ax1.set_xlabel("time quantum", color=INK_2, fontsize=8)
    ax1.set_ylabel("time units (mean over jobs and seeds)", color=INK_2, fontsize=8)
    ax1.set_title("Average turnaround and response time", loc="left", fontsize=10, color=INK)
    ax1.grid(color=GRID, linewidth=0.6)
    ax1.set_ylim(bottom=0)
    ax1.legend(frameon=False, fontsize=7.5, labelcolor=INK_2)
    _style(ax1)

    ax2.plot(QUANTA, [table[(0, q)]["context_switches"] for q in QUANTA],
             color=SERIES[0], lw=2, marker="o", ms=4)
    ax2.set_xlabel("time quantum", color=INK_2, fontsize=8)
    ax2.set_ylabel("context switches per workload", color=INK_2, fontsize=8)
    ax2.set_title("Context switches", loc="left", fontsize=10, color=INK)
    ax2.grid(color=GRID, linewidth=0.6)
    ax2.set_ylim(bottom=0)
    _style(ax2)

    fig.suptitle("Experiment 2: Round Robin quantum sweep (20-job random mixes, 30 seeds)",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    out = os.path.join(figures, "exp2_rr_quantum.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("\nsaved", out)


if __name__ == "__main__":
    main()
