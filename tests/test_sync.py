import argparse

import pytest

from oslab.sync.cli import register
from oslab.sync.dining_philosophers import dine


def test_sync_cli_hook_runs(capsys):
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers()
    register(sub)

    args = parser.parse_args(["sync", "--strategy", "ordered", "--meals", "1"])
    args.func(args)

    output = capsys.readouterr().out
    assert "philosopher 0: 1 meals" in output
    assert "shared meal counter: 5" in output
    assert "finished, no deadlock" in output


@pytest.mark.parametrize("strategy", ["ordered", "fair"])
@pytest.mark.parametrize("n", [2, 5, 20])
def test_safe_strategies_everyone_eats(n, strategy):
    result = dine(n=n, meals=200, strategy=strategy, timeout=5)
    assert not result.deadlocked
    assert result.meals == [200] * n
    assert result.total_meals == 200 * n


@pytest.mark.parametrize("n", [2, 5, 20])
def test_unsafe_deadlocks(n):
    result = dine(n=n, meals=10, strategy="unsafe", timeout=0.2)
    assert result.deadlocked
    assert result.meals == [0] * n


@pytest.mark.parametrize("kwargs", [{"n": 1}, {"meals": 0}, {"strategy": "x"}])
def test_bad_arguments(kwargs):
    with pytest.raises(ValueError):
        dine(**kwargs)


@pytest.mark.parametrize("n", [2, 3, 5, 20])
def test_fair_bounds_waiting(n):
    result = dine(n=n, meals=300, strategy="fair", timeout=5)
    assert result.max_bypass <= min(2, n - 1)


@pytest.mark.parametrize("strategy", ["ordered", "fair"])
def test_neighbours_never_eat_together(strategy):
    eating = set()
    for who, what in dine(n=5, meals=200, strategy=strategy, timeout=5).events:
        if what == "eating":
            assert not eating & {(who - 1) % 5, (who + 1) % 5}
            eating.add(who)
        elif what == "done":
            eating.remove(who)


@pytest.mark.parametrize("strategy", ["ordered", "fair"])
def test_philosophers_really_compete(strategy):
    events = dine(n=5, meals=50, strategy=strategy, timeout=5).events
    first_done = next(k for k, e in enumerate(events) if e[1] == "done")
    assert len({who for who, _ in events[: first_done + 1]}) > 1
