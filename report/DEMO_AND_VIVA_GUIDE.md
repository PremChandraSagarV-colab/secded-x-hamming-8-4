# Faculty Demonstration Script & Viva Q&A Guide

## 3-Minute Live Demonstration Script

Open either `circuits/SECDED_vs_Hamming_Compare.circ` in Logisim Evolution **or** the live GitHub Pages simulator.

1. **Introduction (20 sec)**
   > "Conventional Hamming (7,4) fixes single-bit errors, but on a two-bit error it silently corrupts data even further. My project, **SECDED-X**, upgrades it to Extended Hamming (8,4) with a gated corrector that detects double-bit errors and refuses to perform a wrong correction."

2. **Demo 1 — No Error (`D = 1011`, all faults OFF)**
   - Show codeword `01100110` (even number of 1s).
   - Point out `S = 000`, `Q = 0`, `NO_ERR = 1`, `SAFE_VALID = 1`, Output = `1011`.

3. **Demo 2 — Single-Bit Error (`D = 1011`, flip pos `3`)**
   - `R3` flips `1 → 0`.
   - Show `S = 011` (= binary **3**), `Q = 1`, `SINGLE_ERR = 1`.
   - The corrector flips position 3 back → Output = **`1011`** (recovered!).

4. **Demo 3 — Double-Bit Error (`D = 1011`, flip pos `3` and `5`) — THE KILLER MOMENT**
   - Point at **Hamming (7,4)**: syndrome is `110` (6), so it blindly flips bit 6 (`D3`) and outputs **`0101`** (3 of 4 bits WRONG, claiming "CORRECTED").
   - Point at **SECDED (8,4)**: syndrome is `110`, overall parity `Q = 0` → `DOUBLE_ERR = 1`, `SAFE_VALID = 0`, **corrector is BLOCKED**.

5. **Demo 4 — Parity Bit Error (`D = 1011`, flip pos `8` = `P0`)**
   - Show `S = 000`, `Q = 1` → `PARITY_ERR = 1`. Data bits `1011` are untouched!

6. **Results & Honest Limitation (30 sec)**
   - Exhaustively verified: **464** Hamming cases + **592** SECDED cases + **896** triple-bit cases = **1,952 tests** (plus direct `.circ` XML netlist verification with zero floating wires).
   - Hardware trade-off: **46 vs 25 raw gates** (**64 vs 39** 2-input equivalent gates, **+64.1%**).
   - Limitation: 3-bit errors have odd parity and alias as single-bit errors — we measured all 896 cases transparently.

---

## 12 Likely Viva Questions & Crisp Answers

1. **Why isn't Hamming (7,4) enough for reliable systems?**
   Its minimum Hamming distance is $d_{\min} = 3$. When 2 bits flip, the corrupted word lands at distance 1 from a *different* valid codeword, so Hamming (7,4) silently miscorrects 100% of double-bit errors (336/336 in our tests).
2. **What does SECDED stand for?**
   Single-Error Correction, Double-Error Detection.
3. **Why are parity bits placed at positions 1, 2, 4?**
   They are powers of two, so each bit position index equals the exact binary sum of the parity bits checking it — making the syndrome `(S3 S2 S1)` directly equal the 1-indexed error position.
4. **What does the extra bit `P0` at position 8 do?**
   It enforces overall even parity across all 8 bits, increasing $d_{\min}$ from 3 to 4 so odd error weights yield `Q = 1` and even error weights yield `Q = 0`.
5. **What happens if `P0` itself flips?**
   `S = 000` and `Q = 1`, triggering `PARITY_ERR`. Because the syndrome is zero, no data bit is modified and the message remains intact.
6. **Why must the corrector be *gated* by `SINGLE_ERR`?**
   Without gating, a double-bit fault (which still produces a nonzero syndrome!) would trick the XOR corrector into flipping a third healthy bit. Gating with `SINGLE_ERR = S_NZ · Q` prevents false repair.
7. **Why did you set `xor="odd"` on multi-input XOR gates in Logisim Evolution?**
   Multi-input XOR gates in Logisim can default to `one` (output 1 only when *exactly one* input is 1). Parity requires odd-count XOR (`xor="odd"`).
8. **How much extra hardware did SECDED (8,4) require?**
   From the actual `.circ` XML files: 46 vs 25 total gates (+84.0%), 104 vs 61 gate inputs (+70.5%), and 64 vs 39 two-input equivalent gates (+64.1%), adding 2 logic levels.
9. **What is the algebraic optimization you discovered for `P0`?**
   Expanding `P0 = P1 ⊕ P2 ⊕ D1 ⊕ P3 ⊕ D2 ⊕ D3 ⊕ D4` cancels `D4` (since it appears 4 times), leaving `P0 = D1 ⊕ D2 ⊕ D3`, saving 4 two-input XOR gates.
10. **What happens on a 3-bit error?**
    Any 3-bit flip produces odd parity (`Q = 1`), so SECDED misclassifies it as a single-bit error (784/896 as `SINGLE_ERR`, 112/896 as `PARITY_ERR`). We explicitly disclose this limit.
11. **What is the code rate overhead?**
    Hamming (7,4) has rate `4/7 = 0.5714` (75% parity overhead). SECDED (8,4) has rate `4/8 = 0.5000` (100% parity overhead).
12. **Where is SECDED actually used in the real world?**
    ECC DRAM in servers/workstations, CPU cache tag/data arrays, spacecraft memory, and embedded flash controllers (typically extended to `(72,64)` SECDED).
