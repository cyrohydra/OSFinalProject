"""LRU (Least Recently Used) page replacement.

Rule: on a page fault with every frame full, throw out the page that was
USED the longest time ago. The past is used as a guess for the future.

Example:
    lru([7, 0, 1, 2, 0, 3, 0, 4], 3)["faults"]   ->  6
"""


def lru(pages, num_frames):
    if num_frames < 1:
        raise ValueError("need at least 1 frame")
    frames = []      # what is in memory right now, one item per frame slot
    last_used = {}   # page -> the time (position in the string) it was last used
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
                # find the page in memory with the oldest "last used" time
                victim = frames[0]
                for p in frames:
                    if last_used[p] < last_used[victim]:
                        victim = p
                evicted = victim
                frames[frames.index(victim)] = page

        last_used[page] = time   # a hit or a fault both count as a use
        steps.append({"page": page, "frames": list(frames),
                      "hit": hit, "evicted": evicted})

    return {"algorithm": "LRU", "frames": num_frames, "faults": faults,
            "hits": len(pages) - faults, "steps": steps}
