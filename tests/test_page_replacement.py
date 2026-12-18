"""
Unit Tests for Module 2: Page Replacement Algorithms.

Owner: Sean Obiri-Yeboah (224DCS0201254)
GitHub: seanobiriyeboah460-dotcom
Email: sean.obiri-yeboah@st.vvu.edu.gh

Hand-worked answers from the classic textbook reference string.
Compatible with both `python3 -m unittest` and `pytest`.
"""

import unittest

from modules.page_replacement import clock, evaluate_all, fifo, lru, optimal

REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
BELADY = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]


class TestPageReplacement(unittest.TestCase):
    """Hand-worked textbook tests and edge-case validation for Module 2."""

    def test_fifo(self) -> None:
        self.assertEqual(fifo(REFS, 3)[1], 15)

    def test_fifo_preserves_arrival_order_when_evicting(self) -> None:
        steps, faults = fifo([1, 2, 1, 3, 4, 2], 2)
        self.assertEqual(faults, 5)
        self.assertEqual(
            [step.evicted for step in steps],
            [None, None, None, 1, 2, 3],
        )

    def test_lru(self) -> None:
        self.assertEqual(lru(REFS, 3)[1], 12)

    def test_lru_evicts_least_recently_used_page(self) -> None:
        steps, faults = lru([1, 2, 1, 3, 4], 3)
        self.assertEqual(faults, 4)
        self.assertEqual(steps[-1].evicted, 2)

    def test_optimal(self) -> None:
        self.assertEqual(optimal(REFS, 3)[1], 9)

    def test_optimal_evicts_page_with_no_future_use(self) -> None:
        steps, faults = optimal([1, 2, 3, 4], 3)
        self.assertEqual(faults, 4)
        self.assertEqual(steps[-1].evicted, 1)

    def test_optimal_marks_resident_references_as_hits(self) -> None:
        steps, faults = optimal([1, 2, 3, 1, 4], 3)
        self.assertEqual(faults, 4)
        self.assertFalse(steps[3].fault)

    def test_clock(self) -> None:
        self.assertEqual(clock(REFS, 3)[1], 14)

    def test_clock_updates_page_slots_after_eviction(self) -> None:
        steps, faults = clock([1, 2, 1, 3, 2, 4, 1], 2)
        self.assertEqual(faults, 5)
        self.assertEqual(
            [step.evicted for step in steps],
            [None, None, None, 1, None, 2, 3],
        )

    def test_fifo_belady_anomaly(self) -> None:
        self.assertEqual(fifo(BELADY, 3)[1], 9)
        self.assertEqual(fifo(BELADY, 4)[1], 10)  # more frames, more faults

    def test_invalid_frame_count_raises(self) -> None:
        for algorithm in (fifo, lru, optimal, clock):
            for invalid_count in (0, -1, 1.5, True):
                with self.subTest(algorithm=algorithm.__name__, n_frames=invalid_count):
                    with self.assertRaises(ValueError):
                        algorithm(REFS, invalid_count)

    def test_evaluate_all_shared_contract(self) -> None:
        results = evaluate_all(REFS, 3)
        self.assertEqual(set(results.keys()), {"FIFO", "LRU", "Optimal", "Clock"})
        self.assertEqual(results["FIFO"].page_faults, 15)
        self.assertEqual(results["LRU"].page_faults, 12)
        self.assertEqual(results["Optimal"].page_faults, 9)
        self.assertEqual(results["Clock"].page_faults, 14)
        self.assertEqual(results["Optimal"].page_hits, 11)
        self.assertAlmostEqual(results["Optimal"].fault_rate, 9 / 20, places=6)


if __name__ == "__main__":
    unittest.main()
