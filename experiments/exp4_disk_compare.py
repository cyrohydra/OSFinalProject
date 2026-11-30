"""Compare disk scheduling movement and waiting behavior.

Runs all six algorithms on the textbook and worst-case fixed queues, then
compares response times on the dynamic starvation workload. Tables are printed
to the terminal and four figures are saved to experiments/figures/.

    python experiments/exp4_disk_compare.py
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oslab.disk import dynamic
from oslab.disk.algorithms import compare


def _read_json(name):
    path = os.path.join(ROOT, "data", "disk", name)
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def _print_fixed_results(name, results):
    print(f"\n{name}")
    print(f'{"Algorithm":<9} {"Movement":>9} {"Avg seek":>9} '
          f'{"Max wait":>9} {"Avg wait":>9}')
    for result in results:
        print(f'{result["algorithm"]:<9} {result["total"]:>9} '
              f'{result["average"]:>9} {result["max_wait"]:>9} '
              f'{result["avg_wait"]:>9}')


def _bar_chart(results, field, title, ylabel, output):
    labels = [r["algorithm"] for r in results]
    values = [r[field] for r in results]
    fig, ax = plt.subplots(figsize=(8, 4))
    bars = ax.bar(labels, values, color="#0b5ed7")
    ax.bar_label(bars, padding=3)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    fig.savefig(output, dpi=150)
    plt.close(fig)
    print("saved", output)


def main():
    figures = os.path.join(ROOT, "experiments", "figures")
    os.makedirs(figures, exist_ok=True)

    fixed = {}
    for filename, label in (("textbook.json", "Textbook queue"),
                            ("worst_case.json", "Worst-case queue")):
        workload = _read_json(filename)
        results = compare(workload["requests"], workload["head"],
                          workload.get("cylinders", 200),
                          workload.get("direction", "up"))
        fixed[label] = results
        _print_fixed_results(label, results)

    _bar_chart(fixed["Textbook queue"], "total",
               "Total head movement: textbook queue", "Cylinders moved",
               os.path.join(figures, "exp4_disk_textbook_movement.png"))
    _bar_chart(fixed["Worst-case queue"], "total",
               "Total head movement: worst-case queue", "Cylinders moved",
               os.path.join(figures, "exp4_disk_worst_case_movement.png"))
    _bar_chart(fixed["Worst-case queue"], "max_wait",
               "Worst request wait: worst-case queue", "Head movement before service",
               os.path.join(figures, "exp4_disk_worst_case_wait.png"))

    stream = _read_json("starvation.json")
    results = dynamic.compare(stream["arrivals"], stream["head"],
                              stream.get("cylinders", 200),
                              stream.get("direction", "up"))
    far_arrival, far_cylinder = stream["arrivals"][0]
    far_responses = []
    print("\nDynamic starvation workload")
    print(f'{"Algorithm":<9} {"Movement":>9} {"Avg response":>13} '
          f'{"Max response":>13} {"Far response":>13}')
    for result in results:
        far_response = next(
            request["response"] for request in result["served"]
            if request["arrival"] == far_arrival
            and request["cylinder"] == far_cylinder
        )
        far_responses.append({"algorithm": result["algorithm"],
                              "far_response": far_response})
        print(f'{result["algorithm"]:<9} {result["total"]:>9} '
              f'{result["avg_response"]:>13} {result["max_response"]:>13} '
              f'{far_response:>13}')

    labels = [r["algorithm"] for r in results]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    axes[0].bar(labels, [r["far_response"] for r in far_responses], color="#dc3545")
    axes[0].set_title(f"Response time for request at cylinder {far_cylinder}")
    axes[0].set_ylabel("Ticks")
    axes[1].bar(labels, [r["max_response"] for r in results], color="#fd7e14")
    axes[1].set_title("Worst response time")
    axes[1].set_ylabel("Ticks")
    for ax in axes:
        ax.tick_params(axis="x", rotation=25)
        ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    output = os.path.join(figures, "exp4_disk_starvation_response.png")
    fig.savefig(output, dpi=150)
    plt.close(fig)
    print("\nsaved", output)


if __name__ == "__main__":
    main()
