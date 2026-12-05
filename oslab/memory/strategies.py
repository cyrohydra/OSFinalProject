"""First, Best, Worst and Next Fit placement strategies.

Each strategy takes the holes in address order, the number of units needed and
the Next Fit cursor, and returns the chosen hole (or None if nothing fits).
Ties in Best and Worst Fit go to the lowest address.
"""


def first_fit(holes, size, cursor=0):
    return next((h for h in holes if h.size >= size), None)


def best_fit(holes, size, cursor=0):
    return min((h for h in holes if h.size >= size), key=lambda h: h.size, default=None)


def worst_fit(holes, size, cursor=0):
    return max((h for h in holes if h.size >= size), key=lambda h: h.size, default=None)


def next_fit(holes, size, cursor=0):
    """First Fit starting where the previous allocation ended, wrapping around.

    If coalescing has left the cursor inside a hole, that hole is searched first.
    """
    after = [h for h in holes if h.end > cursor]
    before = [h for h in holes if h.end <= cursor]
    return first_fit(after + before, size)


STRATEGIES = {"first": first_fit, "best": best_fit, "worst": worst_fit, "next": next_fit}
LABELS = {"first": "First Fit", "best": "Best Fit", "worst": "Worst Fit", "next": "Next Fit"}
