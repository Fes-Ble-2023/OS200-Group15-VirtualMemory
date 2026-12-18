"""
JSON Input Loader and Validator for OS200-GroupCaFeS-VirtualMemory.

Primary Author: Charles Pappoe (225IT02000213) — Shared Input Pipeline
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Union

from modules.models import SimulationConfig


VALID_TLB_POLICIES = {"LRU", "FIFO"}


def parse_virtual_address(raw_value: Union[int, str]) -> int:
    """Parse a non-negative virtual address from an int or hex/decimal string."""
    if isinstance(raw_value, bool):
        raise ValueError(f"Invalid virtual address (boolean not allowed): {raw_value}")
    if isinstance(raw_value, int):
        addr = raw_value
    elif isinstance(raw_value, str):
        text = raw_value.strip()
        try:
            addr = int(text, 0)  # Supports "0x1010", "1024", etc.
        except ValueError as exc:
            raise ValueError(f"Invalid virtual address string: {raw_value!r}") from exc
    else:
        raise ValueError(f"Unsupported virtual address type: {type(raw_value).__name__}")

    if addr < 0:
        raise ValueError(f"Virtual address cannot be negative: {addr}")
    return addr


def _parse_page_table(raw_table: Dict[str, Any]) -> Dict[int, int]:
    """Convert JSON string/int VPN keys and PFN values into validated integers."""
    if not isinstance(raw_table, dict):
        raise ValueError("'page_table' must be a JSON object mapping VPN -> PFN.")

    parsed: Dict[int, int] = {}
    for raw_vpn, raw_pfn in raw_table.items():
        try:
            vpn = int(raw_vpn)
            pfn = int(raw_pfn)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid page_table entry {raw_vpn!r}: {raw_pfn!r}") from exc

        if vpn < 0 or pfn < 0:
            raise ValueError(f"Page/frame numbers must be non-negative: {vpn} -> {pfn}")
        parsed[vpn] = pfn
    return parsed


def load_simulation_config(file_path: Union[str, Path]) -> SimulationConfig:
    """Load and validate a simulation workload from a JSON file."""
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Input file not found: {path}")

    with path.open("r", encoding="utf-8") as handle:
        data = json.load(handle)

    required_fields = [
        "name",
        "page_size",
        "tlb_size",
        "num_frames",
        "frame_range",
        "virtual_addresses",
    ]
    missing = [field for field in required_fields if field not in data]
    if missing:
        raise ValueError(f"Missing required field(s) in {path.name}: {', '.join(missing)}")

    page_size = int(data["page_size"])
    tlb_size = int(data["tlb_size"])
    num_frames = int(data["num_frames"])
    if page_size <= 0:
        raise ValueError(f"page_size must be > 0, got {page_size}")
    if tlb_size < 0:
        raise ValueError(f"tlb_size must be >= 0, got {tlb_size}")
    if num_frames <= 0:
        raise ValueError(f"num_frames must be > 0, got {num_frames}")

    raw_addresses = data["virtual_addresses"]
    if not isinstance(raw_addresses, list) or not raw_addresses:
        raise ValueError("'virtual_addresses' must be a non-empty list.")
    virtual_addresses = [parse_virtual_address(val) for val in raw_addresses]

    frame_range = [int(f) for f in data["frame_range"]]
    if not frame_range or any(f <= 0 for f in frame_range):
        raise ValueError("'frame_range' must be a non-empty list of positive integers.")

    tlb_policy = str(data.get("tlb_policy", "LRU")).upper()
    if tlb_policy not in VALID_TLB_POLICIES:
        raise ValueError(f"tlb_policy must be one of {sorted(VALID_TLB_POLICIES)}, got {tlb_policy!r}")

    page_table = _parse_page_table(data.get("page_table", {}))

    return SimulationConfig(
        name=str(data["name"]),
        description=str(data.get("description", "")),
        page_size=page_size,
        tlb_size=tlb_size,
        num_frames=num_frames,
        frame_range=frame_range,
        virtual_addresses=virtual_addresses,
        page_table=page_table,
        tlb_policy=tlb_policy,
        tlb_hit_time_ns=float(data.get("tlb_hit_time_ns", 1.0)),
        mem_access_time_ns=float(data.get("mem_access_time_ns", 100.0)),
    )


def extract_reference_string(virtual_addresses: List[int], page_size: int) -> List[int]:
    """Derive page reference string from virtual addresses and page size."""
    if page_size <= 0:
        raise ValueError(f"page_size must be > 0, got {page_size}")
    return [addr // page_size for addr in virtual_addresses]
