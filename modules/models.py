"""
Shared Data Models for OS200-GroupCaFeS-VirtualMemory Simulator.

Shared Contract Owners:
- Charles Pappoe (225IT02000213) — Module 1: Paging + TLB
- Sean Obiri-Yeboah (224DCS0201254) — Module 2: Page Replacement
- Festus Ayiku Blemano (224IT01001212) — Module 3: Belady's Anomaly & Faults vs Frames
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class SimulationConfig:
    """Configuration loaded from a JSON workload file and editable live at runtime."""

    name: str
    description: str
    page_size: int                  # Page/frame size in bytes (must be > 0)
    tlb_size: int                   # Max TLB entries (>= 0)
    num_frames: int                 # Physical frames used by Module 2 (> 0)
    frame_range: List[int]          # Frame counts swept by Module 3 (each > 0)
    virtual_addresses: List[int]    # Sequence of virtual addresses (>= 0)
    page_table: Dict[int, int]      # Static VPN -> PFN map used by Module 1
    tlb_policy: str = "LRU"         # "LRU" or "FIFO"
    tlb_hit_time_ns: float = 1.0    # TLB lookup latency in nanoseconds
    mem_access_time_ns: float = 100.0  # Main memory access latency in nanoseconds


@dataclass
class TranslationStep:
    """Single virtual-to-physical address translation record from Module 1."""

    step: int
    virtual_address: int
    page_number: int
    offset: int
    tlb_hit: bool
    frame_number: Optional[int]
    physical_address: Optional[int]
    tlb_snapshot: List[Tuple[int, int]]
    event: str                      # "TLB HIT" | "TLB MISS (Page Table Hit)" | "PAGE FAULT"


@dataclass
class TranslationResult:
    """Aggregate output from Module 1; supplies reference_string to Modules 2 & 3."""

    steps: List[TranslationStep]
    reference_string: List[int]
    tlb_hits: int
    tlb_misses: int
    page_faults: int
    tlb_hit_ratio: float
    effective_access_time_ns: float


@dataclass
class ReplacementStep:
    """Single page-reference step produced by a Module 2 replacement algorithm."""

    step: int
    page: int
    frames: List[Optional[int]]
    fault: bool
    evicted_page: Optional[int] = None


@dataclass
class ReplacementResult:
    """Performance metrics and trace for one page replacement algorithm."""

    algorithm: str
    steps: List[ReplacementStep]
    page_faults: int
    page_hits: int
    fault_rate: float
    hit_ratio: float


@dataclass
class BeladyResult:
    """Comparison matrix and anomaly detection summary from Module 3."""

    frame_counts: List[int]
    faults_by_algo: Dict[str, List[int]]
    belady_detected: bool
    anomaly_details: List[str] = field(default_factory=list)
