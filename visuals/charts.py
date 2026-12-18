"""
Visualizations for OS200-GroupCaFeS-VirtualMemory Simulator.

Owner: Festus Ayiku Blemano (224IT01001212)
GitHub: Fes-Ble-2023
Email: festus.ablemano@st.vvu.edu.gh

Generates matplotlib charts for:
1. Faults vs. Frames across FIFO, LRU, Optimal, and Clock (highlighting Belady's anomaly).
2. Page Faults & Hit Ratio comparison at the active frame count, plus Module 1 TLB summary.
"""

from pathlib import Path
from typing import Dict, Optional, Union

import matplotlib.pyplot as plt

from modules.models import BeladyResult, ReplacementResult, TranslationResult

ALGO_COLORS = {
    "FIFO": "#d62728",
    "LRU": "#1f77b4",
    "Optimal": "#2ca02c",
    "Clock": "#ff7f0e",
}

ALGO_MARKERS = {
    "FIFO": "o",
    "LRU": "s",
    "Optimal": "^",
    "Clock": "D",
}


def plot_simulation_results(
    workload_name: str,
    num_frames: int,
    tlb_result: TranslationResult,
    replacement_results: Dict[str, ReplacementResult],
    belady_result: BeladyResult,
    save_path: Optional[Union[str, Path]] = None,
    show: bool = True,
):
    """
    Create a two-panel matplotlib figure comparing page replacement algorithms
    and visualizing Belady's anomaly across the frame sweep.
    """
    fig, (ax_sweep, ax_bar) = plt.subplots(1, 2, figsize=(13, 5.5))
    fig.suptitle(
        f"OS200 GroupCaFeS — {workload_name}  |  "
        f"TLB Hit Ratio: {tlb_result.tlb_hit_ratio:.1%}  |  "
        f"EAT: {tlb_result.effective_access_time_ns:.1f} ns",
        fontsize=12,
        fontweight="bold",
    )

    # Panel 1: Faults vs. Frames (Module 3)
    frames = belady_result.frame_counts
    for algo, faults in belady_result.faults_by_algo.items():
        color = ALGO_COLORS.get(algo, "#333333")
        marker = ALGO_MARKERS.get(algo, "o")
        ax_sweep.plot(
            frames,
            faults,
            label=algo,
            color=color,
            marker=marker,
            linewidth=2,
            markersize=6,
        )

        # Annotate Belady's anomaly points where faults increase with more frames
        for idx in range(1, len(frames)):
            if faults[idx] > faults[idx - 1]:
                ax_sweep.annotate(
                    f"Belady ({algo})\n{frames[idx]}f: {faults[idx]} faults",
                    xy=(frames[idx], faults[idx]),
                    xytext=(frames[idx] + 0.15, faults[idx] + 0.6),
                    arrowprops={"arrowstyle": "->", "color": color, "lw": 1.2},
                    fontsize=8,
                    fontweight="bold",
                    color=color,
                )

    ax_sweep.set_title("Module 3: Page Faults vs. Physical Frames")
    ax_sweep.set_xlabel("Number of Physical Frames")
    ax_sweep.set_ylabel("Total Page Faults")
    ax_sweep.set_xticks(frames)
    ax_sweep.grid(True, linestyle="--", alpha=0.4)
    ax_sweep.legend(loc="upper right")

    # Panel 2: Algorithm Comparison at Active Frame Count (Module 2)
    algos = list(replacement_results.keys())
    fault_counts = [replacement_results[a].page_faults for a in algos]
    hit_ratios = [replacement_results[a].hit_ratio * 100.0 for a in algos]
    bar_colors = [ALGO_COLORS.get(a, "#555555") for a in algos]

    bars = ax_bar.bar(algos, fault_counts, color=bar_colors, alpha=0.85, width=0.55)
    for bar, faults, hit_pct in zip(bars, fault_counts, hit_ratios):
        ax_bar.text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + 0.2,
            f"{faults} faults\n({hit_pct:.1f}% hit)",
            ha="center",
            va="bottom",
            fontsize=8.5,
        )

    max_faults = max(fault_counts) if fault_counts else 1
    ax_bar.set_ylim(0, max_faults * 1.25 + 1)
    ax_bar.set_title(f"Algorithm Comparison (Frames = {num_frames})")
    ax_bar.set_xlabel("Page Replacement Algorithm")
    ax_bar.set_ylabel("Page Faults")
    ax_bar.grid(True, axis="y", linestyle="--", alpha=0.4)

    plt.tight_layout(rect=[0, 0, 1, 0.93])

    if save_path is not None:
        out_path = Path(save_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_path, dpi=150)

    if show:
        plt.show()
    else:
        plt.close(fig)

    return fig
