"""Experiment 1: every CPU scheduling algorithm on the same workloads.

Workloads:
  - textbook: data/scheduling/textbook.json (4 processes)
  - convoy:   data/scheduling/convoy.json (one long job ahead of short ones)
  - random:   30 seeded random mixes of 20 short and long jobs, averaged

All algorithms get identical input (RR quantum 4, MLFQ quanta 4 8 fcfs, no switch cost).
Prints tables and saves three figures to experiments/figures/.

    python experiments/exp1_scheduling_compare.py
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oslab.scheduling.algorithms import compare
from oslab.scheduling.plot import INK, INK_2, METRIC_SERIES, SERIES, metric_bars, plot_gantt
from oslab.scheduling.workloads import generate

SEEDS = range(30)
OPTIONS = {"quantum": 4, "mlfq_quanta": [4, 8, None]}
FIELDS = ["avg_waiting", "avg_turnaround", "avg_response", "max_waiting",
          "throughput", "context_switches"]


def _read(name):
    """Process list from a file in data/scheduling."""
    with open(os.path.join(ROOT, "data", "scheduling", name), encoding="utf-8") as f:
        return json.load(f)["processes"]


def _averaged(workloads):
    """Run every workload and average each metric per algorithm."""
    runs = [compare(w, **OPTIONS) for w in workloads]
    names = [r["algorithm"] for r in runs[0]]
    return names, {name: {f: round(sum(run[i]["metrics"][f] for run in runs) / len(runs), 2)
                          for f in FIELDS}
                   for i, name in enumerate(names)}


def _print(title, names, metrics):
    """Print one workload's table of averaged metrics."""
    print(f"\n{title}")
    print(f'{"Algorithm":<9}{"AvgWait":>9}{"AvgTAT":>9}{"AvgResp":>9}{"MaxWait":>9}'
          f'{"Thruput":>9}{"Switches":>10}')
    for n in names:
        m = metrics[n]
        print(f'{n:<9}{m["avg_waiting"]:>9}{m["avg_turnaround"]:>9}{m["avg_response"]:>9}'
              f'{m["max_waiting"]:>9}{m["throughput"]:>9}{m["context_switches"]:>10}')


def main():
    """Run all three workloads, print the tables and save the three figures."""
    figures = os.path.join(ROOT, "experiments", "figures")
    os.makedirs(figures, exist_ok=True)

    sets = {"Textbook (4 jobs)": [_read("textbook.json")],
            "Convoy (6 jobs)": [_read("convoy.json")],
            f"Random mix (20 jobs, mean of {len(SEEDS)} seeds)":
                [generate(n=20, seed=s) for s in SEEDS]}
    summary = {}
    for title, workloads in sets.items():
        names, metrics = _averaged(workloads)
        summary[title] = metrics
        _print(title, names, metrics)

    # Figure 1: average times per algorithm, one panel per workload
    fig, axes = plt.subplots(len(sets), 1, figsize=(9, 3.1 * len(sets)))
    for ax, (title, metrics) in zip(axes, summary.items()):
        metric_bars(ax, names, [(label, [metrics[n][key] for n in names])
                                for key, label in METRIC_SERIES])
        ax.set_title(title, loc="left", fontsize=10, color=INK)
    axes[0].legend(loc="lower right", bbox_to_anchor=(1, 1.08), ncol=3, frameon=False,
                   fontsize=8, labelcolor=INK_2)
    fig.suptitle("Experiment 1: average waiting, turnaround and response time",
                 x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    out = os.path.join(figures, "exp1_scheduling_compare.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("\nsaved", out)

    # Figure 2: worst-case wait on the random mix (fairness / starvation)
    random_title = list(summary)[-1]
    fig, ax = plt.subplots(figsize=(9, 3.2))
    metric_bars(ax, names, [("max waiting", [summary[random_title][n]["max_waiting"]
                                             for n in names])])
    for i, n in enumerate(names):
        ax.text(i, summary[random_title][n]["max_waiting"], f'{summary[random_title][n]["max_waiting"]:g}',
                ha="center", va="bottom", fontsize=7.5, color=INK_2)
    ax.set_title(f"Experiment 1: worst waiting time of any job, {random_title.lower()}",
                 loc="left", fontsize=10, color=INK)
    fig.tight_layout()
    out = os.path.join(figures, "exp1_max_wait.png")
    fig.savefig(out, dpi=150)
    plt.close(fig)
    print("saved", out)

    # Figure 3: Gantt charts for the convoy workload
    out = os.path.join(figures, "exp1_gantt_convoy.png")
    plot_gantt(compare(_read("convoy.json"), **OPTIONS), out,
               "Experiment 1: Gantt charts, convoy workload")
    print("saved", out)


if __name__ == "__main__":
    main()
