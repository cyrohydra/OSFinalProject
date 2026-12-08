"""CPU scheduling: FCFS, SJF (non-preemptive / preemptive), Priority (non-preemptive /
preemptive), Round Robin and MLFQ.

    algorithms.py   registry (ALGORITHMS) and compare() to run one workload through all
    engine.py       input checks and the shared loop behind FCFS, SJF and Priority
    fcfs.py, sjf.py, priority.py, round_robin.py, mlfq.py   the algorithms
    metrics.py      waiting / turnaround / response time, throughput, utilization
    gantt.py        text Gantt chart (CLI);  plot.py  matplotlib charts
    workloads.py    seeded random workloads for experiments
    cli.py          `python cli.py scheduling ...`;  ui.py  Streamlit page
"""
