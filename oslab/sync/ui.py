"""Streamlit page for synchronization (Dining Philosophers).

Run on its own:
    streamlit run oslab/sync/ui.py
"""

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import pandas as pd
import streamlit as st

from oslab.sync.dining_philosophers import STRATEGIES, dine

STRATEGY_INFO = {
    "unsafe": "Everyone picks up the left fork first. If all of them hold one fork, "
              "each waits forever for the other: a deadlock (circular wait).",
    "ordered": "Everyone picks up the lower-numbered fork first. "
               "This breaks the circular wait, so a deadlock is impossible.",
    "fair": "A monitor hands out both forks at once, and a philosopher never jumps ahead "
            "of a neighbour who has been hungry longer. No deadlock and no starvation.",
}


def show():
    st.header("Dining Philosophers")
    st.write("Each philosopher is a thread and each fork is a lock.")

    left, middle, right = st.columns(3)
    strategy = left.selectbox("Strategy", STRATEGIES, index=2, key="sync_strategy")
    n = middle.number_input("Philosophers", min_value=2, max_value=20, value=5, key="sync_n")
    meals = right.number_input("Meals each", min_value=1, max_value=500, value=50, key="sync_meals")
    st.info(STRATEGY_INFO[strategy])

    if not st.button("Run simulation", key="sync_run"):
        return

    with st.spinner("Running the threads..."):
        result = dine(n=int(n), meals=int(meals), strategy=strategy)
    show_results(result, int(n), int(meals), strategy)


def show_results(result, n, meals, strategy):
    if result.deadlocked:
        st.error("Deadlock detected: every philosopher is holding one fork and waiting for another.")
    else:
        st.success("Finished with no deadlock.")

    first, second, third = st.columns(3)
    first.metric("Meals eaten (shared counter)", result.total_meals)
    second.metric("Meals planned", n * meals)
    if strategy == "fair":
        third.metric("Most neighbour meals during one wait", result.max_bypass)

    st.subheader("Meals per philosopher")
    names = [f"P{i}" for i in range(n)]
    st.bar_chart(pd.DataFrame({"meals": result.meals}, index=names))


if __name__ == "__main__":
    show()