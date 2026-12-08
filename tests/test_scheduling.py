"""Tests for oslab/scheduling. Expected values are worked by hand or taken from
Silberschatz, Operating System Concepts, ch. 5."""

import pytest

from oslab.scheduling.algorithms import ALGORITHMS, compare
from oslab.scheduling.fcfs import fcfs
from oslab.scheduling.gantt import ascii_gantt
from oslab.scheduling.mlfq import mlfq
from oslab.scheduling.priority import priority
from oslab.scheduling.round_robin import round_robin
from oslab.scheduling.sjf import sjf, srtf


def procs(*rows):
    """procs((arrival, burst[, priority]), ...) -> process dicts P1, P2, ..."""
    out = []
    for i, row in enumerate(rows):
        p = {"pid": f"P{i + 1}", "arrival": row[0], "burst": row[1]}
        if len(row) > 2:
            p["priority"] = row[2]
        out.append(p)
    return out


def runs(result):
    """Gantt chart as (pid, start, end) tuples, idle shown as None."""
    return [(s["pid"], s["start"], s["end"]) for s in result["gantt"] if s["kind"] != "switch"]


def waits(result):
    """pid -> waiting time."""
    return {r["pid"]: r["waiting"] for r in result["processes"]}


TEXTBOOK = procs((0, 8, 2), (1, 4, 3), (2, 9, 1), (3, 5, 4))


# ---------- textbook answers ----------

def test_fcfs_convoy_textbook():
    r = fcfs(procs((0, 24), (0, 3), (0, 3)))
    assert runs(r) == [("P1", 0, 24), ("P2", 24, 27), ("P3", 27, 30)]
    assert r["metrics"]["avg_waiting"] == 17


def test_sjf_nonpreemptive_textbook():
    r = sjf(procs((0, 6), (0, 8), (0, 7), (0, 3)))
    assert [s[0] for s in runs(r)] == ["P4", "P1", "P3", "P2"]
    assert r["metrics"]["avg_waiting"] == 7


def test_srtf_textbook():
    r = srtf(TEXTBOOK)
    assert runs(r) == [("P1", 0, 1), ("P2", 1, 5), ("P4", 5, 10), ("P1", 10, 17), ("P3", 17, 26)]
    assert waits(r) == {"P1": 9, "P2": 0, "P3": 15, "P4": 2}
    assert r["metrics"]["avg_waiting"] == 6.5


def test_priority_nonpreemptive_textbook():
    r = priority(procs((0, 10, 3), (0, 1, 1), (0, 2, 4), (0, 1, 5), (0, 5, 2)))
    assert [s[0] for s in runs(r)] == ["P2", "P5", "P1", "P3", "P4"]
    assert r["metrics"]["avg_waiting"] == 8.2


def test_priority_preemptive():
    r = priority(TEXTBOOK, preemptive=True)
    assert runs(r) == [("P1", 0, 2), ("P3", 2, 11), ("P1", 11, 17), ("P2", 17, 21), ("P4", 21, 26)]


def test_priority_nonpreemptive_does_not_interrupt():
    r = priority(TEXTBOOK, preemptive=False)
    assert runs(r) == [("P1", 0, 8), ("P3", 8, 17), ("P2", 17, 21), ("P4", 21, 26)]


def test_rr_textbook_quantum_4():
    r = round_robin(procs((0, 24), (0, 3), (0, 3)), quantum=4)
    assert runs(r) == [("P1", 0, 4), ("P2", 4, 7), ("P3", 7, 10), ("P1", 10, 30)]
    assert waits(r) == {"P1": 6, "P2": 4, "P3": 7}


# ---------- tie-breaking and edge cases ----------

def test_rr_new_arrival_goes_before_preempted_process():
    r = round_robin(procs((0, 5), (2, 2)), quantum=2)
    assert runs(r) == [("P1", 0, 2), ("P2", 2, 4), ("P1", 4, 7)]


def test_srtf_does_not_preempt_on_tie():
    r = srtf(procs((0, 4), (1, 3)))          # at t=1 both have 3 left
    assert runs(r) == [("P1", 0, 4), ("P2", 4, 7)]


def test_equal_keys_served_in_arrival_order():
    r = sjf(procs((0, 1), (1, 3), (1, 3), (1, 3)))
    assert [s[0] for s in runs(r)] == ["P1", "P2", "P3", "P4"]


def test_idle_gaps_and_metrics():
    r = fcfs(procs((2, 3), (10, 1)))
    assert runs(r) == [(None, 0, 2), ("P1", 2, 5), (None, 5, 10), ("P2", 10, 11)]
    m = r["metrics"]
    assert m["cpu_utilization"] == round(4 / 9, 2)
    assert m["throughput"] == round(2 / 9, 4)
    assert m["avg_waiting"] == 0


def test_response_time():
    r = round_robin(procs((0, 6), (0, 6), (0, 6)), quantum=2)
    assert {row["pid"]: row["response"] for row in r["processes"]} == {"P1": 0, "P2": 2, "P3": 4}


def test_fractional_times():
    r = srtf(procs((0, 2.5), (0.5, 1)))
    assert runs(r) == [("P1", 0, 0.5), ("P2", 0.5, 1.5), ("P1", 1.5, 3.5)]


def test_context_switch_cost():
    r = round_robin(procs((0, 3), (0, 3)), quantum=2, switch_cost=1)
    kinds = [(s["kind"], s["start"], s["end"]) for s in r["gantt"]]
    assert kinds == [("run", 0, 2), ("switch", 2, 3), ("run", 3, 5), ("switch", 5, 6),
                     ("run", 6, 7), ("switch", 7, 8), ("run", 8, 9)]
    assert r["metrics"]["context_switches"] == 3
    assert r["metrics"]["cpu_utilization"] == round(6 / 9, 2)


# ---------- MLFQ ----------

def test_mlfq_demotes_after_full_quantum():
    r = mlfq(TEXTBOOK, quanta=(4, 8, None))
    assert runs(r) == [("P1", 0, 4), ("P2", 4, 8), ("P3", 8, 12), ("P4", 12, 16),
                       ("P1", 16, 20), ("P3", 20, 25), ("P4", 25, 26)]
    assert [s["level"] for s in r["gantt"]] == [0, 0, 0, 0, 1, 1, 1]
    assert r["metrics"]["avg_waiting"] == 11.75
    assert {row["pid"]: row["final_level"] for row in r["processes"]} == \
        {"P1": 1, "P2": 0, "P3": 1, "P4": 1}


def test_mlfq_arrival_preempts_lower_level_and_allotment_is_kept():
    r = mlfq(procs((0, 10), (5, 2)), quanta=(2, 4, None))
    got = [(s["pid"], s["start"], s["end"], s["level"]) for s in r["gantt"]]
    assert got == [("P1", 0, 2, 0), ("P1", 2, 5, 1), ("P2", 5, 7, 0),
                   ("P1", 7, 8, 1), ("P1", 8, 12, 2)]


def test_mlfq_priority_boost():
    r = mlfq(procs((0, 10)), quanta=(2, 2, None), boost=5)
    assert [s["level"] for s in r["gantt"]] == [0, 1, 2, 0, 1, 2]
    assert r["gantt"][-1]["end"] == 10


def test_mlfq_boost_stops_starvation():
    # P1 sinks to the bottom queue, then short jobs keep the top queue busy until t=200.
    stream = [(0, 30)] + [(t, 2) for t in range(3, 200, 2)]
    starved = mlfq(procs(*stream), quanta=(2, 4, None))
    boosted = mlfq(procs(*stream), quanta=(2, 4, None), boost=10)
    def p1_cpu_before(r, t):
        """CPU time P1 received before time t."""
        return sum(min(s["end"], t) - s["start"] for s in r["gantt"]
                   if s["pid"] == "P1" and s["start"] < t)
    assert p1_cpu_before(starved, 200) == 3      # stuck at the bottom while the stream runs
    assert p1_cpu_before(boosted, 200) >= 20     # every boost gives it another turn


def test_mlfq_single_round_robin_queue_matches_rr():
    w = procs((0, 5), (1, 3), (2, 7))
    assert runs(mlfq(w, quanta=(3,))) == runs(round_robin(w, quantum=3))


# ---------- properties that every algorithm must keep ----------

WORKLOADS = [
    TEXTBOOK,
    procs((0, 20, 3), (1, 2, 1), (2, 3, 2), (3, 1, 1), (4, 2, 2), (12, 4, 4)),
    procs((5, 3, 2), (5, 1, 1), (20, 2, 3)),
    procs((0, 1)),
]


@pytest.mark.parametrize("workload", WORKLOADS)
@pytest.mark.parametrize("name", list(ALGORITHMS))
def test_every_algorithm_is_consistent(name, workload):
    r = ALGORITHMS[name](workload, quantum=3)
    gantt = r["gantt"]
    for a, b in zip(gantt, gantt[1:]):              # no gaps or overlaps
        assert a["end"] == pytest.approx(b["start"])
    for p in workload:                                # each process gets exactly its burst
        ran = sum(s["end"] - s["start"] for s in gantt if s["pid"] == p["pid"])
        assert ran == pytest.approx(p["burst"])
        assert all(s["start"] >= p["arrival"] for s in gantt if s["pid"] == p["pid"])
    for row in r["processes"]:
        assert row["waiting"] >= 0
        assert row["turnaround"] == pytest.approx(row["waiting"] + row["burst"])
    # never idle while a process is waiting
    for s in gantt:
        if s["kind"] == "idle":
            assert not any(p["arrival"] <= s["start"] and
                           next(x for x in r["processes"] if x["pid"] == p["pid"])["completion"]
                           > s["start"] for p in workload)


def test_compare_runs_every_algorithm_on_same_input():
    results = compare(TEXTBOOK, quantum=4)
    assert [r["algorithm"] for r in results] == \
        ["FCFS", "SJF-NP", "SJF-P", "PRIO-NP", "PRIO-P", "RR", "MLFQ"]
    assert min(r["metrics"]["avg_waiting"] for r in results) == \
        next(r for r in results if r["algorithm"] == "SJF-P")["metrics"]["avg_waiting"]


def test_ascii_gantt_lists_every_boundary():
    text = ascii_gantt(srtf(TEXTBOOK))
    assert text.splitlines()[-1].split() == ["0", "1", "5", "10", "17", "26"]


# ---------- input checking ----------

@pytest.mark.parametrize("bad", [
    [],
    [{"pid": "A", "arrival": -1, "burst": 3}],
    [{"pid": "A", "arrival": 0, "burst": 0}],
    [{"pid": "A", "burst": 3}, {"pid": "A", "burst": 2}],
    [{"pid": "A", "burst": "3"}],
    [{"pid": "A", "arrival": 0}],
])
def test_bad_input_is_rejected(bad):
    with pytest.raises(ValueError):
        fcfs(bad)


def test_bad_parameters_are_rejected():
    with pytest.raises(ValueError):
        round_robin(TEXTBOOK, quantum=0)
    with pytest.raises(ValueError):
        mlfq(TEXTBOOK, quanta=(None, 4))
    with pytest.raises(ValueError):
        mlfq(TEXTBOOK, boost=0)


# ---------- workloads, figures and CLI ----------

def test_generated_workloads_are_reproducible():
    from oslab.scheduling.workloads import generate
    assert generate(n=10, seed=3) == generate(n=10, seed=3)
    assert generate(n=10, seed=3) != generate(n=10, seed=4)
    w = generate(n=10, seed=3)
    assert [p["arrival"] for p in w] == sorted(p["arrival"] for p in w)
    for name in ALGORITHMS:
        ALGORITHMS[name](w)


def test_process_colors_follow_input_order():
    from oslab.scheduling.plot import SERIES, process_colors
    results = compare(TEXTBOOK)
    colors = process_colors(results)
    assert colors == {"P1": SERIES[0], "P2": SERIES[1], "P3": SERIES[2], "P4": SERIES[3]}


def test_gantt_figure_saves(tmp_path):
    pytest.importorskip("matplotlib")
    from oslab.scheduling.plot import plot_gantt
    out = tmp_path / "gantt.png"
    plot_gantt(compare(TEXTBOOK, switch_cost=0.5), str(out), "test")
    assert out.stat().st_size > 0


def test_cli_compares_all_algorithms(capsys):
    import argparse
    from oslab.scheduling import cli
    parser = argparse.ArgumentParser()
    cli.register(parser.add_subparsers())
    args = parser.parse_args(["scheduling", "--data", "data/scheduling/textbook.json"])
    args.func(args)
    out = capsys.readouterr().out
    for name in ["FCFS", "SJF-NP", "SJF-P", "PRIO-NP", "PRIO-P", "RR", "MLFQ"]:
        assert name in out
    assert "Lowest average waiting time: SJF-P (6.5)" in out


def test_cli_rejects_bad_input():
    import argparse
    from oslab.scheduling import cli
    parser = argparse.ArgumentParser()
    cli.register(parser.add_subparsers())
    args = parser.parse_args(["scheduling", "--bursts", "3", "--arrivals", "0", "1"])
    with pytest.raises(SystemExit):
        args.func(args)
