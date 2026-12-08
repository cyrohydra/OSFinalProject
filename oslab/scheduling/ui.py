"""Streamlit page for the CPU scheduling module: FCFS, SJF, Priority, RR, MLFQ.

Run on its own:
    streamlit run oslab/scheduling/ui.py

Or add it to the shared app (oslab/ui/app.py):
    from oslab.scheduling.ui import show
    show()
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# let Streamlit find the oslab package when this file is run directly
sys.path.insert(0, ROOT)

import pandas as pd
import streamlit as st

from oslab.scheduling.algorithms import ALGORITHMS, DESCRIPTIONS, run
from oslab.scheduling.plot import gantt_figure, metrics_figure
from oslab.scheduling.workloads import generate

DATA_DIR = os.path.join(ROOT, "data", "scheduling")
LABELS = {"fcfs": "FCFS", "sjf-np": "SJF (non-preemptive)", "sjf-p": "SJF (preemptive, SRTF)",
          "prio-np": "Priority (non-preemptive)", "prio-p": "Priority (preemptive)",
          "rr": "Round Robin", "mlfq": "MLFQ"}


def _load(name):
    """Read one of the sample workloads in data/scheduling."""
    with open(os.path.join(DATA_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def _workload_editor(example, seed):
    """Show the chosen workload as an editable table and return the edited processes.
    Rows without a burst time are ignored; empty cells fall back to defaults."""
    if example == "Random mix":
        procs = generate(n=8, seed=int(seed))
        description = f"Random mix of short and long jobs (seed {seed})."
    else:
        data = _load(example)
        procs, description = data["processes"], data.get("description", "")
    frame = pd.DataFrame(procs, columns=["pid", "arrival", "burst", "priority"])
    st.caption(description + " Edit the table to try your own processes "
               "(lower priority number = higher priority).")
    # The key changes with the workload, so switching examples resets the table.
    edited = st.data_editor(frame, num_rows="dynamic", width="stretch",
                            key=f"sched_editor_{example}_{seed}")
    edited = edited.dropna(subset=["burst"])
    return [{"pid": str(r.pid) if pd.notna(r.pid) and str(r.pid) else f"P{i + 1}",
             "arrival": float(r.arrival) if pd.notna(r.arrival) else 0,
             "burst": float(r.burst),
             "priority": int(r.priority) if pd.notna(r.priority) else 0}
            for i, r in enumerate(edited.itertuples())]


def _clean(x):
    """0.0 -> 0, so a whole-number switch cost displays without a decimal."""
    return int(x) if float(x).is_integer() else x


def show():
    """Draw the whole scheduling page (sidebar settings, workload table and three tabs)."""
    st.header("CPU Scheduling: FCFS, SJF, Priority, Round Robin, MLFQ")

    with st.sidebar:
        st.subheader("Scheduling settings")
        quantum = st.number_input("Round Robin quantum", 1, 50, 4, key="sched_quantum")
        levels = st.slider("MLFQ queues", 2, 4, 3, key="sched_levels")
        # One quantum per queue except the bottom one; defaults double each level (4, 8, 16).
        quanta = []
        for i in range(levels - 1):
            quanta.append(st.number_input(f"Queue {i} quantum", 1, 100, 4 * 2 ** i,
                                          key=f"sched_mlfq_q{i}"))
        bottom_rr = st.checkbox("Bottom queue is Round Robin (otherwise FCFS)", False,
                                key="sched_bottom_rr")
        quanta.append(st.number_input(f"Queue {levels - 1} quantum", 1, 100, 16,
                                       key="sched_bottom_q")
                      if bottom_rr else None)
        boost_on = st.checkbox("MLFQ priority boost", False,
                               help="Periodically move every process back to the top queue.",
                               key="sched_boost_on")
        boost = st.number_input("Boost period", 1, 1000, 20, key="sched_boost") if boost_on else None
        switch_cost = st.number_input("Context-switch cost", 0.0, 5.0, 0.0, step=0.5,
                                      help="Overhead added every time the CPU changes process.",
                                      key="sched_switch")

    example = st.radio("Workload", ["textbook.json", "convoy.json", "Random mix"],
                       horizontal=True,
                       format_func=lambda s: s.replace(".json", "").capitalize(),
                       key="sched_workload")
    seed = st.number_input("Seed", 0, 9999, 1, key="sched_seed") if example == "Random mix" else 0
    procs = _workload_editor(example, seed)

    options = {"quantum": quantum, "mlfq_quanta": quanta, "boost": boost,
               "switch_cost": _clean(switch_cost)}
    # Run every algorithm on the same workload; bad input shows an error instead.
    try:
        results = [run(name, procs, **options) for name in ALGORITHMS]
    except ValueError as error:
        st.error(str(error))
        return

    tab_compare, tab_gantt, tab_detail = st.tabs(["Compare all", "Gantt charts", "One algorithm"])

    with tab_compare:
        st.caption("Every algorithm runs on the same workload.")
        table = pd.DataFrame([{
            "Algorithm": r["algorithm"],
            "Avg waiting": r["metrics"]["avg_waiting"],
            "Avg turnaround": r["metrics"]["avg_turnaround"],
            "Avg response": r["metrics"]["avg_response"],
            "Max waiting": r["metrics"]["max_waiting"],
            "Throughput (jobs/unit)": r["metrics"]["throughput"],
            "CPU utilization": f'{r["metrics"]["cpu_utilization"]:.0%}',
            "Context switches": r["metrics"]["context_switches"],
        } for r in results]).set_index("Algorithm")
        st.dataframe(table, width="stretch")
        st.pyplot(metrics_figure(results))
        best = min(results, key=lambda r: r["metrics"]["avg_waiting"])
        fair = min(results, key=lambda r: r["metrics"]["max_waiting"])
        st.markdown(f'Lowest average waiting time: **{best["algorithm"]}** '
                    f'({best["metrics"]["avg_waiting"]}). Lowest worst-case wait: '
                    f'**{fair["algorithm"]}** ({fair["metrics"]["max_waiting"]}).')

    with tab_gantt:
        chosen = st.multiselect("Algorithms", [r["algorithm"] for r in results],
                                default=[r["algorithm"] for r in results], key="sched_gantt_algos")
        shown = [r for r in results if r["algorithm"] in chosen]
        if shown:
            st.pyplot(gantt_figure(shown))
            st.caption("Each process keeps its color in every row. Blank = CPU idle; "
                       "hatched = context switch. MLFQ bars show their queue (Q0 = top).")

    with tab_detail:
        key = st.selectbox("Algorithm", list(ALGORITHMS), format_func=LABELS.get,
                           key="sched_detail_algo")
        r = results[list(ALGORITHMS).index(key)]
        st.markdown(f'**{LABELS[key]}** {DESCRIPTIONS[r["algorithm"]]}')
        st.pyplot(gantt_figure([r]))
        rows = pd.DataFrame(r["processes"]).set_index("pid")
        st.dataframe(rows, width="stretch")
        segs = pd.DataFrame([{"process": s["pid"] or s["kind"], "start": s["start"],
                              "end": s["end"], **({"queue": f'Q{s["level"]}'}
                                                  if "level" in s else {})}
                             for s in r["gantt"]])
        with st.expander("Timeline (every CPU segment)"):
            st.dataframe(segs, width="stretch")


if __name__ == "__main__":
    st.set_page_config(page_title="CPU Scheduling", layout="wide")
    show()
