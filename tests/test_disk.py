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