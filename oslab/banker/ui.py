"""Streamlit page for the Banker's algorithm.

Run on its own:
    streamlit run oslab/banker/ui.py

Or add it to the shared app (oslab/ui/app.py):
    from oslab.banker.ui import show
    show()
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

import pandas as pd
import streamlit as st

from oslab.banker.banker import is_safe, need_matrix, request_resources, validate_state

EXAMPLES = {"Request that is granted": "safe_request.json",
            "Request that is denied": "unsafe_request.json"}


def load_example(file_name):
    with open(os.path.join(ROOT, "data", "banker", file_name), encoding="utf-8") as f:
        return json.load(f)


def process_names(count):
    return [f"P{i}" for i in range(count)]


def edit_matrix(title, rows, labels, index, key):
    """Show an editable table and return it as a list of lists."""
    st.markdown(f"**{title}**")
    frame = pd.DataFrame(rows, columns=labels, index=index)
    edited = st.data_editor(frame, key=key)
    return [[to_units(value) for value in row] for row in edited.values.tolist()]


def to_units(value):
    """Convert a table cell to int; empty or fractional cells are left for validation."""
    if pd.isna(value):
        return None
    return int(value) if value == int(value) else value


def show_steps(available, allocation, maximum, result, key):
    """Walk through the safety check one finished process at a time."""
    st.subheader("Safety check, step by step")
    sequence = result["sequence"]
    step = 0
    if sequence:
        step = st.slider("Processes finished", 0, len(sequence), 0, key=f"{key}_step")

    free = list(available)
    for p in sequence[:step]:
        free = [f + a for f, a in zip(free, allocation[p])]
    st.write(f"Free resources: **{free}**")

    finished = sequence[:step]
    need = need_matrix(maximum, allocation)
    st.dataframe(pd.DataFrame({
        "Process": process_names(len(allocation)),
        "Need": [str(row) for row in need],
        "Holds": [str(list(row)) for row in allocation],
        "Status": ["finished" if p in finished else "waiting" for p in range(len(allocation))],
    }), hide_index=True)

    if step:
        st.info(result["trace"][step - 1])
    if step == len(sequence):
        if result["safe"]:
            st.success("SAFE. Safe sequence: " + " → ".join(f"P{p}" for p in sequence))
        else:
            stuck = ", ".join(f"P{p}" for p in result["stuck"])
            st.error(f"UNSAFE. {stuck} can never finish with free resources {result['work']}.")
    else:
        st.caption("Move the slider to run the next step.")


def show():
    st.header("Banker's Algorithm: deadlock avoidance")

    example = st.radio("Example", list(EXAMPLES), horizontal=True, key="banker_example")
    state = load_example(EXAMPLES[example])
    key = f"banker_{EXAMPLES[example]}"
    labels = [chr(ord("A") + i) for i in range(len(state["available"]))]
    names = process_names(len(state["allocation"]))
    st.caption("Every table cell can be edited.")

    available = edit_matrix("Available", [state["available"]], labels, ["free"], f"{key}_avail")[0]
    left, middle, right = st.columns(3)
    with left:
        allocation = edit_matrix("Allocation", state["allocation"], labels, names, f"{key}_alloc")
    with middle:
        maximum = edit_matrix("Max", state["max"], labels, names, f"{key}_max")

    try:
        validate_state(available, allocation, maximum)
    except ValueError as error:
        st.error(f"Fix the tables: {error}")
        return

    with right:
        st.markdown("**Need (Max - Allocation)**")
        st.dataframe(pd.DataFrame(need_matrix(maximum, allocation), columns=labels, index=names))

    show_steps(available, allocation, maximum, is_safe(available, allocation, maximum), key)

    st.subheader("Try a request")
    preset = state["request"]
    process = st.selectbox("Process", range(len(allocation)), index=preset["process"],
                           format_func=lambda p: f"P{p}", key=f"{key}_process")
    requested = [
        int(column.number_input(label, min_value=0, value=amount, step=1, key=f"{key}_req_{label}"))
        for column, label, amount in zip(st.columns(len(labels)), labels, preset["amount"])
    ]
    decision = request_resources(process, requested, available, allocation, maximum)
    if decision["granted"]:
        st.success(decision["explanation"])
        st.write(f"New available: {decision['new_available']}")
    else:
        st.error(decision["explanation"])


if __name__ == "__main__":
    st.set_page_config(page_title="Banker's Algorithm", layout="wide")
    show()
