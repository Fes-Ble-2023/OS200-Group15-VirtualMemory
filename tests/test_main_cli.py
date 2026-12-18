"""
Integration Tests for Unified Simulator Entry Point (main.py).

Owner: Festus Ayiku Blemano (224IT01001212)
GitHub: Fes-Ble-2023
Email: festus.ablemano@st.vvu.edu.gh
"""

import tempfile
import unittest
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

from main import format_comparison_table, run_full_simulation
from modules.input_loader import load_simulation_config

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestMainIntegration(unittest.TestCase):
    """End-to-end integration tests across all 3 JSON workloads."""

    def test_run_full_simulation_all_workloads(self) -> None:
        """Verify Modules 1, 2, and 3 execute cleanly end-to-end on every sample JSON."""
        workloads = [
            ("sample_basic.json", False),
            ("sample_tlb_locality.json", False),
            ("edge_belady_anomaly.json", True),
        ]

        with tempfile.TemporaryDirectory() as tmp_dir:
            for filename, expected_belady in workloads:
                cfg = load_simulation_config(DATA_DIR / filename)
                chart_path = Path(tmp_dir) / f"{filename}.png"
                tlb_res, rep_res, belady_res = run_full_simulation(
                    cfg,
                    show_steps=False,
                    show_chart=False,
                    save_chart_path=chart_path,
                )

                self.assertEqual(len(tlb_res.steps), len(cfg.virtual_addresses))
                self.assertEqual(set(rep_res.keys()), {"FIFO", "LRU", "Optimal", "Clock"})
                self.assertEqual(belady_res.belady_detected, expected_belady)
                self.assertTrue(chart_path.is_file())
                self.assertGreater(chart_path.stat().st_size, 0)

                table = format_comparison_table(tlb_res, rep_res, cfg.num_frames)
                self.assertIn("Algorithm Comparison Table", table)
                self.assertIn("Module 1 TLB:", table)


if __name__ == "__main__":
    unittest.main()
