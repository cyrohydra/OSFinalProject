"""FIFO (First In, First Out) page replacement.

Rule: on a page fault with every frame full, throw out the page that was
LOADED the longest time ago.

Like the textbook, we keep a FIFO queue of the pages in memory:
new pages join the back, and the victim is taken from the front.

Example:
    fifo([7, 0, 1, 2, 0, 3, 0, 4], 3)["faults"]   ->  7
"""


def fifo(pages, num_frames):
    if num_frames < 1:
        raise ValueError("need at least 1 frame")
    frames = []      # what is in memory right now, one item per frame slot
    queue = []       # the same pages in the order they were loaded (front = oldest)
    faults = 0
    steps = []       # one record per request (used to print the table)

    for page in pages:
        evicted = None

        if page in frames:
            hit = True                        # already in memory: nothing to do
        else:
            hit = False
            faults += 1
            if len(frames) < num_frames:
                frames.append(page)           # a free frame is still available
            else:
                victim = queue.pop(0)         # oldest page = front of the queue
                evicted = victim
                frames[frames.index(victim)] = page
            queue.append(page)                # new page joins the back of the queue

        steps.append({"page": page, "frames": list(frames),
                      "hit": hit, "evicted": evicted})

    return {"algorithm": "FIFO", "frames": num_frames, "faults": faults,
            "hits": len(pages) - faults, "steps": steps}
