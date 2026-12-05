"""Tests for memory. Use hand-checked textbook examples."""
import argparse
import random

import pytest

from oslab.memory.allocator import Allocator
from oslab.memory.cli import load
from oslab.memory.fragmentation import measure, simulate
from oslab.memory.strategies import STRATEGIES

# Silberschatz: holes 100 500 200 300 600, requests 212 417 112 426
HOLES = [100, 500, 200, 300, 600]
EVENTS = [{"op": "alloc", "id": f"P{i}", "size": s}
          for i, s in enumerate([212, 417, 112, 426], start=1)]


@pytest.mark.parametrize("strategy, remaining, failures", [
    ("first", [100, 176, 200, 300, 183], 1),
    ("best",  [100, 83, 88, 88, 174], 0),
    ("worst", [100, 83, 200, 300, 276], 1),
    ("next",  [100, 288, 200, 300, 71], 1),
])
def test_textbook(strategy, remaining, failures):
    r = simulate(EVENTS, strategy, holes=HOLES)
    assert [b["size"] for b in r["steps"][-1]["layout"] if b["owner"] is None] == remaining
    assert r["failures"] == r["external_failures"] == failures


def filled(strategy="first"):
    m = Allocator(300, strategy)
    for name in "ABC":
        m.allocate(name, 100)
    return m


@pytest.mark.parametrize("order", ["ABC", "CBA", "ACB", "BAC"])
def test_coalescing_restores_one_hole(order):
    m = filled()
    for name in order:
        m.free(name)
    assert [(b.start, b.size, b.owner) for b in m.blocks] == [(0, 300, None)]


def test_free_does_not_merge_across_allocated_block():
    m = filled()
    m.free("A")
    m.free("C")
    assert [h.size for h in m.holes()] == [100, 100]
    assert measure(m)["external"] == 100 and measure(m)["external_ratio"] == 0.5
    assert m.allocate("D", 150) is None


def test_next_fit_wraps_around():
    m = filled("next")
    m.free("A")
    assert m.allocate("D", 50).start == 0       # cursor was at the end of memory


def test_next_fit_uses_hole_containing_cursor():
    m = Allocator(300, "next")
    m.allocate("A", 100)
    m.allocate("B", 100)                        # cursor = 200
    m.free("B")                                 # merges into hole 100..299
    assert m.allocate("C", 150).start == 100


def test_internal_fragmentation_from_unit():
    m = Allocator(64, unit=16)
    assert m.allocate("A", 17).size == 32
    assert measure(m)["internal"] == 15
    m.free("A")
    assert measure(m)["internal"] == 0


def test_failure_kinds_and_skipped_free():
    r = simulate([{"op": "alloc", "id": "A", "size": 200},
                  {"op": "free", "id": "A"}], "first", size=100)
    assert (r["failures"], r["external_failures"]) == (1, 0)
    assert "skipped" in r["steps"][1]["event"]


def test_invalid_operations():
    m = filled()
    for bad in (lambda: m.allocate("A", 1), lambda: m.allocate("Z", 0),
                lambda: m.free("Z"), lambda: m.free(None),
                lambda: Allocator(0), lambda: Allocator(10, "quick"),
                lambda: simulate([{"op": "alloc"}], "first", size=10),
                lambda: simulate([], "first")):
        with pytest.raises(ValueError):
            bad()


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_random_operations_keep_invariants(strategy):
    rng, m, live = random.Random(1), Allocator(1000, strategy, unit=8), []
    for i in range(2000):
        if live and rng.random() < 0.45:
            m.free(live.pop(rng.randrange(len(live))))
        elif m.allocate(str(i), rng.randint(1, 120)):
            live.append(str(i))
        assert m.blocks[0].start == 0 and m.blocks[-1].end == 1000
        for a, b in zip(m.blocks, m.blocks[1:]):
            assert a.end == b.start and not (a.free and b.free)


@pytest.mark.parametrize("name", ["textbook", "workload"])
def test_sample_data_runs(name):
    settings = load(argparse.Namespace(data=f"data/memory/{name}.json", unit=None))
    for strategy in STRATEGIES:
        assert simulate(strategy=strategy, **settings)["steps"]
