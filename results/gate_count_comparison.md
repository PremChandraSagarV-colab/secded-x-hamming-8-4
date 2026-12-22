# 3-Way Gate Count, Depth & Hardware Ablation Comparison

Computed programmatically from the actual Logisim Evolution `.circ` XML netlists via `simulation/analyze_gates.py`.

| Metric | Hamming (7,4) Baseline | SECDED (8,4) Textbook | SECDED (8,4) Optimized | Opt vs Textbook |
| --- | ---: | ---: | ---: | ---: |
| `XOR Gate` count | 17 | 31 | 26 | -5 |
| `AND Gate` count | 4 | 8 | 8 | +0 |
| `OR Gate` count | 1 | 1 | 1 | +0 |
| `NOT Gate` count | 3 | 6 | 6 | +0 |
| **Total Raw Gates** | **25** | **46** | **41** | **-5** |
| **Total Gate Inputs** | **61** | **104** | **89** | **-15** |
| **2-Input Equivalent Gates** | **39** | **64** | **54** | **-10 (-15.6%)** |
| XOR2 Equivalents | 26 | 40 | 30 | -10 |
| Est. CMOS Transistors* | 306T | 484T | 384T | -100T (-20.7%) |
| DAG Depth (raw gates) | 6 | 11 | 8 | -3 |
| DAG Depth (2-in tree) | 9 | 13 | 11 | -2 |

> *Standard static CMOS proxy model: `NOT = 2T`, `AND/OR = 2n+2T`, `XOR2 = 10T`. Structural metrics only; not physical silicon delay/power.

### Why `SECDED_8_4_Optimized.circ` Wins
1. **Shared-Factor Encoder (6 XOR2 vs 12):** Shares `D12 = D1 ⊕ D2` and `D34 = D3 ⊕ D4`, and exploits the algebraic cancellation `P0 = D1 ⊕ D2 ⊕ D3 = D12 ⊕ D3`.
2. **Factored Syndrome + S1-Reusing Parity `Q` (12 XOR2 vs 16):** Shares `R37 = R3 ⊕ R7` and computes `Q = S1 ⊕ (R2 ⊕ R4) ⊕ (R6 ⊕ R8)` instead of an independent 8-input parity tree.
3. **Net Savings:** Cuts **10 XOR2 equivalents** (**-15.6%** total 2-input equivalent gates, **-100T** estimated CMOS) with **zero loss of accuracy** (verified identically on all 1,488 cases!).
