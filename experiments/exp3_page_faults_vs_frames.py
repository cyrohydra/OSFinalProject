"""Experiment 3: page faults vs. number of frames (incl. Belady's anomaly).

Runs FIFO, LRU and OPT on two reference strings with 1 to 7 frames,
prints the fault counts and saves a chart to experiments/figures/.

    python experiments/exp3_page_faults_vs_frames.py
"""

import os
import sys

# let this script find the oslab package when run from anywhere
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import matplotlib
matplotlib.use("Agg")            # save to a file, no window needed
import matplotlib.pyplot as plt

from oslab.paging import ALGORITHMS

STRINGS = {
    "Textbook string (20 requests)": [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1],
    "Belady string (12 requests)": [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5],
}
FRAME_COUNTS = range(1, 8)


def main():
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    for ax, (name, pages) in zip(axes, STRINGS.items()):
        print(f"\n{name}")
        print("Frames  " + "".join(f"{n:>5}" for n in FRAME_COUNTS))
        for algo_name, algo in ALGORITHMS.items():
            faults = [algo(pages, n)["faults"] for n in FRAME_COUNTS]
            print(f"{algo_name.upper():<8}" + "".join(f"{f:>5}" for f in faults))
            ax.plot(list(FRAME_COUNTS), faults, marker="o", label=algo_name.upper())
        ax.set_title(name)
        ax.set_xlabel("Number of frames")
        ax.set_ylabel("Page faults")
        ax.grid(alpha=0.3)
        ax.legend()

    out = os.path.join(ROOT, "experiments", "figures", "exp3_page_faults_vs_frames.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=150)
    print("\nsaved", out)


if __name__ == "__main__":
    main()
