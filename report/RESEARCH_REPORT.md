# Design, Optimization, and Comparative Analysis of an Extended Hamming-Based Self-Correcting Digital Communication System with Double-Error Detection (SECDED-X)

## 1. Abstract
Digital communication channels and memory arrays suffer random and burst bit corruption. While conventional Hamming (7,4) coding corrects single-bit faults, it **silently miscorrects 100% of double-bit faults** because its minimum Hamming distance ($d_{\min} = 3$) cannot distinguish a two-bit error from a single-bit error. This project presents **SECDED-X**, implementing and comparing three Logisim Evolution architectures: (1) **Hamming (7,4) Baseline**, (2) **SECDED (8,4) Textbook**, and (3) **SECDED (8,4) Optimized** featuring a shared-factor encoder ($P_0 = D_1 \oplus D_2 \oplus D_3$) and syndrome-reusing overall parity ($Q = S_1 \oplus (R_2 \oplus R_4) \oplus (R_6 \oplus R_8)$). Exhaustive verification across **1,952 fault cases** and direct XML netlist simulation confirm 100% single-bit recovery (128/128), 100% double-bit detection & correction blocking (448/448), and **−15.6% fewer 2-input equivalent gates** (**54 vs 64**, **−10 XOR2**, **−3 raw DAG depth levels**) compared to the textbook SECDED circuit. A **400,000-frame Binary Symmetric Channel (BSC) Monte Carlo study** demonstrates up to a **375.2× reduction in silent undetected failures** at $\text{BER} = 10^{-3}$. We also transparently quantify the theoretical $d_{\min} = 4$ limit across all 896 triple-bit faults and contiguous burst lengths $L = 2, 3, 4$.

## 2. Problem Statement & Research Questions
**RQ1 (Reliability):** How effectively does adding an overall parity bit and a gated corrector eliminate silent double-bit miscorrections compared to Hamming (7,4)?

**RQ2 (Hardware Cost & Optimization):** How much gate, input, transistor-model, and logic-depth overhead does SECDED (8,4) add — and how much can algebraic factorization recover without sacrificing correctness?

**RQ3 (Channel & Boundary Limits):** How does SECDED (8,4) behave across realistic BSC bit-error rates, contiguous burst errors, and triple-bit fault limits?

## 3. Codeword Format & Three Architectures

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Signal | `P1` | `P2` | `D1` | `P3` | `D2` | `D3` | `D4` | `P0` |

### 3.1 Textbook SECDED (8,4) (`circuits/SECDED_8_4_Full.circ`)
- **Encoder (12 XOR2 eq.):** `P1 = D1⊕D2⊕D4`, `P2 = D1⊕D3⊕D4`, `P3 = D2⊕D3⊕D4`, `P0 = P1⊕P2⊕D1⊕P3⊕D2⊕D3⊕D4`
- **Receiver Syndrome & Parity (16 XOR2 eq.):**
  - `S1 = R1⊕R3⊕R5⊕R7`, `S2 = R2⊕R3⊕R6⊕R7`, `S3 = R4⊕R5⊕R6⊕R7`
  - `Q  = R1⊕R2⊕R3⊕R4⊕R5⊕R6⊕R7⊕R8`

### 3.2 Optimized Factored SECDED (8,4) (`circuits/SECDED_8_4_Optimized.circ`)
- **Algebraic Proof of `P0` Simplification:**
  $$P_0 = (D_1 \oplus D_2 \oplus D_4) \oplus (D_1 \oplus D_3 \oplus D_4) \oplus D_1 \oplus (D_2 \oplus D_3 \oplus D_4) \oplus D_2 \oplus D_3 \oplus D_4 = D_1 \oplus D_2 \oplus D_3$$
  Because $D_4$ appears 4 times (even), it cancels identically!
- **Shared-Factor Encoder (6 XOR2 eq. — 50% reduction):**
  - `D12 = D1⊕D2`, `D34 = D3⊕D4`
  - `P1 = D12⊕D4`, `P2 = D1⊕D34`, `P3 = D2⊕D34`, `P0 = D12⊕D3`
- **Factored Syndrome + Syndrome-Reusing Parity `Q` (12 XOR2 eq. — 25% reduction):**
  - `R37 = R3⊕R7`, `R56 = R5⊕R6`, `R24 = R2⊕R4`, `R68 = R6⊕R8`
  - `S1 = R1⊕R5⊕R37`, `S2 = R2⊕R6⊕R37`, `S3 = R4⊕R7⊕R56`
  - `Q  = S1⊕R24⊕R68` (since $S_1$ already covers $R_1, R_3, R_5, R_7$!)

### 3.3 Error Classification & Gated Corrector
| Syndrome `(S3 S2 S1)` | `Q` | Classification | Action |
| :---: | :---: | --- | --- |
| `000` | `0` | `NO_ERROR` | Accept (`SAFE_VALID = 1`) |
| `≠ 000` | `1` | `SINGLE_ERR` | Flip bit `S` (`SAFE_VALID = 1`) |
| `000` | `1` | `PARITY_ERR` | `P0` corrupted; data intact (`SAFE_VALID = 1`) |
| `≠ 000` | `0` | `DOUBLE_ERR` | **Block corrector & reject (`SAFE_VALID = 0`)** |

## 4. 3-Way Hardware Ablation (Actual XML Netlist DAG Metrics)

| Metric | Hamming (7,4) | SECDED Textbook | SECDED Optimized | Opt vs Textbook |
| --- | ---: | ---: | ---: | ---: |
| `XOR Gate` | 17 | 31 | 26 | −5 |
| `AND Gate` | 4 | 8 | 8 | 0 |
| `OR Gate` | 1 | 1 | 1 | 0 |
| `NOT Gate` | 3 | 6 | 6 | 0 |
| **Total Raw Gates** | **25** | **46** | **41** | **−5** |
| **Total Gate Inputs** | **61** | **104** | **89** | **−15** |
| **2-Input Eq. Gates** | **39** | **64 (+64.1%)** | **54 (+38.5%)** | **−10 (−15.6%)** |
| XOR2 Equivalents | 26 | 40 | 30 | −10 (−25.0%) |
| Est. CMOS Transistors* | 306T | 484T | 384T | −100T (−20.7%) |
| DAG Depth (raw gates) | 6 | 11 | 8 | −3 |
| DAG Depth (2-in tree) | 9 | 13 | 11 | −2 |

*\*Standard static CMOS model: `NOT=2T`, `AND/OR=2n+2T`, `XOR2=10T`. Area proxy only; not physical silicon synthesis.*

## 5. Exhaustive Fault Verification (1,952 Cases)
| Fault Weight | Hamming (7,4) | SECDED (8,4) Textbook & Optimized |
| --- | --- | --- |
| 0-bit | 16 / 16 exact | 16 / 16 accepted (`NO_ERROR`) |
| 1-bit | 112 / 112 corrected | 128 / 128 corrected (112 pos 1–7, 16 pos 8 `P0`) |
| **2-bit** | **336 / 336 silent miscorrections (100% fail)** | **448 / 448 detected & blocked (0 silent fails)** |
| 3-bit (limit) | N/A | 0 / 896 flagged (784 `SINGLE_ERR`, 112 `PARITY_ERR`) |

## 6. BSC Channel Reliability Study (400,000 Monte Carlo Frames)
| BER (`p`) | Uncoded FER | Hamming (7,4) Silent | SECDED Detected (ARQ) | SECDED Silent | Safety Gain (Theory) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.001 | 0.0038 | 0.00002 | 0.00004 | 0.00000 | **375.2×** |
| 0.005 | 0.0199 | 0.00052 | 0.00056 | 0.00002 | **75.2×** |
| 0.010 | 0.0391 | 0.00192 | 0.00256 | 0.00006 | **37.7×** |
| 0.020 | 0.0768 | 0.00860 | 0.00934 | 0.00044 | **18.9×** |
| 0.050 | 0.1852 | 0.04376 | 0.05208 | 0.00552 | **7.7×** |
| 0.100 | 0.3428 | 0.15154 | 0.15314 | 0.03344 | **3.9×** |
| 0.150 | 0.4831 | 0.28286 | 0.25422 | 0.08864 | **2.7×** |
| 0.200 | 0.5896 | 0.42394 | 0.33050 | 0.16556 | **2.1×** |

### Contiguous Burst Errors
| Burst Length | Hamming (7,4) Silent | SECDED (8,4) Detected (ARQ) | SECDED Silent |
| :---: | ---: | ---: | ---: |
| `L = 2` | 100.0% | **100.0%** | **0.0%** |
| `L = 3` | 100.0% | 0.0% | 100.0% |
| `L = 4` | 100.0% | **60.0%** | 40.0% |

## 7. Honest Limitations & Future Work
1. **3-bit aliasing:** Because $d_{\min} = 4$, any 3-bit fault produces odd overall parity ($Q = 1$) and aliases to a single-bit decision. Extending to double-error correction requires BCH / Reed–Solomon codes.
2. **Structural vs. Physical metrics:** Gate counts, CMOS transistor counts, and DAG depths are computed from structural XML netlists; real silicon timing (ps) and dynamic power (µW) require ASIC/FPGA synthesis.
3. **Future Extension:** Scale the factored encoder/syndrome methodology to industrial `(72,64)` Hsiao SECDED ECC memory controllers in Verilog/SystemVerilog with FPGA synthesis.

## 8. References
- R. W. Hamming, *Error Detecting and Error Correcting Codes*, Bell System Technical Journal, 1950.
- [chenavin/hamming-code](https://github.com/chenavin/hamming-code) — Algorithmic Hamming (7,4) reference.
- [Hackaday Project #17947](https://hackaday.io/project/17947-hamming-code-error-detection-electronic-circuit) — Legacy Hamming (7,4) circuit reference.
