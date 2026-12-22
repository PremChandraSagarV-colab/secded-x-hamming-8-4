#!/usr/bin/env python3
"""
Netlist-level XML circuit simulator for our Logisim Evolution .circ files.
Parses the actual <comp> and <wire> elements of the `main` circuit, builds
the electrical connectivity graph via union-find + tunnel name binding,
verifies every pin and gate input is driven (no floating nets!), and simulates
all exhaustive test vectors directly on the .circ XML netlist!
"""

from __future__ import annotations

import itertools
from pathlib import Path
from typing import Dict, List, Set, Tuple
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
CIRCUITS_DIR = ROOT / "circuits"


def gate_input_ports(name: str, attrs: dict, x: int, y: int) -> List[Tuple[int, int]]:
    if name == "NOT Gate":
        return [(x - 30, y)]
    fanin = int(attrs.get("inputs", "2"))
    offsets = {
        2: [-20, 20],
        3: [-20, 0, 20],
        4: [-20, -10, 10, 20],
        5: [-20, -10, 0, 10, 20],
    }[fanin]
    dx = -60 if name == "XOR Gate" else -50
    return [(x + dx, y + dy) for dy in offsets]


class Netlist:
    def __init__(self, path: Path):
        self.path = path
        tree = ET.parse(path)
        root = tree.getroot()
        main = next(c for c in root.findall("circuit") if c.attrib["name"] == "main")

        parent: Dict[object, object] = {}

        def find(a: object) -> object:
            parent.setdefault(a, a)
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a: object, b: object) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        # Union wire endpoints
        for w in main.findall("wire"):
            p1 = ("pt", w.attrib["from"])
            p2 = ("pt", w.attrib["to"])
            union(p1, p2)

        # Union tunnels sharing the same label
        self.in_pins: Dict[str, object] = {}
        self.out_pins: Dict[str, object] = {}
        self.leds: Dict[str, object] = {}
        self.gates: List[Tuple[str, dict, List[object], object]] = []

        for comp in main.findall("comp"):
            lib = comp.attrib.get("lib")
            nm = comp.attrib.get("name")
            loc = comp.attrib["loc"]
            x, y = (int(v) for v in loc.strip("()").split(","))
            attrs = {a.attrib["name"]: a.attrib["val"] for a in comp.findall("a")}

            if nm == "Tunnel":
                lbl = attrs["label"]
                union(("pt", loc), ("tun", lbl))
            elif nm == "Pin":
                lbl = attrs["label"]
                if attrs.get("output") == "true":
                    self.out_pins[lbl] = ("pt", loc)
                else:
                    self.in_pins[lbl] = ("pt", loc)
            elif nm == "LED":
                self.leds[attrs.get("label", loc)] = ("pt", loc)
            elif lib == "1":
                in_ports = [("pt", f"({px},{py})") for px, py in gate_input_ports(nm, attrs, x, y)]
                out_port = ("pt", loc)
                self.gates.append((nm, attrs, in_ports, out_port))

        self._find = find
        # Verify zero floating gate inputs and zero floating output pins
        self.drivers: Dict[object, object] = {}
        for idx, (nm, attrs, in_ports, out_port) in enumerate(self.gates):
            self.drivers[find(out_port)] = ("gate", idx)
        for lbl, node in self.in_pins.items():
            self.drivers[find(node)] = ("in", lbl)

        for idx, (nm, attrs, in_ports, out_port) in enumerate(self.gates):
            for port in in_ports:
                assert find(port) in self.drivers, f"{path.name}: Floating input {port} on {nm} #{idx}!"
        for lbl, node in self.out_pins.items():
            assert find(node) in self.drivers, f"{path.name}: Floating output pin {lbl}!"
        for lbl, node in self.leds.items():
            assert find(node) in self.drivers, f"{path.name}: Floating LED {lbl}!"

    def evaluate(self, inputs: Dict[str, int]) -> Dict[str, int]:
        net_val: Dict[object, int] = {}
        for lbl, node in self.in_pins.items():
            net_val[self._find(node)] = inputs[lbl]

        # Fixed-point relaxation (DAG converges in a few passes)
        for _ in range(len(self.gates) + 2):
            changed = False
            for nm, attrs, in_ports, out_port in self.gates:
                if any(self._find(p) not in net_val for p in in_ports):
                    continue
                vals = [net_val[self._find(p)] for p in in_ports]
                if nm == "NOT Gate":
                    res = 1 - vals[0]
                elif nm == "AND Gate":
                    res = int(all(vals))
                elif nm == "OR Gate":
                    res = int(any(vals))
                elif nm == "XOR Gate":
                    assert attrs.get("xor") == "odd", "XOR gate must be odd parity"
                    res = sum(vals) % 2
                else:
                    raise ValueError(f"Unsupported gate {nm}")
                out_net = self._find(out_port)
                if out_net not in net_val or net_val[out_net] != res:
                    net_val[out_net] = res
                    changed = True
            if not changed:
                break

        return {lbl: net_val[self._find(node)] for lbl, node in self.out_pins.items()}


def main() -> None:
    import sys
    sys.path.insert(0, str(ROOT / "simulation"))
    import verify_secded as ref

    # 1. Verify Hamming_7_4_Baseline.circ (464 cases)
    h_net = Netlist(CIRCUITS_DIR / "Hamming_7_4_Baseline.circ")
    for d in itertools.product([0, 1], repeat=4):
        cw = ref.encode_hamming_7_4(d)
        for k in (0, 1, 2):
            for combo in itertools.combinations(range(1, 8), k):
                mask, rx = ref.apply_error(cw, combo)
                exp = ref.decode_hamming_7_4(rx)
                inp = {f"D{i+1}": d[i] for i in range(4)}
                inp.update({f"E{i+1}": mask[i] for i in range(7)})
                got = h_net.evaluate(inp)
                assert (got["D1_OUT"], got["D2_OUT"], got["D3_OUT"], got["D4_OUT"]) == exp["d_out"]
                assert (got["S3"], got["S2"], got["S1"]) == (exp["s3"], exp["s2"], exp["s1"])
                assert got["ERR_FLAG"] == exp["error_flagged"]
    print("VERIFIED: Hamming_7_4_Baseline.circ netlist passed 464/464 vectors (0 floating nets)!")

    # 2. Verify SECDED_8_4_Full.circ (592 cases + 896 triple-bit cases = 1,488 cases!)
    s_net = Netlist(CIRCUITS_DIR / "SECDED_8_4_Full.circ")
    for d in itertools.product([0, 1], repeat=4):
        cw = ref.encode_secded_8_4(d)
        for k in (0, 1, 2, 3):
            for combo in itertools.combinations(range(1, 9), k):
                mask, rx = ref.apply_error(cw, combo)
                exp = ref.decode_secded_8_4(rx)
                inp = {f"D{i+1}": d[i] for i in range(4)}
                inp.update({f"E{i+1}": mask[i] for i in range(8)})
                got = s_net.evaluate(inp)
                assert (got["D1_OUT"], got["D2_OUT"], got["D3_OUT"], got["D4_OUT"]) == exp["d_out"]
                assert (got["S3"], got["S2"], got["S1"], got["Q"]) == (exp["s3"], exp["s2"], exp["s1"], exp["q"])
                assert got["NO_ERR"] == exp["no_error"]
                assert got["SINGLE_ERR"] == exp["single_err"]
                assert got["PARITY_ERR"] == exp["parity_err"]
                assert got["DOUBLE_ERR"] == exp["double_err"]
                assert got["SAFE_VALID"] == exp["safe_valid"]
    print("VERIFIED: SECDED_8_4_Full.circ netlist passed 1,488/1,488 vectors (592 standard + 896 3-bit, 0 floating nets)!")

    # 3. Verify SECDED_vs_Hamming_Compare.circ (all 592 cases)
    c_net = Netlist(CIRCUITS_DIR / "SECDED_vs_Hamming_Compare.circ")
    for d in itertools.product([0, 1], repeat=4):
        cw_h = ref.encode_hamming_7_4(d)
        cw_s = ref.encode_secded_8_4(d)
        for k in (0, 1, 2):
            for combo in itertools.combinations(range(1, 9), k):
                mask8, rx_s = ref.apply_error(cw_s, combo)
                mask7 = mask8[:7]
                rx_h = [cw_h[i] ^ mask7[i] for i in range(7)]
                exp_h = ref.decode_hamming_7_4(rx_h)
                exp_s = ref.decode_secded_8_4(rx_s)
                inp = {f"D{i+1}": d[i] for i in range(4)}
                inp.update({f"E{i+1}": mask8[i] for i in range(8)})
                got = c_net.evaluate(inp)
                assert (got["H_D1_OUT"], got["H_D2_OUT"], got["H_D3_OUT"], got["H_D4_OUT"]) == exp_h["d_out"]
                assert (got["X_D1_OUT"], got["X_D2_OUT"], got["X_D3_OUT"], got["X_D4_OUT"]) == exp_s["d_out"]
    print("VERIFIED: SECDED_vs_Hamming_Compare.circ netlist passed 592/592 dual-path vectors (0 floating nets)!")


if __name__ == "__main__":
    main()
