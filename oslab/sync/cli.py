"""CLI hook for the sync module (called from the top-level cli.py).

    python cli.py sync --strategy unsafe
    python cli.py sync --strategy ordered --meals 50
    python cli.py sync --strategy fair --timeline
"""
from .dining_philosophers import add_arguments, run


def register(sub):
    p = sub.add_parser("sync", help="Synchronization: Dining Philosophers")
    add_arguments(p)
    p.set_defaults(func=run)
