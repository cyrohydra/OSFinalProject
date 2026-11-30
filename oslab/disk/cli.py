"""CLI hook for the disk module (called from the top-level cli.py).

    python cli.py disk --data data/disk/textbook.json
    python cli.py disk --data data/disk/worst_case.json --plot disk.png
    python cli.py disk --requests 98 183 37 122 14 124 65 67 --head 53
"""
import json

from .algorithms import ALGORITHMS, compare


def register(sub):
    p = sub.add_parser("disk", help="Disk scheduling: FCFS, SSTF, SCAN, C-SCAN, LOOK, C-LOOK")
    p.add_argument("--data", help="JSON file with requests, head, cylinders, direction")
    p.add_argument("--requests", type=int, nargs="+")
    p.add_argument("--head", type=int)
    p.add_argument("--cylinders", type=int, help="number of cylinders (default 200)")
    p.add_argument("--direction", choices=["up", "down"], help="initial sweep direction (default up)")
    p.add_argument("--algo", choices=list(ALGORITHMS) + ["all"], default="all")
    p.add_argument("--no-jump-cost", action="store_true",
                   help="don't count the C-SCAN/C-LOOK return jump")
    p.add_argument("--plot", metavar="FILE.png", help="save a head-movement plot")
    p.set_defaults(func=run)


def load_input(args):
    """Merge --data file with command-line flags (flags win). Returns a settings dict."""
    settings = {"requests": None, "head": None, "cylinders": 200, "direction": "up"}
    if args.data:
        with open(args.data) as f:
            settings.update(json.load(f))
    for key in ("requests", "head", "cylinders", "direction"):
        value = getattr(args, key)
        if value is not None:
            settings[key] = value
    if not settings["requests"] or settings["head"] is None:
        raise SystemExit("disk: give --data FILE, or both --requests and --head")
    cylinders = settings["cylinders"]
    for position in settings["requests"] + [settings["head"]]:
        if not 0 <= position < cylinders:
            raise SystemExit(f"disk: cylinder {position} is outside 0..{cylinders - 1}")
    return settings


def run(args):
    s = load_input(args)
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
        best = min(results, key=lambda r: r["max_wait"])
        worst = max(results, key=lambda r: r["max_wait"])
        print(f'Lowest worst-case wait: {best["algorithm"]} ({best["max_wait"]}); '
              f'highest: {worst["algorithm"]} ({worst["max_wait"]})')
    if args.plot:
        from .plot import plot_head_movement
        print("saved", plot_head_movement(results, args.plot))