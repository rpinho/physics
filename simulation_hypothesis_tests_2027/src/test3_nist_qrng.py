#!/usr/bin/env python3
"""Test 3: Statistical Randomness & Lossless Compressibility Audit of NIST Randomness Beacon v2.0.

Evaluates 1,024 consecutive indexed NIST Randomness Beacon v2.0 pulses (524,288 bits = 65,536 bytes)
for BOTH conditioned `localRandomValue` and chained `outputValue`, compared against:
  - 500 independent CSPRNG (os.urandom) null streams (sufficient rank resolution for Bonferroni 0.05/18)
  - Positive Control A: Weak 32-bit LCG (low-byte stream, period 256)
  - Positive Control B: Subtle Markov-correlated stream (p_stay = 0.51)
  - Positive Control C: Subtle biased-coin stream (p_1 = 0.505)

Implements a subset of NIST SP 800-22 Rev 1a tests (with corrected exact n/2 DFT spectral slice,
M=8,192 block frequency, and forward+reverse Cusum), multi-algorithm compressibility (zlib, bz2,
lzma, zstd, exact LZ76 on first 32,768 bits), lag-1..64 autocorrelation, adjacent-pulse XOR sum,
and exact Clopper-Pearson 95% Bernoulli bit-bias CI.
"""

from __future__ import annotations

import argparse
import bz2
import json
import lzma
import math
import os
import time
import zlib
from pathlib import Path
from typing import Any

import numpy as np
import zstandard as zstd
from scipy import special, stats


def bytes_to_bits(data: bytes) -> np.ndarray:
    return np.unpackbits(np.frombuffer(data, dtype=np.uint8))


def bits_to_bytes(bits: np.ndarray) -> bytes:
    return np.packbits(bits.astype(np.uint8)).tobytes()


def lz76_complexity_bits(bit_str: str) -> int:
    """Exact Lempel-Ziv 1976 exhaustive parsing complexity c(n) using C-level str.find."""
    n = len(bit_str)
    if n == 0:
        return 0
    c = 1
    idx = 1
    while idx < n:
        length = 1
        while idx + length <= n:
            sub = bit_str[idx : idx + length]
            if bit_str.find(sub, 0, idx + length - 1) == -1:
                break
            length += 1
        c += 1
        idx += length
    return c


def cusum_p(z_val: float, n_bits: int) -> float:
    if z_val <= 0:
        return 1.0
    sq_n = math.sqrt(n_bits)
    k1_lo = int(math.floor((-n_bits / z_val + 1.0) / 4.0))
    k1_hi = int(math.floor((n_bits / z_val - 1.0) / 4.0))
    sum1 = sum(
        stats.norm.cdf((4 * k + 1) * z_val / sq_n) - stats.norm.cdf((4 * k - 1) * z_val / sq_n)
        for k in range(k1_lo, k1_hi + 1)
    )
    k2_lo = int(math.floor((-n_bits / z_val - 3.0) / 4.0))
    k2_hi = int(math.floor((n_bits / z_val - 1.0) / 4.0))
    sum2 = sum(
        stats.norm.cdf((4 * k + 3) * z_val / sq_n) - stats.norm.cdf((4 * k + 1) * z_val / sq_n)
        for k in range(k2_lo, k2_hi + 1)
    )
    return float(max(0.0, min(1.0, 1.0 - sum1 + sum2)))


def nist_sp800_22_subset(data: bytes) -> dict[str, Any]:
    """Run core NIST SP 800-22 Rev 1a subset + byte chi2 + lag 1..64 autocorrelation."""
    bits = bytes_to_bits(data)
    n = len(bits)
    pm1 = 2.0 * bits.astype(np.float64) - 1.0
    n_ones = int(np.sum(bits))
    ones_frac = n_ones / n

    # 1. Frequency (Monobit) Test (Section 2.1)
    s_obs = abs(float(np.sum(pm1))) / math.sqrt(n)
    p_monobit = float(special.erfc(s_obs / math.sqrt(2.0)))

    # 2. Frequency Test within a Block (Section 2.2, M = 8192 -> 64 blocks, satisfies M > 0.01n & N < 100)
    M = 8192
    n_blocks = n // M
    blocks = bits[: n_blocks * M].reshape(n_blocks, M)
    pi_blocks = np.mean(blocks, axis=1)
    chi2_block = float(4.0 * M * np.sum((pi_blocks - 0.5) ** 2))
    p_block = float(special.gammaincc(n_blocks / 2.0, chi2_block / 2.0))

    # 3. Runs Test (Section 2.3)
    tau = 2.0 / math.sqrt(n)
    v_obs = int(np.sum(bits[1:] != bits[:-1]) + 1)
    runs_prereq_passed = abs(ones_frac - 0.5) < tau
    if not runs_prereq_passed:
        p_runs = 0.0
    else:
        denom = 2.0 * math.sqrt(2.0 * n) * ones_frac * (1.0 - ones_frac)
        p_runs = float(special.erfc(abs(v_obs - 2.0 * n * ones_frac * (1.0 - ones_frac)) / denom))

    # 4. Longest Run of Ones in a Block (Section 2.4, M = 10000)
    M_lr = 10000
    n_lr = n // M_lr
    pi_lr = np.array([0.0882, 0.2092, 0.2483, 0.1933, 0.1208, 0.0675, 0.0727])
    counts_lr = np.zeros(7, dtype=np.float64)
    for b in range(n_lr):
        blk = bits[b * M_lr : (b + 1) * M_lr]
        padded = np.concatenate(([0], blk, [0]))
        diffs = np.diff(padded)
        starts = np.where(diffs == 1)[0]
        ends = np.where(diffs == -1)[0]
        max_run = int(np.max(ends - starts)) if len(starts) > 0 else 0
        if max_run <= 10:
            counts_lr[0] += 1
        elif max_run >= 16:
            counts_lr[6] += 1
        else:
            counts_lr[max_run - 10] += 1
    chi2_lr = float(np.sum((counts_lr - n_lr * pi_lr) ** 2 / (n_lr * pi_lr)))
    p_longest_run = float(special.gammaincc(6.0 / 2.0, chi2_lr / 2.0))

    # 5. Discrete Fourier Transform (Spectral) Test (Section 2.6, exact n//2 slice including DC, excluding Nyquist)
    fft_mag = np.abs(np.fft.rfft(pm1))[: n // 2]
    T_spec = math.sqrt(math.log(1.0 / 0.05) * n)
    N0 = 0.95 * (n / 2.0)
    N1 = float(np.sum(fft_mag < T_spec))
    d_spec = (N1 - N0) / math.sqrt(n * 0.95 * 0.05 / 4.0)
    p_spectral = float(special.erfc(abs(d_spec) / math.sqrt(2.0)))

    # 6. Serial Test & Approximate Entropy (Sections 2.11 & 2.12)
    def psi2_and_phi(m: int) -> tuple[float, float]:
        ext = np.concatenate([bits, bits[: m - 1]])
        vals = np.zeros(n, dtype=np.int32)
        for shift in range(m):
            vals = (vals << 1) | ext[shift : shift + n]
        cnt = np.bincount(vals, minlength=1 << m).astype(np.float64)
        psi2 = ((1 << m) / n) * float(np.sum(cnt ** 2)) - n
        nz = cnt[cnt > 0]
        phi = float(np.sum((nz / n) * np.log(nz / n)))
        return psi2, phi

    psi2_4, phi_4 = psi2_and_phi(4)
    psi2_3, phi_3 = psi2_and_phi(3)
    psi2_2, _ = psi2_and_phi(2)
    delta_psi2 = psi2_4 - psi2_3
    delta2_psi2 = psi2_4 - 2.0 * psi2_3 + psi2_2
    p_serial_1 = float(special.gammaincc(2 ** (4 - 2), delta_psi2 / 2.0))
    p_serial_2 = float(special.gammaincc(2 ** (4 - 3), delta2_psi2 / 2.0))

    apen_3 = phi_3 - phi_4
    chi2_apen = 2.0 * n * (math.log(2.0) - apen_3)
    p_apen = float(special.gammaincc(2 ** (3 - 1), max(chi2_apen, 0.0) / 2.0))

    # 7. Cumulative Sums Forward & Reverse (Section 2.13)
    z_cusum_fwd = float(np.max(np.abs(np.cumsum(pm1))))
    z_cusum_rev = float(np.max(np.abs(np.cumsum(pm1[::-1]))))
    p_cusum_fwd = cusum_p(z_cusum_fwd, n)
    p_cusum_rev = cusum_p(z_cusum_rev, n)

    # 8. Byte-level uniformity chi2 (255 DOF)
    byte_counts = np.bincount(np.frombuffer(data, dtype=np.uint8), minlength=256)
    chi2_byte, p_byte = stats.chisquare(byte_counts)

    # 9. Bit-level Autocorrelation (lags 1..64) with inner Bonferroni over 64 lags
    max_lag = 64
    r_lags = np.array([float(np.mean(pm1[:-lag] * pm1[lag:])) for lag in range(1, max_lag + 1)])
    z_lags = np.abs(r_lags) * np.sqrt(n - np.arange(1, max_lag + 1))
    best_lag_idx = int(np.argmax(z_lags))
    p_autocorr_raw = float(2.0 * stats.norm.sf(z_lags[best_lag_idx]))
    p_autocorr_bonf = float(min(1.0, p_autocorr_raw * max_lag))

    # 10. Adjacent 512-bit pulse XOR Hamming weight sum
    n_pulses = len(data) // 64
    if n_pulses >= 2:
        p_bits = bits[: n_pulses * 512].reshape(n_pulses, 512)
        xor_bits = np.bitwise_xor(p_bits[:-1], p_bits[1:])
        total_xor_bits = (n_pulses - 1) * 512
        z_xor = (float(np.sum(xor_bits)) - 0.5 * total_xor_bits) / math.sqrt(0.25 * total_xor_bits)
        p_interpulse = float(2.0 * stats.norm.sf(abs(z_xor)))
    else:
        z_xor, p_interpulse = 0.0, 1.0

    # Exact Clopper-Pearson 95% two-sided CI under iid Bernoulli(p)
    cp_lo = float(stats.beta.ppf(0.025, n_ones, n - n_ones + 1))
    cp_hi = float(stats.beta.ppf(0.975, n_ones + 1, n - n_ones))

    return {
        "n_bits": n,
        "n_ones": n_ones,
        "ones_fraction": ones_frac,
        "clopper_pearson_95_ci": [cp_lo, cp_hi],
        "clopper_pearson_95_abs_bias_bound": max(abs(cp_lo - 0.5), abs(cp_hi - 0.5)),
        "monobit": {"stat": s_obs, "p": p_monobit},
        "block_frequency_M8192": {"chi2": chi2_block, "p": p_block},
        "runs": {"v_obs": v_obs, "prereq_passed": runs_prereq_passed, "p": p_runs},
        "longest_run_M10000": {"chi2": chi2_lr, "p": p_longest_run},
        "spectral_dft": {"d": d_spec, "p": p_spectral},
        "serial_m4_1": {"delta_psi2": delta_psi2, "p": p_serial_1},
        "serial_m4_2": {"delta2_psi2": delta2_psi2, "p": p_serial_2},
        "approx_entropy_m3": {"apen": apen_3, "chi2": chi2_apen, "p": p_apen},
        "cusum_forward": {"z_max": z_cusum_fwd, "p": p_cusum_fwd},
        "cusum_reverse": {"z_max": z_cusum_rev, "p": p_cusum_rev},
        "byte_uniformity_255dof": {"chi2": float(chi2_byte), "p": float(p_byte)},
        "autocorr_lags_1_64": {
            "max_abs_r": float(abs(r_lags[best_lag_idx])),
            "best_lag": best_lag_idx + 1,
            "max_z": float(z_lags[best_lag_idx]),
            "p_raw": p_autocorr_raw,
            "p_bonf_64": p_autocorr_bonf,
        },
        "interpulse_xor": {"z": z_xor, "p": p_interpulse},
    }


def compressibility_metrics(data: bytes) -> dict[str, Any]:
    """Compute lossless compressed sizes/ratios + exact LZ76 complexity on first 32,768 bits."""
    n_bytes = len(data)
    b_zlib = len(zlib.compress(data, level=9))
    b_bz2 = len(bz2.compress(data, compresslevel=9))
    b_lzma = len(lzma.compress(data, preset=6))
    b_zstd = len(zstd.ZstdCompressor(level=19).compress(data))

    bits_32k = bytes_to_bits(data[:4096])
    bit_str = "".join("1" if b else "0" for b in bits_32k)
    n_b = len(bit_str)
    c_lz76 = lz76_complexity_bits(bit_str)
    lz76_norm = c_lz76 / (n_b / math.log2(n_b))
    return {
        "zlib_bytes": b_zlib,
        "zlib_ratio": b_zlib / n_bytes,
        "bz2_bwt_bytes": b_bz2,
        "bz2_bwt_ratio": b_bz2 / n_bytes,
        "lzma_bytes": b_lzma,
        "lzma_ratio": b_lzma / n_bytes,
        "zstd_bytes": b_zstd,
        "zstd_ratio": b_zstd / n_bytes,
        "lz76_phrases_32kbits": c_lz76,
        "lz76_norm_32kbits": lz76_norm,
    }


def make_positive_controls(n_bytes: int) -> dict[str, bytes]:
    state = 123456789
    lcg_out = bytearray(n_bytes)
    for i in range(n_bytes):
        state = (1103515245 * state + 12345) & 0x7FFFFFFF
        lcg_out[i] = state & 0xFF

    rng = np.random.default_rng(20270303)
    n_bits = n_bytes * 8
    flips = rng.random(n_bits) > 0.51
    markov_bits = np.cumsum(flips, dtype=np.uint8) & 1
    biased_bits = (rng.random(n_bits) < 0.505).astype(np.uint8)

    return {
        "pos_ctrl_weak_lcg_lowbyte": bytes(lcg_out),
        "pos_ctrl_subtle_markov_0p51": bits_to_bytes(markov_bits),
        "pos_ctrl_subtle_bias_0p505": bits_to_bytes(biased_bits),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Test 3: NIST Beacon randomness & compressibility audit.")
    parser.add_argument("--in-file", type=Path, default=Path("data/nist/nist_beacon_1024.json"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "results" / "test3_nist_qrng.json",
    )
    args = parser.parse_args()

    t0 = time.time()
    raw = json.loads(args.in_file.read_text(encoding="utf-8"))
    pulses = raw["pulses"]
    local_bytes = b"".join(bytes.fromhex(p["localRandomValue"]) for p in pulses)
    output_bytes = b"".join(bytes.fromhex(p["outputValue"]) for p in pulses)
    n_bytes = len(local_bytes)
    print(f"Loaded {len(pulses)} NIST Beacon pulses: {n_bytes} bytes ({n_bytes * 8} bits) each.")

    # 500 CSPRNG null realizations so min empirical p = 1/501 = 0.001996 < 0.05/18 = 0.002778!
    n_null = 500
    metric_keys = ["zlib_ratio", "bz2_bwt_ratio", "lzma_ratio", "zstd_ratio", "lz76_norm_32kbits"]
    null_comp: dict[str, list[float]] = {k: [] for k in metric_keys}
    for _ in range(n_null):
        cm = compressibility_metrics(os.urandom(n_bytes))
        for k in metric_keys:
            null_comp[k].append(float(cm[k]))

    null_stats = {
        k: {
            "mean": float(np.mean(v)),
            "std": float(np.std(v, ddof=1)),
            "min": float(np.min(v)),
            "q05": float(np.quantile(v, 0.05)),
        }
        for k, v in null_comp.items()
    }

    streams = {
        "nist_localRandomValue_conditioned": local_bytes,
        "nist_outputValue_chained": output_bytes,
        "csprng_os_urandom_control": os.urandom(n_bytes),
        **make_positive_controls(n_bytes),
    }

    results: dict[str, Any] = {}
    for name, data in streams.items():
        sp = nist_sp800_22_subset(data)
        comp = compressibility_metrics(data)
        comp_eval = {}
        for k in metric_keys:
            val = float(comp[k])
            arr_null = np.array(null_comp[k])
            n_le = int(np.sum(arr_null <= val))
            p_emp = float((n_le + 1) / (n_null + 1))
            sd = null_stats[k]["std"]
            z_emp = float((val - null_stats[k]["mean"]) / sd) if sd > 0.0 else None
            comp_eval[k] = {"value": val, "n_null_le": n_le, "z_vs_csprng": z_emp, "p_lower_emp": p_emp}

        p_map = {
            "monobit": sp["monobit"]["p"],
            "block_freq_M8192": sp["block_frequency_M8192"]["p"],
            "runs": sp["runs"]["p"],
            "longest_run": sp["longest_run_M10000"]["p"],
            "spectral_dft": sp["spectral_dft"]["p"],
            "serial_1": sp["serial_m4_1"]["p"],
            "serial_2": sp["serial_m4_2"]["p"],
            "apen": sp["approx_entropy_m3"]["p"],
            "cusum_fwd": sp["cusum_forward"]["p"],
            "cusum_rev": sp["cusum_reverse"]["p"],
            "byte_chi2": sp["byte_uniformity_255dof"]["p"],
            "autocorr_bonf64": sp["autocorr_lags_1_64"]["p_bonf_64"],
            "interpulse_xor": sp["interpulse_xor"]["p"],
            "zlib_emp": comp_eval["zlib_ratio"]["p_lower_emp"],
            "bz2_emp": comp_eval["bz2_bwt_ratio"]["p_lower_emp"],
            "lzma_emp": comp_eval["lzma_ratio"]["p_lower_emp"],
            "zstd_emp": comp_eval["zstd_ratio"]["p_lower_emp"],
            "lz76_emp": comp_eval["lz76_norm_32kbits"]["p_lower_emp"],
        }
        min_test = min(p_map, key=lambda k: p_map[k])
        min_p = p_map[min_test]
        min_p_bonf = min(1.0, min_p * len(p_map))
        results[name] = {
            "nist_sp800_22_subset": sp,
            "compressibility": comp_eval,
            "raw_compressed_sizes": {k: comp[k] for k in ["zlib_bytes", "bz2_bwt_bytes", "lzma_bytes", "zstd_bytes", "lz76_phrases_32kbits"]},
            "n_tests_per_stream": len(p_map),
            "min_p_test": min_test,
            "min_p_raw": min_p,
            "min_p_bonferroni_per_stream": min_p_bonf,
            "no_rejection_bonf_0p05": bool(min_p_bonf >= 0.05),
        }
        print(
            f"[{name}] min_p={min_p:.4g} ({min_test}) | p_bonf={min_p_bonf:.4g} | "
            f"no_rej={min_p_bonf >= 0.05} | zlib={comp['zlib_bytes']}B | lz76={comp['lz76_norm_32kbits']:.5f}"
        )

    out = {
        "test": "Test 3: Statistical Randomness & Lossless Compressibility Audit of NIST Randomness Beacon v2.0",
        "dataset": "NIST Randomness Beacon v2.0 Chain 2",
        "pulse_range": [raw["startPulseIndex"], raw["endPulseIndex"]],
        "time_range": [raw["firstTimeStamp"], raw["lastTimeStamp"]],
        "n_pulses": len(pulses),
        "n_bits_per_stream": n_bytes * 8,
        "csprng_null_n": n_null,
        "csprng_null_min_emp_p": round(1.0 / (n_null + 1), 6),
        "csprng_null_compressibility": null_stats,
        "streams": results,
        "bernoulli_bit_bias_95_ci_local": {
            "clopper_pearson_95_ci": results["nist_localRandomValue_conditioned"]["nist_sp800_22_subset"]["clopper_pearson_95_ci"],
            "abs_bias_95_bound_iid_bernoulli": results["nist_localRandomValue_conditioned"]["nist_sp800_22_subset"]["clopper_pearson_95_abs_bias_bound"],
        },
        "runtime_sec": round(time.time() - t0, 2),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved Test 3 results -> {args.out} in {out['runtime_sec']}s")


if __name__ == "__main__":
    main()
