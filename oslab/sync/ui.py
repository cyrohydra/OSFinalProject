"""Streamlit page for the Dining Philosophers synchronization strategies.

Run on its own:
    streamlit run oslab/sync/ui.py

Or add it to the shared app (oslab/ui/app.py):
    from oslab.sync.ui import show
    show()
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import matplotlib.pyplot as plt
import streamlit as st
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.patches import Patch

from oslab.sync.dining_philosophers import STRATEGIES, dine, timeline


def _timeline_figure(events, n):
    """Draw the timeline helper's state snapshots as a colored event chart."""
    lines = timeline(events, n).splitlines()
    states = [line.split(maxsplit=1)[1] for line in lines]
    values = {".": 0, "h": 1, "E": 2}
    matrix = [[values[state] for state in row] for row in states]

    colors = ListedColormap(["#e5e7eb", "#f4b942", "#2ca25f"])
    norm = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], colors.N)
    fig, ax = plt.subplots(figsize=(10, max(2.5, n * 0.35)))
    ax.imshow(matrix, aspect="auto", interpolation="nearest", cmap=colors, norm=norm)

    width = len(matrix[0])
    ticks = list(range(0, width, 10))
    ax.set_xticks(ticks, [str(tick + 1) for tick in ticks])
    ax.set_yticks(range(n), [f"P{i}" for i in range(n)])
    ax.set_xlabel("Event")
    ax.set_ylabel("Philosopher")
    ax.set_title("State after each event (first 60 events)")
    ax.legend(handles=[
        Patch(color="#e5e7eb", label="Thinking"),
        Patch(color="#f4b942", label="Hungry"),
        Patch(color="#2ca25f", label="Eating"),
    ], loc="upper right", ncols=3, bbox_to_anchor=(1, -0.18), frameon=False)
    fig.tight_layout()
    return fig


def show():
    st.header("Synchronization: Dining Philosophers")
    st.caption("Compare deadlock-avoidance strategies and see how philosopher states change.")

    strategy = st.selectbox("Strategy", STRATEGIES, key="sync_strategy")
    left, right = st.columns(2)
    with left:
        n = st.slider("Philosophers", 2, 10, 5, key="sync_philosophers")
    with right:
        meals = st.slider("Meals per philosopher", 1, 100, 25, key="sync_meals")

    result = dine(n=n, meals=meals, strategy=strategy)
    if result.deadlocked:
        st.error("DEADLOCK detected. Some philosophers could not finish.")
    else:
        st.success("Finished, no deadlock.")

    st.subheader("Meals per philosopher")
    st.dataframe(
        [{"Philosopher": f"P{i}", "Meals": count}
         for i, count in enumerate(result.meals)],
        hide_index=True,
        width="stretch",
    )

    st.subheader("Philosopher timeline")
    st.pyplot(_timeline_figure(result.events, n), clear_figure=True)
    st.caption("Gray = thinking · yellow = hungry · green = eating. Each column is one event.")
