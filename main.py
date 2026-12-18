"""
Unified Entry Point for OS200-GroupCaFeS-VirtualMemory Simulator.

Integrates:
- Module 1: Paging Address Translation with TLB (Charles Pappoe)
- Module 2: Page Replacement Algorithms (Sean Obiri-Yeboah)
- Module 3: Belady's Anomaly, Faults vs Frames & Visuals (Festus Ayiku Blemano)
"""

import argparse
from pathlib import Path
from typing import Dict, List

from modules.belady_anomaly import analyze_belady_anomaly, format_faults_vs_frames_table
from modules.input_loader import load_simulation_config, parse_virtual_address
from modules.models import BeladyResult, ReplacementResult, SimulationConfig, TranslationResult
from modules.page_replacement import evaluate_all
from modules.tlb_paging import format_translation_table, run_tlb_paging
from visuals.charts import plot_simulation_results

DATA_DIR = Path(__file__).resolve().parent / "data"


def format_replacement_steps(result: ReplacementResult) -> str:
    """Format step-by-step frame contents for one Module 2 algorithm."""
    lines = [f"\n=== {result.algorithm} (Frames={len(result.steps[0].frames) if result.steps else 0}) ==="]
    for s in result.steps:
        cells = " ".join("-" if p is None else str(p) for p in s.frames)
        tag = "FAULT" if s.fault else "hit  "
        ev = f" (evict {s.evicted_page})" if s.evicted_page is not None else ""
        lines.append(f"Step {s.step:>2} | ref {s.page:>2} | [{cells}] | {tag}{ev}")
    lines.append(
        f"Summary: Faults={result.page_faults} | Hits={result.page_hits} | "
        f"Fault Rate={result.fault_rate:.2%} | Hit Ratio={result.hit_ratio:.2%}"
    )
    return "\n".join(lines)


def format_comparison_table(
    tlb_result: TranslationResult,
    replacement_results: Dict[str, ReplacementResult],
    num_frames: int,
) -> str:
    """Print standard metrics for all algorithms in one comparison table."""
    header = f"{'Algorithm':<12} {'Frames':<8} {'Page Faults':<13} {'Page Hits':<11} {'Fault Rate':<12} {'Hit Ratio'}"
    sep = "-" * len(header)
    lines = ["\n=== Algorithm Comparison Table ===", header, sep]
    for algo, res in replacement_results.items():
        lines.append(
            f"{algo:<12} {num_frames:<8} {res.page_faults:<13} {res.page_hits:<11} "
            f"{res.fault_rate:<12.2%} {res.hit_ratio:.2%}"
        )
    lines.append(sep)
    lines.append(
        f"Module 1 TLB: Hits={tlb_result.tlb_hits} | Misses={tlb_result.tlb_misses} | "
        f"Hit Ratio={tlb_result.tlb_hit_ratio:.2%} | EAT={tlb_result.effective_access_time_ns:.2f} ns"
    )
    return "\n".join(lines)


def run_full_simulation(
    config: SimulationConfig,
    show_steps: bool = True,
    show_chart: bool = False,
    save_chart_path: Path | None = None,
) -> tuple[TranslationResult, Dict[str, ReplacementResult], BeladyResult]:
    """Execute Modules 1, 2, and 3 on `config` and print all tables."""
    print("\n" + "=" * 78)
    print(f"WORKLOAD: {config.name}")
    print(
        f"Params: page_size={config.page_size}, tlb_size={config.tlb_size} ({config.tlb_policy}), "
        f"num_frames={config.num_frames}, frame_range={config.frame_range}"
    )
    print("=" * 78)

    # Module 1: Paging + TLB
    tlb_result = run_tlb_paging(config)
    print("\n--- MODULE 1: Paging Address Translation & TLB ---")
    if show_steps:
        print(format_translation_table(tlb_result))

    refs = tlb_result.reference_string

    # Module 2: Page Replacement
    replacement_results = evaluate_all(refs, config.num_frames)
    print("\n--- MODULE 2: Page Replacement Algorithms ---")
    if show_steps:
        for res in replacement_results.values():
            print(format_replacement_steps(res))

    print(format_comparison_table(tlb_result, replacement_results, config.num_frames))

    # Module 3: Belady's Anomaly & Faults vs Frames
    belady_result = analyze_belady_anomaly(refs, config.frame_range)
    print("\n--- MODULE 3: Belady's Anomaly & Faults vs. Frames ---")
    print(format_faults_vs_frames_table(belady_result, len(refs)))

    if show_chart or save_chart_path is not None:
        plot_simulation_results(
            workload_name=config.name,
            num_frames=config.num_frames,
            tlb_result=tlb_result,
            replacement_results=replacement_results,
            belady_result=belady_result,
            save_path=save_chart_path,
            show=show_chart,
        )

    return tlb_result, replacement_results, belady_result


def _choose_workload_file() -> Path | None:
    """List available JSON workloads in data/ and let the user pick one."""
    json_files = sorted(DATA_DIR.glob("*.json"))
    print("\nAvailable JSON workloads:")
    for idx, path in enumerate(json_files, start=1):
        print(f"  {idx}. {path.name}")
    print("  c. Enter custom JSON path")
    choice = input("Select workload: ").strip()
    if choice.lower() == "c":
        custom = Path(input("Enter path to JSON file: ").strip())
        return custom if custom.is_file() else None
    if choice.isdigit() and 1 <= int(choice) <= len(json_files):
        return json_files[int(choice) - 1]
    print("Invalid selection.")
    return None


def interactive_loop(config: SimulationConfig) -> None:
    """Live-parameter menu allowing runtime tuning and re-execution."""
    tlb_res, rep_res, belady_res = run_full_simulation(config, show_steps=True, show_chart=False)

    while True:
        print(
            "\n--- Live Parameters Menu ---\n"
            f"  Current: frames={config.num_frames}, tlb_size={config.tlb_size}, "
            f"tlb_policy={config.tlb_policy}, frame_range={config.frame_range}\n"
            "  1) Change number of frames (num_frames)\n"
            "  2) Change TLB size (tlb_size)\n"
            "  3) Change TLB policy (LRU / FIFO)\n"
            "  4) Change frame sweep range (e.g. 1,2,3,4,5)\n"
            "  5) Change virtual addresses / reference string\n"
            "  6) Load another JSON workload\n"
            "  7) Show & save matplotlib chart\n"
            "  8) Re-run simulation with current parameters\n"
            "  0) Exit"
        )
        choice = input("Choose an option: ").strip()

        try:
            if choice == "1":
                val = int(input("Enter new num_frames (> 0): ").strip())
                if val <= 0:
                    raise ValueError("num_frames must be > 0.")
                config.num_frames = val
            elif choice == "2":
                val = int(input("Enter new tlb_size (>= 0): ").strip())
                if val < 0:
                    raise ValueError("tlb_size must be >= 0.")
                config.tlb_size = val
            elif choice == "3":
                pol = input("Enter TLB policy (LRU or FIFO): ").strip().upper()
                if pol not in {"LRU", "FIFO"}:
                    raise ValueError("TLB policy must be 'LRU' or 'FIFO'.")
                config.tlb_policy = pol
            elif choice == "4":
                raw = input("Enter comma-separated frame counts (e.g. 1,2,3,4,5): ").strip()
                parsed = [int(x.strip()) for x in raw.split(",") if x.strip()]
                if not parsed or any(x <= 0 for x in parsed):
                    raise ValueError("All frame counts must be > 0.")
                config.frame_range = parsed
            elif choice == "5":
                raw = input("Enter comma-separated virtual addresses (int or 0x hex): ").strip()
                addrs: List[int] = [parse_virtual_address(x.strip()) for x in raw.split(",") if x.strip()]
                if not addrs:
                    raise ValueError("Virtual address list cannot be empty.")
                config.virtual_addresses = addrs
            elif choice == "6":
                new_path = _choose_workload_file()
                if new_path is not None:
                    config = load_simulation_config(new_path)
            elif choice == "7":
                out_file = Path("docs") / f"{config.name.lower().replace(' ', '_')}_chart.png"
                plot_simulation_results(
                    workload_name=config.name,
                    num_frames=config.num_frames,
                    tlb_result=tlb_res,
                    replacement_results=rep_res,
                    belady_result=belady_res,
                    save_path=out_file,
                    show=True,
                )
                print(f"Chart saved to {out_file}")
                continue
            elif choice == "8":
                pass
            elif choice == "0":
                print("Exiting OS200 GroupCaFeS Virtual Memory Simulator.")
                break
            else:
                print("Unknown option. Please select 0-8.")
                continue

            tlb_res, rep_res, belady_res = run_full_simulation(config, show_steps=True, show_chart=False)
        except ValueError as exc:
            print(f"Input error: {exc}")


def main() -> None:
    parser = argparse.ArgumentParser(description="OS200 GroupCaFeS Virtual Memory Simulator")
    parser.add_argument(
        "--input",
        type=str,
        default=str(DATA_DIR / "edge_belady_anomaly.json"),
        help="Path to JSON workload file (default: data/edge_belady_anomaly.json)",
    )
    parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Run once and exit without opening the live-parameter menu.",
    )
    parser.add_argument(
        "--save-chart",
        type=str,
        default=None,
        help="Optional path to save the matplotlib comparison chart PNG.",
    )
    parser.add_argument(
        "--show-chart",
        action="store_true",
        help="Display the matplotlib chart window.",
    )
    args = parser.parse_args()

    config = load_simulation_config(args.input)
    if args.no_interactive:
        run_full_simulation(
            config,
            show_steps=True,
            show_chart=args.show_chart,
            save_chart_path=Path(args.save_chart) if args.save_chart else None,
        )
    else:
        interactive_loop(config)


if __name__ == "__main__":
    main()
