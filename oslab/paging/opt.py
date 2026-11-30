"""OPT (Optimal) page replacement.

Rule: on a page fault with every frame full, throw out the page that will
not be needed for the LONGEST time in the future (or never again).

A real OS can't do this because it can't see the future. We can, because
the whole reference string is given up front, so OPT is used as the
best-possible score to compare FIFO and LRU against.

Example:
    opt([7, 0, 1, 2, 0, 3, 0, 4], 3)["faults"]   ->  6
"""


def next_use(page, pages, start):
    """Position of the next request for `page` at or after `start`.
    Returns infinity if the page is never requested again."""
    for i in range(start, len(pages)):
        if pages[i] == page:
            return i
    return float("inf")


def opt(pages, num_frames):
    if num_frames < 1:
        raise ValueError("need at least 1 frame")
    frames = []
    faults = 0
    steps = []

    for time, page in enumerate(pages):
        evicted = None

        if page in frames:
            hit = True
        else:
            hit = False
            faults += 1
            if len(frames) < num_frames:
                frames.append(page)
            else:
                # find the page in memory whose next use is furthest away
                victim = frames[0]
                for p in frames:
                    if next_use(p, pages, time + 1) > next_use(victim, pages, time + 1):
                        victim = p
                evicted = victim
                frames[frames.index(victim)] = page

        steps.append({"page": page, "frames": list(frames),
                      "hit": hit, "evicted": evicted})

    return {"algorithm": "OPT", "frames": num_frames, "faults": faults,
            "hits": len(pages) - faults, "steps": steps}
