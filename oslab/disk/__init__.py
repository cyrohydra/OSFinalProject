"""Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK.

    algorithms.py  fixed request queue -> path, total movement, average seek
    dynamic.py     requests arriving over time -> response times (shows starvation)
    plot.py        text track, head-movement figure, time trace figure
    cli.py         `python cli.py disk ...`
    ui.py          Streamlit page (show())
"""

from .algorithms import ALGORITHMS, compare, fcfs, sstf, scan, cscan, look, clook
