# OS200-Group15-VirtualMemory

**Valley View University — Operating Systems (Fall 2026)**  
**Option 3: Virtual Memory Simulator**

A modular Python simulator demonstrating Virtual Memory concepts end-to-end:
1. **Paging Address Translation with a Configurable TLB** (Module 1)
2. **Page Replacement Algorithms: FIFO, LRU, Optimal, Clock** (Module 2)
3. **Belady's Anomaly & Faults vs. Frames Analysis + Matplotlib Visuals** (Module 3)

---

## Group Members & Module Ownership

| Module | Topic | Owner | Index Number | GitHub Username |
|---|---|---|---|---|
| **Module 1** | Paging Address Translation + TLB & Input Loader | Charles Pappoe | `225IT02000213` | `bechamcharles0-blip` |
| **Module 2** | Page Replacement (`FIFO`, `LRU`, `Optimal`, `Clock`) | Sean Obiri-Yeboah | `224DCS0201254` | `seanobiriyeboah460-dotcom` |
| **Module 3** | Belady's Anomaly, Faults vs. Frames, Visuals & Integration | Festus Ayiku Blemano | `224IT01001212` | `Fes-Ble-2023` |

---

## Project Structure

```text
OS200-Group15-VirtualMemory/
├── data/
│   ├── sample_basic.json           # Basic classroom paging trace
│   ├── sample_tlb_locality.json    # Hex addresses with high locality
│   └── edge_belady_anomaly.json    # Edge case: Belady's anomaly + unmapped VPN + max offset
├── modules/
│   ├── models.py                   # Shared dataclasses (SimulationConfig, TranslationResult, ReplacementResult, BeladyResult)
│   ├── input_loader.py             # JSON loader & validator
│   ├── tlb_paging.py               # Module 1: Address translation & TLB simulator
│   ├── page_replacement.py         # Module 2: FIFO, LRU, Optimal, Clock
│   └── belady_anomaly.py           # Module 3: Frame-count sweep & Belady anomaly detector
├── visuals/
│   └── charts.py                   # Matplotlib Faults vs. Frames & algorithm comparison charts
├── tests/
│   ├── test_tlb_paging.py          # Module 1 unit tests
│   ├── test_page_replacement.py    # Module 2 unit tests
│   └── test_belady_anomaly.py      # Module 3 unit tests
├── main.py                         # Unified CLI entry point with live-parameter menu
├── requirements.txt                # matplotlib, pytest
└── README.md
```

---

## Installation

1. **Create and activate a virtual environment:**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

---

## How to Run

### Interactive Simulator (Recommended for Demo)
```powershell
python main.py
```
Loads `data/edge_belady_anomaly.json` by default, prints step-by-step Module 1, 2, and 3 tables, and opens the **Live Parameters Menu** where you can change:
- `num_frames`
- `tlb_size`
- `tlb_policy` (`LRU` / `FIFO`)
- `frame_range`
- Custom virtual addresses or another JSON workload
- Display and save the Matplotlib comparison chart

### Non-Interactive Run (with Chart Export)
```powershell
python main.py --input data/edge_belady_anomaly.json --no-interactive --save-chart docs/belady_chart.png
```

### Run Individual Modules
```powershell
python -m modules.tlb_paging data/sample_basic.json
python -m modules.page_replacement
python -m modules.belady_anomaly data/edge_belady_anomaly.json
```

---

## How to Run Tests

Using `pytest`:
```powershell
pytest -v
```

Or using Python's built-in `unittest`:
```powershell
python -m unittest discover -s tests -v
```

---

## Generated Comparison Charts

- **Belady's Anomaly Edge Case (`data/edge_belady_anomaly.json`):** `docs/belady_chart.png`
- **Basic Classroom Trace (`data/sample_basic.json`):** `docs/basic_chart.png`
- **High-Locality Hex Trace (`data/sample_tlb_locality.json`):** `docs/tlb_locality_chart.png`

