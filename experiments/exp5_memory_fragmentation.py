"""Experiment 5: fragmentation across the four fit strategies.

Every strategy gets the identical random workload (fixed seeds, so results
repeat). One request arrives per tick and stays for a random lifetime, so the
offered load does not depend on which strategy is running. Metrics are averaged
over all events after a warm-up, then over all seeds.

    python experiments/exp5_memory_fragmentation.py
"""

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oslab.memory.fragmentation import simulate
from oslab.memory.strategies import LABELS, STRATEGIES

MEMORY, UNIT = 4096, 16
MIN_REQUEST, MAX_REQUEST = 8, 512
TICKS, WARMUP, SEEDS = 1000, 200, range(30)
MEAN_LIFETIME = 10          # about this many requests are wanted at once
METRICS = {"external_pct": "External fragmentation (% of free)",
           "internal": "Internal fragmentation (units)",
           "holes": "Number of holes",
           "failed_pct": "Failed requests (%)"}


def workload(seed, mean_lifetime=MEAN_LIFETIME):
    """Events that do not depend on the strategy."""
    rng = random.Random(seed)
    events, expiring = [], {}
    for tick in range(TICKS):
        events += [{"op": "free", "id": name} for name in expiring.pop(tick, [])]
        name = f"r{tick}"
        events.append({"op": "alloc", "id": name,
                       "size": rng.randint(MIN_REQUEST, MAX_REQUEST)})
        expiring.setdefault(tick + rng.randint(1, 2 * mean_lifetime - 1), []).append(name)
    return events


def run_once(strategy, events):
    r = simulate(events, strategy, size=MEMORY, unit=UNIT)
    steady = r["steps"][WARMUP:]
    mean = lambda key: sum(s[key] for s in steady) / len(steady)
    return {"external_pct": 100 * mean("external_ratio"), "internal": mean("internal"),
            "holes": mean("holes"), "failed_pct": 100 * r["failures"] / r["requests"],
            "external_share": 100 * r["external_failures"] / max(r["failures"], 1)}


def experiment():
    runs = {name: [] for name in STRATEGIES}
    for seed in SEEDS:
        events = workload(seed)
        for name in STRATEGIES:
            runs[name].append(run_once(name, events))
    return {name: {k: sum(x[k] for x in rows) / len(rows) for k in rows[0]}
            for name, rows in runs.items()}


def main():
    results = experiment()
    print(f"{len(SEEDS)} seeds x {TICKS} requests, mean lifetime {MEAN_LIFETIME}, memory {MEMORY}, unit {UNIT}, "
          f"requests {MIN_REQUEST}..{MAX_REQUEST}")
    print(f'{"Strategy":<10} {"External %":>11} {"Internal":>9} {"Holes":>6} '
          f'{"Failed %":>9} {"of which external %":>20}')
    for name, r in results.items():
        print(f'{LABELS[name]:<10} {r["external_pct"]:>11.1f} {r["internal"]:>9.1f} '
              f'{r["holes"]:>6.2f} {r["failed_pct"]:>9.1f} {r["external_share"]:>20.1f}')

    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    for ax, (key, title) in zip(axes.flat, METRICS.items()):
        bars = ax.bar([LABELS[n] for n in results], [r[key] for r in results.values()],
                      color="#0b5ed7")
        ax.bar_label(bars, fmt="%.1f", padding=2)
        ax.set_title(title)
        ax.margins(y=0.15)
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("Experiment 5: same workloads, four placement strategies")
    fig.tight_layout()
    out = os.path.join(ROOT, "experiments", "figures", "exp5_memory_fragmentation.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.savefig(out, dpi=150)
    print("\nsaved", out)


if __name__ == "__main__":
    main()
