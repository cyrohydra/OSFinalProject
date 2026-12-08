"""Matplotlib figures for scheduling results (used by the CLI --plot, Streamlit and experiments).

    gantt_figure(results)            -> one Gantt row per algorithm, shared time axis
    plot_gantt(results, path)        -> save that figure to a PNG
    metrics_figure(results)          -> grouped bars: avg waiting / turnaround / response

Each process keeps the same color in every chart (by input order, never by rank).
Every bar is also labeled with its pid, so color is never the only cue. Processes past
the 8th fall back to gray and rely on their label.
"""

# Validated categorical order (blue, orange, aqua, yellow, magenta, green, violet, red)
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
OVERFLOW = "#8a8a8a"
INK, INK_2, GRID, AXIS, SURFACE = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
SWITCH = "#c2c2c2"


def _plt():
    """Import pyplot with the non-interactive backend (works without a display)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def process_colors(results):
    """pid -> color, assigned in input order so a process looks the same everywhere."""
    pids = [row["pid"] for row in results[0]["processes"]]
    return {pid: SERIES[i] if i < len(SERIES) else OVERFLOW for i, pid in enumerate(pids)}


def _label_ink(color):
    """Text color inside a bar: white, except dark on yellow, where white is unreadable."""
    return "#0b0b0b" if color == "#f2a600" else "#ffffff"


def _style(ax):
    """Quiet chart chrome: no box, a light baseline, gray tick labels."""
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS)
    ax.tick_params(colors=INK_2, labelsize=8, length=0)
    ax.set_axisbelow(True)


def gantt_figure(results, title=None):
    """One horizontal Gantt row per algorithm. Idle time is left blank; context-switch
    overhead is a narrow hatched gray block. MLFQ bars show their queue level."""
    plt = _plt()
    from matplotlib.patches import Patch

    colors = process_colors(results)
    end = max(r["gantt"][-1]["end"] for r in results)
    fig, ax = plt.subplots(figsize=(10, 0.62 * len(results) + 1.3))
    fig.patch.set_facecolor(SURFACE)
    px_per_unit = 10 * 72 * 0.8 / end            # approx. points per time unit, to test
                                                 # whether a label fits inside its bar

    for row, r in enumerate(results):
        y = len(results) - 1 - row                  # first algorithm at the top
        for seg in r["gantt"]:
            width = seg["end"] - seg["start"]
            if seg["kind"] == "idle":
                continue
            if seg["kind"] == "switch":
                ax.barh(y, width, left=seg["start"], height=0.6, color=SURFACE,
                        edgecolor=SWITCH, hatch="////", linewidth=0)
                continue
            color = colors[seg["pid"]]
            ax.barh(y, width, left=seg["start"], height=0.6, color=color,
                    edgecolor=SURFACE, linewidth=1.5)
            # Label with "P1 Q2" if it fits, else just "P1", else nothing (the legend and
            # the neighbouring segments still identify it).
            label = seg["pid"] + (f' Q{seg["level"]}' if "level" in seg else "")
            if width * px_per_unit >= 6.5 * len(label) + 4:
                ax.text(seg["start"] + width / 2, y, label, ha="center", va="center",
                        fontsize=7.5, color=_label_ink(color))
            elif width * px_per_unit >= 6.5 * len(seg["pid"]) + 2:
                ax.text(seg["start"] + width / 2, y, seg["pid"], ha="center", va="center",
                        fontsize=7.5, color=_label_ink(color))
        m = r["metrics"]                            # summary to the right of each row
        ax.text(end * 1.01, y, f'wait {m["avg_waiting"]:g}  TAT {m["avg_turnaround"]:g}',
                va="center", fontsize=7.5, color=INK_2)

    ax.set_yticks(range(len(results)))
    ax.set_yticklabels([r["algorithm"] for r in reversed(results)], color=INK, fontsize=9)
    ax.set_xlim(0, end)
    ax.set_ylim(-0.6, len(results) - 0.4)
    ax.set_xlabel("time", color=INK_2, fontsize=8)
    ax.grid(axis="x", color=GRID, linewidth=0.6)
    _style(ax)

    handles = [Patch(facecolor=c, label=pid) for pid, c in colors.items()]
    if any(s["kind"] == "switch" for r in results for s in r["gantt"]):
        handles.append(Patch(facecolor=SURFACE, edgecolor=SWITCH, hatch="////",
                             label="context switch"))
    ax.legend(handles=handles, loc="lower left", bbox_to_anchor=(0, 1.0),
              ncol=min(len(handles), 9), frameon=False, fontsize=8, handlelength=1.2,
              labelcolor=INK_2)
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    fig.subplots_adjust(right=0.84)
    return fig


def plot_gantt(results, path, title=None):
    """Save gantt_figure(results) as a PNG and return the path."""
    fig = gantt_figure(results, title)
    fig.savefig(path, dpi=150)
    _plt().close(fig)
    return path


METRIC_SERIES = [("avg_waiting", "avg waiting"), ("avg_turnaround", "avg turnaround"),
                 ("avg_response", "avg response")]


def metric_bars(ax, names, values_by_metric, ylabel="time units"):
    """Grouped bars on an existing axis. values_by_metric: [(label, [value per name])]."""
    n = len(values_by_metric)
    width = 0.8 / n                             # each group of bars fills 80% of a slot
    for i, (label, values) in enumerate(values_by_metric):
        xs = [x + (i - (n - 1) / 2) * width for x in range(len(names))]
        ax.bar(xs, values, width * 0.92, color=SERIES[i], label=label)
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, fontsize=8, color=INK)
    ax.set_ylabel(ylabel, color=INK_2, fontsize=8)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    _style(ax)


def metrics_figure(results, title=None):
    """Grouped bars of average waiting, turnaround and response time per algorithm."""
    plt = _plt()
    fig, ax = plt.subplots(figsize=(9, 3.6))
    names = [r["algorithm"] for r in results]
    metric_bars(ax, names, [(label, [r["metrics"][key] for r in results])
                            for key, label in METRIC_SERIES])
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3, frameon=False,
              fontsize=8, labelcolor=INK_2)
    if title:
        fig.suptitle(title, x=0.01, ha="left", fontsize=11, color=INK)
    fig.tight_layout()
    return fig
