# SECDED-X: Extended Hamming (8,4) Self-Correcting Digital Communication System

**Live Interactive Simulator (GitHub Pages):** https://premchandrasagarv-colab.github.io/secded-x-hamming-8-4/

**Design, Optimization, and Comparative Analysis of an Extended Hamming-Based Self-Correcting Digital Communication System with Double-Error Detection (ADLD PBL Research Project)**

This repository is a complete, submission-ready hardware research package containing:
- **4 modular Logisim Evolution `.circ` circuits** (`circuits/`), including an **algebraically optimized SECDED (8,4)** design that cuts **10 two-input XOR equivalents (−15.6% total eq2 gates, −3 DAG depth levels)** — **verified in real Logisim Evolution v5.1.0 (`1,648 / 1,648` test vectors passed, `0` failures)**.
- **Interactive web simulator & research lab** (`docs/`) ready for GitHub Pages (live fault injection, step-by-step numerical trace, Hamming-sphere geometry diagram, BSC channel log-plot, burst-error chart, 3-way ablation, live 1,952-test runner, viva quiz, and downloads).
- **400,000-frame Binary Symmetric Channel (BSC) Monte Carlo + analytical study** and **contiguous burst-error evaluation** (`simulation/channel_study.py`).
- **Automated XML netlist verification & DAG-depth analyzer** (`simulation/verify_netlist.py`, `simulation/analyze_gates.py`).
- **Full research report, 8-slide presentation deck, Logisim guide, and viva Q&A pack** (`report/`).

---

## Architecture Overview

```mermaid
flowchart LR
  D["TX Data (D1..D4)"] --> ENC["Factored Encoder<br/>(6 XOR2 vs 12)"]
  ENC --> CH["8-Bit Noisy Channel<br/>(XOR Faults E1..E8)"]
  CH --> SYN["Factored Syndrome<br/>& S1-Reusing Q"]
  SYN --> CLS["Error Classifier<br/>(NO / SINGLE / PARITY / DOUBLE)"]
  CLS --> COR["Gated Corrector<br/>(Blocks Double-Bit Repair!)"]
  CH -. "R3, R5, R6, R7" .-> COR
  COR --> OUT["RX Output (D1..D4)<br/>+ SAFE_VALID Flag"]
```

---

## 3-Way Hardware Ablation (Parsed Directly from `.circ` XML DAGs)

| Metric | Hamming (7,4) Baseline | SECDED (8,4) Textbook | SECDED (8,4) Optimized | Opt vs Textbook |
| --- | ---: | ---: | ---: | ---: |
| Raw Logic Gates | 25 | 46 | **41** | −5 |
| Total Gate Inputs | 61 | 104 | **89** | −15 |
| **2-Input Equivalent Gates** | **39** | **64 (+64.1%)** | **54 (+38.5%)** | **−10 (−15.6%)** |
| XOR2 Equivalents | 26 | 40 | **30** | −10 (−25.0%) |
| Est. CMOS Transistors* | 306T | 484T | **384T** | −100T (−20.7%) |
| DAG Depth (raw gates) | 6 | 11 | **8** | −3 levels |
| DAG Depth (2-in tree) | 9 | 13 | **11** | −2 levels |

*\*Standard static CMOS textbook model (`NOT=2T`, `AND/OR=2n+2T`, `XOR2=10T`). Area proxy only, not physical silicon synthesis.*

---

## Reliability & Channel Study Summary

- **Exhaustive Fault Sweep (1,952 Cases):**
  - Hamming (7,4): 16/16 (0-bit ok), 112/112 (1-bit corrected), **336/336 silent 2-bit failures (100% fail)**
  - SECDED (8,4) Textbook & Optimized: 16/16 (0-bit ok), 128/128 (1-bit corrected), **448/448 double-bit errors detected & blocked (0 silent fails)**, 0/896 triple-bit errors flagged (honest $d_{\min} = 4$ limit)
- **BSC Monte Carlo (400,000 frames, 50k/BER):**
  - At `p = 0.001`: **375.2×** reduction in silent undetected failure probability vs. Hamming (7,4)
  - At `p = 0.010`: **37.7×** reduction (`0.00192` → `0.00006`)
- **Contiguous Burst Errors:**
  - `L = 2`: Hamming **100% silent fail** vs. SECDED **100% detected (0% silent)**
  - `L = 3`: Both **100% silent fail** (odd-weight aliasing limit)
  - `L = 4`: Hamming **100% silent fail** vs. SECDED **60% detected (ARQ)**

---

## Repository Structure

```text
├── circuits/
│   ├── SECDED_8_4_Optimized.circ        # Shared-factor encoder + S1-reusing Q (41 gates)
│   ├── SECDED_8_4_Full.circ             # Textbook SECDED (8,4) + 5 subcircuits (46 gates)
│   ├── Hamming_7_4_Baseline.circ        # Conventional Hamming (7,4) baseline (25 gates)
│   └── SECDED_vs_Hamming_Compare.circ   # Side-by-side live demo circuit
├── docs/                                # GitHub Pages interactive simulator & lab
├── simulation/
│   ├── verify_secded.py                 # Exhaustive 1,952-case model + test vector gen
│   ├── build_circs.py                   # Reproducible Logisim .circ generator
│   ├── analyze_gates.py                 # 3-way XML gate, CMOS proxy & DAG depth analyzer
│   ├── verify_netlist.py                # XML netlist simulator across all 4 .circ files
│   └── channel_study.py                 # 400k-frame BSC Monte Carlo + burst-error study
├── tests/                               # Logisim Simulate -> Test Vector files
├── results/                             # All CSV datasets & JSON metrics
└── report/
    ├── RESEARCH_REPORT.md               # Complete academic research paper
    ├── SLIDE_DECK.md                    # 8-slide ready-to-present college deck
    ├── DEMO_AND_VIVA_GUIDE.md           # 3-minute live demo script & 12 viva Q&As
    └── LOGISIM_OPEN_GUIDE.md            # Opening & testing .circ files in Logisim
```

---

## Reproduce Everything

```bash
python simulation/verify_secded.py
python simulation/build_circs.py
python simulation/analyze_gates.py
python simulation/verify_netlist.py
python simulation/channel_study.py
```

---

## Attribution & Honest Scope
- Mathematical Hamming (7,4) concept cross-checked against [chenavin/hamming-code](https://github.com/chenavin/hamming-code) and legacy reference [Hackaday #17947](https://hackaday.io/project/17947-hamming-code-error-detection-electronic-circuit).
- All `.circ` circuits, algebraic optimizations, netlist verifiers, BSC/burst studies, and interactive web simulator were engineered for this project.
