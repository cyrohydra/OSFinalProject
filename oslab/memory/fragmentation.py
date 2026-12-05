"""Internal and external fragmentation tracking.

Definitions used throughout this module:

internal fragmentation
    Units inside allocated blocks that their owners did not ask for:
    sum(block size - requested size). Caused by rounding to the allocation unit.

external fragmentation
    Free units outside the largest hole: total free - largest hole. They are
    free but cannot serve a request as large as the total free space.
    As a ratio: 1 - largest hole / total free (0 when nothing is free).

external failure
    A request that fails although total free space was enough for it.
"""

from .allocator import RESERVED, Allocator


def measure(memory):
    """Fragmentation snapshot of an Allocator."""
    sizes = [h.size for h in memory.holes()]
    free, largest = sum(sizes), max(sizes, default=0)
    used = [b for b in memory.blocks if not b.free and b.owner != RESERVED]
    return {
        "free": free,
        "holes": len(sizes),
        "largest_hole": largest,
        "internal": sum(b.size - b.requested for b in used),
        "external": free - largest,
        "external_ratio": 1 - largest / free if free else 0.0,
    }


def simulate(events, strategy, size=None, unit=1, holes=None):
    """Run alloc/free events and record the layout and metrics after each one.

    events: [{"op": "alloc", "id": "A", "size": 100}, {"op": "free", "id": "A"}]
    Give either size (one empty memory) or holes (preset hole sizes).
    Freeing a request that failed earlier is skipped, not an error.
    """
    if (size is None) == (holes is None):
        raise ValueError("give exactly one of size or holes")
    memory = (Allocator(size, strategy, unit) if holes is None
              else Allocator.from_holes(holes, strategy, unit))
    failed, steps = set(), []
    requests = failures = external_failures = 0

    for number, event in enumerate(events, start=1):
        try:
            op, owner = event["op"], str(event["id"])
            amount = event["size"] if op == "alloc" else None
        except (KeyError, TypeError) as error:
            raise ValueError(f"event {number} is missing or has a malformed field: {error}") from error
        ok = True
        if op == "alloc":
            free_before = measure(memory)["free"]
            block = memory.allocate(owner, amount)
            requests += 1
            failed.discard(owner)
            if block:
                text = f"alloc {owner} {amount}: placed at {block.start}, takes {block.size}"
            else:
                ok = False
                failures += 1
                failed.add(owner)
                external = free_before >= memory.rounded(amount)
                external_failures += external
                why = "external fragmentation" if external else "not enough free memory"
                text = f"alloc {owner} {amount}: FAILED ({why})"
        elif op == "free":
            if owner in failed:
                failed.discard(owner)
                text = f"free {owner}: skipped, its allocation had failed"
            else:
                hole = memory.free(owner)
                text = f"free {owner}: hole at {hole.start}, size {hole.size}"
        else:
            raise ValueError(f"event {number}: op must be 'alloc' or 'free', got {op!r}")
        steps.append({"event": text, "ok": ok, **measure(memory),
                      "layout": [{"start": b.start, "size": b.size, "owner": b.owner,
                                  "requested": b.requested} for b in memory.blocks]})

    return {"strategy": strategy, "size": memory.size, "unit": unit, "steps": steps,
            "requests": requests, "failures": failures,
            "external_failures": external_failures, "final": measure(memory)}


def format_layout(layout):
    """One-line text picture of a layout: [owner start-end] ..."""
    parts = []
    for b in layout:
        name = {None: "free", RESERVED: "reserved"}.get(b["owner"], b["owner"])
        waste = b["size"] - b["requested"] if b["owner"] is not None else 0
        extra = f" +{waste} waste" if waste else ""
        parts.append(f'[{name} {b["start"]}-{b["start"] + b["size"] - 1}{extra}]')
    return " ".join(parts)
