# SECDED-X — 8-Slide College Presentation Deck

---

## Slide 1: Title
**SECDED-X: Design, Optimization, and Comparative Analysis of an Extended Hamming (8,4) Self-Correcting Digital Communication System**
- Course: ADLD & Computer Organization PBL Research Project
- Tool: Logisim Evolution + Python Verification + Interactive Web Simulator

---

## Slide 2: The Hidden Danger in Hamming (7,4)
- Hamming (7,4) fixes **1-bit errors** cleanly.
- **Problem:** On **2-bit errors**, its minimum distance ($d_{\min} = 3$) forces the codeword 1 hop away from a *wrong* valid codeword.
- Result: **336 / 336 double-bit errors (100%) silently miscorrect** into corrupted data while claiming "corrected"!

---

## Slide 3: Our Solution — SECDED-X with Gated Correction
- Append overall even-parity bit `P0` at position 8 → raises $d_{\min}$ from **3 to 4**.
- Receiver computes **syndrome `(S3 S2 S1)`** + **overall parity `Q`**:
  - `S = 000, Q = 0` → `NO_ERROR` (Accept)
  - `S ≠ 000, Q = 1` → `SINGLE_ERR` (Auto-correct bit `S`)
  - `S = 000, Q = 1` → `PARITY_ERR` (`P0` flipped; data intact)
  - `S ≠ 000, Q = 0` → `DOUBLE_ERR` (**Block corrector & reject!**)

---

## Slide 4: Original Engineering Contribution — Algebraic Factorization
- **Discovery 1 (`P0` Cancellation):** $P_0 = P_1 \oplus P_2 \oplus D_1 \oplus P_3 \oplus D_2 \oplus D_3 \oplus D_4 = D_1 \oplus D_2 \oplus D_3$ ($D_4$ cancels!).
- **Discovery 2 (Shared-Factor Encoder):** Share `D12 = D1⊕D2` and `D34 = D3⊕D4` → **6 XOR2 gates instead of 12 (−50%)**.
- **Discovery 3 (Syndrome-Reusing `Q`):** Compute `Q = S1 ⊕ (R2⊕R4) ⊕ (R6⊕R8)` → **12 XOR2 instead of 16 (−25%)**.

---

## Slide 5: 3-Way Hardware Ablation (From `.circ` XML DAGs)
- **Hamming (7,4):** 25 raw gates | 39 eq2 | 306T est. CMOS | depth 6
- **SECDED Textbook:** 46 raw gates | 64 eq2 (+64.1%) | 484T | depth 11
- **SECDED Optimized:** **41 raw | 54 eq2 (+38.5%) | 384T (−20.7%) | depth 8 (−3 levels)**

---

## Slide 6: Live Demo — `D = 1011`, Fault at Positions `3 & 5`
- **Hamming (7,4):** Syndrome `110` (6) → blindly flips `D3` → outputs **`0101`** (SILENT FAILURE!)
- **SECDED (8,4):** Syndrome `110`, `Q = 0` → `DOUBLE_ERR = 1`, `SAFE_VALID = 0`, corrector **BLOCKED**!

---

## Slide 7: 400,000-Frame BSC Channel & Burst Results
- At **BER = 0.001**: **375.2×** fewer silent failures than Hamming (7,4).
- At **BER = 0.010**: **37.7×** fewer silent failures (`0.00192` → `0.00006`).
- **Burst Errors:** `L = 2` → **100% detected (0% silent)**; `L = 4` → **60% detected**.

---

## Slide 8: Honest Limitations & Conclusion
- **3-bit fault limit:** All 896 triple-bit cases produce odd parity (`Q = 1`) and alias as single-bit errors.
- **Conclusion:** Our optimized SECDED (8,4) architecture eliminates **100% of double-bit silent failures** with only **+38.5%** 2-input equivalent gate overhead and **375×** lower silent error probability at `p = 10⁻³`.
- **Future Work:** Scale factored syndrome/parity reuse to `(72,64)` Hsiao SECDED in Verilog/FPGA.
