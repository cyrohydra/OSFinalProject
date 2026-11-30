"""Disk scheduling with requests that ARRIVE OVER TIME.

algorithms.py schedules a fixed queue. That cannot show starvation: with a fixed
queue every request is eventually served. Starvation happens when new requests
keep arriving near the head. SSTF keeps picking them and a far request waits
"forever", while SCAN-based algorithms reach every cylinder once per sweep.

Model (kept simple on purpose):
  * time is in ticks; the head moves 1 cylinder per tick
  * a request is (arrival_time, cylinder); it can be served once it has arrived
  * response time = tick it was served - arrival tick
  * C-SCAN / C-LOOK return jumps also move 1 cylinder per tick and serve nothing

Every policy returns a dict:
    {"algorithm", "total" (head movement), "served": [{"cylinder", "arrival",
     "served_at", "response"}, ...], "avg_response", "max_response",
     "trace": [head position at tick 0, 1, 2, ...]}
"""

MAX_TICKS = 1_000_000          # safety stop for bad input


def _pick_fcfs(pending, pos, state, end):
    return pending[0]["cylinder"]


def _pick_sstf(pending, pos, state, end):
    # nearest request; ties go to the one that arrived first (pending is in arrival order)
    return min(pending, key=lambda r: abs(r["cylinder"] - pos))["cylinder"]


def _pick_scan(pending, pos, state, end):
    if state["dir"] == 1 and pos == end:
        state["dir"] = -1
    elif state["dir"] == -1 and pos == 0:
        state["dir"] = 1
    return end if state["dir"] == 1 else 0          # always sweep to the edge


def _pick_look(pending, pos, state, end):
    ahead = [r["cylinder"] for r in pending if (r["cylinder"] - pos) * state["dir"] > 0]
    if not ahead:
        state["dir"] = -state["dir"]                 # nothing further this way: turn
        ahead = [r["cylinder"] for r in pending if (r["cylinder"] - pos) * state["dir"] > 0]
    if not ahead:
        return pos
    return min(ahead) if state["dir"] == 1 else max(ahead)


def _pick_cscan(pending, pos, state, end):
    if state["returning"]:
        return state["return_to"]
    if pos == end:
        state["returning"], state["return_to"] = True, 0   # jump back to cylinder 0
        return 0
    return end


def _pick_clook(pending, pos, state, end):
    if state["returning"]:
        return state["return_to"]
    ahead = [r["cylinder"] for r in pending if r["cylinder"] > pos]
    if ahead:
        return min(ahead)
    lowest = min(r["cylinder"] for r in pending)
    if lowest < pos:                                 # jump back to the lowest request
        state["returning"], state["return_to"] = True, lowest
        return lowest
    return pos


POLICIES = {"fcfs": ("FCFS", _pick_fcfs), "sstf": ("SSTF", _pick_sstf),
            "scan": ("SCAN", _pick_scan), "cscan": ("C-SCAN", _pick_cscan),
            "look": ("LOOK", _pick_look), "clook": ("C-LOOK", _pick_clook)}


def _run_up(name, arrivals, head, cylinders):
    """Simulate one policy with the initial sweep direction = up."""
    label, pick = POLICIES[name]
    end = cylinders - 1
    queue = sorted(({"arrival": t, "cylinder": c, "order": i}
                    for i, (t, c) in enumerate(arrivals)),
                   key=lambda r: (r["arrival"], r["order"]))
    pending, served, trace = [], [], [head]
    state = {"dir": 1, "returning": False, "return_to": 0}
    pos, t, total, nxt = head, 0, 0, 0

    while nxt < len(queue) or pending:
        if t > MAX_TICKS:
            raise RuntimeError("disk simulation did not finish")
        while nxt < len(queue) and queue[nxt]["arrival"] <= t:
            pending.append(queue[nxt])
            nxt += 1

        # serve requests at the head's cylinder (not while doing a return jump)
        if not state["returning"]:
            if name == "fcfs":       # strict order: only the oldest request
                while pending and pending[0]["cylinder"] == pos:
                    r = pending.pop(0)
                    served.append({"cylinder": r["cylinder"], "arrival": r["arrival"],
                                   "served_at": t, "response": t - r["arrival"]})
            else:
                for r in [r for r in pending if r["cylinder"] == pos]:
                    pending.remove(r)
                    served.append({"cylinder": r["cylinder"], "arrival": r["arrival"],
                                   "served_at": t, "response": t - r["arrival"]})

        if pending or state["returning"]:
            target = pick(pending, pos, state, end)
            if target != pos:
                pos += 1 if target > pos else -1
                total += 1
            if state["returning"] and pos == state["return_to"]:
                state["returning"] = False           # jump finished; serve here next tick
        elif nxt < len(queue):
            pass                     # idle: wait for the next request to arrive
        else:
            break
        t += 1
        trace.append(pos)

    responses = [s["response"] for s in served]
    return {"algorithm": label, "total": total, "served": served,
            "avg_response": round(sum(responses) / len(responses), 2) if responses else 0.0,
            "max_response": max(responses, default=0), "trace": trace}


def simulate(name, arrivals, head, cylinders=200, direction="up"):
    """Run one policy ("fcfs", "sstf", "scan", "cscan", "look", "clook").

    arrivals: list of (arrival_time, cylinder) pairs.
    """
    if direction == "up":
        return _run_up(name, arrivals, head, cylinders)
    end = cylinders - 1                              # mirror the disk, as in algorithms.py
    r = _run_up(name, [(t, end - c) for t, c in arrivals], end - head, cylinders)
    for s in r["served"]:
        s["cylinder"] = end - s["cylinder"]
    r["trace"] = [end - p for p in r["trace"]]
    return r


def compare(arrivals, head, cylinders=200, direction="up"):
    """Run the SAME arrival stream through every policy."""
    return [simulate(name, arrivals, head, cylinders, direction) for name in POLICIES]


def starvation_workload(far=190, band=(40, 60), every=3, duration=600, seed=1):
    """One request at cylinder `far` at time 0, then a steady stream of requests
    near the head (inside `band`) every `every` ticks for `duration` ticks."""
    import random
    rng = random.Random(seed)
    stream = [(t, rng.randint(*band)) for t in range(1, duration, every)]
    return [(0, far)] + stream


def random_workload(n, rate, cylinders=200, seed=0):
    """n requests at uniformly random cylinders; on average `rate` arrivals per tick."""
    import random
    rng = random.Random(seed)
    t, out = 0.0, []
    for _ in range(n):
        t += rng.expovariate(rate)
        out.append((int(t), rng.randrange(cylinders)))
    return out
