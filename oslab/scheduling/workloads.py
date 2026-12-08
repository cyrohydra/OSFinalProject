"""Reproducible random workloads for experiments and the Streamlit page.

generate(n, seed) mixes short interactive jobs with long CPU-bound ones, which is where
the algorithms differ most. The same seed always gives the same workload.
"""

import random


def generate(n=20, seed=0, mean_gap=4.0, short=(2, 6), long=(15, 30), long_share=0.3,
             priorities=(1, 5)):
    """Return n processes P1..Pn.

    Gaps between arrivals are exponential with mean `mean_gap` (rounded to whole ticks).
    A `long_share` fraction of jobs get a burst from `long`, the rest from `short`
    (both inclusive ranges). Priorities are uniform over `priorities`.
    """
    rng = random.Random(seed)               # private generator: same seed, same workload
    procs, t = [], 0
    for i in range(n):
        if i:
            t += max(0, round(rng.expovariate(1 / mean_gap)))
        lo, hi = long if rng.random() < long_share else short
        procs.append({"pid": f"P{i + 1}", "arrival": t, "burst": rng.randint(lo, hi),
                      "priority": rng.randint(*priorities)})
    return procs
