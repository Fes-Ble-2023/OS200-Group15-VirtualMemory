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

