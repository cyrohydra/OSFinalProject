"""Head-movement visuals for disk scheduling results.

    ascii_track(result, cylinders)  -> text picture of the head's path (for the CLI)
    head_movement_figure(results)   -> matplotlib Figure (CLI --plot, Streamlit, experiments)
    plot_head_movement(results, f)  -> save that figure to a PNG
"""

KIND_STYLE = {"request": "-", "edge": ":", "jump": "--"}


def ascii_track(result, cylinders=200, width=60):
    """One line per stop: a ruler from 0 to cylinders-1 with the head marked.

    Arrows show the travel direction (> up, < down); '*' marks where the head stopped.
    """
    scale = (width - 1) / max(cylinders - 1, 1)
    col = lambda c: round(c * scale)
    lines = [f'{result["algorithm"]}  total={result["total"]}  avg={result["average"]}',
             f'{"step":>4} {"cyl":>4} {"seek":>5}  0{" " * (width - 2 - len(str(cylinders - 1)))}{cylinders - 1}']
    path = result["path"]
    lines.append(f'{"0":>4} {path[0]:>4} {"":>5}  ' + " " * col(path[0]) + "*")
    for i, step in enumerate(result.get("steps", []), start=1):
        a, b = col(step["from"]), col(step["to"])
        row = [" "] * width
        lo, hi = min(a, b), max(a, b)
        fill = "." if step["kind"] == "jump" else ("<" if b < a else ">")
        for x in range(lo, hi + 1):
            row[x] = fill
        row[b] = "*"
        note = {"edge": " (edge)", "jump": " (jump)"}.get(step["kind"], "")
        lines.append(f'{i:>4} {step["to"]:>4} {step["distance"]:>5}  ' + "".join(row).rstrip() + note)
    return "\n".join(lines)


def head_movement_figure(results, cylinders=200):
    """One subplot per algorithm: cylinder (x) vs. step number (y, going down).

    Each stop is numbered; edge trips are dotted and return jumps are dashed.
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(results), 1, figsize=(9, 2.4 * len(results)), squeeze=False)
    for ax, r in zip(axes[:, 0], results):
        path = r["path"]
        steps = r.get("steps") or [{"kind": "request"}] * (len(path) - 1)
        for i, step in enumerate(steps):
            ax.plot(path[i:i + 2], [i, i + 1], KIND_STYLE[step["kind"]],
                    color="#999" if step["kind"] != "request" else "#0b5ed7", lw=1.6)
        ax.plot(path[:1], [0], "s", color="#198754", ms=8, label="start")
        req_idx = [i + 1 for i, s in enumerate(steps) if s["kind"] != "edge"]
        ax.plot([path[i] for i in req_idx], req_idx, "o", color="#0b5ed7", ms=5)
        if len(path) <= 25:                      # number the stops when it stays readable
            for i, p in enumerate(path):
                ax.annotate(str(p), (p, i), textcoords="offset points", xytext=(5, -3), fontsize=7)
        ax.set_xlim(-2, cylinders + 1)
        ax.invert_yaxis()
        ax.set_ylabel("step")
        ax.set_title(f'{r["algorithm"]}   total = {r["total"]}   avg seek = {r["average"]}',
                     fontsize=10, loc="left")
        ax.grid(alpha=0.3)
    axes[-1, 0].set_xlabel("cylinder   (dotted = trip to disk edge, dashed = return jump)")
    fig.tight_layout()
    return fig


def plot_head_movement(results, filename="disk_movement.png", cylinders=200):
    fig = head_movement_figure(results, cylinders)
    fig.savefig(filename, dpi=120)
    return filename


def trace_figure(results, cylinders=200, highlight=None):
    """Head position over time for the arrival-based simulation (oslab/disk/dynamic.py).

    highlight = a cylinder whose request is marked on every panel (e.g. the starved one).
    """
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(results), 1, figsize=(10, 1.9 * len(results)),
                             sharex=True, squeeze=False)
    for ax, r in zip(axes[:, 0], results):
        ax.plot(range(len(r["trace"])), r["trace"], color="#0b5ed7", lw=1)
        if highlight is not None:
            ax.axhline(highlight, color="#dc3545", lw=0.8, ls=":")
            hits = [s for s in r["served"] if s["cylinder"] == highlight]
            if hits:
                ax.plot([hits[0]["served_at"]], [highlight], "o", color="#dc3545")
        ax.set_ylim(-5, cylinders + 5)
        ax.set_ylabel("cylinder")
        ax.set_title(f'{r["algorithm"]}   avg response = {r["avg_response"]}   '
                     f'max response = {r["max_response"]}', fontsize=9, loc="left")
        ax.grid(alpha=0.3)
    axes[-1, 0].set_xlabel("time (ticks; the head moves 1 cylinder per tick)")
    fig.tight_layout()
    return fig
