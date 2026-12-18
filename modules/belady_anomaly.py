"""
Module 3: Belady's Anomaly and Faults vs Frames.

Owner: Festus Ayiku Blemano (224IT01001212)
GitHub: Fes-Ble-2023
Email: festus.ablemano@st.vvu.edu.gh

Sweeps a page reference string across a range of physical frame counts for
FIFO, LRU, Optimal, and Clock (via Module 2), detects Belady's anomaly where
more frames yield more page faults, and formats a comparison table.
"""

from typing import Dict, List

from modules.models import BeladyResult
from modules.page_replacement import ALGORITHMS, evaluate_all


def _validate_frame_counts(frame_counts: List[int]) -> List[int]:
    """Validate and sort unique positive frame counts in ascending order."""
    if not frame_counts:
        raise ValueError("frame_counts must be a non-empty list of positive integers.")
    cleaned: List[int] = []
    for count in frame_counts:
        if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
            raise ValueError(f"Each frame count must be a positive integer, got {count!r}")
        if count not in cleaned:
            cleaned.append(count)
    return sorted(cleaned)


def analyze_belady_anomaly(refs: List[int], frame_counts: List[int]) -> BeladyResult:
    """
    Sweep all page replacement algorithms over `frame_counts` and detect Belady's anomaly.

    Args:
        refs: Page reference string (list of virtual page numbers).
        frame_counts: Physical frame counts to evaluate (each > 0).

    Returns:
        BeladyResult containing sorted frame counts, fault counts per algorithm,
        whether Belady's anomaly was detected, and descriptive anomaly details.
    """
    sorted_frames = _validate_frame_counts(frame_counts)
    faults_by_algo: Dict[str, List[int]] = {name: [] for name in ALGORITHMS}

    for n_frames in sorted_frames:
        results = evaluate_all(refs, n_frames)
        for name in ALGORITHMS:
            faults_by_algo[name].append(results[name].page_faults)

    anomaly_details: List[str] = []
    for name, faults in faults_by_algo.items():
        for idx in range(1, len(sorted_frames)):
            prev_frames, curr_frames = sorted_frames[idx - 1], sorted_frames[idx]
            prev_faults, curr_faults = faults[idx - 1], faults[idx]
            if curr_faults > prev_faults:
                diff = curr_faults - prev_faults
                anomaly_details.append(
                    f"{name}: {prev_frames} frames -> {prev_faults} faults, "
                    f"{curr_frames} frames -> {curr_faults} faults (+{diff} fault{'s' if diff != 1 else ''})"
                )

    return BeladyResult(
        frame_counts=sorted_frames,
        faults_by_algo=faults_by_algo,
        belady_detected=len(anomaly_details) > 0,
        anomaly_details=anomaly_details,
    )


def compute_fault_rates(result: BeladyResult, total_refs: int) -> Dict[str, List[float]]:
    """Convert raw fault counts in a BeladyResult into fault rates in [0.0, 1.0]."""
    if total_refs < 0:
        raise ValueError(f"total_refs cannot be negative, got {total_refs}")
    if total_refs == 0:
        return {algo: [0.0 for _ in faults] for algo, faults in result.faults_by_algo.items()}
    return {
        algo: [faults / total_refs for faults in fault_list]
        for algo, fault_list in result.faults_by_algo.items()
    }


def format_faults_vs_frames_table(result: BeladyResult, total_refs: int) -> str:
    """Format Module 3 Faults vs. Frames comparison matrix and anomaly summary."""
    algos = list(result.faults_by_algo.keys())
    col_headers = [f"{algo} (Faults / Rate)" for algo in algos]
    header = f"{'Frames':<8} " + " ".join(f"{h:<21}" for h in col_headers)
    separator = "-" * len(header)
    lines = [header, separator]

    for row_idx, n_frames in enumerate(result.frame_counts):
        cells: List[str] = []
        for algo in algos:
            faults = result.faults_by_algo[algo][row_idx]
            rate = (faults / total_refs) if total_refs > 0 else 0.0
            cells.append(f"{faults:>3} ({rate:>6.2%})")
        lines.append(f"{n_frames:<8} " + " ".join(f"{c:<21}" for c in cells))

    lines.append(separator)
    if result.belady_detected:
        lines.append("Belady's Anomaly DETECTED:")
        for detail in result.anomaly_details:
            lines.append(f"  - {detail}")
    else:
        lines.append("Belady's Anomaly: Not detected across the tested frame counts.")

    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    from modules.input_loader import extract_reference_string, load_simulation_config

    sample_file = sys.argv[1] if len(sys.argv) > 1 else "data/edge_belady_anomaly.json"
    cfg = load_simulation_config(sample_file)
    refs = extract_reference_string(cfg.virtual_addresses, cfg.page_size)
    res = analyze_belady_anomaly(refs, cfg.frame_range)
    print(f"\n=== Module 3 Demo: {cfg.name} ===")
    print(f"Reference String ({len(refs)} refs): {refs}\n")
    print(format_faults_vs_frames_table(res, len(refs)))
