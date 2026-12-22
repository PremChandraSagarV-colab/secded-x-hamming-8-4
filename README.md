# SECDED-X: Extended Hamming (8,4) Self-Correcting Digital Communication System

**Design and Comparative Analysis of an Extended Hamming-Based Self-Correcting Digital Communication System with Double-Error Detection (ADLD PBL Research Project)**

This repository contains:
- **3 modular Logisim Evolution `.circ` circuit files** (netlist-verified with zero floating wires and explicit `xor="odd"` parity attributes).
- **An interactive web simulator & research dashboard** (`docs/`) ready for GitHub Pages.
- **Exhaustive Python verification & netlist simulation suite** (`simulation/`) validating **1,952 test cases** (464 Hamming (7,4) + 592 SECDED (8,4) + 896 triple-bit limitation cases).
- **Academic research report, Logisim guide, and faculty demo/viva guide** (`report/`).

---

## Architecture Overview

```mermaid
flowchart LR
  D["TX Data (D1..D4)"] --> ENC["SECDED (8,4) Encoder<br/>(P1,P2,D1,P3,D2,D3,D4,P0)"]
  ENC --> CH["8-Bit Noisy Channel<br/>(XOR Fault Injector E1..E8)"]
  CH --> SYN["Syndrome (S3 S2 S1)<br/>& Overall Parity (Q)"]
  SYN --> CLS["Error Classifier<br/>(NO / SINGLE / PARITY / DOUBLE)"]
  CLS --> COR["Gated Corrector<br/>(Blocks Double-Bit Repair!)"]
  CH -. "R3, R5, R6, R7" .-> COR
  COR --> OUT["RX Output (D1..D4)<br/>+ SAFE_VALID Flag"]
```

---

## Key Verified Results

| Metric | Hamming (7,4) Baseline | SECDED (8,4) Extended |
| --- | ---: | ---: |
| Codeword length / Parity bits | 7 bits (3 parity) | 8 bits (4 parity) |
| Minimum Hamming distance ($d_{\min}$) | 3 | 4 |
| Code rate ($k/n$) | 0.5714 | 0.5000 |
| 0-bit errors accepted | 16 / 16 (100%) | 16 / 16 (100%) |
| 1-bit errors corrected | 112 / 112 (100%) | 128 / 128 (100%) |
| **2-bit errors detected & blocked** | **0 / 336 (0%)** | **448 / 448 (100%)** |
| **2-bit silent miscorrections** | **336 / 336 (100%)** | **0 / 448 (0%)** |
| 3-bit errors flagged (honest limit) | N/A | 0 / 896 (aliases to `Q=1`) |
| Logic gates (`main`) | 25 | 46 (+84.0%) |
| Total gate inputs | 61 | 104 (+70.5%) |
| 2-input equivalent gates | 39 | 64 (+64.1%) |
| Max combinational logic levels | 7 | 9 (+2 levels) |

> **Encoder Optimization Finding:** Expanding the overall parity equation $P_0 = P_1 \oplus P_2 \oplus D_1 \oplus P_3 \oplus D_2 \oplus D_3 \oplus D_4$ cancels $D_4$ and simplifies to $P_0 = D_1 \oplus D_2 \oplus D_3$, saving **4 two-input XOR gates** and **1 logic level** without changing any output bit.

---

## Quick Faculty Demo (3 Core Cases)

| Demo | Input `D1..D4` | Injected Faults | Syndrome / `Q` | Hamming (7,4) Result | SECDED (8,4) Result |
| --- | :---: | :---: | :---: | :---: | :---: |
| 1. No Error | `1011` | None | `000` / `Q=0` | `1011` (`NO_ERROR`) | `1011` (`NO_ERROR`, `SAFE_VALID=1`) |
| 2. Single Error | `1011` | Pos `3` (`D1`) | `011` / `Q=1` | `1011` (`CORRECTED`) | `1011` (`SINGLE_ERR_CORRECTED`) |
| **3. Double Error** | **`1011`** | **Pos `3 & 5`** | **`110` / `Q=0`** | **`0101` (Silent Failure!)** | **`DOUBLE_ERR_DETECTED` (`SAFE_VALID=0`)** |
| 4. Parity Bit Error | `1011` | Pos `8` (`P0`) | `000` / `Q=1` | N/A | `1011` (`PARITY_BIT_ERR`, intact) |
| 5. 3-Bit Limit | `1011` | Pos `1, 2, 3` | `000` / `Q=1` | N/A | Aliased (`PARITY_BIT_ERR`, limit demo) |

---

## Repository Structure

```text
├── circuits/
│   ├── SECDED_8_4_Full.circ             # Main SECDED (8,4) system + 5 subcircuits
│   ├── Hamming_7_4_Baseline.circ        # Conventional Hamming (7,4) baseline
│   └── SECDED_vs_Hamming_Compare.circ   # Side-by-side dual-path live demo circuit
├── docs/                                # GitHub Pages interactive web simulator
│   ├── index.html
│   ├── styles.css
│   ├── app.js
│   └── downloads/                       # Direct download copies (.circ, .txt, .csv)
├── simulation/
│   ├── verify_secded.py                 # Exhaustive 1,952-case logic verification
│   ├── build_circs.py                   # Reproducible Logisim .circ XML generator
│   ├── analyze_gates.py                 # XML gate-count & hardware overhead analyzer
│   └── verify_netlist.py                # Parses .circ XML and verifies every net
├── tests/
│   ├── secded_test_vector.txt           # 592 vectors for Logisim Simulate -> Test Vector
│   └── hamming_test_vector.txt          # 464 vectors for Logisim Simulate -> Test Vector
├── results/
│   ├── exhaustive_secded_592.csv
│   ├── exhaustive_hamming_464.csv
│   ├── triple_bit_limitation_896.csv
│   ├── gate_count_comparison.md
│   ├── gate_metrics.json
│   └── summary_metrics.json
└── report/
    ├── RESEARCH_REPORT.md               # Full academic PBL research report
    ├── DEMO_AND_VIVA_GUIDE.md           # Step-by-step presentation & 12 viva Q&As
    └── LOGISIM_OPEN_GUIDE.md            # How to open & test .circ files in Logisim
```

---

## Reproduce Locally

```bash
python simulation/verify_secded.py
python simulation/build_circs.py
python simulation/analyze_gates.py
python simulation/verify_netlist.py
```

---

## Limitations & Attribution

- **3-bit error limitation:** SECDED (8,4) guarantees single-error correction and double-error detection ($d_{\min} = 4$). It cannot reliably detect arbitrary 3-bit errors because any 3-bit flip yields odd overall parity ($Q = 1$).
- **Simulation scope:** Hardware metrics report exact gate counts, gate inputs, 2-input equivalents, and logic levels from Logisim `.circ` files — not physical silicon power or ns propagation delay.
- **References:** Mathematical Hamming (7,4) concept cross-checked against [chenavin/hamming-code](https://github.com/chenavin/hamming-code) and legacy reference [Hackaday Project #17947](https://hackaday.io/project/17947-hamming-code-error-detection-electronic-circuit). All SECDED-X `.circ` files, netlist verifiers, datasets, and interactive web simulator were authored fresh for this project.
