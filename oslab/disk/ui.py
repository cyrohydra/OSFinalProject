"""Streamlit page for the disk module: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.

Run on its own:
    streamlit run oslab/disk/ui.py

Or add it to the shared app (oslab/ui/app.py):
    from oslab.disk.ui import show
    show()
"""

import os
import sys

# let Streamlit find the oslab package when this file is run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import streamlit as st

from oslab.disk import dynamic
from oslab.disk.algorithms import ALGORITHMS
from oslab.disk.plot import head_movement_figure, trace_figure

EXAMPLES = {
    "Textbook queue": ("98 183 37 122 14 124 65 67", 53),
    "Worst-case queue": ("190 95 105 90 110 85 115 80 120 75 125 10", 100),
}
LABELS = {"fcfs": "FCFS", "sstf": "SSTF", "scan": "SCAN",
          "cscan": "C-SCAN", "look": "LOOK", "clook": "C-LOOK"}
RULES = {
    "FCFS": "serves requests in the order they arrived.",
    "SSTF": "always serves the pending request closest to the head.",
    "SCAN": "sweeps to the edge of the disk serving requests, then reverses (elevator).",
    "C-SCAN": "sweeps up to the edge, jumps back to cylinder 0, and sweeps up again.",
    "LOOK": "like SCAN, but turns around at the last request instead of the disk edge.",
    "C-LOOK": "like C-SCAN, but only goes as far as the last request and jumps to the lowest one.",
}


def show():
    st.header("Disk Scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK")

    with st.sidebar:
        st.subheader("Settings")
        example = st.radio("Request queue", list(EXAMPLES) + ["Custom"])
        default_text, default_head = EXAMPLES.get(example, EXAMPLES["Textbook queue"])
        text = st.text_input("Cylinder requests (numbers separated by spaces)", default_text,
                             disabled=example != "Custom")
        cylinders = st.number_input("Number of cylinders", 10, 10000, 200, step=10)
        head = st.number_input("Initial head position", 0, int(cylinders) - 1,
                               min(default_head, int(cylinders) - 1))
        direction = st.radio("Initial direction (SCAN family)", ["up", "down"], horizontal=True,
                             help="up = toward higher cylinder numbers")
        count_jump = st.checkbox("Count the C-SCAN / C-LOOK return jump", True,
                                 help="Textbooks differ. Unchecked = the jump back is free.")

    try:
        requests = [int(x) for x in text.replace(",", " ").split()]
    except ValueError:
        st.error("Requests can only contain whole numbers.")
        return
    if not requests:
        st.warning("Enter at least one cylinder request.")
        return
    outside = [r for r in requests if not 0 <= r < cylinders]
    if outside:
        st.error(f"Cylinders must be between 0 and {cylinders - 1}: {outside} are outside.")
        return

    results = [fn(requests, int(head), cylinders=int(cylinders), direction=direction,
                  count_jump=count_jump) for fn in ALGORITHMS.values()]
    by_name = {r["algorithm"]: r for r in results}

    tab_compare, tab_move, tab_steps, tab_starve = st.tabs(
        ["Compare all", "Head movement", "Step by step", "Starvation demo"])

    # --- tab 1: one input, every algorithm ---
    with tab_compare:
        st.caption(f"{len(requests)} requests, head at {head}, {cylinders} cylinders, "
                   f"direction {direction}. Same input for every algorithm.")
        table = pd.DataFrame([{"Algorithm": r["algorithm"],
                               "Total head movement": r["total"],
                               "Average seek distance": r["average"],
                               "Order served": " → ".join(map(str, r["path"]))}
                              for r in results]).set_index("Algorithm")
        st.dataframe(table, width="stretch")
        st.bar_chart(table["Total head movement"], y_label="cylinders moved")
        best = min(results, key=lambda r: r["total"])
        st.success(f'{best["algorithm"]} moved the head the least ({best["total"]} cylinders, '
                   f'{best["average"]} per request). {best["algorithm"]} {RULES[best["algorithm"]]}')
        st.caption("Average seek distance = total head movement ÷ number of requests.")

    # --- tab 2: head movement pictures ---
    with tab_move:
        chosen = st.multiselect("Algorithms to draw", list(by_name), default=list(by_name))
        if chosen:
            st.pyplot(head_movement_figure([by_name[n] for n in chosen], int(cylinders)))
            st.caption("Read top to bottom: each dot is a stop of the head, numbered by cylinder. "
                       "Dotted = trip to the disk edge (no request), dashed = return jump.")

    # --- tab 3: one algorithm, every move ---
    with tab_steps:
        name = st.radio("Algorithm", list(by_name), horizontal=True)
        r = by_name[name]
        st.markdown(f"**{name}** {RULES[name]}")
        kinds = {"request": "serve request", "edge": "go to disk edge", "jump": "return jump"}
        steps = pd.DataFrame([{"Step": i, "From": s["from"], "To": s["to"],
                               "Seek distance": s["distance"],
                               "Total so far": s["moved_so_far"], "What": kinds[s["kind"]]}
                              for i, s in enumerate(r["steps"], start=1)]).set_index("Step")
        st.dataframe(steps, width="stretch")
        c1, c2, c3 = st.columns(3)
        c1.metric("Total head movement", r["total"])
        c2.metric("Average seek distance", r["average"])
        c3.metric("Requests", len(requests))

    # --- tab 4: requests arriving over time ---
    with tab_starve:
        st.markdown(
            "With a fixed queue every request gets served eventually. Starvation needs **new "
            "requests that keep arriving**. Here one request waits at a far cylinder while a "
            "steady stream arrives near the head. The head moves 1 cylinder per tick.")
        c1, c2, c3 = st.columns(3)
        far = c1.slider("Far request at cylinder", 0, int(cylinders) - 1, min(190, int(cylinders) - 1))
        every = c2.slider("A new nearby request every … ticks", 1, 10, 3)
        duration = c3.slider("Stream lasts (ticks)", 100, 1500, 600, step=50)
        band_lo, band_hi = max(0, int(head) - 10), min(int(cylinders) - 1, int(head) + 10)
        arrivals = dynamic.starvation_workload(far, (band_lo, band_hi), every, duration)
        dyn = dynamic.compare(arrivals, int(head), int(cylinders), direction)

        rows = []
        for d in dyn:
            far_wait = next(s["response"] for s in d["served"] if s["cylinder"] == far)
            rows.append({"Algorithm": d["algorithm"], f"Wait for cylinder {far}": far_wait,
                         "Average response": d["avg_response"],
                         "Worst response": d["max_response"], "Head movement": d["total"]})
        st.dataframe(pd.DataFrame(rows).set_index("Algorithm"), width="stretch")
        sstf = next(row for row in rows if row["Algorithm"] == "SSTF")
        scan = next(row for row in rows if row["Algorithm"] == "SCAN")
        st.warning(f"SSTF keeps choosing the nearby requests, so cylinder {far} waits "
                   f"{sstf[f'Wait for cylinder {far}']} ticks. SCAN reaches it in "
                   f"{scan[f'Wait for cylinder {far}']} ticks because every sweep crosses "
                   "the whole disk.")
        st.pyplot(trace_figure(dyn, int(cylinders), highlight=far))
        st.caption(f"Red dotted line = cylinder {far}; red dot = when it was finally served.")


if __name__ == "__main__":
    st.set_page_config(page_title="Disk Scheduling", layout="wide")
    show()
