#!/usr/bin/env python3
"""
Binary Symmetric Channel (BSC) Analytical + Monte Carlo Reliability Study
AND Contiguous Burst-Error Study comparing:
  - Uncoded 4-bit transmission
  - Conventional Hamming (7,4) [SEC only]
  - Extended Hamming (8,4) SECDED [SEC-DED]

Outputs:
  - results/bsc_channel_study.csv
  - results/burst_error_study.csv
  - results/channel_study.json
"""

from __future__ import annotations

import csv
import json
import math
import random
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
sys.path.insert(0, str(ROOT / "simulation"))
import verify_secded as ref

NOISE_LEVELS = [0.001, 0.005, 0.01, 0.02, 0.05, 0.10, 0.15, 0.20]
TRIALS_PER_P = 50_000  # 400,000 total simulated frames!
RNG_SEED = 20261221


def binom_prob(n: int, k: int, p: float) -> float:
    return math.comb(n, k) * (p ** k) * ((1.0 - p) ** (n - k))


def run_bsc_study() -> dict:
    rng = random.Random(RNG_SEED)
    bsc_rows = []

    for p in NOISE_LEVELS:
        # Exact analytical closed-form probabilities
        unc_fer = 1.0 - (1.0 - p) ** 4
        # Hamming (7,4): succeeds iff 0 or 1 error in 7 bits; silent fail iff >=2 errors
        h_succ_theory = binom_prob(7, 0, p) + binom_prob(7, 1, p)
        h_silent_theory = 1.0 - h_succ_theory
        # SECDED (8,4): succeeds iff 0 or 1 error; detects & requests retry on 2 errors
        # Note: even error weights >= 4 can be detected OR miss; exact checked via empirical + lower-bound
        s_succ_theory = binom_prob(8, 0, p) + binom_prob(8, 1, p)
        s_det2_theory = binom_prob(8, 2, p)
        s_ge3_theory = 1.0 - s_succ_theory - s_det2_theory

        # Monte Carlo (50,000 random frames per p)
        u_fail = 0
        h_ok = 0
        h_silent = 0
        s_ok = 0
        s_det = 0
        s_silent = 0

        for _ in range(TRIALS_PER_P):
            d = (rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1), rng.randint(0, 1))
            # Uncoded
            u_err = any(rng.random() < p for _ in range(4))
            if u_err:
                u_fail += 1
            # Hamming (7,4)
            cw_h = ref.encode_hamming_7_4(d)
            rx_h = [b ^ (1 if rng.random() < p else 0) for b in cw_h]
            res_h = ref.decode_hamming_7_4(rx_h)
            if res_h["d_out"] == d:
                h_ok += 1
            else:
                h_silent += 1
            # SECDED (8,4)
            cw_s = ref.encode_secded_8_4(d)
            rx_s = [b ^ (1 if rng.random() < p else 0) for b in cw_s]
            res_s = ref.decode_secded_8_4(rx_s)
            if res_s["double_err"]:
                s_det += 1
            elif res_s["d_out"] == d:
                s_ok += 1
            else:
                s_silent += 1

        bsc_rows.append({
            "ber_p": p,
            "uncoded_fer_theory": round(unc_fer, 6),
            "uncoded_fer_mc": round(u_fail / TRIALS_PER_P, 6),
            "hamming_succ_theory": round(h_succ_theory, 6),
            "hamming_succ_mc": round(h_ok / TRIALS_PER_P, 6),
            "hamming_silent_fail_theory": round(h_silent_theory, 6),
            "hamming_silent_fail_mc": round(h_silent / TRIALS_PER_P, 6),
            "secded_succ_theory": round(s_succ_theory, 6),
            "secded_succ_mc": round(s_ok / TRIALS_PER_P, 6),
            "secded_detected_arq_mc": round(s_det / TRIALS_PER_P, 6),
            "secded_det2_theory": round(s_det2_theory, 6),
            "secded_silent_fail_mc": round(s_silent / TRIALS_PER_P, 6),
            "secded_ge3_theory": round(s_ge3_theory, 6),
            "silent_reduction_factor": round((h_silent_theory / max(s_ge3_theory, 1e-12)), 1),
        })

    with open(RESULTS_DIR / "bsc_channel_study.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(bsc_rows[0].keys()))
        w.writeheader()
        w.writerows(bsc_rows)

    # --- Contiguous Burst Error Study (lengths L = 2, 3, 4) ---
    burst_rows = []
    for burst_len in (2, 3, 4):
        s_total = 0
        s_detected = 0
        s_silent = 0
        h_total = 0
        h_silent = 0
        for d in [(v >> 3 & 1, v >> 2 & 1, v >> 1 & 1, v & 1) for v in range(16)]:
            cw_s = ref.encode_secded_8_4(d)
            for start in range(1, 9 - burst_len + 1):
                combo = tuple(range(start, start + burst_len))
                _, rx = ref.apply_error(cw_s, combo)
                res = ref.decode_secded_8_4(rx)
                s_total += 1
                if res["double_err"]:
                    s_detected += 1
                elif res["d_out"] != d:
                    s_silent += 1
            cw_h = ref.encode_hamming_7_4(d)
            for start in range(1, 8 - burst_len + 1):
                combo = tuple(range(start, start + burst_len))
                _, rx = ref.apply_error(cw_h, combo)
                res = ref.decode_hamming_7_4(rx)
                h_total += 1
                if res["d_out"] != d:
                    h_silent += 1

        burst_rows.append({
            "burst_length": burst_len,
            "hamming_cases": h_total,
            "hamming_silent_fail": h_silent,
            "hamming_silent_pct": round(h_silent / h_total * 100, 1),
            "secded_cases": s_total,
            "secded_detected_arq": s_detected,
            "secded_detected_pct": round(s_detected / s_total * 100, 1),
            "secded_silent_fail": s_silent,
            "secded_silent_pct": round(s_silent / s_total * 100, 1),
        })

    with open(RESULTS_DIR / "burst_error_study.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(burst_rows[0].keys()))
        w.writeheader()
        w.writerows(burst_rows)

    out = {"trials_per_p": TRIALS_PER_P, "seed": RNG_SEED, "bsc": bsc_rows, "burst": burst_rows}
    (RESULTS_DIR / "channel_study.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    return out


if __name__ == "__main__":
    data = run_bsc_study()
    print("=== BSC CHANNEL STUDY (50,000 Monte Carlo frames per BER) ===")
    print(f"{'p':>6} | {'Unc FER':>8} | {'H74 Silent':>10} | {'SECDED Det':>10} | {'SECDED Silent':>13} | {'Safety Gain':>11}")
    for r in data["bsc"]:
        print(
            f"{r['ber_p']:>6.3f} | {r['uncoded_fer_mc']:>8.4f} | {r['hamming_silent_fail_mc']:>10.5f} | "
            f"{r['secded_detected_arq_mc']:>10.5f} | {r['secded_silent_fail_mc']:>13.5f} | "
            f"{r['silent_reduction_factor']:>10.1f}x"
        )
    print("\n=== CONTIGUOUS BURST ERROR STUDY ===")
    for b in data["burst"]:
        print(f"  Burst L={b['burst_length']}: Hamming silent {b['hamming_silent_pct']}% | SECDED detected {b['secded_detected_pct']}% (silent {b['secded_silent_pct']}%)")
