"""Streamlit page for the paging module: a step-by-step page replacement explainer.

Run on its own:
    streamlit run oslab/paging/ui.py

Or add it to the shared app (oslab/ui/app.py):
    from oslab.paging.ui import show
    show()
"""

import os
import sys

# let Streamlit find the oslab package when this file is run directly
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import pandas as pd
import streamlit as st

from oslab.paging import ALGORITHMS

EXAMPLES = {
    "Textbook string": "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1",
    "Belady string": "1 2 3 4 1 2 5 1 2 3 4 5",
}
RULES = {
    "FIFO": "removes the page that was loaded into memory first (the oldest page).",
    "LRU": "removes the page that has gone the longest without being used.",
    "OPT": "removes the page that will not be needed for the longest time in the future.",
}

# colors (dark text on light backgrounds so it reads on any theme / projector)
RED, GREEN, BLUE, GREY = "#f8d7da", "#d4edda", "#cfe2ff", "#eeeeee"


# ---------- explanations: WHY each step happened ----------

def reason_for_victim(algo, pages, steps, i, before, victim):
    """Plain-English lines explaining why `victim` was chosen at request i."""
    lines = []
    if algo == "FIFO":
        # a page was loaded the last time it caused a fault
        loaded = {}
        for j in range(i):
            if not steps[j]["hit"]:
                loaded[steps[j]["page"]] = j
        order = sorted(before, key=lambda p: loaded[p])
        lines.append("Load order, oldest first: "
                     + ", ".join(f"page {p} (request {loaded[p] + 1})" for p in order) + ".")
        lines.append(f"Page {victim} has been in memory the longest, so it is removed.")

    elif algo == "LRU":
        last = {}
        for j in range(i):
            last[pages[j]] = j
        order = sorted(before, key=lambda p: last[p])
        lines.append("Last time each page was used: "
                     + ", ".join(f"page {p} (request {last[p] + 1})" for p in order) + ".")
        lines.append(f"Page {victim} was used the longest time ago, so it is removed.")

    else:  # OPT
        def next_use(p):
            for j in range(i + 1, len(pages)):
                if pages[j] == p:
                    return j
            return None
        parts = []
        for p in before:
            n = next_use(p)
            parts.append(f"page {p} (never again)" if n is None else f"page {p} (request {n + 1})")
        lines.append("Next time each page is needed: " + ", ".join(parts) + ".")
        never = [p for p in before if next_use(p) is None]
        if len(never) > 1:
            lines.append(f"Pages {', '.join(map(str, never))} are never needed again, so any of them "
                         f"is a perfect choice; the first one in memory, page {victim}, is removed.")
        elif never:
            lines.append(f"Page {victim} is never needed again, so it is removed.")
        else:
            lines.append(f"Page {victim} is needed furthest in the future, so it is removed.")
    return lines


def explain(algo, pages, steps, i, before, num_frames):
    """Full explanation for request i (0-based)."""
    step = steps[i]
    page = step["page"]
    if step["hit"]:
        slot = before.index(page) + 1
        lines = [f"Page {page} is already in memory (frame {slot}).",
                 "Nothing is loaded and nothing is removed."]
        if algo == "LRU":
            lines.append(f"LRU notes that page {page} was just used (request {i + 1}), "
                         "so it is now the most recently used page.")
        return ("HIT", lines)
    slot = step["frames"].index(page) + 1
    if step["evicted"] is None:
        return ("PAGE FAULT", [f"Page {page} is not in memory, so it must be loaded from disk.",
                               f"Frame {slot} is still empty, so page {page} goes there. "
                               "Nothing needs to be removed."])
    victim = step["evicted"]
    lines = [f"Page {page} is not in memory, so it must be loaded from disk.",
             f"All {num_frames} frames are full, so {algo} must pick a page to remove."]
    lines += reason_for_victim(algo, pages, steps, i, before, victim)
    lines.append(f"Page {page} is loaded into frame {slot}, where page {victim} was.")
    return ("PAGE FAULT", lines)


# ---------- small HTML pieces ----------

def chip(text, bg, bold=False, border="#999"):
    weight = "700" if bold else "400"
    return (f"<span style='display:inline-block;min-width:34px;padding:6px 8px;margin:2px;"
            f"text-align:center;border:2px solid {border};border-radius:6px;background:{bg};"
            f"color:#111;font-size:18px;font-weight:{weight}'>{text}</span>")


def reference_row(steps, i):
    """The reference string: past requests colored by result, current one highlighted."""
    html = ""
    for j, s in enumerate(steps):
        if j < i:
            html += chip(s["page"], GREEN if s["hit"] else RED)
        elif j == i:
            html += chip(s["page"], BLUE, bold=True, border="#0b5ed7")
        else:
            html += chip(s["page"], "#ffffff", border="#ccc")
    return html


def frame_boxes(frames, num_frames, mark_page=None, mark="", size=80):
    """A row of boxes, one per frame. `mark_page` gets highlighted with label `mark`."""
    colors = {"just loaded": (RED, "#dc3545"), "used (hit)": (GREEN, "#198754"),
              "removed": ("#ffe5b4", "#fd7e14")}
    html = "<div style='display:flex;gap:10px;flex-wrap:wrap'>"
    for slot in range(num_frames):
        page = frames[slot] if slot < len(frames) else None
        bg, border = colors[mark] if (page is not None and page == mark_page) else (GREY, "#999")
        label = mark if (page is not None and page == mark_page) else ""
        html += (f"<div style='width:{size + 20}px;text-align:center'>"
                 f"<div style='font-size:13px'>Frame {slot + 1}</div>"
                 f"<div style='height:{size}px;line-height:{size}px;font-size:{size // 2}px;"
                 f"font-weight:700;border:3px solid {border};border-radius:10px;"
                 f"background:{bg};color:#111'>"
                 f"{'&nbsp;' if page is None else page}</div>"
                 f"<div style='font-size:13px;min-height:18px'>{label}</div></div>")
    return html + "</div>"


def before_after(step, before, num_frames):
    """Memory before the request (victim marked), then memory after (new page marked)."""
    if step["hit"]:
        return ("<b>Memory</b>"
                + frame_boxes(step["frames"], num_frames, step["page"], "used (hit)"))
    left = frame_boxes(before, num_frames, step["evicted"], "removed", size=64)
    right = frame_boxes(step["frames"], num_frames, step["page"], "just loaded", size=64)
    return (f"<b>Memory before</b>{left}"
            f"<div style='font-size:28px;margin:-4px 0 0 40px'>&darr;</div>"
            f"<b>Memory after</b>{right}")


def frame_table(result):
    """One column per request, one row per frame, plus a Fault/Hit row."""
    columns = {}
    for i, s in enumerate(result["steps"]):
        col = [str(s["frames"][slot]) if slot < len(s["frames"]) else ""
               for slot in range(result["frames"])]
        col.append("Hit" if s["hit"] else "Fault")
        columns[f'{i + 1}: {s["page"]}'] = col
    rows = [f"Frame {n + 1}" for n in range(result["frames"])] + ["Result"]
    return pd.DataFrame(columns, index=rows)


def color_result(value):
    return {"Fault": f"background-color: {RED}; color: #111",
            "Hit": f"background-color: {GREEN}; color: #111"}.get(value, "")


# ---------- the page ----------

def show():
    st.header("Page Replacement: FIFO, LRU and OPT")

    # inputs
    with st.sidebar:
        st.subheader("Settings")
        example = st.radio("Reference string", list(EXAMPLES) + ["Custom"])
        text = st.text_input("Pages (numbers separated by spaces)",
                             EXAMPLES.get(example, EXAMPLES["Textbook string"]),
                             disabled=example != "Custom")
        num_frames = st.slider("Number of frames", 1, 7, 3)
        algo = st.radio("Algorithm to step through", ["FIFO", "LRU", "OPT"], horizontal=True)

    try:
        pages = [int(x) for x in text.split()]
    except ValueError:
        st.error("The reference string can only contain whole numbers.")
        return
    if not pages:
        st.warning("Enter at least one page number.")
        return

    results = {name.upper(): fn(pages, num_frames) for name, fn in ALGORITHMS.items()}

    # summary: faults for all three
    st.caption(f"{len(pages)} requests, {num_frames} frames. "
               "A page fault means the page was not in memory and had to be loaded from disk.")
    cols = st.columns(3)
    for col, (name, r) in zip(cols, results.items()):
        col.metric(f"{name} page faults", r["faults"], help=f"{name} {RULES[name]}")

    tab_steps, tab_table, tab_frames = st.tabs(
        ["Step by step", "Full frame table", "Faults vs. number of frames"])

    # --- tab 1: step by step ---
    with tab_steps:
        result = results[algo]
        steps = result["steps"]
        n = len(steps)

        # keep the step number valid when the inputs change
        if "paging_step" not in st.session_state or st.session_state.paging_step > n:
            st.session_state.paging_step = 1

        def go(delta):
            st.session_state.paging_step = min(n, max(1, st.session_state.paging_step + delta))

        b1, b2, b3, b4 = st.columns([1, 1, 1, 4])
        b1.button("Start", on_click=lambda: st.session_state.update(paging_step=1))
        b2.button("Previous", on_click=go, args=(-1,))
        b3.button("Next", on_click=go, args=(1,), type="primary")
        b4.slider("Request", 1, n, key="paging_step", label_visibility="collapsed")

        i = st.session_state.paging_step - 1
        step = steps[i]
        before = steps[i - 1]["frames"] if i > 0 else []
        status, lines = explain(algo, pages, steps, i, before, num_frames)
        faults_so_far = sum(1 for s in steps[: i + 1] if not s["hit"])

        st.markdown(f"**{algo}** {RULES[algo]}")
        st.markdown("**Reference string** (green = hit, red = fault, blue = current request)")
        st.markdown(reference_row(steps, i), unsafe_allow_html=True)

        st.markdown(f"### Request {i + 1} of {n}: page {step['page']} → {status}")
        left, right = st.columns([2, 3])
        with left:
            st.markdown(before_after(step, before, num_frames), unsafe_allow_html=True)
        with right:
            st.markdown("**What happened**")
            explanation = "\n".join(f"- {line}" for line in lines)
            if step["hit"]:
                st.success(explanation)
            else:
                st.error(explanation)
            st.metric("Page faults so far", f"{faults_so_far} of {i + 1} requests")

        if i == n - 1:
            st.info(f"Done: {algo} had {result['faults']} page faults and "
                    f"{result['hits']} hits on {n} requests.")

    # --- tab 2: the whole table at once ---
    with tab_table:
        for name, r in results.items():
            st.markdown(f"**{name}**: {r['faults']} faults. {name} {RULES[name]}")
            st.dataframe(frame_table(r).style.map(color_result))
        st.caption("Each column is one request (request number: page). "
                   "Each row is one frame. The last row shows hit or fault.")

    # --- tab 3: faults vs. frames ---
    with tab_frames:
        counts = list(range(1, 8))
        data = pd.DataFrame({name.upper(): [fn(pages, k)["faults"] for k in counts]
                             for name, fn in ALGORITHMS.items()}, index=counts)
        data.index.name = "Frames"
        st.line_chart(data, x_label="Number of frames", y_label="Page faults",
                      color=["#fd7e14", "#0b5ed7", "#198754"])   # FIFO, LRU, OPT
        st.dataframe(data.T.rename(columns=lambda k: f"{k} frame" if k == 1 else f"{k} frames"))
        rises = [k for k in counts[1:] if data["FIFO"][k] > data["FIFO"][k - 1]]
        if rises:
            k = rises[0]
            st.warning(f"Belady's anomaly: FIFO goes from {data['FIFO'][k - 1]} faults with "
                       f"{k - 1} frames to {data['FIFO'][k]} faults with {k} frames. "
                       "More memory made FIFO worse. LRU and OPT can never do this.")
        else:
            st.caption("More frames never made any algorithm worse here. "
                       "Try the Belady string to see FIFO get worse (Belady's anomaly).")


if __name__ == "__main__":
    st.set_page_config(page_title="Page Replacement", layout="wide")
    show()
