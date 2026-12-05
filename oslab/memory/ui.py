"""Streamlit page for the memory module: First, Best, Worst and Next Fit.

Run on its own:
    streamlit run oslab/memory/ui.py
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from oslab.memory.allocator import RESERVED
from oslab.memory.fragmentation import simulate
from oslab.memory.strategies import LABELS

EXAMPLES = {"Allocations and frees": "workload.json", "Textbook holes": "textbook.json"}


def load_example(file_name):
    with open(os.path.join(ROOT, "data", "memory", file_name), encoding="utf-8") as f:
        return json.load(f)


def parse_events(text):
    """Lines of 'alloc ID SIZE' or 'free ID'."""
    events = []
    for number, line in enumerate(text.splitlines(), start=1):
        words = line.split()
        if not words:
            continue
        op = words[0].lower()
        if op == "alloc" and len(words) == 3 and words[2].isdecimal():
            events.append({"op": op, "id": words[1], "size": int(words[2])})
        elif op == "free" and len(words) == 2:
            events.append({"op": op, "id": words[1]})
        else:
            raise ValueError(f"line {number}: use 'alloc ID SIZE' or 'free ID', got {line!r}")
    return events


def layout_figure(layout, total):
    fig, ax = plt.subplots(figsize=(11, 1.6))
    for b in layout:
        if b["owner"] == RESERVED:
            ax.barh(0, b["size"], left=b["start"], color="#495057")
            continue
        free = b["owner"] is None
        ax.barh(0, b["size"], left=b["start"], edgecolor="black",
                color="#e9ecef" if free else "#0b5ed7", hatch="//" if free else None)
        if not free and b["size"] > b["requested"]:
            ax.barh(0, b["size"] - b["requested"], left=b["start"] + b["requested"],
                    color="#fd7e14")
        if b["size"] >= total * 0.04:
            label = f'hole\n{b["size"]}' if free else f'{b["owner"]}\n{b["size"]}'
            ax.text(b["start"] + b["size"] / 2, 0, label, ha="center", va="center", fontsize=8,
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
    ax.set_xlim(0, total)
    ax.set_yticks([])
    ax.set_xlabel("Address")
    fig.tight_layout()
    return fig


def show():
    st.header("Memory Allocation: First, Best, Worst, Next Fit")

    example = st.radio("Example", list(EXAMPLES), horizontal=True, key="memory_example")
    data = load_example(EXAMPLES[example])
    key = f"memory_{EXAMPLES[example]}"
    st.caption(data["description"])

    left, right = st.columns(2)
    if "holes" in data:
        text = left.text_input("Hole sizes", " ".join(map(str, data["holes"])), key=f"{key}_holes")
    else:
        size = left.number_input("Memory size", 1, 1_000_000, data["size"], key=f"{key}_size")
    unit = left.number_input("Allocation unit", 1, 1024, data.get("unit", 1), key=f"{key}_unit",
                             help="Requests round up to a multiple of this")
    script = right.text_area(
        "Events, one per line",
        "\n".join(" ".join(str(v) for v in e.values()) for e in data["events"]),
        height=220, key=f"{key}_events")
    strategy = st.radio("Strategy", list(LABELS), format_func=LABELS.get, horizontal=True,
                        key="memory_strategy")

    try:
        events = parse_events(script)
        if "holes" in data:
            space = {"holes": [int(x) for x in text.replace(",", " ").split()]}
        else:
            space = {"size": int(size)}
        results = {n: simulate(events, n, unit=int(unit), **space) for n in LABELS}
    except ValueError as error:
        st.error(str(error))
        return
    if not events:
        st.warning("Enter at least one event.")
        return

    result = results[strategy]
    count = len(result["steps"])
    number = 1
    if count > 1:
        number = st.slider("After event", 1, count, count, key=f"{key}_step_{count}")
    step = result["steps"][number - 1]
    (st.info if step["ok"] else st.error)(step["event"])

    st.pyplot(layout_figure(step["layout"], result["size"]))
    plt.close("all")
    st.caption("Blue = allocated, orange = internal fragmentation, hatched = hole, "
               "dark = reserved separator between preset holes.")

    for column, (label, value) in zip(st.columns(5), [
            ("Holes", step["holes"]), ("Free", step["free"]),
            ("Largest hole", step["largest_hole"]), ("Internal frag.", step["internal"]),
            ("External frag.", f'{step["external"]} ({100 * step["external_ratio"]:.0f}%)')]):
        column.metric(label, value)

    holes = [{"Start": b["start"], "Size": b["size"]}
             for b in step["layout"] if b["owner"] is None]
    if holes:
        st.dataframe(pd.DataFrame(holes), hide_index=True)
    else:
        st.write("No holes: memory is full.")

    st.subheader("All strategies after the last event")
    st.dataframe(pd.DataFrame([{
        "Strategy": LABELS[n], "Failed": r["failures"],
        "Failed (external)": r["external_failures"], "Holes": r["final"]["holes"],
        "Largest hole": r["final"]["largest_hole"], "Internal": r["final"]["internal"],
        "External": r["final"]["external"]} for n, r in results.items()]), hide_index=True)
    st.caption("External fragmentation = free units outside the largest hole.")


if __name__ == "__main__":
    st.set_page_config(page_title="Memory Allocation", layout="wide")
    show()
