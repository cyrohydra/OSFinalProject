"""CLI hook for the memory module (called from the top-level cli.py).

    python cli.py memory --data data/memory/textbook.json
    python cli.py memory --data data/memory/workload.json --algo best
    python cli.py memory --data data/memory/workload.json --unit 16 --algo all
"""
import json

from .fragmentation import format_layout, simulate
from .strategies import LABELS, STRATEGIES


def register(sub):
    p = sub.add_parser("memory", help="Memory allocation: First, Best, Worst, Next Fit")
    p.add_argument("--data", required=True,
                   help="JSON with events and either size or holes (optionally unit)")
    p.add_argument("--algo", choices=list(STRATEGIES) + ["all"], default="all")
    p.add_argument("--unit", type=int, help="allocation unit; requests round up to it (default 1)")
    p.add_argument("--summary", action="store_true", help="skip the layout after each event")
    p.set_defaults(func=run)


def load(args):
    """Read the data file (--unit wins over the file). Raises ValueError if bad."""
    with open(args.data, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or not isinstance(data.get("events"), list):
        raise ValueError("data file needs an 'events' list")
    unit = args.unit if args.unit is not None else data.get("unit", 1)
    return {"events": data["events"], "size": data.get("size"),
            "holes": data.get("holes"), "unit": unit}


def run(args):
    names = list(STRATEGIES) if args.algo == "all" else [args.algo]
    try:
        settings = load(args)
        results = [simulate(strategy=n, **settings) for n in names]
    except (OSError, ValueError, TypeError) as error:
        raise SystemExit(f"memory: {error}")

    if not args.summary:
        for r in results:
            print(f'\n=== {LABELS[r["strategy"]]} ===')
            for i, step in enumerate(r["steps"], start=1):
                print(f'{i:>3}. {step["event"]}')
                print("     " + format_layout(step["layout"]))
                print(f'     holes {step["holes"]}, free {step["free"]}, '
                      f'internal {step["internal"]}, external {step["external"]}')

    print(f'\nMemory {results[0]["size"]} units, allocation unit {results[0]["unit"]}; '
          "fragmentation after the last event")
    print(f'{"Strategy":<10} {"Failed":>7} {"ExtFail":>8} {"Holes":>6} {"Largest":>8} '
          f'{"Internal":>9} {"External":>9} {"Ext %":>6}')
    for r in results:
        end = r["final"]
        print(f'{LABELS[r["strategy"]]:<10} {r["failures"]:>7} {r["external_failures"]:>8} '
              f'{end["holes"]:>6} {end["largest_hole"]:>8} {end["internal"]:>9} '
              f'{end["external"]:>9} {100 * end["external_ratio"]:>5.1f}%')
