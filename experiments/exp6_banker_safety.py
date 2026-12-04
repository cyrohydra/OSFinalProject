"""Experiment 6: how do free resources affect Banker's decisions?

For each number of free units per resource type, generates random systems and
measures (a) the share that are safe and (b) for the safe ones, what happens
to one random request. The random seed is fixed, so results repeat.

    python experiments/exp6_banker_safety.py
"""

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from oslab.banker.banker import is_safe, need_matrix, request_resources

PROCESSES, RESOURCES, MAX_DEMAND = 5, 3, 9
FREE_LEVELS = range(0, 11)
TRIALS = 2000
SEED = 42
OUTCOMES = {"safe": "granted", "unsafe": "denied: unsafe", "not_available": "must wait"}


def random_state(rng):
    """Random maximums; each process starts holding at most half of its maximum."""
    maximum = [[rng.randint(0, MAX_DEMAND) for _ in range(RESOURCES)] for _ in range(PROCESSES)]
    allocation = [[rng.randint(0, units // 2) for units in row] for row in maximum]
    return allocation, maximum


def random_request(rng, allocation, maximum):
    """A non-empty request within the remaining need of a random process."""
    need = need_matrix(maximum, allocation)
    process = rng.choice([p for p, row in enumerate(need) if any(row)])
    requested = [0] * RESOURCES
    while not any(requested):
        requested = [rng.randint(0, units) for units in need[process]]
    return process, requested


def measure(free_units):
    """Return (percent of states that are safe, percent of each outcome among safe states)."""
    rng = random.Random(SEED)          # same systems at every level, only free units change
    available = [free_units] * RESOURCES
    safe_states = 0
    counts = dict.fromkeys(OUTCOMES, 0)
    for _ in range(TRIALS):
        allocation, maximum = random_state(rng)
        process, requested = random_request(rng, allocation, maximum)
        if not is_safe(available, allocation, maximum)["safe"]:
            continue
        safe_states += 1
        decision = request_resources(process, requested, available, allocation, maximum)
        counts[decision["reason"]] += 1
    shares = {k: 100 * n / safe_states if safe_states else None for k, n in counts.items()}
    return 100 * safe_states / TRIALS, safe_states, shares


def main():
    results = [measure(level) for level in FREE_LEVELS]

    print("Free  Safe states  " + "".join(f"{name:>16}" for name in OUTCOMES.values()))
    for level, (safe, count, shares) in zip(FREE_LEVELS, results):
        cells = "".join(f"{'-' if v is None else format(v, '.1f') + '%':>16}" for v in shares.values())
        print(f"{level:>4}  {safe:>6.1f}% ({count:>4})" + cells)

    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4))
    levels = list(FREE_LEVELS)
    left.plot(levels, [r[0] for r in results], marker="o")
    left.set_title("Random states that are safe")
    left.set_ylabel("Percent of all states")
    for reason, name in OUTCOMES.items():
        right.plot(levels, [float("nan") if r[2][reason] is None else r[2][reason] for r in results],
                   marker="o", label=name)
    right.set_title("One random request from a safe state")
    right.set_ylabel("Percent of safe states")
    right.legend()
    for ax in (left, right):
        ax.set_xlabel("Free units of each resource")
        ax.set_xticks(levels)
        ax.set_ylim(-3, 103)
        ax.grid(alpha=0.3)

    out = os.path.join(ROOT, "experiments", "figures", "exp6_banker_safety.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print("\nsaved", out)


if __name__ == "__main__":
    main()
