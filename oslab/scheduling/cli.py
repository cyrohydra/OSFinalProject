"""CLI hook for the scheduling module (called from the top-level cli.py).

    python cli.py scheduling --data data/scheduling/textbook.json
    python cli.py scheduling --data data/scheduling/textbook.json --algo rr --quantum 2
    python cli.py scheduling --data data/scheduling/textbook.json --gantt
    python cli.py scheduling --arrivals 0 1 2 3 --bursts 8 4 9 5 --priorities 3 1 4 2
    python cli.py scheduling --data data/scheduling/convoy.json --mlfq-quanta 2 4 fcfs --boost 20
    python cli.py scheduling --data data/scheduling/textbook.json --plot gantt.png
"""
import json

from .algorithms import ALGORITHMS, DESCRIPTIONS, run as run_algorithm
from .gantt import ascii_gantt, fmt_time
from .mlfq import DEFAULT_QUANTA


def register(sub):
    """Add the `scheduling` subcommand and its options to the top-level parser."""
    p = sub.add_parser("scheduling", help="CPU scheduling: FCFS, SJF, Priority, RR, MLFQ")
    p.add_argument("--data", help="JSON file with a 'processes' list (and optional settings)")
    p.add_argument("--arrivals", type=float, nargs="+", help="arrival times (default all 0)")
    p.add_argument("--bursts", type=float, nargs="+", help="CPU burst times")
    p.add_argument("--priorities", type=int, nargs="+",
                   help="priorities, lower number = higher priority")
    p.add_argument("--algo", choices=list(ALGORITHMS) + ["all"], default="all")
    p.add_argument("--quantum", type=float, help="Round Robin time quantum (default 4)")
    p.add_argument("--mlfq-quanta", nargs="+", metavar="Q",
                   help="MLFQ quantum per queue, top first; 'fcfs' for the bottom queue "
                        "(default 4 8 fcfs)")
    p.add_argument("--boost", type=float, help="MLFQ priority boost period (default off)")
    p.add_argument("--switch-cost", type=float,
                   help="context-switch overhead added each time the CPU changes process")
    p.add_argument("--gantt", action="store_true", help="print a Gantt chart per algorithm")
    p.add_argument("--table", action="store_true", help="print per-process results")
    p.add_argument("--plot", metavar="FILE.png", help="save a Gantt chart of every algorithm run")
    p.set_defaults(func=run)


def _number(x):
    """4.0 -> 4, 2.5 -> 2.5 (argparse gives floats; whole numbers print nicer as ints)."""
    return int(x) if float(x).is_integer() else float(x)


def _parse_quanta(values):
    """Turn MLFQ quanta from the command line or JSON into numbers, with
    'fcfs' / 'none' / null meaning an FCFS bottom queue (None)."""
    out = []
    for v in values:
        if v is None or str(v).lower() in ("fcfs", "none", "null"):
            out.append(None)
        else:
            out.append(_number(float(v)))
    return out


def load_input(args):
    """Merge the --data file with command-line flags (flags win). Returns a settings dict."""
    s = {"processes": None, "quantum": 4, "mlfq_quanta": list(DEFAULT_QUANTA),
         "boost": None, "switch_cost": 0, "description": None}
    if args.data:
        with open(args.data, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("data file must hold a JSON object")
        s.update({k: v for k, v in data.items() if k in s})

    # Processes given on the command line replace the ones in the data file.
    if args.bursts:
        n = len(args.bursts)
        arrivals = args.arrivals or [0] * n
        priorities = args.priorities or [0] * n
        if len(arrivals) != n or len(priorities) != n:
            raise ValueError("--arrivals, --bursts and --priorities need the same length")
        s["processes"] = [{"pid": f"P{i + 1}", "arrival": _number(a), "burst": _number(b),
                           "priority": pr}
                          for i, (a, b, pr) in enumerate(zip(arrivals, args.bursts, priorities))]
    elif args.arrivals or args.priorities:
        raise ValueError("--arrivals and --priorities need --bursts")
    if not s["processes"]:
        raise ValueError("give --data FILE or --bursts ...")

    # Settings given on the command line override the data file.
    if args.quantum is not None:
        s["quantum"] = _number(args.quantum)
    if args.mlfq_quanta:
        s["mlfq_quanta"] = args.mlfq_quanta
    s["mlfq_quanta"] = _parse_quanta(s["mlfq_quanta"])
    if args.boost is not None:
        s["boost"] = _number(args.boost)
    if args.switch_cost is not None:
        s["switch_cost"] = _number(args.switch_cost)
    return s


def _options(s):
    """The settings every algorithm accepts, as keyword arguments."""
    return {k: s[k] for k in ("quantum", "mlfq_quanta", "boost", "switch_cost")}


def print_process_table(result):
    """Print one row per process: arrival, burst, priority, start, completion,
    turnaround, waiting and response time (and final queue for MLFQ)."""
    rows = result["processes"]
    extra = "final_level" in rows[0]
    print(f'{"PID":<6}{"Arr":>6}{"Burst":>7}{"Prio":>6}{"Start":>7}{"Done":>7}'
          f'{"TAT":>7}{"Wait":>7}{"Resp":>7}' + ("  Queue" if extra else ""))
    for r in rows:
        print(f'{r["pid"]:<6}{fmt_time(r["arrival"]):>6}{fmt_time(r["burst"]):>7}'
              f'{r["priority"]:>6}{fmt_time(r["start"]):>7}{fmt_time(r["completion"]):>7}'
              f'{fmt_time(r["turnaround"]):>7}{fmt_time(r["waiting"]):>7}'
              f'{fmt_time(r["response"]):>7}' + (f'  Q{r["final_level"]}' if extra else ""))


def print_comparison(results):
    """Print one row of summary metrics per algorithm."""
    print(f'{"Algorithm":<9}{"AvgWait":>9}{"AvgTAT":>9}{"AvgResp":>9}{"MaxWait":>9}'
          f'{"Thruput":>9}{"CPU%":>7}{"Switches":>10}')
    for r in results:
        m = r["metrics"]
        print(f'{r["algorithm"]:<9}{m["avg_waiting"]:>9}{m["avg_turnaround"]:>9}'
              f'{m["avg_response"]:>9}{fmt_time(m["max_waiting"]):>9}{m["throughput"]:>9}'
              f'{round(m["cpu_utilization"] * 100):>6}%{m["context_switches"]:>10}')


def save_plot(args, results, s):
    """Save a color Gantt chart if --plot was given."""
    if args.plot:
        from .plot import plot_gantt
        print("saved", plot_gantt(results, args.plot, s["description"]))


def run(args):
    """Entry point for `python cli.py scheduling ...`."""
    try:
        s = load_input(args)
        names = list(ALGORITHMS) if args.algo == "all" else [args.algo]
        results = [run_algorithm(n, s["processes"], **_options(s)) for n in names]
    except (OSError, ValueError, TypeError, KeyError) as error:
        raise SystemExit(f"scheduling: {error}")

    if s["description"]:
        print(s["description"])
    q = " ".join("fcfs" if x is None else fmt_time(x) for x in s["mlfq_quanta"])
    print(f'{len(s["processes"])} processes | RR quantum {fmt_time(s["quantum"])} | '
          f'MLFQ quanta {q}, boost {s["boost"] or "off"} | '
          f'switch cost {fmt_time(s["switch_cost"])}')
    print()

    # One algorithm: show its details. Several: show the comparison first.
    if len(results) == 1:
        r = results[0]
        print(f'{r["algorithm"]} {DESCRIPTIONS[r["algorithm"]]}')
        print(ascii_gantt(r))
        print()
        print_process_table(r)
        print()
        print_comparison(results)
        save_plot(args, results, s)
        return

    print_comparison(results)
    best = min(results, key=lambda r: r["metrics"]["avg_waiting"])
    resp = min(results, key=lambda r: r["metrics"]["avg_response"])
    print(f'Lowest average waiting time: {best["algorithm"]} ({best["metrics"]["avg_waiting"]}); '
          f'lowest average response time: {resp["algorithm"]} '
          f'({resp["metrics"]["avg_response"]})')
    if args.gantt:
        for r in results:
            print()
            print(ascii_gantt(r))
    if args.table:
        for r in results:
            print(f'\n{r["algorithm"]}')
            print_process_table(r)
    save_plot(args, results, s)
