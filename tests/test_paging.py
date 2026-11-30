# Page replacement tests. Expected numbers come from the Silberschatz textbook.
from oslab.paging import fifo, lru, opt, compare

TEXTBOOK = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


# --- textbook answers with 3 frames ---
def test_fifo_textbook():  assert fifo(TEXTBOOK, 3)["faults"] == 15
def test_lru_textbook():   assert lru(TEXTBOOK, 3)["faults"] == 12
def test_opt_textbook():   assert opt(TEXTBOOK, 3)["faults"] == 9


# --- Belady's anomaly: FIFO gets WORSE with more frames ---
def test_fifo_belady_anomaly():
    assert fifo(BELADY, 3)["faults"] == 9
    assert fifo(BELADY, 4)["faults"] == 10


def test_lru_and_opt_no_anomaly():
    # LRU and OPT are "stack algorithms": more frames never means more faults
    for algo in (lru, opt):
        counts = [algo(BELADY, n)["faults"] for n in range(1, 8)]
        assert counts == sorted(counts, reverse=True)


# --- general rules every algorithm must follow ---
def test_opt_is_never_beaten():
    for n in range(1, 6):
        best = opt(TEXTBOOK, n)["faults"]
        assert best <= fifo(TEXTBOOK, n)["faults"]
        assert best <= lru(TEXTBOOK, n)["faults"]


def test_faults_plus_hits_equals_requests():
    for r in compare(TEXTBOOK, 3):
        assert r["faults"] + r["hits"] == len(TEXTBOOK)


def test_enough_frames_only_first_loads_fault():
    # with a frame for every distinct page, only the first load of each page faults
    for r in compare(TEXTBOOK, 10):
        assert r["faults"] == len(set(TEXTBOOK))   # 6 distinct pages


def test_one_frame_every_change_faults():
    assert fifo([1, 1, 2, 2, 1], 1)["faults"] == 3


def test_empty_string():
    for r in compare([], 3):
        assert r["faults"] == 0


def test_zero_frames_rejected():
    import pytest
    for algo in (fifo, lru, opt):
        with pytest.raises(ValueError):
            algo(TEXTBOOK, 0)


def test_steps_trace():
    s = fifo([7, 0, 1, 2], 3)["steps"]
    assert s[-1]["frames"] == [2, 0, 1]    # 2 replaced 7 in slot 1
    assert s[-1]["evicted"] == 7
    assert s[0]["hit"] is False
