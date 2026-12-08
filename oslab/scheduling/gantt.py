"""Text Gantt chart for the terminal.

    | P1 |    P2    | P4 |  P1  |    P3     |
    0    1          5    10     17          26
"""


def fmt_time(t):
    """Show whole numbers without a decimal point (8, not 8.0) and others to 2 places."""
    return str(int(round(t))) if abs(t - round(t)) < 1e-9 else f"{t:.2f}".rstrip("0")


def _label(seg):
    """Text shown inside a segment of the chart."""
    if seg["kind"] == "idle":
        return "idle"
    if seg["kind"] == "switch":
        return "cs"
    return seg["pid"]


def ascii_gantt(result, width=72):
    """Return a text Gantt chart for one result: a bar row, a queue row for MLFQ, and a
    time axis with the time under every segment boundary.

    Segments are scaled to about `width` characters in total, but each is at least wide
    enough for its label, so very short segments stay readable.
    """
    gantt = result["gantt"]
    start, end = gantt[0]["start"], gantt[-1]["end"]
    scale = width / (end - start) if end > start else 1
    bar, axis = "|", fmt_time(start)
    level_row = "|" if any("level" in s for s in gantt) else None
    for seg in gantt:
        label = _label(seg)
        w = max(len(label) + 2, round((seg["end"] - seg["start"]) * scale))
        bar += label.center(w) + "|"
        if level_row is not None:
            lv = f'Q{seg["level"]}' if "level" in seg else ""
            level_row += lv.center(w) + "|"
        # Put the end time under the closing "|"; push it right if the previous label
        # would overlap it.
        t = fmt_time(seg["end"])
        col = max(len(bar) - 1, len(axis) + 1)
        axis = axis.ljust(col) + t
    lines = [f'{result["algorithm"]}', bar]
    if level_row is not None:
        lines.append(level_row)
    lines.append(axis)
    return "\n".join(lines)
