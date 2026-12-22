# Gate Count & Hardware Overhead Comparison

Generated automatically from the actual Logisim Evolution `.circ` XML files via `simulation/analyze_gates.py`.

| Metric | Hamming (7,4) Baseline | SECDED (8,4) Extended | Overhead Delta |
| --- | ---: | ---: | ---: |
| `XOR Gate` count | 17 | 31 | +14 |
| `AND Gate` count | 4 | 8 | +4 |
| `OR Gate` count | 1 | 1 | +0 |
| `NOT Gate` count | 3 | 6 | +3 |
| **Total Logic Gates** | **25** | **46** | **+21 (+84.0%)** |
| **Total Gate Inputs** | **61** | **104** | **+43 (+70.5%)** |
| **2-Input Equivalent Gates** | **39** | **64** | **+25 (+64.1%)** |
| Input Pins | 11 | 12 | +1 |
| Output Pins | 8 | 13 | +5 |
| Status LEDs | 1 | 5 | +4 |
| Max Combinational Logic Levels | 7 | 9 | +2 levels |

### Note on Encoder Optimization (`P0` Algebraic Simplification)
In our `.circ` implementation, `P0` is constructed explicitly as the textbook even-parity XOR tree over all 7 base codeword bits (`P1 ⊕ P2 ⊕ D1 ⊕ P3 ⊕ D2 ⊕ D3 ⊕ D4`, 6 two-input XOR gates). Algebraically, expanding the parity definitions cancels `D4` and leaves:

```
P0 = D1 ⊕ D2 ⊕ D3
```

Using that simplified identity reduces `SECDED_8_4_Full.circ` encoder cost from **6 two-input XOR gates down to 2 two-input XOR gates** (saving 4 XOR gates and 1 logic level while producing the exact same codeword for all 16 messages).
