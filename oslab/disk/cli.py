"""CLI hook for the disk module (called from the top-level cli.py).

    python cli.py disk --data data/disk/textbook.json
    python cli.py disk --data data/disk/textbook.json --algo scan --track
    python cli.py disk --data data/disk/worst_case.json --plot disk.png
    python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53
    python cli.py disk --data data/disk/starvation.json        # requests arrive over time
"""
import json

from . import dynamic
from .algorithms import ALGORITHMS, compare


def register(sub):
    p = sub.add_parser("disk", help="Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK")
    p.add_argument("--data", help="JSON file with requests (or arrivals), head, cylinders, direction")
    p.add_argument("--requests", type=int, nargs="+")
    p.add_argument("--head", type=int)
    p.add_argument("--cylinders", type=int, help="number of cylinders (default 200)")
    p.add_argument("--direction", choices=["up", "down"], help="initial sweep direction (default up)")
    p.add_argument("--algo", choices=list(ALGORITHMS) + ["all"], default="all")
    p.add_argument("--no-jump-cost", action="store_true",
                   help="don't count the C-SCAN/C-LOOK return jump")
    p.add_argument("--track", action="store_true",
                   help="print a text track of the head movement for each algorithm")
    p.add_argument("--plot", metavar="FILE.png", help="save a head-movement plot")
    p.set_defaults(func=run)


def load_input(args):
    """Merge --data file with command-line flags (flags win). Returns a settings dict.

    A data file may hold "requests" (fixed queue) or "arrivals" ([time, cylinder] pairs).
    """
    settings = {"requests": None, "arrivals": None, "head": None,
                "cylinders": 200, "direction": "up"}
    if args.data:
        with open(args.data) as f:
            settings.update(json.load(f))
    for key in ("requests", "head", "cylinders", "direction"):
        value = getattr(args, key, None)
        if value is not None:
            settings[key] = value
    if args.requests:                      # explicit requests on the command line win
        settings["arrivals"] = None

    if settings["head"] is None or not (settings["requests"] or settings["arrivals"]):
        raise SystemExit("disk: give --data FILE, or both --requests and --head")
    cylinders = settings["cylinders"]
    if not isinstance(cylinders, int) or cylinders < 1:
        raise SystemExit("disk: cylinders must be a positive whole number")
    if settings["direction"] not in ("up", "down"):
        raise SystemExit('disk: direction must be "up" or "down"')
    positions = ([c for _, c in settings["arrivals"]] if settings["arrivals"]
                 else list(settings["requests"]))
    for position in positions + [settings["head"]]:
        if not 0 <= position < cylinders:
            raise SystemExit(f"disk: cylinder {position} is outside 0..{cylinders - 1}")
    if settings["arrivals"] and any(t < 0 for t, _ in settings["arrivals"]):
        raise SystemExit("disk: arrival times can't be negative")
    return settings


def run(args):
    s = load_input(args)
    if s["arrivals"]:
        return run_arrivals(args, s)

    count_jump = not args.no_jump_cost
    if args.algo == "all":
        results = compare(s["requests"], s["head"], s["cylinders"], s["direction"], count_jump)
    else:
        results = [ALGORITHMS[args.algo](s["requests"], s["head"], cylinders=s["cylinders"],
                                         direction=s["direction"], count_jump=count_jump)]
    print(f'Head starts at {s["head"]}, {len(s["requests"])} requests, '
          f'{s["cylinders"]} cylinders, direction {s["direction"]}')
    print(f'{"Algorithm":<8} {"Total":>6} {"Avg":>7} {"MaxWait":>8} {"AvgWait":>8}   Path')
    for r in results:
        print(f'{r["algorithm"]:<8} {r["total"]:>6} {r["average"]:>7} '
              f'{r["max_wait"]:>8} {r["avg_wait"]:>8}   ' + " -> ".join(map(str, r["path"])))
    if len(results) > 1:
        best = min(results, key=lambda r: r["total"])
        print(f'Least head movement: {best["algorithm"]} ({best["total"]} cylinders)')
        print("Wait = head movement before a request is served. With a fixed queue the last "
              "request always waits about the total;\nrun data/disk/starvation.json to see "
              "SSTF starve a request while the SCAN family does not.")
    if args.track:
        from .plot import ascii_track
        for r in results:
            print()
            print(ascii_track(r, s["cylinders"]))
    if args.plot:
        from .plot import plot_head_movement
        print("saved", plot_head_movement(results, args.plot, s["cylinders"]))


def run_arrivals(args, s):
    """Requests that arrive over time (see oslab/disk/dynamic.py)."""
    names = list(dynamic.POLICIES) if args.algo == "all" else [args.algo]
    results = [dynamic.simulate(n, s["arrivals"], s["head"], s["cylinders"], s["direction"])
               for n in names]
    if s.get("description"):
        print(s["description"])
    print(f'Head starts at {s["head"]}, {len(s["arrivals"])} requests arriving over time, '
          f'{s["cylinders"]} cylinders, direction {s["direction"]}')
    print(f'{"Algorithm":<8} {"Movement":>9} {"AvgResponse":>12} {"MaxResponse":>12}')
    for r in results:
        print(f'{r["algorithm"]:<8} {r["total"]:>9} {r["avg_response"]:>12} {r["max_response"]:>12}')
    if len(results) > 1:
        best = min(results, key=lambda r: r["max_response"])
        worst = max(results, key=lambda r: r["max_response"])
        print(f'Lowest worst-case response: {best["algorithm"]} ({best["max_response"]} ticks); '
              f'highest: {worst["algorithm"]} ({worst["max_response"]} ticks)')
    if args.plot:
        from .plot import trace_figure
        far = max(s["arrivals"], key=lambda a: abs(a[1] - s["head"]))[1]
        trace_figure(results, s["cylinders"], highlight=far).savefig(args.plot, dpi=120)
        print("saved", args.plot)
