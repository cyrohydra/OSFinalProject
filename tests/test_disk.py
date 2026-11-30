# Textbook example (Silberschatz): queue 98 183 37 122 14 124 65 67, head 53, 200 cylinders
from oslab.disk.algorithms import fcfs, sstf, scan, cscan, look, clook

Q, H = [98, 183, 37, 122, 14, 124, 65, 67], 53

def test_fcfs():  assert fcfs(Q, H)["total"] == 640
def test_sstf():  assert sstf(Q, H)["total"] == 236
def test_scan_down():  assert scan(Q, H, 200, "down")["total"] == 236
def test_look_down():  assert look(Q, H, 200, "down")["total"] == 208
def test_cscan_up():   assert cscan(Q, H, 200, "up")["total"] == 382
def test_clook_up():   assert clook(Q, H, 200, "up")["total"] == 322
def test_cscan_no_jump_cost():
    assert cscan(Q, H, 200, "up", count_jump=False)["total"] == 183
def test_average():    assert fcfs(Q, H)["average"] == 80.0
def test_empty_queue(): assert fcfs([], H)["total"] == 0


# ---- worst-case wait metric and the --data / validation path ----
def test_fcfs_max_wait_is_total():
    r = fcfs(Q, H)                      # last request is served last
    assert r["max_wait"] == r["total"] == 640

def test_max_wait_ignores_edge_stops():
    # SCAN goes on to cylinder 199 after serving 70, but 199 is not a request:
    # the head moves 149 in total, yet the last REAL request (70) was served after only 20.
    r = scan([60, 70], 50, 200, "up")
    assert r["total"] == 149 and r["max_wait"] == 20

def test_scan_beats_fcfs_and_sstf_worst_case():
    reqs, head = [190, 95, 105, 90, 110, 85, 115, 80, 120, 75, 125, 10], 100
    assert scan(reqs, head)["max_wait"] < sstf(reqs, head)["max_wait"] < fcfs(reqs, head)["max_wait"]
    assert look(reqs, head)["max_wait"] < sstf(reqs, head)["max_wait"]

def test_load_input_from_file_and_validation():
    import argparse, pytest
    from oslab.disk.cli import load_input
    ns = argparse.Namespace(data="data/disk/textbook.json", requests=None, head=None,
                            cylinders=None, direction=None)
    assert load_input(ns)["head"] == 53
    bad = argparse.Namespace(data=None, requests=[250], head=10, cylinders=200, direction=None)
    with pytest.raises(SystemExit):
        load_input(bad)

# ---- more edge cases ----
from oslab.disk import dynamic

def test_scan_up_textbook():          # 53 -> 199 -> 14
    assert scan(Q, H, 200, "up")["total"] == (199 - 53) + (199 - 14)

def test_look_up_and_clook_down():
    assert look(Q, H, 200, "up")["total"] == (183 - 53) + (183 - 14)
    assert clook(Q, H, 200, "down")["total"] == (53 - 14) + (183 - 14) + (183 - 65)

def test_clook_no_jump_cost():
    assert clook(Q, H, 200, "up", count_jump=False)["total"] == 322 - (183 - 14)

def test_every_request_served_once():
    for fn in (fcfs, sstf, scan, cscan, look, clook):
        r = fn(Q + [53, 0, 199, 0], H)
        served = [s["to"] for s in r["steps"] if s["kind"] != "edge"]
        assert sorted(served) == sorted(Q + [53, 0, 199, 0]), r["algorithm"]

def test_request_at_head_costs_nothing():
    assert sstf([53], 53)["total"] == 0 and look([53], 53)["total"] == 0

def test_cscan_request_at_zero_is_served_by_jump():
    r = cscan([0, 10], 100, 200, "up")
    assert r["path"] == [100, 199, 0, 10] and r["total"] == 99 + 199 + 10

def test_steps_add_up_to_total():
    for fn in (fcfs, sstf, scan, cscan, look, clook):
        r = fn(Q, H)
        assert sum(s["distance"] for s in r["steps"]) == r["total"]


# ---- requests arriving over time ----
def test_dynamic_matches_static_when_everything_arrives_at_once():
    for name, fn in [("fcfs", fcfs), ("sstf", sstf), ("scan", scan),
                     ("cscan", cscan), ("look", look), ("clook", clook)]:
        for d in ("up", "down"):
            static = fn(Q, H, cylinders=200, direction=d)
            dyn = dynamic.simulate(name, [(0, c) for c in Q], H, 200, d)
            assert dyn["total"] == static["total"], (name, d)
            assert len(dyn["served"]) == len(Q)

def test_sstf_starves_far_request_but_scan_does_not():
    arrivals = dynamic.starvation_workload()
    wait = {r["algorithm"]: next(s["response"] for s in r["served"] if s["cylinder"] == 190)
            for r in dynamic.compare(arrivals, 50)}
    assert wait["SSTF"] > 600                   # waits until the nearby stream stops
    for name in ("SCAN", "C-SCAN", "LOOK", "C-LOOK"):
        assert wait[name] == 140                # reached on the first sweep up

def test_dynamic_serves_everything_on_random_input():
    for seed in range(30):
        arrivals = dynamic.random_workload(40, 0.05, seed=seed)
        for r in dynamic.compare(arrivals, seed * 6 % 200, 200, "down" if seed % 2 else "up"):
            assert len(r["served"]) == 40, r["algorithm"]
            assert all(s["response"] >= 0 for s in r["served"])

def test_cli_arrivals_file_loads():
    import argparse
    from oslab.disk.cli import load_input
    ns = argparse.Namespace(data="data/disk/starvation.json", requests=None, head=None,
                            cylinders=None, direction=None)
    s = load_input(ns)
    assert s["arrivals"] and s["head"] == 50

def test_ascii_track_has_a_row_per_stop():
    from oslab.disk.plot import ascii_track
    r = cscan(Q, H)
    assert len(ascii_track(r).splitlines()) == 2 + len(r["path"])
