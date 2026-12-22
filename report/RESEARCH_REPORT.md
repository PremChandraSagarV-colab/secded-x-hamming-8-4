# Design and Comparative Analysis of an Extended Hamming-Based Self-Correcting Digital Communication System with Double-Error Detection (SECDED-X)

## 1. Abstract
Digital communication channels and semiconductor memories frequently suffer single- and multi-bit corruption due to noise, interference, or voltage transients. Conventional Hamming (7,4) coding can correct single-bit errors, yet it **silently miscorrects 100% of double-bit errors** because its syndrome decoder cannot distinguish a two-bit fault from a single-bit fault. This project implements and exhaustively evaluates **SECDED-X**, an extended Hamming (8,4) Single-Error Correction, Double-Error Detection architecture built in Logisim Evolution and mirrored in a live browser-based simulator. Adding one overall even-parity bit ($P_0$), a 4-state error classifier, and a gated corrector eliminates all 448 double-bit silent failures across all 16 four-bit messages while increasing 2-input equivalent gate count by 64.1% (39 → 64 equivalent gates) and logic depth by 2 levels (7 → 9). We also quantify the theoretical $d_{\min} = 4$ boundary across all 896 triple-bit error cases and document an algebraic encoder simplification ($P_0 = D_1 \oplus D_2 \oplus D_3$) that saves 4 two-input XOR gates.

## 2. Problem Statement & Research Question
**Problem:** How can a compact digital receiver reliably decide whether a corrupted codeword is safe to auto-correct instead of blindly flipping the wrong data bit during a double-bit error?

**Research Question:** *How much additional combinational hardware complexity (gates, gate inputs, 2-input equivalents, and logic levels) is required to upgrade Hamming (7,4) to SECDED (8,4), and how does that overhead transform reliability across 0-, 1-, 2-, and 3-bit fault scenarios?*

## 3. Literature & Reference Context
- **Hamming Codes (R. W. Hamming, 1950):** Places parity bits at power-of-two positions (1, 2, 4) to achieve $d_{\min} = 3$, enabling single-bit error correction (SEC).
- **Extended Hamming / SECDED:** Appends an overall parity bit ($P_0$) at position 8, increasing $d_{\min}$ from 3 to 4 so that single-bit faults yield odd parity ($Q = 1$) while double-bit faults yield even parity ($Q = 0$) with a nonzero syndrome.
- **Open References Studied:**
  - Algorithm reference: [chenavin/hamming-code](https://github.com/chenavin/hamming-code) (browser-based Hamming (7,4) demonstration).
  - Legacy circuit description: [Hackaday Project #17947](https://hackaday.io/project/17947-hamming-code-error-detection-electronic-circuit) (legacy Hamming (7,4) reference).

## 4. Architecture & Boolean Equations

### Codeword Format (1-Indexed)
| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| Signal | `P1` | `P2` | `D1` | `P3` | `D2` | `D3` | `D4` | `P0` |

### Encoder Equations (Even Parity)
- `P1 = D1 ⊕ D2 ⊕ D4`
- `P2 = D1 ⊕ D3 ⊕ D4`
- `P3 = D2 ⊕ D3 ⊕ D4`
- `P0 = P1 ⊕ P2 ⊕ D1 ⊕ P3 ⊕ D2 ⊕ D3 ⊕ D4` *(algebraically simplifies to `D1 ⊕ D2 ⊕ D3`)*

### Receiver Syndrome & Overall Parity
- `S1 = R1 ⊕ R3 ⊕ R5 ⊕ R7`
- `S2 = R2 ⊕ R3 ⊕ R6 ⊕ R7`
- `S3 = R4 ⊕ R5 ⊕ R6 ⊕ R7`
- `Q  = R1 ⊕ R2 ⊕ R3 ⊕ R4 ⊕ R5 ⊕ R6 ⊕ R7 ⊕ R8`

### Error Classification Truth Table
| Syndrome `(S3 S2 S1)` | Overall Parity `Q` | Classification | Receiver Action |
| :---: | :---: | --- | --- |
| `000` | `0` | `NO_ERROR` | Accept directly (`SAFE_VALID = 1`) |
| `≠ 000` | `1` | `SINGLE_ERR` | Correct bit at position `S` (`SAFE_VALID = 1`) |
| `000` | `1` | `PARITY_ERR` | `P0` corrupted; data intact (`SAFE_VALID = 1`) |
| `≠ 000` | `0` | `DOUBLE_ERR` | Block correction & reject (`SAFE_VALID = 0`) |

### Gated Correction Logic
To prevent corrupting data during detected double-bit faults, every data-bit flipper is gated with `SINGLE_ERR`:
- `FLIP_3 = SINGLE_ERR · ~S3 · S2 · S1` → `D1_OUT = R3 ⊕ FLIP_3`
- `FLIP_5 = SINGLE_ERR · S3 · ~S2 · S1` → `D2_OUT = R5 ⊕ FLIP_5`
- `FLIP_6 = SINGLE_ERR · S3 · S2 · ~S1` → `D3_OUT = R6 ⊕ FLIP_6`
- `FLIP_7 = SINGLE_ERR · S3 · S2 · S1`  → `D4_OUT = R7 ⊕ FLIP_7`

## 5. Experimental Verification & Results

All circuits were verified at two levels:
1. Reference Python gate-level model (`simulation/verify_secded.py`) generating CSV datasets and Logisim Test Vector files.
2. Direct XML netlist simulation (`simulation/verify_netlist.py`) parsing every `<comp>`, `<wire>`, `Tunnel`, and `Pin` inside the actual `.circ` files with zero floating nets.

### Reliability Summary
| Error Weight | Hamming (7,4) Cases | Hamming Result | SECDED (8,4) Cases | SECDED Result |
| --- | ---: | --- | ---: | --- |
| 0-bit | 16 | 16/16 exact (100%) | 16 | 16/16 accepted (100%) |
| 1-bit | 112 | 112/112 corrected (100%) | 128 | 128/128 corrected (100%; 112 data/pos 1–7, 16 `P0`/pos 8) |
| **2-bit** | **336** | **336/336 silent miscorrections (100% fail)** | **448** | **448/448 detected & blocked (0 silent failures)** |
| 3-bit (limit) | — | — | 896 | 784 aliased as `SINGLE_ERR`, 112 as `PARITY_ERR`, 0 flagged as `DOUBLE_ERR` |

### Hardware Overhead Summary (Parsed from `.circ` XML)
| Metric | Hamming (7,4) | SECDED (8,4) | Overhead |
| --- | ---: | ---: | ---: |
| `XOR Gate` | 17 | 31 | +14 |
| `AND Gate` | 4 | 8 | +4 |
| `OR Gate` | 1 | 1 | 0 |
| `NOT Gate` | 3 | 6 | +3 |
| **Total Logic Gates** | **25** | **46** | **+21 (+84.0%)** |
| **Total Gate Inputs** | **61** | **104** | **+43 (+70.5%)** |
| **2-Input Eq. Gates** | **39** | **64** | **+25 (+64.1%)** |
| Max Logic Levels | 7 | 9 | +2 |

## 6. Key Engineering Insights & Limitations
1. **Safety vs. Area Trade-off:** Adding 25 two-input equivalent gates (+64.1%) and 2 logic levels eliminates 100% of silent two-bit failures — an essential trade-off in aerospace, ECC DRAM, and safety-critical buses.
2. **Encoder Simplification Discovery:** In our `.circ` files we implement the textbook 7-input XOR tree for `P0` so the architecture matches the definition visibly. Algebraically, `D4` appears 4 times (`P1, P2, P3, D4`) and cancels out, yielding `P0 = D1 ⊕ D2 ⊕ D3` (saving 4 two-input XOR gates and 1 level).
3. **3-Bit Fault Limitation:** With $d_{\min} = 4$, any 3-bit error produces odd overall parity ($Q = 1$) and aliases to either `SINGLE_ERR` (784/896) or `PARITY_ERR` (112/896). Higher-order protection requires larger-distance codes (e.g., BCH or Reed–Solomon).
4. **Simulation Scope:** Gate counts and logic levels are exact structural properties of the `.circ` netlists; physical transistor power and nanosecond timing require ASIC/FPGA synthesis.
