"""
Module 1: Paging Address Translation with a Configurable TLB.

Owner: Charles Pappoe (225IT02000213)
GitHub: 69deep
Email: charlesadotey.pappoe@st.vvu.edu.gh
"""

from collections import OrderedDict
from typing import Dict, List, Optional

from modules.models import SimulationConfig, TranslationResult, TranslationStep


class TLBPagingSimulator:
    """
    Simulates virtual-to-physical address translation using a TLB and a page table.

    Address split:
        page_number (VPN) = virtual_address // page_size
        offset            = virtual_address % page_size
        physical_address  = (frame_number * page_size) + offset

    Supports configurable TLB size (>= 0) and replacement policy ("LRU" or "FIFO").
    """

    def __init__(
        self,
        page_size: int,
        tlb_size: int,
        page_table: Dict[int, int],
        tlb_policy: str = "LRU",
        tlb_hit_time_ns: float = 1.0,
        mem_access_time_ns: float = 100.0,
    ) -> None:
        if page_size <= 0:
            raise ValueError(f"page_size must be > 0, got {page_size}")
        if tlb_size < 0:
            raise ValueError(f"tlb_size must be >= 0, got {tlb_size}")

        policy = tlb_policy.upper()
        if policy not in {"LRU", "FIFO"}:
            raise ValueError(f"Unsupported TLB policy: {tlb_policy!r}. Use 'LRU' or 'FIFO'.")

        self.page_size = page_size
        self.tlb_size = tlb_size
        self.page_table = dict(page_table)
        self.tlb_policy = policy
        self.tlb_hit_time_ns = tlb_hit_time_ns
        self.mem_access_time_ns = mem_access_time_ns

        # OrderedDict preserves order:
        # - For LRU, hits call move_to_end() so the front item is always least recently used.
        # - For FIFO, hits leave order unchanged so the front item is always oldest inserted.
        self._tlb: "OrderedDict[int, int]" = OrderedDict()

    def reset(self) -> None:
        """Clear all cached TLB entries."""
        self._tlb.clear()

    def _insert_tlb(self, vpn: int, pfn: int) -> None:
        """Insert a (VPN, PFN) mapping into the TLB, evicting if at capacity."""
        if self.tlb_size == 0:
            return
        if vpn in self._tlb:
            self._tlb[vpn] = pfn
            if self.tlb_policy == "LRU":
                self._tlb.move_to_end(vpn)
            return

        if len(self._tlb) >= self.tlb_size:
            self._tlb.popitem(last=False)  # Evict LRU or oldest FIFO entry
        self._tlb[vpn] = pfn

    def translate_address(self, step_num: int, virtual_address: int) -> TranslationStep:
        """Translate a single virtual address and update TLB state."""
        if virtual_address < 0:
            raise ValueError(f"Virtual address cannot be negative: {virtual_address}")

        vpn = virtual_address // self.page_size
        offset = virtual_address % self.page_size

        # 1. Check TLB first
        if vpn in self._tlb:
            pfn = self._tlb[vpn]
            if self.tlb_policy == "LRU":
                self._tlb.move_to_end(vpn)
            physical_address = (pfn * self.page_size) + offset
            return TranslationStep(
                step=step_num,
                virtual_address=virtual_address,
                page_number=vpn,
                offset=offset,
                tlb_hit=True,
                frame_number=pfn,
                physical_address=physical_address,
                tlb_snapshot=list(self._tlb.items()),
                event="TLB HIT",
            )

        # 2. TLB miss -> fall back to page table
        if vpn in self.page_table:
            pfn = self.page_table[vpn]
            self._insert_tlb(vpn, pfn)
            physical_address = (pfn * self.page_size) + offset
            return TranslationStep(
                step=step_num,
                virtual_address=virtual_address,
                page_number=vpn,
                offset=offset,
                tlb_hit=False,
                frame_number=pfn,
                physical_address=physical_address,
                tlb_snapshot=list(self._tlb.items()),
                event="TLB MISS (Page Table Hit)",
            )

        # 3. Page fault (VPN not mapped in page table)
        return TranslationStep(
            step=step_num,
            virtual_address=virtual_address,
            page_number=vpn,
            offset=offset,
            tlb_hit=False,
            frame_number=None,
            physical_address=None,
            tlb_snapshot=list(self._tlb.items()),
            event="PAGE FAULT (Unmapped)",
        )

    def run(self, virtual_addresses: List[int]) -> TranslationResult:
        """
        Translate all virtual addresses in sequence and compute summary metrics.

        Effective Access Time (EAT):
            EAT = h * (T_tlb + T_mem) + (1 - h) * (T_tlb + 2 * T_mem)
        where h is the TLB hit ratio.
        """
        self.reset()
        steps: List[TranslationStep] = []
        reference_string: List[int] = []
        tlb_hits = 0
        tlb_misses = 0
        page_faults = 0

        for idx, va in enumerate(virtual_addresses, start=1):
            step = self.translate_address(idx, va)
            steps.append(step)
            reference_string.append(step.page_number)

            if step.tlb_hit:
                tlb_hits += 1
            else:
                tlb_misses += 1
                if step.frame_number is None:
                    page_faults += 1

        total = len(steps)
        hit_ratio = (tlb_hits / total) if total > 0 else 0.0
        eat = (
            hit_ratio * (self.tlb_hit_time_ns + self.mem_access_time_ns)
            + (1.0 - hit_ratio) * (self.tlb_hit_time_ns + 2.0 * self.mem_access_time_ns)
        ) if total > 0 else 0.0

        return TranslationResult(
            steps=steps,
            reference_string=reference_string,
            tlb_hits=tlb_hits,
            tlb_misses=tlb_misses,
            page_faults=page_faults,
            tlb_hit_ratio=hit_ratio,
            effective_access_time_ns=eat,
        )


def run_tlb_paging(config: SimulationConfig) -> TranslationResult:
    """Convenience entry point to run Module 1 directly from a SimulationConfig."""
    simulator = TLBPagingSimulator(
        page_size=config.page_size,
        tlb_size=config.tlb_size,
        page_table=config.page_table,
        tlb_policy=config.tlb_policy,
        tlb_hit_time_ns=config.tlb_hit_time_ns,
        mem_access_time_ns=config.mem_access_time_ns,
    )
    return simulator.run(config.virtual_addresses)

