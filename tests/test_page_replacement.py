"""Hand-worked answers from the classic textbook reference string."""
from modules.page_replacement import fifo, lru, optimal, clock

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


def test_fifo():
    assert fifo(REFS, 3)[1] == 15


def test_lru():
    assert lru(REFS, 3)[1] == 12


def test_optimal():
    assert optimal(REFS, 3)[1] == 9


def test_clock():
    assert clock(REFS, 3)[1] == 14   # verify this by hand before your viva


def test_fifo_belady_anomaly():
    assert fifo(BELADY, 3)[1] == 9
    assert fifo(BELADY, 4)[1] == 10   # more frames, more faults
