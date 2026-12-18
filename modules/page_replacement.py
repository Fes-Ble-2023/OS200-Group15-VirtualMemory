"""
Module 2: Page Replacement Algorithms (FIFO, LRU, Optimal, Clock).

Owner: Sean Obiri-Yeboah (224DCS0201254)
GitHub: seanobiriyeboah460-dotcom
Email: sean.obiri-yeboah@st.vvu.edu.gh

Every algorithm takes a reference string (list of page numbers) and a frame
count, and returns a list of Step records plus the total fault count.
Frames are fixed slots, so the frame table looks like the ones drawn in class.
"""

from collections import OrderedDict, defaultdict, deque, namedtuple
from typing import Dict, List

from modules.models import ReplacementResult, ReplacementStep

# page: page referenced | frames: snapshot of slots (None = empty)
# fault: True/False | evicted: page removed (or None)
Step = namedtuple("Step", "page frames fault evicted")


def _validate_frames(n_frames: int) -> None:
    """Ensure the physical frame count is positive."""
    if isinstance(n_frames, bool) or not isinstance(n_frames, int) or n_frames <= 0:
        raise ValueError(f"n_frames must be > 0, got {n_frames}")


def _first_empty(frames: List[int]) -> int | None:
    """Index of the first empty slot, or None if memory is full."""
    for i, p in enumerate(frames):
        if p is None:
            return i
    return None


def fifo(refs: List[int], n_frames: int):
    """First-In, First-Out page replacement."""
    _validate_frames(n_frames)
    frames = [None] * n_frames
    resident_pages = set()
    next_empty = 0
    next_victim = 0            # slots are replaced in round-robin = arrival order
    steps, faults = [], 0
    for page in refs:
        fault, evicted = False, None
        if page not in resident_pages:
            fault = True
            faults += 1
            if next_empty < n_frames:
                slot = next_empty
                next_empty += 1
            else:
                slot = next_victim
                evicted = frames[slot]
                resident_pages.remove(evicted)
                next_victim = (next_victim + 1) % n_frames
            frames[slot] = page
            resident_pages.add(page)
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def lru(refs: List[int], n_frames: int):
    """Least Recently Used page replacement."""
    _validate_frames(n_frames)
    frames = [None] * n_frames
    page_to_slot: Dict[int, int] = {}
    usage_order = OrderedDict()
    steps, faults = [], 0
    for page in refs:
        fault, evicted = False, None
        if page in page_to_slot:
            usage_order.move_to_end(page)
        else:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:
                evicted, _ = usage_order.popitem(last=False)
                slot = page_to_slot.pop(evicted)
            frames[slot] = page
            page_to_slot[page] = slot
            usage_order[page] = None
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def optimal(refs: List[int], n_frames: int):
    """Belady's Optimal (MIN) page replacement."""
    _validate_frames(n_frames)
    frames = [None] * n_frames
    resident_pages = set()
    steps, faults = [], 0
    future_positions = defaultdict(deque)
    for position, page in enumerate(refs):
        future_positions[page].append(position)

    for page in refs:
        future_positions[page].popleft()
        fault, evicted = False, None
        if page not in resident_pages:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:   # evict the page used farthest in the future
                slot = max(
                    range(n_frames),
                    key=lambda i: (
                        future_positions[frames[i]][0]
                        if future_positions[frames[i]]
                        else len(refs)
                    ),
                )
                evicted = frames[slot]
                resident_pages.remove(evicted)
            frames[slot] = page
            resident_pages.add(page)
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def clock(refs: List[int], n_frames: int):
    """Second-chance / Clock: a hand sweeps the frames; ref bit 1 -> clear it
    and move on, ref bit 0 -> evict."""
    _validate_frames(n_frames)
    frames = [None] * n_frames
    page_to_slot: Dict[int, int] = {}
    ref_bit = [0] * n_frames
    hand = 0
    steps, faults = [], 0
    for page in refs:
        fault, evicted = False, None
        if page in page_to_slot:
            ref_bit[page_to_slot[page]] = 1      # hit: set reference bit
        else:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:
                while ref_bit[hand] == 1:        # give second chances
                    ref_bit[hand] = 0
                    hand = (hand + 1) % n_frames
                slot = hand
                evicted = frames[slot]
                del page_to_slot[evicted]
                hand = (hand + 1) % n_frames
            frames[slot] = page
            page_to_slot[page] = slot
            ref_bit[slot] = 1
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


ALGORITHMS = {"FIFO": fifo, "LRU": lru, "Optimal": optimal, "Clock": clock}


def run_all(refs: List[int], n_frames: int):
    """Run every algorithm on the same input -> {name: (steps, faults)}."""
    return {name: fn(refs, n_frames) for name, fn in ALGORITHMS.items()}


def evaluate_all(refs: List[int], n_frames: int) -> Dict[str, ReplacementResult]:
    """Run every algorithm and return shared ReplacementResult objects for integration."""
    total = len(refs)
    results: Dict[str, ReplacementResult] = {}
    for name, (raw_steps, faults) in run_all(refs, n_frames).items():
        converted_steps = [
            ReplacementStep(
                step=idx,
                page=s.page,
                frames=list(s.frames),
                fault=s.fault,
                evicted_page=s.evicted,
            )
            for idx, s in enumerate(raw_steps, start=1)
        ]
        hits = total - faults
        fault_rate = (faults / total) if total > 0 else 0.0
        hit_ratio = (hits / total) if total > 0 else 0.0
        results[name] = ReplacementResult(
            algorithm=name,
            steps=converted_steps,
            page_faults=faults,
            page_hits=hits,
            fault_rate=fault_rate,
            hit_ratio=hit_ratio,
        )
    return results


def print_trace(name: str, steps, faults: int) -> None:
    """Step-by-step frame table, as required by the brief."""
    print(f"\n=== {name} ===")
    for s in steps:
        cells = " ".join("-" if p is None else str(p) for p in s.frames)
        tag = "FAULT" if s.fault else "hit  "
        ev = f" (evict {s.evicted})" if s.evicted is not None else ""
        print(f"ref {s.page:>2} | [{cells}] | {tag}{ev}")
    fault_rate = (faults / len(steps)) if steps else 0.0
    print(f"Total page faults: {faults}  |  fault rate: {fault_rate:.2%}")


if __name__ == "__main__":
    refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    for name, (steps, faults) in run_all(refs, 3).items():
        print_trace(name, steps, faults)
