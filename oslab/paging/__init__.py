"""Page replacement: FIFO, LRU, OPT.

Every algorithm takes (pages, num_frames) and returns a dict:
    {"algorithm", "frames", "faults", "hits",
     "steps": [{"page", "frames", "hit", "evicted"}, ...]}
"""

from .fifo import fifo
from .lru import lru
from .opt import opt

ALGORITHMS = {"fifo": fifo, "lru": lru, "opt": opt}


def compare(pages, num_frames):
    """Run the SAME reference string through every algorithm."""
    return [fn(pages, num_frames) for fn in ALGORITHMS.values()]
