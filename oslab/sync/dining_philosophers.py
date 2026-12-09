"""Dining philosophers: a version that deadlocks and a version that cannot.

Each philosopher is a thread and each fork is a lock. Philosopher i sits
between fork i (left) and fork (i + 1) % n (right).

unsafe:  everyone takes the left fork, then the right. If all hold their left
         fork at once, each waits on a neighbour forever (circular wait).
ordered: everyone takes the lower-numbered fork first. A cycle of waiting
         threads is then impossible, so there is no deadlock.
fair:    a monitor hands out both forks at once, and a hungry philosopher never
         jumps ahead of a neighbour who has been hungry longer. No deadlock,
         and each neighbour can eat at most once while you wait (no starvation).

A shared meal counter is updated by every thread and protected by a mutex.
"""

import argparse
import threading
import time
from dataclasses import dataclass


STRATEGIES = ("unsafe", "ordered", "fair")
PAUSE = 0.001  # seconds spent eating, and again thinking


@dataclass
class Result:
    meals: list[int]  # meals eaten by each philosopher
    deadlocked: bool
    total_meals: int  # shared counter, updated under a mutex
    max_bypass: int  # most neighbour meals seen during one wait (fair only)
    events: list[tuple[int, str]]  # (philosopher, "hungry" | "eating" | "done")


def dine(n=5, meals=100, strategy="fair", timeout=1.0):
    """Run the simulation and report what happened.

    A philosopher who waits longer than `timeout` seconds for a fork gives up
    and flags a deadlock, so the unsafe run ends instead of hanging. This is a
    heuristic: a very small timeout on a loaded machine could flag a slow run.
    """
    if n < 2:
        raise ValueError("need at least 2 philosophers")
    if meals < 1:
        raise ValueError("meals must be at least 1")
    if strategy not in STRATEGIES:
        raise ValueError(f"unknown strategy: {strategy}")

    forks = [threading.Lock() for _ in range(n)]
    eaten = [0] * n
    stop = threading.Event()
    # In the unsafe run, make everyone pick up the left fork before anyone
    # reaches for the right, so the deadlock happens every time.
    all_hold_left = threading.Barrier(n)

    # Start together, so the philosophers really compete for forks.
    seated = threading.Barrier(n)

    total = 0
    events = []
    data_lock = threading.Lock()  # protects total and events

    # Monitor state for the fair strategy, all protected by `table`.
    table = threading.Condition()
    fork_free = [True] * n
    hungry_since = [None] * n  # ticket number while waiting
    bypassed = [0] * n
    next_ticket = 0
    max_bypass = 0

    def log(i, state):
        with data_lock:
            events.append((i, state))

    def eat(i):
        nonlocal total
        log(i, "eating")
        eaten[i] += 1  # only thread i writes this slot
        with data_lock:
            total += 1
        time.sleep(PAUSE)
        log(i, "done")

    def neighbours(i):
        return {(i - 1) % n, (i + 1) % n}

    def may_eat(i):
        return (
            fork_free[i]
            and fork_free[(i + 1) % n]
            and all(
                hungry_since[j] is None or hungry_since[j] > hungry_since[i]
                for j in neighbours(i)
            )
        )

    def fair_meal(i):
        nonlocal next_ticket, max_bypass
        left, right = i, (i + 1) % n
        with table:
            hungry_since[i] = next_ticket
            next_ticket += 1
            bypassed[i] = 0
            log(i, "hungry")
            if not table.wait_for(lambda: may_eat(i), timeout=timeout):
                stop.set()
                return False
            hungry_since[i] = None
            fork_free[left] = fork_free[right] = False
            max_bypass = max(max_bypass, bypassed[i])
            for j in neighbours(i):
                if hungry_since[j] is not None:
                    bypassed[j] += 1
            # Someone may have been waiting only for us to stop being older.
            table.notify_all()
        try:
            eat(i)
        finally:
            with table:
                fork_free[left] = fork_free[right] = True
                table.notify_all()
        return True

    def take(fork):
        if forks[fork].acquire(timeout=timeout):
            return True
        stop.set()
        return False

    def philosopher(i):
        seated.wait()
        if strategy == "fair":
            for _ in range(meals):
                if stop.is_set() or not fair_meal(i):
                    return
                time.sleep(PAUSE)  # think
            return

        first, second = i, (i + 1) % n
        if strategy == "ordered":
            first, second = sorted((first, second))

        for meal in range(meals):
            if stop.is_set():
                return
            log(i, "hungry")
            if not take(first):
                return
            try:
                if strategy == "unsafe" and meal == 0:
                    all_hold_left.wait()
                if not take(second):
                    # Keep holding the first fork until every waiter has timed
                    # out, otherwise a neighbour could slip through and eat.
                    if strategy == "unsafe":
                        threading.Event().wait(timeout)
                    return
                try:
                    eat(i)
                finally:
                    forks[second].release()
            finally:
                forks[first].release()
            time.sleep(PAUSE)  # think

    threads = [threading.Thread(target=philosopher, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return Result(eaten, stop.is_set(), total, max_bypass, events)


def timeline(events, n, width=60):
    """One row per philosopher, one column per event: h hungry, E eating."""
    state = ["."] * n
    rows = [""] * n
    for who, what in events[:width]:
        state[who] = {"hungry": "h", "eating": "E", "done": "."}[what]
        for i in range(n):
            rows[i] += state[i]
    return "\n".join(f"P{i:<3}{row}" for i, row in enumerate(rows))


def add_arguments(parser):
    """Options shared by `python cli.py sync` and running this file directly."""
    parser.add_argument("--strategy", choices=STRATEGIES, default="fair")
    parser.add_argument("-n", type=int, default=5, help="number of philosophers")
    parser.add_argument("--meals", type=int, default=100, help="meals per philosopher")
    parser.add_argument("--timeout", type=float, default=1.0, help="seconds before declaring deadlock")
    parser.add_argument("--timeline", action="store_true", help="show the first 60 events")


def run(args):
    if args.n < 2 or args.meals < 1 or args.timeout <= 0:
        raise SystemExit("sync: need n >= 2, meals >= 1 and timeout > 0")

    result = dine(args.n, args.meals, args.strategy, args.timeout)
    for i, count in enumerate(result.meals):
        print(f"philosopher {i}: {count} meals")
    print(f"shared meal counter: {result.total_meals}")
    if args.strategy == "fair":
        print(f"most neighbour meals during one wait: {result.max_bypass}")
    if args.timeline:
        print("timeline (h = hungry, E = eating, . = thinking)")
        print(timeline(result.events, args.n))
    print("DEADLOCK detected" if result.deadlocked else "finished, no deadlock")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Dining philosophers")
    add_arguments(parser)
    args = parser.parse_args(argv)
    run(args)


if __name__ == "__main__":
    main()
