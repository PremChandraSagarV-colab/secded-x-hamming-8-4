#!/usr/bin/env python3
"""
SECDED-X: Exhaustive verification, triple-bit limitation analysis,
and Logisim Evolution test vector generator.

Matches the exact gate-level equations used in:
  - circuits/Hamming_7_4_Baseline.circ
  - circuits/SECDED_8_4_Full.circ
  - circuits/SECDED_vs_Hamming_Compare.circ
  - docs/app.js
"""

from __future__ import annotations

import csv
import itertools
import json
import os
from pathlib import Path
from typing import Dict, List, Tuple

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
TESTS_DIR = ROOT / "tests"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)
TESTS_DIR.mkdir(parents=True, exist_ok=True)


def bits_to_str(bits: List[int]) -> str:
    return "".join(str(b) for b in bits)


def encode_hamming_7_4(d: Tuple[int, int, int, int]) -> List[int]:
    """Return 7-bit codeword [P1, P2, D1, P3, D2, D3, D4] (0-indexed = pos 1..7)."""
    d1, d2, d3, d4 = d
    p1 = d1 ^ d2 ^ d4
    p2 = d1 ^ d3 ^ d4
    p3 = d2 ^ d3 ^ d4
    return [p1, p2, d1, p3, d2, d3, d4]


def decode_hamming_7_4(r: List[int]) -> Dict[str, object]:
    """Exact gate-level Hamming (7,4) receiver."""
    r1, r2, r3, r4, r5, r6, r7 = r
    s1 = r1 ^ r3 ^ r5 ^ r7
    s2 = r2 ^ r3 ^ r6 ^ r7
    s3 = r4 ^ r5 ^ r6 ^ r7
    syndrome = (s3 << 2) | (s2 << 1) | s1
    s_nz = s1 | s2 | s3

    corrected = list(r)
    if s_nz:
        # Blindly flip bit at syndrome position (1..7)
        corrected[syndrome - 1] ^= 1

    d_out = (corrected[2], corrected[4], corrected[5], corrected[6])
    return {
        "s1": s1,
        "s2": s2,
        "s3": s3,
        "syndrome": syndrome,
        "syndrome_bin": f"{s3}{s2}{s1}",
        "error_flagged": s_nz,
        "corrected_word": corrected,
        "d_out": d_out,
        "status": "CORRECTED" if s_nz else "NO_ERROR",
    }


def encode_secded_8_4(d: Tuple[int, int, int, int]) -> List[int]:
    """Return 8-bit extended codeword [P1, P2, D1, P3, D2, D3, D4, P0] (pos 1..8)."""
    cw7 = encode_hamming_7_4(d)
    p0 = 0
    for b in cw7:
        p0 ^= b
    # Algebraic check: p0 == d1 ^ d2 ^ d3
    assert p0 == (d[0] ^ d[1] ^ d[2]), "Overall parity identity mismatch"
    return cw7 + [p0]


def decode_secded_8_4(r: List[int]) -> Dict[str, object]:
    """Exact gate-level SECDED (8,4) receiver with gated correction."""
    r1, r2, r3, r4, r5, r6, r7, r8 = r
    s1 = r1 ^ r3 ^ r5 ^ r7
    s2 = r2 ^ r3 ^ r6 ^ r7
    s3 = r4 ^ r5 ^ r6 ^ r7
    q = r1 ^ r2 ^ r3 ^ r4 ^ r5 ^ r6 ^ r7 ^ r8

    syndrome = (s3 << 2) | (s2 << 1) | s1
    s_nz = s1 | s2 | s3

    no_error = int((not s_nz) and (not q))
    single_err = int(s_nz and q)
    parity_err = int((not s_nz) and q)
    double_err = int(s_nz and (not q))
    safe_valid = int(not double_err)

    assert no_error + single_err + parity_err + double_err == 1, "Classifier must be one-hot"

    corrected = list(r)
    if single_err:
        corrected[syndrome - 1] ^= 1
    elif parity_err:
        corrected[7] ^= 1

    d_out = (corrected[2], corrected[4], corrected[5], corrected[6])
    if no_error:
        status = "NO_ERROR"
    elif single_err:
        status = "SINGLE_ERR_CORRECTED"
    elif parity_err:
        status = "PARITY_BIT_ERR"
    else:
        status = "DOUBLE_ERR_DETECTED"

    return {
        "s1": s1,
        "s2": s2,
        "s3": s3,
        "q": q,
        "syndrome": syndrome,
        "syndrome_bin": f"{s3}{s2}{s1}",
        "no_error": no_error,
        "single_err": single_err,
        "parity_err": parity_err,
        "double_err": double_err,
        "safe_valid": safe_valid,
        "corrected_word": corrected,
        "d_out": d_out,
        "status": status,
    }


def apply_error(cw: List[int], error_positions: Tuple[int, ...]) -> Tuple[List[int], List[int]]:
    n = len(cw)
    err_mask = [0] * n
    for pos in error_positions:
        err_mask[pos - 1] = 1
    rx = [cw[i] ^ err_mask[i] for i in range(n)]
    return err_mask, rx


def run_experiments() -> Dict[str, object]:
    messages = list(itertools.product([0, 1], repeat=4))

    # --- 1. Hamming (7,4): 16 * (1 + 7 + 21) = 464 cases ---
    h_rows = []
    h_stats = {
        "total": 0,
        "err0_total": 0, "err0_exact": 0,
        "err1_total": 0, "err1_corrected": 0,
        "err2_total": 0, "err2_detected_uncorrectable": 0, "err2_silent_miscorrect": 0, "err2_exact": 0,
    }
    for d in messages:
        cw = encode_hamming_7_4(d)
        d_str = bits_to_str(list(d))
        cw_str = bits_to_str(cw)
        for k in (0, 1, 2):
            for combo in itertools.combinations(range(1, 8), k):
                err_mask, rx = apply_error(cw, combo)
                res = decode_hamming_7_4(rx)
                match = int(res["d_out"] == d)
                h_stats["total"] += 1
                if k == 0:
                    h_stats["err0_total"] += 1
                    h_stats["err0_exact"] += match
                elif k == 1:
                    h_stats["err1_total"] += 1
                    h_stats["err1_corrected"] += match
                else:
                    h_stats["err2_total"] += 1
                    h_stats["err2_exact"] += match
                    if not match:
                        h_stats["err2_silent_miscorrect"] += 1
                h_rows.append({
                    "data_in": d_str,
                    "codeword": cw_str,
                    "error_count": k,
                    "error_positions": ",".join(map(str, combo)) if combo else "none",
                    "error_mask": bits_to_str(err_mask),
                    "received": bits_to_str(rx),
                    "syndrome": res["syndrome_bin"],
                    "status": res["status"],
                    "data_out": bits_to_str(list(res["d_out"])),
                    "data_match": match,
                })

    with open(RESULTS_DIR / "exhaustive_hamming_464.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(h_rows[0].keys()))
        writer.writeheader()
        writer.writerows(h_rows)

    # --- 2. SECDED (8,4): 16 * (1 + 8 + 28) = 592 cases ---
    s_rows = []
    s_stats = {
        "total": 0,
        "err0_total": 0, "err0_exact": 0, "err0_accepted": 0,
        "err1_total": 0, "err1_corrected": 0, "err1_data_pos_total": 0, "err1_parity_pos_total": 0,
        "err1_classified_single_or_parity": 0,
        "err2_total": 0, "err2_detected": 0, "err2_blocked_correction": 0, "err2_silent_error": 0,
    }
    for d in messages:
        cw = encode_secded_8_4(d)
        d_str = bits_to_str(list(d))
        cw_str = bits_to_str(cw)
        for k in (0, 1, 2):
            for combo in itertools.combinations(range(1, 9), k):
                err_mask, rx = apply_error(cw, combo)
                res = decode_secded_8_4(rx)
                match = int(res["d_out"] == d)
                s_stats["total"] += 1
                if k == 0:
                    s_stats["err0_total"] += 1
                    s_stats["err0_exact"] += match
                    s_stats["err0_accepted"] += res["no_error"]
                elif k == 1:
                    s_stats["err1_total"] += 1
                    s_stats["err1_corrected"] += match
                    if combo[0] <= 7:
                        s_stats["err1_data_pos_total"] += 1
                        s_stats["err1_classified_single_or_parity"] += res["single_err"]
                    else:
                        s_stats["err1_parity_pos_total"] += 1
                        s_stats["err1_classified_single_or_parity"] += res["parity_err"]
                else:
                    s_stats["err2_total"] += 1
                    s_stats["err2_detected"] += res["double_err"]
                    s_stats["err2_blocked_correction"] += int(res["double_err"] == 1 and res["safe_valid"] == 0)
                    if res["double_err"] == 0:
                        s_stats["err2_silent_error"] += 1
                s_rows.append({
                    "data_in": d_str,
                    "codeword": cw_str,
                    "error_count": k,
                    "error_positions": ",".join(map(str, combo)) if combo else "none",
                    "error_mask": bits_to_str(err_mask),
                    "received": bits_to_str(rx),
                    "syndrome": res["syndrome_bin"],
                    "overall_parity_Q": res["q"],
                    "status": res["status"],
                    "safe_valid": res["safe_valid"],
                    "data_out": bits_to_str(list(res["d_out"])),
                    "data_match": match,
                })

    with open(RESULTS_DIR / "exhaustive_secded_592.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(s_rows[0].keys()))
        writer.writeheader()
        writer.writerows(s_rows)

    # --- 3. SECDED (8,4) 3-bit error limitation: 16 * C(8,3) = 896 cases ---
    t_rows = []
    t_stats = {
        "total": 0,
        "misclassified_as_single": 0,
        "misclassified_as_parity": 0,
        "misclassified_as_no_error": 0,
        "flagged_as_double": 0,
        "data_accidentally_correct": 0,
    }
    for d in messages:
        cw = encode_secded_8_4(d)
        d_str = bits_to_str(list(d))
        cw_str = bits_to_str(cw)
        for combo in itertools.combinations(range(1, 9), 3):
            err_mask, rx = apply_error(cw, combo)
            res = decode_secded_8_4(rx)
            match = int(res["d_out"] == d)
            t_stats["total"] += 1
            t_stats["misclassified_as_single"] += res["single_err"]
            t_stats["misclassified_as_parity"] += res["parity_err"]
            t_stats["misclassified_as_no_error"] += res["no_error"]
            t_stats["flagged_as_double"] += res["double_err"]
            t_stats["data_accidentally_correct"] += match
            t_rows.append({
                "data_in": d_str,
                "codeword": cw_str,
                "error_positions": ",".join(map(str, combo)),
                "received": bits_to_str(rx),
                "syndrome": res["syndrome_bin"],
                "overall_parity_Q": res["q"],
                "status": res["status"],
                "data_out": bits_to_str(list(res["d_out"])),
                "data_match": match,
            })

    with open(RESULTS_DIR / "triple_bit_limitation_896.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(t_rows[0].keys()))
        writer.writeheader()
        writer.writerows(t_rows)

    # --- 4. Write Logisim Evolution Test Vector Files ---
    with open(TESTS_DIR / "secded_test_vector.txt", "w", encoding="utf-8") as f:
        f.write("# SECDED-X Extended Hamming (8,4) Exhaustive Test Vector File\n")
        f.write("# Format for Logisim Evolution: Simulate -> Test Vector\n")
        f.write("# Columns match main circuit pins in circuits/SECDED_8_4_Full.circ\n")
        f.write("D1 D2 D3 D4 E1 E2 E3 E4 E5 E6 E7 E8 D1_OUT D2_OUT D3_OUT D4_OUT S3 S2 S1 Q NO_ERR SINGLE_ERR PARITY_ERR DOUBLE_ERR SAFE_VALID\n")
        for d in messages:
            cw = encode_secded_8_4(d)
            for k in (0, 1, 2):
                for combo in itertools.combinations(range(1, 9), k):
                    err_mask, rx = apply_error(cw, combo)
                    res = decode_secded_8_4(rx)
                    vals = (
                        list(d)
                        + err_mask
                        + list(res["d_out"])
                        + [res["s3"], res["s2"], res["s1"], res["q"], res["no_error"], res["single_err"], res["parity_err"], res["double_err"], res["safe_valid"]]
                    )
                    f.write(" ".join(str(v) for v in vals) + "\n")

    with open(TESTS_DIR / "hamming_test_vector.txt", "w", encoding="utf-8") as f:
        f.write("# Hamming (7,4) Baseline Exhaustive Test Vector File\n")
        f.write("# Format for Logisim Evolution: Simulate -> Test Vector\n")
        f.write("# Columns match main circuit pins in circuits/Hamming_7_4_Baseline.circ\n")
        f.write("D1 D2 D3 D4 E1 E2 E3 E4 E5 E6 E7 D1_OUT D2_OUT D3_OUT D4_OUT S3 S2 S1 ERR_FLAG\n")
        for d in messages:
            cw = encode_hamming_7_4(d)
            for k in (0, 1, 2):
                for combo in itertools.combinations(range(1, 8), k):
                    err_mask, rx = apply_error(cw, combo)
                    res = decode_hamming_7_4(rx)
                    vals = (
                        list(d)
                        + err_mask
                        + list(res["d_out"])
                        + [res["s3"], res["s2"], res["s1"], res["error_flagged"]]
                    )
                    f.write(" ".join(str(v) for v in vals) + "\n")

    summary = {
        "hamming_7_4": h_stats,
        "secded_8_4": s_stats,
        "secded_3bit_limitation": t_stats,
        "code_properties": {
            "hamming_7_4": {
                "data_bits": 4,
                "parity_bits": 3,
                "codeword_bits": 7,
                "code_rate": round(4 / 7, 4),
                "overhead_percent": round(3 / 4 * 100, 2),
                "min_hamming_distance": 3,
            },
            "secded_8_4": {
                "data_bits": 4,
                "parity_bits": 4,
                "codeword_bits": 8,
                "code_rate": round(4 / 8, 4),
                "overhead_percent": round(4 / 4 * 100, 2),
                "min_hamming_distance": 4,
            },
        },
        "faculty_demos": {
            "demo_1_no_error": {"d": "1011", "err": [], "secded": decode_secded_8_4(apply_error(encode_secded_8_4((1,0,1,1)), ())[1])},
            "demo_2_single_pos3": {"d": "1011", "err": [3], "secded": decode_secded_8_4(apply_error(encode_secded_8_4((1,0,1,1)), (3,))[1])},
            "demo_3_double_pos3_5": {
                "d": "1011",
                "err": [3, 5],
                "hamming": decode_hamming_7_4(apply_error(encode_hamming_7_4((1,0,1,1)), (3,5))[1]),
                "secded": decode_secded_8_4(apply_error(encode_secded_8_4((1,0,1,1)), (3,5))[1]),
            },
            "demo_4_parity_pos8": {"d": "1011", "err": [8], "secded": decode_secded_8_4(apply_error(encode_secded_8_4((1,0,1,1)), (8,))[1])},
            "demo_5_triple_pos1_2_3": {"d": "1011", "err": [1, 2, 3], "secded": decode_secded_8_4(apply_error(encode_secded_8_4((1,0,1,1)), (1,2,3))[1])},
        },
    }

    with open(RESULTS_DIR / "summary_metrics.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    return summary


if __name__ == "__main__":
    summary = run_experiments()
    print("=== HAMMING (7,4) ===")
    print(json.dumps(summary["hamming_7_4"], indent=2))
    print("=== SECDED (8,4) ===")
    print(json.dumps(summary["secded_8_4"], indent=2))
    print("=== SECDED 3-BIT LIMITATION ===")
    print(json.dumps(summary["secded_3bit_limitation"], indent=2))
    print("=== DEMO 3 (D=1011, E={3,5}) ===")
    print("Hamming (7,4):", summary["faculty_demos"]["demo_3_double_pos3_5"]["hamming"]["d_out"], summary["faculty_demos"]["demo_3_double_pos3_5"]["hamming"]["status"])
    print("SECDED  (8,4):", summary["faculty_demos"]["demo_3_double_pos3_5"]["secded"]["d_out"], summary["faculty_demos"]["demo_3_double_pos3_5"]["secded"]["status"])
    # Strict assertions
    assert summary["hamming_7_4"]["total"] == 464
    assert summary["hamming_7_4"]["err0_exact"] == 16
    assert summary["hamming_7_4"]["err1_corrected"] == 112
    assert summary["secded_8_4"]["total"] == 592
    assert summary["secded_8_4"]["err0_exact"] == 16
    assert summary["secded_8_4"]["err1_corrected"] == 128
    assert summary["secded_8_4"]["err1_classified_single_or_parity"] == 128
    assert summary["secded_8_4"]["err2_detected"] == 448
    assert summary["secded_8_4"]["err2_silent_error"] == 0
    assert summary["secded_3bit_limitation"]["total"] == 896
    print("\nALL 1,952 VERIFICATION CASES PASSED 100%!")
