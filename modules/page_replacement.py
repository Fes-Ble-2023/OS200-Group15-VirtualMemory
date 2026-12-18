"""Module 2 - Page Replacement Algorithms (FIFO, LRU, Optimal, Clock).

Every algorithm takes a reference string (list of page numbers) and a frame
count, and returns a list of Step records plus the total fault count.
Frames are fixed slots, so the frame table looks like the ones drawn in class.
"""
from collections import namedtuple

# page: page referenced | frames: snapshot of slots (None = empty)
# fault: True/False | evicted: page removed (or None)
Step = namedtuple("Step", "page frames fault evicted")


def _first_empty(frames):
    """Index of the first empty slot, or None if memory is full."""
    for i, p in enumerate(frames):
        if p is None:
            return i
    return None


def fifo(refs, n_frames):
    frames = [None] * n_frames
    next_victim = 0            # slots are replaced in round-robin = arrival order
    steps, faults = [], 0
    for page in refs:
        fault, evicted = False, None
        if page not in frames:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:
                slot = next_victim
                evicted = frames[slot]
                next_victim = (next_victim + 1) % n_frames
            frames[slot] = page
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def lru(refs, n_frames):
    frames = [None] * n_frames
    last_used = {}             # page -> time of most recent use
    steps, faults = [], 0
    for t, page in enumerate(refs):
        fault, evicted = False, None
        if page not in frames:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:   # evict the least recently used page
                slot = min(range(n_frames), key=lambda i: last_used[frames[i]])
                evicted = frames[slot]
            frames[slot] = page
        last_used[page] = t
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def optimal(refs, n_frames):
    frames = [None] * n_frames
    steps, faults = [], 0
    for t, page in enumerate(refs):
        fault, evicted = False, None
        if page not in frames:
            fault = True
            faults += 1
            slot = _first_empty(frames)
            if slot is None:   # evict the page used farthest in the future
                future = refs[t + 1:]

                def next_use(i):
                    p = frames[i]
                    return future.index(p) if p in future else len(refs) + 1

                slot = max(range(n_frames), key=next_use)
                evicted = frames[slot]
            frames[slot] = page
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


def clock(refs, n_frames):
    """Second-chance / Clock: a hand sweeps the frames; ref bit 1 -> clear it
    and move on, ref bit 0 -> evict."""
    frames = [None] * n_frames
    ref_bit = [0] * n_frames
    hand = 0
    steps, faults = [], 0
    for page in refs:
        fault, evicted = False, None
        if page in frames:
            ref_bit[frames.index(page)] = 1      # hit: set reference bit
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
                hand = (hand + 1) % n_frames
            frames[slot] = page
            ref_bit[slot] = 1
        steps.append(Step(page, list(frames), fault, evicted))
    return steps, faults


ALGORITHMS = {"FIFO": fifo, "LRU": lru, "Optimal": optimal, "Clock": clock}


def run_all(refs, n_frames):
    """Run every algorithm on the same input -> {name: (steps, faults)}."""
    return {name: fn(refs, n_frames) for name, fn in ALGORITHMS.items()}


def print_trace(name, steps, faults):
    """Step-by-step frame table, as required by the brief."""
    print(f"\n=== {name} ===")
    for s in steps:
        cells = " ".join("-" if p is None else str(p) for p in s.frames)
        tag = "FAULT" if s.fault else "hit  "
        ev = f" (evict {s.evicted})" if s.evicted is not None else ""
        print(f"ref {s.page:>2} | [{cells}] | {tag}{ev}")
    print(f"Total page faults: {faults}  |  fault rate: {faults/len(steps):.2%}")


if __name__ == "__main__":
    refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]
    for name, (steps, faults) in run_all(refs, 3).items():
        print_trace(name, steps, faults)
