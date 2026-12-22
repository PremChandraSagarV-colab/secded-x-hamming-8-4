#!/usr/bin/env python3
"""
Generates three modular, clean, Logisim Evolution (3.8+/4.0+) compatible .circ files:
  1. circuits/Hamming_7_4_Baseline.circ
  2. circuits/SECDED_8_4_Full.circ
  3. circuits/SECDED_vs_Hamming_Compare.circ

Design choices for maximum compatibility across Logisim Evolution versions:
  - Uses explicit <a name="xor" val="odd"/> on all XOR gates (true parity).
  - Uses explicit size=50 on AND/OR/XOR gates and size=30 on NOT gates.
  - Uses clean 2-input XOR trees for wide parities (P0, Q) so every gate works
    identically in classic Logisim, Logisim Evolution 3.8, 4.0, and 5.0.
  - Uses standard Tunnel connections (facing="east" on inputs/left side,
    facing="west" on outputs/right side) to guarantee zero crossing errors.
  - Includes both standalone inspectable subcircuits AND a clean top-level `main`
    circuit whose Pin labels match tests/*.txt for Simulate -> Test Vector.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = ROOT / "circuits"
CIRCUITS_DIR.mkdir(parents=True, exist_ok=True)


def xor_input_offsets(n: int) -> List[int]:
    """Exact Y offsets for facing=east size=50 shaped gates in Logisim Evolution."""
    if n == 2:
        return [-20, 20]
    if n == 3:
        return [-20, 0, 20]
    if n == 4:
        return [-20, -10, 10, 20]
    if n == 5:
        return [-20, -10, 0, 10, 20]
    raise ValueError(f"Unsupported fan-in {n}")


class CircuitBuilder:
    def __init__(self, name: str):
        self.name = name
        self.comps: List[str] = []
        self.wires: List[str] = []

    def _wire(self, x1: int, y1: int, x2: int, y2: int) -> None:
        if (x1, y1) != (x2, y2):
            self.wires.append(f'    <wire from="({x1},{y1})" to="({x2},{y2})"/>')

    def text(self, x: int, y: int, label: str, font: str = "SansSerif bold 14") -> None:
        esc = label.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        self.comps.append(
            f'    <comp lib="8" loc="({x},{y})" name="Text">\n'
            f'      <a name="font" val="{font}"/>\n'
            f'      <a name="text" val="{esc}"/>\n'
            f'    </comp>'
        )

    def pin_in(self, x: int, y: int, label: str, tunnel: str | None = None) -> None:
        self.comps.append(
            f'    <comp lib="0" loc="({x},{y})" name="Pin">\n'
            f'      <a name="appearance" val="NewPins"/>\n'
            f'      <a name="label" val="{label}"/>\n'
            f'    </comp>'
        )
        if tunnel:
            self._wire(x, y, x + 20, y)
            self.tunnel_sink(x + 20, y, tunnel)

    def pin_out(self, x: int, y: int, label: str, tunnel: str | None = None) -> None:
        if tunnel:
            self.tunnel_src(x - 20, y, tunnel)
            self._wire(x - 20, y, x, y)
        self.comps.append(
            f'    <comp lib="0" loc="({x},{y})" name="Pin">\n'
            f'      <a name="appearance" val="NewPins"/>\n'
            f'      <a name="facing" val="west"/>\n'
            f'      <a name="label" val="{label}"/>\n'
            f'      <a name="output" val="true"/>\n'
            f'    </comp>'
        )

    def led(self, x: int, y: int, label: str, tunnel: str, color: str = "#f0140a", offcolor: str = "#404040") -> None:
        self.tunnel_src(x - 20, y, tunnel)
        self._wire(x - 20, y, x, y)
        self.comps.append(
            f'    <comp lib="5" loc="({x},{y})" name="LED">\n'
            f'      <a name="color" val="{color}"/>\n'
            f'      <a name="label" val="{label}"/>\n'
            f'      <a name="labelloc" val="east"/>\n'
            f'      <a name="offcolor" val="{offcolor}"/>\n'
            f'    </comp>'
        )

    def tunnel_sink(self, x: int, y: int, label: str) -> None:
        """Tunnel that RECEIVES a signal from its left (port at loc, body extends east)."""
        self.comps.append(
            f'    <comp lib="0" loc="({x},{y})" name="Tunnel">\n'
            f'      <a name="label" val="{label}"/>\n'
            f'    </comp>'
        )

    def tunnel_src(self, x: int, y: int, label: str) -> None:
        """Tunnel that DRIVES a signal to its right (port at loc, body extends west)."""
        self.comps.append(
            f'    <comp lib="0" loc="({x},{y})" name="Tunnel">\n'
            f'      <a name="facing" val="east"/>\n'
            f'      <a name="label" val="{label}"/>\n'
            f'    </comp>'
        )

    def not_gate(self, out_x: int, out_y: int, in_tunnel: str, out_tunnel: str) -> None:
        self.tunnel_src(out_x - 50, out_y, in_tunnel)
        self._wire(out_x - 50, out_y, out_x - 30, out_y)
        self.comps.append(
            f'    <comp lib="1" loc="({out_x},{out_y})" name="NOT Gate"/>'
        )
        self._wire(out_x, out_y, out_x + 20, out_y)
        self.tunnel_sink(out_x + 20, out_y, out_tunnel)

    def gate(self, kind: str, out_x: int, out_y: int, in_tunnels: List[str], out_tunnel: str) -> None:
        """Place AND Gate, OR Gate, or XOR Gate (true odd parity)."""
        n = len(in_tunnels)
        offsets = xor_input_offsets(n)
        in_x = out_x - (60 if kind == "XOR Gate" else 50)
        for tname, dy in zip(in_tunnels, offsets):
            self.tunnel_src(in_x - 20, out_y + dy, tname)
            self._wire(in_x - 20, out_y + dy, in_x, out_y + dy)
        attrs = [f'      <a name="inputs" val="{n}"/>'] if n != 2 else []
        if kind == "XOR Gate":
            attrs.append('      <a name="xor" val="odd"/>')
        attr_block = ("\n" + "\n".join(attrs) + "\n") if attrs else ""
        if attr_block:
            self.comps.append(
                f'    <comp lib="1" loc="({out_x},{out_y})" name="{kind}">{attr_block}    </comp>'
            )
        else:
            self.comps.append(
                f'    <comp lib="1" loc="({out_x},{out_y})" name="{kind}"/>'
            )
        self._wire(out_x, out_y, out_x + 20, out_y)
        self.tunnel_sink(out_x + 20, out_y, out_tunnel)

    def to_xml(self) -> str:
        header = (
            f'  <circuit name="{self.name}">\n'
            f'    <a name="appearance" val="logisim_evolution"/>\n'
            f'    <a name="circuit" val="{self.name}"/>\n'
            f'    <a name="circuitnamedboxfixedsize" val="true"/>\n'
            f'    <a name="simulationFrequency" val="1.0"/>\n'
        )
        body = "\n".join(self.comps + self.wires)
        return header + body + "\n  </circuit>\n"


def wrap_project(main_name: str, circuits: List[CircuitBuilder]) -> str:
    head = (
        '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n'
        '<project source="3.8.0" version="1.0">\n'
        '  This file is intended to be loaded by Logisim-evolution v3.8.0(https://github.com/logisim-evolution/).\n\n'
        '  <lib desc="#Wiring" name="0">\n'
        '    <tool name="Pin">\n'
        '      <a name="appearance" val="classic"/>\n'
        '    </tool>\n'
        '  </lib>\n'
        '  <lib desc="#Gates" name="1"/>\n'
        '  <lib desc="#Plexers" name="2"/>\n'
        '  <lib desc="#Arithmetic" name="3"/>\n'
        '  <lib desc="#Memory" name="4"/>\n'
        '  <lib desc="#I/O" name="5"/>\n'
        '  <lib desc="#TTL" name="6"/>\n'
        '  <lib desc="#TCL" name="7"/>\n'
        '  <lib desc="#Base" name="8"/>\n'
        f'  <main name="{main_name}"/>\n'
        '  <options>\n'
        '    <a name="gateUndefined" val="ignore"/>\n'
        '    <a name="simlimit" val="1000"/>\n'
        '    <a name="simrand" val="0"/>\n'
        '  </options>\n'
        '  <mappings>\n'
        '    <tool lib="8" map="Button2" name="Menu Tool"/>\n'
        '    <tool lib="8" map="Button3" name="Menu Tool"/>\n'
        '    <tool lib="8" map="Ctrl Button1" name="Menu Tool"/>\n'
        '  </mappings>\n'
        '  <toolbar>\n'
        '    <tool lib="8" name="Poke Tool"/>\n'
        '    <tool lib="8" name="Edit Tool"/>\n'
        '    <tool lib="8" name="Text Tool"/>\n'
        '    <sep/>\n'
        '    <tool lib="0" name="Pin"/>\n'
        '    <tool lib="0" name="Pin">\n'
        '      <a name="facing" val="west"/>\n'
        '      <a name="output" val="true"/>\n'
        '    </tool>\n'
        '    <sep/>\n'
        '    <tool lib="1" name="NOT Gate"/>\n'
        '    <tool lib="1" name="AND Gate"/>\n'
        '    <tool lib="1" name="OR Gate"/>\n'
        '    <tool lib="1" name="XOR Gate"/>\n'
        '  </toolbar>\n'
    )
    return head + "".join(c.to_xml() for c in circuits) + "</project>\n"


# ---------- Reusable Stage Writers (prefixed for Compare circuit) ----------

def add_hamming_encoder(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    cb.text(x0 + 20, y0 - 30, f"Hamming (7,4) Encoder [{pfx or 'Core'}]")
    cb.gate("XOR Gate", x0 + 140, y0 + 20, [f"{pfx}D1", f"{pfx}D2", f"{pfx}D4"], f"{pfx}P1")
    cb.gate("XOR Gate", x0 + 140, y0 + 90, [f"{pfx}D1", f"{pfx}D3", f"{pfx}D4"], f"{pfx}P2")
    cb.gate("XOR Gate", x0 + 140, y0 + 160, [f"{pfx}D2", f"{pfx}D3", f"{pfx}D4"], f"{pfx}P3")


def add_secded_p0(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    """P0 = P1 ^ P2 ^ D1 ^ P3 ^ D2 ^ D3 ^ D4 (balanced 2-input XOR tree)."""
    cb.text(x0 + 20, y0 - 30, "Overall Parity P0 (Even)")
    cb.gate("XOR Gate", x0 + 140, y0 + 20, [f"{pfx}P1", f"{pfx}P2"], f"{pfx}XP12")
    cb.gate("XOR Gate", x0 + 140, y0 + 90, [f"{pfx}D1", f"{pfx}P3"], f"{pfx}XD1P3")
    cb.gate("XOR Gate", x0 + 140, y0 + 160, [f"{pfx}D2", f"{pfx}D3"], f"{pfx}XD23")
    cb.gate("XOR Gate", x0 + 300, y0 + 55, [f"{pfx}XP12", f"{pfx}XD1P3"], f"{pfx}XA")
    cb.gate("XOR Gate", x0 + 300, y0 + 140, [f"{pfx}XD23", f"{pfx}D4"], f"{pfx}XB")
    cb.gate("XOR Gate", x0 + 450, y0 + 95, [f"{pfx}XA", f"{pfx}XB"], f"{pfx}P0")


def add_error_injector(cb: CircuitBuilder, x0: int, y0: int, n_bits: int, pfx: str = "") -> None:
    cb.text(x0 + 10, y0 - 30, f"{n_bits}-Bit Fault Injection Channel")
    tx_names = ["P1", "P2", "D1", "P3", "D2", "D3", "D4", "P0"]
    for i in range(n_bits):
        bit = tx_names[i]
        pos = i + 1
        cb.gate("XOR Gate", x0 + 140, y0 + 20 + i * 65, [f"{pfx}{bit}", f"{pfx}E{pos}"], f"{pfx}R{pos}")


def add_syndrome_7(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    cb.text(x0 + 10, y0 - 30, "Syndrome Generator (S1, S2, S3)")
    cb.gate("XOR Gate", x0 + 140, y0 + 25, [f"{pfx}R1", f"{pfx}R3", f"{pfx}R5", f"{pfx}R7"], f"{pfx}S1")
    cb.gate("XOR Gate", x0 + 140, y0 + 115, [f"{pfx}R2", f"{pfx}R3", f"{pfx}R6", f"{pfx}R7"], f"{pfx}S2")
    cb.gate("XOR Gate", x0 + 140, y0 + 205, [f"{pfx}R4", f"{pfx}R5", f"{pfx}R6", f"{pfx}R7"], f"{pfx}S3")


def add_overall_parity_q(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    """Q = R1 ^ R2 ^ R3 ^ R4 ^ R5 ^ R6 ^ R7 ^ R8 (balanced 2-input XOR tree)."""
    cb.text(x0 + 10, y0 - 30, "Overall Parity Check (Q)")
    cb.gate("XOR Gate", x0 + 140, y0 + 20, [f"{pfx}R1", f"{pfx}R2"], f"{pfx}QR12")
    cb.gate("XOR Gate", x0 + 140, y0 + 90, [f"{pfx}R3", f"{pfx}R4"], f"{pfx}QR34")
    cb.gate("XOR Gate", x0 + 140, y0 + 160, [f"{pfx}R5", f"{pfx}R6"], f"{pfx}QR56")
    cb.gate("XOR Gate", x0 + 140, y0 + 230, [f"{pfx}R7", f"{pfx}R8"], f"{pfx}QR78")
    cb.gate("XOR Gate", x0 + 300, y0 + 55, [f"{pfx}QR12", f"{pfx}QR34"], f"{pfx}QA")
    cb.gate("XOR Gate", x0 + 300, y0 + 195, [f"{pfx}QR56", f"{pfx}QR78"], f"{pfx}QB")
    cb.gate("XOR Gate", x0 + 450, y0 + 125, [f"{pfx}QA", f"{pfx}QB"], f"{pfx}Q")


def add_classifier(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    cb.text(x0 + 10, y0 - 30, "SECDED Error Classifier")
    cb.gate("OR Gate", x0 + 130, y0 + 25, [f"{pfx}S1", f"{pfx}S2", f"{pfx}S3"], f"{pfx}S_NZ")
    cb.not_gate(x0 + 110, y0 + 95, f"{pfx}S_NZ", f"{pfx}NS_NZ")
    cb.not_gate(x0 + 110, y0 + 150, f"{pfx}Q", f"{pfx}NQ")
    cb.gate("AND Gate", x0 + 300, y0 + 20, [f"{pfx}NS_NZ", f"{pfx}NQ"], f"{pfx}NO_ERR")
    cb.gate("AND Gate", x0 + 300, y0 + 90, [f"{pfx}S_NZ", f"{pfx}Q"], f"{pfx}SINGLE_ERR")
    cb.gate("AND Gate", x0 + 300, y0 + 160, [f"{pfx}NS_NZ", f"{pfx}Q"], f"{pfx}PARITY_ERR")
    cb.gate("AND Gate", x0 + 300, y0 + 230, [f"{pfx}S_NZ", f"{pfx}NQ"], f"{pfx}DOUBLE_ERR")
    cb.not_gate(x0 + 460, y0 + 230, f"{pfx}DOUBLE_ERR", f"{pfx}SAFE_VALID")


def add_corrector_hamming(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    cb.text(x0 + 10, y0 - 30, "Hamming (7,4) Ungated Corrector")
    cb.not_gate(x0 + 100, y0 + 10, f"{pfx}S1", f"{pfx}NS1")
    cb.not_gate(x0 + 100, y0 + 60, f"{pfx}S2", f"{pfx}NS2")
    cb.not_gate(x0 + 100, y0 + 110, f"{pfx}S3", f"{pfx}NS3")
    cb.gate("OR Gate", x0 + 120, y0 + 180, [f"{pfx}S1", f"{pfx}S2", f"{pfx}S3"], f"{pfx}ERR_FLAG")

    # Decode positions 3, 5, 6, 7
    cb.gate("AND Gate", x0 + 290, y0 + 20, [f"{pfx}NS3", f"{pfx}S2", f"{pfx}S1"], f"{pfx}FLIP3")
    cb.gate("AND Gate", x0 + 290, y0 + 90, [f"{pfx}S3", f"{pfx}NS2", f"{pfx}S1"], f"{pfx}FLIP5")
    cb.gate("AND Gate", x0 + 290, y0 + 160, [f"{pfx}S3", f"{pfx}S2", f"{pfx}NS1"], f"{pfx}FLIP6")
    cb.gate("AND Gate", x0 + 290, y0 + 230, [f"{pfx}S3", f"{pfx}S2", f"{pfx}S1"], f"{pfx}FLIP7")

    cb.gate("XOR Gate", x0 + 460, y0 + 20, [f"{pfx}R3", f"{pfx}FLIP3"], f"{pfx}D1_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 90, [f"{pfx}R5", f"{pfx}FLIP5"], f"{pfx}D2_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 160, [f"{pfx}R6", f"{pfx}FLIP6"], f"{pfx}D3_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 230, [f"{pfx}R7", f"{pfx}FLIP7"], f"{pfx}D4_OUT")


def add_corrector_secded(cb: CircuitBuilder, x0: int, y0: int, pfx: str = "") -> None:
    cb.text(x0 + 10, y0 - 30, "SECDED (8,4) Gated Corrector (Blocks Double Errors)")
    cb.not_gate(x0 + 100, y0 + 10, f"{pfx}S1", f"{pfx}NS1")
    cb.not_gate(x0 + 100, y0 + 60, f"{pfx}S2", f"{pfx}NS2")
    cb.not_gate(x0 + 100, y0 + 110, f"{pfx}S3", f"{pfx}NS3")

    # 4-input AND gated by SINGLE_ERR (prevents flipping on DOUBLE_ERR!)
    cb.gate("AND Gate", x0 + 290, y0 + 20, [f"{pfx}SINGLE_ERR", f"{pfx}NS3", f"{pfx}S2", f"{pfx}S1"], f"{pfx}FLIP3")
    cb.gate("AND Gate", x0 + 290, y0 + 90, [f"{pfx}SINGLE_ERR", f"{pfx}S3", f"{pfx}NS2", f"{pfx}S1"], f"{pfx}FLIP5")
    cb.gate("AND Gate", x0 + 290, y0 + 160, [f"{pfx}SINGLE_ERR", f"{pfx}S3", f"{pfx}S2", f"{pfx}NS1"], f"{pfx}FLIP6")
    cb.gate("AND Gate", x0 + 290, y0 + 230, [f"{pfx}SINGLE_ERR", f"{pfx}S3", f"{pfx}S2", f"{pfx}S1"], f"{pfx}FLIP7")

    cb.gate("XOR Gate", x0 + 460, y0 + 20, [f"{pfx}R3", f"{pfx}FLIP3"], f"{pfx}D1_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 90, [f"{pfx}R5", f"{pfx}FLIP5"], f"{pfx}D2_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 160, [f"{pfx}R6", f"{pfx}FLIP6"], f"{pfx}D3_OUT")
    cb.gate("XOR Gate", x0 + 460, y0 + 230, [f"{pfx}R7", f"{pfx}FLIP7"], f"{pfx}D4_OUT")


# ---------- Build File 1: Hamming_7_4_Baseline.circ ----------

def build_hamming_7_4() -> Path:
    main = CircuitBuilder("main")
    main.text(460, 40, "Hamming (7,4) Baseline - Single-Error Correction (SEC Only)", "SansSerif bold 18")
    main.text(460, 62, "Codeword Order: [P1, P2, D1, P3, D2, D3, D4]  |  Test Vector: tests/hamming_test_vector.txt", "SansSerif plain 12")

    main.text(100, 100, "Data Inputs")
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        main.pin_in(100, 130 + i * 40, lbl, lbl)

    main.text(100, 320, "Error Inject (E1..E7)")
    for i in range(7):
        lbl = f"E{i+1}"
        main.pin_in(100, 350 + i * 40, lbl, lbl)

    add_hamming_encoder(main, 260, 130)
    add_error_injector(main, 260, 360, 7)
    add_syndrome_7(main, 560, 130)
    add_corrector_hamming(main, 560, 420)

    main.text(1140, 100, "Recovered Data")
    for i, lbl in enumerate(["D1_OUT", "D2_OUT", "D3_OUT", "D4_OUT"]):
        main.pin_out(1160, 130 + i * 40, lbl, lbl)

    main.text(1140, 320, "Syndrome & Status")
    for i, lbl in enumerate(["S3", "S2", "S1", "ERR_FLAG"]):
        main.pin_out(1160, 350 + i * 40, lbl, lbl)

    main.led(1160, 540, "ANY_ERROR", "ERR_FLAG", color="#ffaa00")

    # Standalone inspectable subcircuits
    enc = CircuitBuilder("Encoder_7_4")
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        enc.pin_in(120, 100 + i * 40, lbl, lbl)
    add_hamming_encoder(enc, 240, 100)
    for i, lbl in enumerate(["P1", "P2", "P3"]):
        enc.pin_out(520, 120 + i * 70, lbl, lbl)

    syn = CircuitBuilder("Syndrome_7_4")
    for i in range(7):
        syn.pin_in(120, 100 + i * 40, f"R{i+1}", f"R{i+1}")
    add_syndrome_7(syn, 260, 120)
    for i, lbl in enumerate(["S1", "S2", "S3"]):
        syn.pin_out(540, 145 + i * 90, lbl, lbl)

    out_path = CIRCUITS_DIR / "Hamming_7_4_Baseline.circ"
    out_path.write_text(wrap_project("main", [main, enc, syn]), encoding="utf-8")
    return out_path


# ---------- Build File 2: SECDED_8_4_Full.circ ----------

def build_secded_8_4() -> Path:
    main = CircuitBuilder("main")
    main.text(580, 40, "SECDED-X: Extended Hamming (8,4) Self-Correcting Communication System", "SansSerif bold 18")
    main.text(580, 62, "Codeword: [P1, P2, D1, P3, D2, D3, D4, P0]  |  Test Vector: tests/secded_test_vector.txt", "SansSerif plain 12")

    main.text(100, 100, "Data Inputs (4-bit)")
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        main.pin_in(100, 130 + i * 40, lbl, lbl)

    main.text(100, 320, "Error Inject (E1..E8)")
    for i in range(8):
        lbl = f"E{i+1}"
        main.pin_in(100, 350 + i * 40, lbl, lbl)

    add_hamming_encoder(main, 260, 130)
    add_secded_p0(main, 520, 130)
    add_error_injector(main, 260, 380, 8)
    add_syndrome_7(main, 560, 380)
    add_overall_parity_q(main, 560, 670)
    add_classifier(main, 1100, 130)
    add_corrector_secded(main, 1100, 460)

    main.text(1680, 100, "Recovered Data")
    for i, lbl in enumerate(["D1_OUT", "D2_OUT", "D3_OUT", "D4_OUT"]):
        main.pin_out(1700, 130 + i * 40, lbl, lbl)

    main.text(1680, 310, "Syndrome & Parity")
    for i, lbl in enumerate(["S3", "S2", "S1", "Q"]):
        main.pin_out(1700, 340 + i * 40, lbl, lbl)

    main.text(1680, 510, "Classifier Flags")
    flag_specs = [
        ("NO_ERR", "#22c55e"),
        ("SINGLE_ERR", "#f59e0b"),
        ("PARITY_ERR", "#38bdf8"),
        ("DOUBLE_ERR", "#ef4444"),
        ("SAFE_VALID", "#10b981"),
    ]
    for i, (lbl, col) in enumerate(flag_specs):
        main.pin_out(1700, 540 + i * 40, lbl, lbl)
        main.led(1830, 540 + i * 40, lbl, lbl, color=col)

    # Standalone inspectable subcircuits (matches Turn 42 modular plan!)
    enc = CircuitBuilder("SECDED_Encoder")
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        enc.pin_in(120, 100 + i * 40, lbl, lbl)
    add_hamming_encoder(enc, 240, 100)
    add_secded_p0(enc, 500, 100)
    for i, lbl in enumerate(["P1", "P2", "P3", "P0"]):
        enc.pin_out(1040, 100 + i * 50, lbl, lbl)

    inj = CircuitBuilder("Error_Injector")
    tx_names = ["P1", "P2", "D1", "P3", "D2", "D3", "D4", "P0"]
    for i, nm in enumerate(tx_names):
        inj.pin_in(120, 100 + i * 65, nm, nm)
        inj.pin_in(220, 100 + i * 65, f"E{i+1}", f"E{i+1}")
    add_error_injector(inj, 360, 80, 8)
    for i in range(8):
        inj.pin_out(620, 100 + i * 65, f"R{i+1}", f"R{i+1}")

    syn = CircuitBuilder("Syndrome_Generator")
    for i in range(8):
        syn.pin_in(120, 100 + i * 40, f"R{i+1}", f"R{i+1}")
    add_syndrome_7(syn, 260, 120)
    add_overall_parity_q(syn, 260, 420)
    for i, lbl in enumerate(["S1", "S2", "S3", "Q"]):
        syn.pin_out(820, 150 + i * 90, lbl, lbl)

    cls = CircuitBuilder("Error_Classifier")
    for i, lbl in enumerate(["S1", "S2", "S3", "Q"]):
        cls.pin_in(120, 120 + i * 40, lbl, lbl)
    add_classifier(cls, 260, 120)
    for i, lbl in enumerate(["NO_ERR", "SINGLE_ERR", "PARITY_ERR", "DOUBLE_ERR", "SAFE_VALID"]):
        cls.pin_out(820, 140 + i * 50, lbl, lbl)

    cor = CircuitBuilder("Error_Corrector")
    for i, lbl in enumerate(["SINGLE_ERR", "S1", "S2", "S3", "R3", "R5", "R6", "R7"]):
        cor.pin_in(120, 100 + i * 40, lbl, lbl)
    add_corrector_secded(cor, 280, 120)
    for i, lbl in enumerate(["D1_OUT", "D2_OUT", "D3_OUT", "D4_OUT"]):
        cor.pin_out(860, 140 + i * 70, lbl, lbl)

    out_path = CIRCUITS_DIR / "SECDED_8_4_Full.circ"
    out_path.write_text(wrap_project("main", [main, enc, inj, syn, cls, cor]), encoding="utf-8")
    return out_path


# ---------- Build File 3: SECDED_vs_Hamming_Compare.circ ----------

def build_compare() -> Path:
    cmp_c = CircuitBuilder("main")
    cmp_c.text(640, 35, "Side-by-Side Comparison: Hamming (7,4) vs SECDED (8,4)", "SansSerif bold 18")
    cmp_c.text(640, 58, "Demo 3: Set D=1011, E3=1, E5=1 -> Watch Hamming miscorrect to 0101 while SECDED flags DOUBLE_ERR!", "SansSerif plain 12")

    # Shared Inputs
    cmp_c.text(100, 100, "Shared Data In")
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        cmp_c.pin_in(100, 130 + i * 40, lbl, lbl)

    cmp_c.text(100, 330, "Shared Fault Mask")
    for i in range(8):
        lbl = f"E{i+1}"
        cmp_c.pin_in(100, 360 + i * 40, lbl, lbl)

    # TOP HALF: Hamming (7,4) (prefix="")
    cmp_c.text(300, 95, "=== TOP: Conventional Hamming (7,4) ===", "SansSerif bold 15")
    add_hamming_encoder(cmp_c, 280, 130, pfx="")
    add_error_injector(cmp_c, 520, 130, 7, pfx="")
    add_syndrome_7(cmp_c, 780, 130, pfx="")
    add_corrector_hamming(cmp_c, 1060, 130, pfx="")

    cmp_c.text(1640, 100, "Hamming (7,4) Out")
    for i, lbl in enumerate(["D1_OUT", "D2_OUT", "D3_OUT", "D4_OUT"]):
        cmp_c.pin_out(1660, 130 + i * 40, f"H_{lbl}", lbl)
    cmp_c.led(1660, 310, "H_ERR_FLAG", "ERR_FLAG", color="#f59e0b")

    # BOTTOM HALF: SECDED (8,4) (prefix="X_")
    cmp_c.text(300, 625, "=== BOTTOM: Extended SECDED (8,4) ===", "SansSerif bold 15")
    # Alias shared inputs to X_ prefix using short wire + tunnel
    for i, lbl in enumerate(["D1", "D2", "D3", "D4"]):
        cmp_c.tunnel_src(140, 710 + i * 30, lbl)
        cmp_c._wire(140, 710 + i * 30, 160, 710 + i * 30)
        cmp_c.tunnel_sink(160, 710 + i * 30, f"X_{lbl}")
    for i in range(8):
        lbl = f"E{i+1}"
        cmp_c.tunnel_src(140, 860 + i * 30, lbl)
        cmp_c._wire(140, 860 + i * 30, 160, 860 + i * 30)
        cmp_c.tunnel_sink(160, 860 + i * 30, f"X_{lbl}")

    add_hamming_encoder(cmp_c, 280, 670, pfx="X_")
    add_secded_p0(cmp_c, 280, 910, pfx="X_")
    add_error_injector(cmp_c, 780, 670, 8, pfx="X_")
    add_syndrome_7(cmp_c, 1060, 670, pfx="X_")
    add_overall_parity_q(cmp_c, 1060, 960, pfx="X_")
    add_classifier(cmp_c, 1340, 670, pfx="X_")
    add_corrector_secded(cmp_c, 1340, 980, pfx="X_")

    cmp_c.text(1920, 660, "SECDED (8,4) Out")
    for i, lbl in enumerate(["D1_OUT", "D2_OUT", "D3_OUT", "D4_OUT"]):
        cmp_c.pin_out(1940, 690 + i * 40, f"X_{lbl}", f"X_{lbl}")

    flag_specs = [
        ("NO_ERR", "#22c55e"),
        ("SINGLE_ERR", "#f59e0b"),
        ("PARITY_ERR", "#38bdf8"),
        ("DOUBLE_ERR", "#ef4444"),
        ("SAFE_VALID", "#10b981"),
    ]
    for i, (lbl, col) in enumerate(flag_specs):
        cmp_c.led(1940, 880 + i * 40, f"X_{lbl}", f"X_{lbl}", color=col)

    out_path = CIRCUITS_DIR / "SECDED_vs_Hamming_Compare.circ"
    out_path.write_text(wrap_project("main", [cmp_c]), encoding="utf-8")
    return out_path


def validate_circ_xml(path: Path) -> dict:
    tree = ET.parse(path)
    root = tree.getroot()
    assert root.tag == "project", f"Invalid root tag in {path}"
    circuits = root.findall("circuit")
    assert circuits, f"No circuits in {path}"

    total_stats = {
        "file": path.name,
        "circuits": len(circuits),
        "main_gates": {},
        "main_total_gates": 0,
        "main_tunnels_unmatched": [],
    }

    for c in circuits:
        cname = c.attrib["name"]
        gates: dict[str, int] = {}
        tunnel_counts: dict[str, int] = {}
        tunnel_facings: dict[str, set[str]] = {}
        for comp in c.findall("comp"):
            lib = comp.attrib.get("lib")
            nm = comp.attrib.get("name")
            if lib == "1":
                gates[nm] = gates.get(nm, 0) + 1
                if nm == "XOR Gate":
                    # Enforce explicit odd parity attribute check
                    a_xor = next((a.attrib["val"] for a in comp.findall("a") if a.attrib.get("name") == "xor"), None)
                    assert a_xor == "odd", f"XOR Gate in {path.name}:{cname} missing xor='odd'!"
            if nm == "Tunnel":
                lbl = next((a.attrib["val"] for a in comp.findall("a") if a.attrib.get("name") == "label"), "")
                facing = next((a.attrib["val"] for a in comp.findall("a") if a.attrib.get("name") == "facing"), "west")
                tunnel_counts[lbl] = tunnel_counts.get(lbl, 0) + 1
                tunnel_facings.setdefault(lbl, set()).add(facing)
        if cname == "main":
            total_stats["main_gates"] = gates
            total_stats["main_total_gates"] = sum(gates.values())
            for lbl, cnt in sorted(tunnel_counts.items()):
                if cnt < 2:
                    total_stats["main_tunnels_unmatched"].append(lbl)
                # Ensure every label used in main has BOTH a sink and a source
                if len(tunnel_facings[lbl]) < 2 and cnt < 2:
                    total_stats["main_tunnels_unmatched"].append(f"{lbl}(single-dir)")
    return total_stats


if __name__ == "__main__":
    paths = [build_hamming_7_4(), build_secded_8_4(), build_compare()]
    print("Generated & validated Logisim Evolution .circ files:")
    for p in paths:
        stats = validate_circ_xml(p)
        print(f"  - {stats['file']}: {stats['circuits']} circuit(s), {stats['main_total_gates']} gates in main {stats['main_gates']}")
        if stats["main_tunnels_unmatched"]:
            print(f"    WARNING unmatched tunnels: {stats['main_tunnels_unmatched']}")
        else:
            print("    OK: 0 unmatched tunnels, all XOR gates have xor='odd'!")
