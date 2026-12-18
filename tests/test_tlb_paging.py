"""
Unit Tests for Module 1: Paging Address Translation with a TLB.

Owner: Charles Pappoe (225IT02000213)
GitHub: bechamcharles0-blip
Email: charlesadotey.pappoe@st.vvu.edu.gh
"""

import unittest
from pathlib import Path

from modules.input_loader import load_simulation_config
from modules.models import SimulationConfig
from modules.tlb_paging import TLBPagingSimulator, run_tlb_paging


DATA_DIR = Path(__file__).resolve().parent.parent / "data"


class TestTLBPaging(unittest.TestCase):
    """Tests covering a hand-worked classroom example and TLB edge cases."""

    def test_hand_worked_tlb_lru_example(self) -> None:
        """
        Hand-worked example (page_size=1024, tlb_size=2, policy=LRU):
          Page table: {0: 5, 1: 2, 2: 7, 3: 1}
          Trace: [0, 1024, 512, 2048, 128, 3072, 1100]
            1) VA=0    -> VPN=0, Off=0   -> MISS -> TLB=[(0,5)]        PA=5120
            2) VA=1024 -> VPN=1, Off=0   -> MISS -> TLB=[(0,5),(1,2)]  PA=2048
            3) VA=512  -> VPN=0, Off=512 -> HIT  -> TLB=[(1,2),(0,5)]  PA=5632
            4) VA=2048 -> VPN=2, Off=0   -> MISS -> TLB=[(0,5),(2,7)]  PA=7168  (evicts 1)
            5) VA=128  -> VPN=0, Off=128 -> HIT  -> TLB=[(2,7),(0,5)]  PA=5248
            6) VA=3072 -> VPN=3, Off=0   -> MISS -> TLB=[(0,5),(3,1)]  PA=1024  (evicts 2)
            7) VA=1100 -> VPN=1, Off=76  -> MISS -> TLB=[(3,1),(1,2)]  PA=2124  (evicts 0)
          Totals: 2 TLB hits, 5 TLB misses, 0 page faults, hit_ratio = 2/7.
        """
        cfg = SimulationConfig(
            name="Hand-worked LRU",
            description="Classroom trace",
            page_size=1024,
            tlb_size=2,
            num_frames=3,
            frame_range=[1, 2, 3],
            virtual_addresses=[0, 1024, 512, 2048, 128, 3072, 1100],
            page_table={0: 5, 1: 2, 2: 7, 3: 1},
            tlb_policy="LRU",
            tlb_hit_time_ns=1.0,
            mem_access_time_ns=100.0,
        )
        result = run_tlb_paging(cfg)

        self.assertEqual(result.tlb_hits, 2)
        self.assertEqual(result.tlb_misses, 5)
        self.assertEqual(result.page_faults, 0)
        self.assertAlmostEqual(result.tlb_hit_ratio, 2 / 7, places=6)
        self.assertEqual(result.reference_string, [0, 1, 0, 2, 0, 3, 1])

        expected_pas = [5120, 2048, 5632, 7168, 5248, 1024, 2124]
        self.assertEqual([s.physical_address for s in result.steps], expected_pas)
        self.assertEqual([s.tlb_hit for s in result.steps], [False, False, True, False, True, False, False])
        self.assertEqual(result.steps[-1].tlb_snapshot, [(3, 1), (1, 2)])
        self.assertAlmostEqual(result.effective_access_time_ns, 1207 / 7, places=6)

    def test_fifo_vs_lru_eviction_difference(self) -> None:
        """Under FIFO on the same trace, step 3 does not refresh VPN 0 so step 5 misses."""
        sim = TLBPagingSimulator(
            page_size=1024,
            tlb_size=2,
            page_table={0: 5, 1: 2, 2: 7, 3: 1},
            tlb_policy="FIFO",
        )
        result = sim.run([0, 1024, 512, 2048, 128, 3072, 1100])
        self.assertEqual(result.tlb_hits, 1)
        self.assertEqual(result.tlb_misses, 6)
        self.assertFalse(result.steps[4].tlb_hit)  # Step 5 misses under FIFO

    def test_zero_tlb_size_edge_case(self) -> None:
        """With tlb_size=0, every lookup misses the TLB and falls back to the page table."""
        sim = TLBPagingSimulator(
            page_size=1024,
            tlb_size=0,
            page_table={0: 3, 1: 4},
        )
        result = sim.run([0, 100, 1024, 1500])
        self.assertEqual(result.tlb_hits, 0)
        self.assertEqual(result.tlb_misses, 4)
        self.assertEqual(result.page_faults, 0)
        self.assertTrue(all(s.tlb_snapshot == [] for s in result.steps))
        self.assertEqual([s.physical_address for s in result.steps], [3072, 3172, 4096, 4572])

    def test_edge_belady_workload_unmapped_page_and_boundary_offset(self) -> None:
        """Edge workload tests unmapped VPN 5 (2 faults) and max offset 1023 at VA 6143."""
        cfg = load_simulation_config(DATA_DIR / "edge_belady_anomaly.json")
        result = run_tlb_paging(cfg)

        self.assertEqual(result.reference_string, [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5])
        self.assertEqual(result.page_faults, 2)
        last_step = result.steps[-1]
        self.assertEqual(last_step.page_number, 5)
        self.assertEqual(last_step.offset, 1023)
        self.assertIsNone(last_step.physical_address)
        self.assertEqual(last_step.event, "PAGE FAULT (Unmapped)")


    def test_hex_locality_workload_and_input_validation(self) -> None:
        """Hex workload parses 0x addresses accurately and rejects invalid inputs."""
        from modules.input_loader import parse_virtual_address

        cfg = load_simulation_config(DATA_DIR / "sample_tlb_locality.json")
        result = run_tlb_paging(cfg)

        self.assertEqual(result.tlb_hits, 6)
        self.assertEqual(result.tlb_misses, 8)
        self.assertEqual(result.page_faults, 0)
        self.assertEqual(result.reference_string, [1, 1, 2, 1, 2, 3, 1, 2, 3, 4, 6, 1, 2, 3])
        with self.assertRaises(ValueError):
            parse_virtual_address(-1)
        with self.assertRaises(ValueError):
            parse_virtual_address(True)


if __name__ == "__main__":
    unittest.main()
