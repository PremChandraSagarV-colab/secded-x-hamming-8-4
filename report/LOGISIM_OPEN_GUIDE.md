# Opening & Testing `.circ` Files in Logisim Evolution

## 1. Install Logisim Evolution
Download **Logisim Evolution v3.8.0 or v4.0+** from the official repository:
https://github.com/logisim-evolution/logisim-evolution/releases

## 2. Open Any Project Circuit
1. Launch Logisim Evolution.
2. Go to **File → Open...**
3. Select one of:
   - `circuits/SECDED_8_4_Full.circ` — Full SECDED (8,4) with 5 inspectable subcircuits (`SECDED_Encoder`, `Error_Injector`, `Syndrome_Generator`, `Error_Classifier`, `Error_Corrector`).
   - `circuits/Hamming_7_4_Baseline.circ` — Conventional Hamming (7,4) baseline.
   - `circuits/SECDED_vs_Hamming_Compare.circ` — Dual-path side-by-side demo.
4. Select the **Poke Tool** (hand icon) to click input pins `D1..D4` and fault switches `E1..E8`.

## 3. Run Exhaustive Test Vector Verification Inside Logisim
1. Open `circuits/SECDED_8_4_Full.circ` (stay on `main`).
2. Menu: **Simulate → Test Vector...**
3. Click **Load Vector** and choose `tests/secded_test_vector.txt`.
4. All **592** vectors should show **green / passed**.
5. Repeat with `circuits/Hamming_7_4_Baseline.circ` and `tests/hamming_test_vector.txt` (**464** vectors).

> Note: All `.circ` files were generated programmatically and netlist-verified via `simulation/verify_netlist.py` against all 1,952 cases with zero floating wires and explicit `xor="odd"` attributes on every XOR gate.
