"""CLI hook for the paging module (called from the top-level cli.py).

    python cli.py paging --pages 7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1 --frames 3
    python cli.py paging --data data/paging/textbook.json --algo lru --table
    python cli.py paging --pages 1 2 3 4 1 2 5 1 2 3 4 5 --frames 2 3 4 5
"""

import json

from . import ALGORITHMS, compare


def register(sub):
    p = sub.add_parser("paging", help="Page replacement: FIFO, LRU, OPT")
    p.add_argument("--pages", type=int, nargs="+", help="reference string")
    p.add_argument("--frames", type=int, nargs="+",
                   help="number of frames (give several, e.g. 2 3 4 5, to compare)")
    p.add_argument("--data", help="JSON file with 'pages' and 'frames'")
    p.add_argument("--algo", choices=list(ALGORITHMS) + ["all"], default="all")
    p.add_argument("--table", action="store_true",
                   help="print the step-by-step frame table")
    p.set_defaults(func=run)


def print_table(result):
    """Textbook-style table: one column per request, one row per frame."""
    steps = result["steps"]
    print(f'\n{result["algorithm"]} with {result["frames"]} frames')
    print("Page    " + "".join(f'{s["page"]:>3}' for s in steps))
    for slot in range(result["frames"]):
        row = ""
        for s in steps:
            row += f'{s["frames"][slot]:>3}' if slot < len(s["frames"]) else "   "
        print(f"Frame {slot + 1} " + row)
    print("        " + "".join("  ." if s["hit"] else "  F" for s in steps))


def print_frames_comparison(pages, frame_counts, algos):
    """Faults for each algorithm at each frame count (one row per algorithm)."""
    print("\nPage faults by number of frames")
    print(f'{"Frames":<8}' + "".join(f"{n:>5}" for n in frame_counts))
    for name in algos:
        faults = [ALGORITHMS[name](pages, n)["faults"] for n in frame_counts]
        print(f"{name.upper():<8}" + "".join(f"{f:>5}" for f in faults))


def run(args):
    pages, frames = args.pages, args.frames
    if args.data:
        with open(args.data) as f:
            data = json.load(f)
        pages = pages or data["pages"]
        frames = frames or [data["frames"]]
    if not pages or not frames:
        raise SystemExit("paging: give --pages and --frames, or --data FILE")
    if min(frames) < 1:
        raise SystemExit("paging: number of frames must be at least 1")

    algos = list(ALGORITHMS) if args.algo == "all" else [args.algo]
    print("Reference string:", " ".join(map(str, pages)))

    # several frame counts -> show how faults change as frames increase
    if len(frames) > 1:
        print_frames_comparison(pages, frames, algos)
        return

    n = frames[0]
    results = compare(pages, n) if args.algo == "all" else [ALGORITHMS[args.algo](pages, n)]
    print(f'{"Algorithm":<10}{"Frames":>7}{"Faults":>8}{"Hits":>6}{"Fault rate":>12}')
    for r in results:
        rate = r["faults"] / len(pages)
        print(f'{r["algorithm"]:<10}{r["frames"]:>7}{r["faults"]:>8}{r["hits"]:>6}{rate:>11.0%}')

    if args.table:
        for r in results:
            print_table(r)
