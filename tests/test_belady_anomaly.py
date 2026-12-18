"""
Unit Tests for Module 3: Belady's Anomaly and Faults vs Frames.

Owner: Festus Ayiku Blemano (224IT01001212)
GitHub: Fes-Ble-2023
Email: festus.ablemano@st.vvu.edu.gh

Verifies hand-worked Belady's anomaly fault counts, stack-algorithm monotonicity
(LRU & Optimal never exhibit Belady's anomaly), and JSON edge-case integration.
"""

import tempfile
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

from modules.belady_anomaly import (
    analyze_belady_anomaly,
    compute_fault_rates,
    format_faults_vs_frames_table,
)
from modules.input_loader import extract_reference_string, load_simulation_config
from modules.page_replacement import evaluate_all
from modules.tlb_paging import run_tlb_paging
from visuals.charts import plot_simulation_results


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BELADY_REFS = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
TEXTBOOK_REFS = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]


class TestBeladyAnomaly(unittest.TestCase):
    """Tests covering Module 3 Belady's anomaly detection and frame sweeps."""

    def test_classic_belady_anomaly_fifo_3_vs_4_frames(self) -> None:
        """
        Hand-worked Belady's anomaly trace: [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
          - FIFO with 3 frames -> 9 page faults
          - FIFO with 4 frames -> 10 page faults (anomaly: +1 fault)
          - LRU with 3 vs 4 frames -> 10 -> 8 faults (monotonic)
          - Optimal with 3 vs 4 frames -> 7 -> 6 faults (monotonic)
        """
        result = analyze_belady_anomaly(BELADY_REFS, [4, 2, 3, 1])

        self.assertEqual(result.frame_counts, [1, 2, 3, 4])
        self.assertEqual(result.faults_by_algo["FIFO"], [12, 12, 9, 10])
        self.assertEqual(result.faults_by_algo["LRU"], [12, 12, 10, 8])
        self.assertEqual(result.faults_by_algo["Optimal"], [12, 9, 7, 6])
        self.assertTrue(result.belady_detected)
        self.assertTrue(any("FIFO: 3 frames -> 9 faults, 4 frames -> 10 faults" in d for d in result.anomaly_details))

    def test_stack_algorithms_never_show_belady_anomaly(self) -> None:
        """LRU and Optimal satisfy the inclusion property and are monotonically non-increasing."""
        result = analyze_belady_anomaly(TEXTBOOK_REFS, [1, 2, 3, 4, 5])
        for algo in ("LRU", "Optimal"):
            faults = result.faults_by_algo[algo]
            for idx in range(1, len(faults)):
                self.assertLessEqual(faults[idx], faults[idx - 1])

    def test_edge_belady_json_integration(self) -> None:
        """Verify Module 3 detects Belady's anomaly directly from data/edge_belady_anomaly.json."""
        cfg = load_simulation_config(DATA_DIR / "edge_belady_anomaly.json")
        refs = extract_reference_string(cfg.virtual_addresses, cfg.page_size)
        result = analyze_belady_anomaly(refs, cfg.frame_range)

        self.assertEqual(result.frame_counts, [1, 2, 3, 4, 5, 6])
        self.assertTrue(result.belady_detected)
        rates = compute_fault_rates(result, len(refs))
        self.assertAlmostEqual(rates["FIFO"][2], 9 / 12, places=6)
        self.assertAlmostEqual(rates["FIFO"][3], 10 / 12, places=6)

        table = format_faults_vs_frames_table(result, len(refs))
        self.assertIn("Belady's Anomaly DETECTED:", table)
        self.assertIn("FIFO", table)

    def test_invalid_frame_counts_raise(self) -> None:
        """Empty or non-positive frame_counts must raise ValueError."""
        with self.assertRaises(ValueError):
            analyze_belady_anomaly(BELADY_REFS, [])
        with self.assertRaises(ValueError):
            analyze_belady_anomaly(BELADY_REFS, [1, 0, 3])

    def test_chart_generation_saves_png(self) -> None:
        """Verify matplotlib chart renders and saves a non-empty PNG file."""
        cfg = load_simulation_config(DATA_DIR / "edge_belady_anomaly.json")
        tlb_res = run_tlb_paging(cfg)
        rep_res = evaluate_all(tlb_res.reference_string, cfg.num_frames)
        belady_res = analyze_belady_anomaly(tlb_res.reference_string, cfg.frame_range)

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_png = Path(tmp_dir) / "test_chart.png"
            plot_simulation_results(
                workload_name=cfg.name,
                num_frames=cfg.num_frames,
                tlb_result=tlb_res,
                replacement_results=rep_res,
                belady_result=belady_res,
                save_path=out_png,
                show=False,
            )
            self.assertTrue(out_png.is_file())
            self.assertGreater(out_png.stat().st_size, 0)

    def test_non_belady_workloads_no_anomaly(self) -> None:
        """Verify sample_basic.json and sample_tlb_locality.json do not trigger Belady's anomaly."""
        for filename in ("sample_basic.json", "sample_tlb_locality.json"):
            cfg = load_simulation_config(DATA_DIR / filename)
            refs = extract_reference_string(cfg.virtual_addresses, cfg.page_size)
            result = analyze_belady_anomaly(refs, cfg.frame_range)
            self.assertFalse(result.belady_detected, msg=f"Unexpected anomaly in {filename}")
            self.assertEqual(result.anomaly_details, [])


if __name__ == "__main__":
    unittest.main()
