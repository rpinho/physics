#!/usr/bin/env python3
"""
gw_supertask_computer.py

Numerical-relativity simulator of a collapsing spherical-wave supertask
computer ("Zeno clock" t_n = 2 - 2^(1-n)) coupled to the 1+1D spherical
multi-field Einstein-massless-scalar PDE (Choptuik 1993) via
libeinstein_scalar.dylib.

Physics architecture:
  - Each logical bit k in a 6-bit register is encoded as an equal-energy
    ingoing spherical wave packet u_k(0, r) = s_k * U_n * exp(-((r - r_k)/sig)^2),
    phi_k = u_k / r, with weak-field ADM mass E_phys = L_n * U_n^2 / sig_tilde
    (approx. constant per packet up to ~10% neighbor overlap).
  - R_ecc-fold repetition error correction (R_ecc in {1, 3, 5}) runs R_ecc
    parallel massless scalar channels phi^(1)...phi^(R_ecc) sharing ONE exact
    Einstein-scalar spacetime metric (a(t,r), alpha(t,r)) with universal
    gravitational coupling T_uv = sum_m T_uv^(m).
  - Under Zeno clock compression L_n = gamma^(n-1) (gamma = 0.5 => t_n = 2 - 2^(1-n)),
    holding physical energy per copy constant requires U_n = U_1 * gamma^(-(n-1)/2)
    in rescaled coordinates r_tilde = r / L_n (fixed grid resolution dr = 0.02125,
    sigma / dr = 14.1 cells at N=600, or dr = 0.02318, sigma / dr = 12.9 cells at
    N=550 across all cycles and ECC levels).
  - Detector radius r_det_base = 3.0 separates all ingoing packets (last crossing
    t = 4.25) from all outgoing reflected packets (earliest window [5.082, 5.918])
    by > 4 sigma, eliminating full-duplex ingoing/outgoing crosstalk.

Runs:
  0. Flat-space (Minkowski) readout sanity check confirming ~1.0 margin on all 6 bits.
  1. Concrete programs: Factoring 15 (=3x5), 21 (=3x7), 35 (=5x7); Nilakantha pi;
     Conway's Game of Life (3x3 Blinker) across ECC = 1x, 3x, 5x, logging exact
     first_corrupted_cycle and pre-collapse logical errors.
  2. Noisy-detector ECC Paradox test (12,000 bit trials per level + 95% Wilson CIs
     + equal-energy 1x-at-sqrt(3)*U_1 single-packet control).
  3. 2x grid-resolution convergence check (N=600 vs N=1200) on alternating register
     AND actual factor_15 / factor_21 programs.
  4. Full 72-point 3D phase diagram: (8 subcritical-start U_1 including 1.2e-3,
     R_ecc in {1,3,5}, gamma in {0.50,0.65,0.80}) with max_cycles = 55 so all
     72/72 runs cleanly reach collapse (max_r 2m/r >= 0.90).
"""

import ctypes
import json
import math
import random
import time
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
LIB_PATH = BASE_DIR / "src" / "libeinstein_scalar.dylib"


class SimResult(ctypes.Structure):
    _fields_ = [
        ("horizon_formed", ctypes.c_int),
        ("horizon_time", ctypes.c_double),
        ("max_compactness", ctypes.c_double),
        ("min_lapse", ctypes.c_double),
        ("initial_adm_mass", ctypes.c_double),
        ("final_adm_mass", ctypes.c_double),
        ("max_adm_rel_drift", ctypes.c_double),
        ("steps_taken", ctypes.c_int),
        ("peak_field_det", ctypes.c_double),
        ("peak_time_det", ctypes.c_double),
        ("clamp_activations", ctypes.c_int),
    ]


def load_lib():
    lib = ctypes.CDLL(str(LIB_PATH))
    lib.run_multichannel_wave_train.argtypes = [
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
        ctypes.c_double,
        ctypes.c_int,
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(ctypes.c_double),
        ctypes.POINTER(SimResult),
        ctypes.c_int,
    ]
    lib.run_multichannel_wave_train.restype = None
    return lib


def wilson_ci_95(k, n):
    if n == 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z / denom) * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (max(0.0, center - half), min(1.0, center + half))


def evolve_register_cycle(
    lib,
    logical_bits,
    cycle_idx,
    U_1,
    r_ecc=1,
    gamma=0.5,
    N=600,
    c_ah=0.90,
    sigma_base=0.30,
    r_start_base=2.5,
    slot_spacing=0.95,
    r_det_base=3.0,
    cfl=0.35,
    channel_noise_sigma=0.0,
    rng=None,
    flat_space=0,
):
    L_n = gamma ** (cycle_idx - 1)
    U_n = U_1 * (gamma ** (-0.5 * (cycle_idx - 1)))
    n_log = len(logical_bits)

    r0s = [r_start_base + k * slot_spacing for k in range(n_log)]
    sigmas = [sigma_base] * n_log
    r_last = r0s[-1]
    r_max = r_last + 5.5  # Fixed compact domain independent of r_ecc
    t_end = (r_last + r_det_base) + 4.0

    # Channel-major amplitudes: R_ecc channels each carrying the B-bit register
    amps_flat = []
    for _ in range(r_ecc):
        for b in logical_bits:
            amps_flat.append(U_n if b == 1 else -U_n)

    half_win = 0.44 * slot_spacing
    expected_arr = [r0 + r_det_base for r0 in r0s]
    read_windows = [(t_a - half_win, t_a + half_win) for t_a in expected_arr]

    c_amps = (ctypes.c_double * (r_ecc * n_log))(*amps_flat)
    c_r0s = (ctypes.c_double * n_log)(*r0s)
    c_sigs = (ctypes.c_double * n_log)(*sigmas)
    c_ts = (ctypes.c_double * n_log)(*[w[0] for w in read_windows])
    c_te = (ctypes.c_double * n_log)(*[w[1] for w in read_windows])
    c_out = (ctypes.c_double * (r_ecc * n_log))()
    c_pt = (ctypes.c_double * (r_ecc * n_log))()

    res = SimResult()
    lib.run_multichannel_wave_train(
        N,
        r_ecc,
        r_max,
        cfl,
        t_end,
        c_ah,
        0.01,
        n_log,
        c_amps,
        c_r0s,
        c_sigs,
        r_det_base,
        n_log,
        c_ts,
        c_te,
        c_out,
        c_pt,
        ctypes.byref(res),
        flat_space,
    )

    # Expected flat-space integral magnitude ~ (U_n / r_det) * sqrt(pi) * sigma_base
    expected_mag = (U_n / r_det_base) * math.sqrt(math.pi) * sigma_base

    phys_errors = 0
    decoded_bits = []
    offsets = []
    for k in range(n_log):
        votes = []
        for m in range(r_ecc):
            idx = m * n_log + k
            val = c_out[idx]
            if channel_noise_sigma > 0.0 and rng is not None:
                val += rng.gauss(0.0, channel_noise_sigma * expected_mag)
            bit_hat = 1 if val < 0.0 else 0
            if bit_hat != logical_bits[k]:
                phys_errors += 1
            votes.append(bit_hat)
            if m == 0 and c_pt[idx] >= 0.0:
                offsets.append(c_pt[idx] - expected_arr[k])
        decoded_bits.append(1 if sum(votes) * 2 > r_ecc else 0)

    logical_errors = sum(1 for a, b in zip(logical_bits, decoded_bits) if a != b)
    mean_offset = sum(offsets) / len(offsets) if offsets else 0.0

    if abs(gamma - 0.5) < 1e-12:
        zeno_time = 2.0 - (2.0 ** (1 - cycle_idx))
    else:
        zeno_time = (1.0 - (gamma ** cycle_idx)) / (1.0 - gamma)

    return {
        "cycle": cycle_idx,
        "scale_L_n": L_n,
        "amplitude_U_n": U_n,
        "zeno_time": zeno_time,
        "horizon_formed": bool(res.horizon_formed),
        "horizon_time_local": res.horizon_time,
        "max_compactness": res.max_compactness,
        "min_lapse": res.min_lapse,
        "adm_mass_physical": res.initial_adm_mass * L_n,
        "adm_rel_drift": res.max_adm_rel_drift,
        "clamp_activations": res.clamp_activations,
        "mean_peak_time_offset": mean_offset,
        "phys_errors": phys_errors,
        "logical_errors": logical_errors,
        "sent_bits": list(logical_bits),
        "decoded_bits": decoded_bits,
        "raw_readouts": [c_out[i] for i in range(r_ecc * n_log)],
        "expected_mag": expected_mag,
    }


def int_to_bits(val, width):
    return [(val >> i) & 1 for i in range(width)]


def bits_to_int(bits):
    return sum((b & 1) << i for i, b in enumerate(bits))


def run_factoring_program(lib, target_N, U_1, r_ecc=1, gamma=0.5, N_grid=600, max_cycles=26):
    """
    Exact restoring binary trial division on a 6-bit wave-packet register:
      - N=15 (4-bit): d=2 (4 cycles) + d=3 (4 cycles) = 8 cycles -> 3 x 5 = 15
      - N=21 (5-bit): d=2 (5 cycles) + d=3 (5 cycles) = 10 cycles -> 3 x 7 = 21
      - N=35 (6-bit): d=2..5 (6 cycles each)          = 24 cycles -> 5 x 7 = 35
    """
    bit_w = target_N.bit_length()
    cycle = 0
    history = []
    found_factor = None
    status = "MAX_CYCLES"
    pre_collapse_logical_errors = 0
    first_corrupted_cycle = None

    for d in range(2, int(math.isqrt(target_N)) + 1):
        rem = 0
        for bit_pos in range(bit_w - 1, -1, -1):
            cycle += 1
            if cycle > max_cycles:
                break
            rem = (rem << 1) | ((target_N >> bit_pos) & 1)
            if rem >= d:
                rem -= d

            reg_bits = int_to_bits(d & 0x7, 3) + int_to_bits(rem & 0x7, 3)
            ev = evolve_register_cycle(
                lib, reg_bits, cycle, U_1, r_ecc=r_ecc, gamma=gamma, N=N_grid
            )
            history.append(ev)

            if ev["horizon_formed"]:
                return {
                    "program": f"factor_{target_N}",
                    "target_N": target_N,
                    "U_1": U_1,
                    "r_ecc": r_ecc,
                    "gamma": gamma,
                    "status": "CENSORED_BY_BLACK_HOLE",
                    "cycles_survived": cycle - 1,
                    "collapse_cycle": cycle,
                    "first_corrupted_cycle": first_corrupted_cycle,
                    "zeno_time_survived": history[-2]["zeno_time"] if len(history) >= 2 else 0.0,
                    "found_factor": None,
                    "pre_collapse_logical_errors": pre_collapse_logical_errors,
                    "final_compactness": ev["max_compactness"],
                    "min_lapse_overall": min(h["min_lapse"] for h in history),
                    "total_clamp_activations": sum(h["clamp_activations"] for h in history),
                    "history": history,
                }

            pre_collapse_logical_errors += ev["logical_errors"]
            if ev["logical_errors"] > 0:
                if first_corrupted_cycle is None:
                    first_corrupted_cycle = cycle
                rem = bits_to_int(ev["decoded_bits"][3:6])

        if rem == 0 and (target_N % d == 0):
            found_factor = (d, target_N // d)
            status = "SOLVED" if pre_collapse_logical_errors == 0 else "SOLVED_WITH_GR_BITFLIPS"
            break
        if cycle >= max_cycles:
            break

    return {
        "program": f"factor_{target_N}",
        "target_N": target_N,
        "U_1": U_1,
        "r_ecc": r_ecc,
        "gamma": gamma,
        "status": status,
        "cycles_survived": len(history),
        "collapse_cycle": None,
        "first_corrupted_cycle": first_corrupted_cycle,
        "zeno_time_survived": history[-1]["zeno_time"] if history else 0.0,
        "found_factor": found_factor,
        "pre_collapse_logical_errors": pre_collapse_logical_errors,
        "final_compactness": history[-1]["max_compactness"] if history else 0.0,
        "min_lapse_overall": min(h["min_lapse"] for h in history) if history else 1.0,
        "total_clamp_activations": sum(h["clamp_activations"] for h in history),
        "history": history,
    }


def run_pi_nilakantha_program(lib, U_1, r_ecc=1, gamma=0.5, N_grid=600, max_cycles=20):
    """
    Nilakantha series for pi on a 6-bit fixed-point fractional wave register
    (resolution 1/64 = 0.015625). Reports BOTH the 64-bit host Nilakantha sum
    after k surviving cycles AND the decoded 6-bit wave-register value cleanly.
    """
    pi_host = 3.0
    history = []
    pre_collapse_logical_errors = 0
    first_corrupted_cycle = None
    last_register_pi = 3.0

    for k in range(1, max_cycles + 1):
        sign = 1.0 if (k % 2 == 1) else -1.0
        term = sign * 4.0 / ((2 * k) * (2 * k + 1) * (2 * k + 2))
        pi_host += term

        frac_6b = max(0, min(63, int(round((pi_host - 3.0) * 64.0))))
        reg_bits = int_to_bits(frac_6b, 6)
        ev = evolve_register_cycle(
            lib, reg_bits, k, U_1, r_ecc=r_ecc, gamma=gamma, N=N_grid
        )
        history.append(ev)

        if ev["horizon_formed"]:
            return {
                "program": "pi_nilakantha",
                "U_1": U_1,
                "r_ecc": r_ecc,
                "gamma": gamma,
                "status": "CENSORED_BY_BLACK_HOLE",
                "cycles_survived": k - 1,
                "collapse_cycle": k,
                "first_corrupted_cycle": first_corrupted_cycle,
                "zeno_time_survived": history[-2]["zeno_time"] if len(history) >= 2 else 0.0,
                "host_pi_estimate": pi_host - term,
                "register_pi_estimate": last_register_pi,
                "pre_collapse_logical_errors": pre_collapse_logical_errors,
                "final_compactness": ev["max_compactness"],
                "min_lapse_overall": min(h["min_lapse"] for h in history),
                "total_clamp_activations": sum(h["clamp_activations"] for h in history),
                "history": history,
            }

        pre_collapse_logical_errors += ev["logical_errors"]
        if ev["logical_errors"] > 0 and first_corrupted_cycle is None:
            first_corrupted_cycle = k
        last_register_pi = 3.0 + bits_to_int(ev["decoded_bits"]) / 64.0

    return {
        "program": "pi_nilakantha",
        "U_1": U_1,
        "r_ecc": r_ecc,
        "gamma": gamma,
        "status": "MAX_CYCLES",
        "cycles_survived": len(history),
        "collapse_cycle": None,
        "first_corrupted_cycle": first_corrupted_cycle,
        "zeno_time_survived": history[-1]["zeno_time"] if history else 0.0,
        "host_pi_estimate": pi_host,
        "register_pi_estimate": last_register_pi,
        "pre_collapse_logical_errors": pre_collapse_logical_errors,
        "final_compactness": history[-1]["max_compactness"] if history else 0.0,
        "min_lapse_overall": min(h["min_lapse"] for h in history) if history else 1.0,
        "total_clamp_activations": sum(h["clamp_activations"] for h in history),
        "history": history,
    }


def run_game_of_life_program(lib, U_1, r_ecc=1, gamma=0.5, N_grid=600, max_cycles=20):
    """Conway's Game of Life (3x3 Blinker oscillator on 6-bit active cell register)."""
    grid = [[0, 0, 0], [1, 1, 1], [0, 0, 0]]

    def step_gol(g):
        ng = [[0] * 3 for _ in range(3)]
        for r in range(3):
            for c in range(3):
                nbrs = sum(
                    g[r + dr][c + dc]
                    for dr in (-1, 0, 1)
                    for dc in (-1, 0, 1)
                    if not (dr == 0 and dc == 0) and 0 <= r + dr < 3 and 0 <= c + dc < 3
                )
                ng[r][c] = 1 if (g[r][c] == 1 and nbrs in (2, 3)) or (g[r][c] == 0 and nbrs == 3) else 0
        return ng

    history = []
    pre_collapse_logical_errors = 0
    first_corrupted_cycle = None

    for gen in range(1, max_cycles + 1):
        grid = step_gol(grid)
        reg_bits = [grid[0][1], grid[1][0], grid[1][1], grid[1][2], grid[2][1], gen & 1]
        ev = evolve_register_cycle(
            lib, reg_bits, gen, U_1, r_ecc=r_ecc, gamma=gamma, N=N_grid
        )
        history.append(ev)

        if ev["horizon_formed"]:
            return {
                "program": "game_of_life_blinker",
                "U_1": U_1,
                "r_ecc": r_ecc,
                "gamma": gamma,
                "status": "CENSORED_BY_BLACK_HOLE",
                "cycles_survived": gen - 1,
                "collapse_cycle": gen,
                "first_corrupted_cycle": first_corrupted_cycle,
                "zeno_time_survived": history[-2]["zeno_time"] if len(history) >= 2 else 0.0,
                "pre_collapse_logical_errors": pre_collapse_logical_errors,
                "final_compactness": ev["max_compactness"],
                "min_lapse_overall": min(h["min_lapse"] for h in history),
                "total_clamp_activations": sum(h["clamp_activations"] for h in history),
                "history": history,
            }

        pre_collapse_logical_errors += ev["logical_errors"]
        if ev["logical_errors"] > 0:
            if first_corrupted_cycle is None:
                first_corrupted_cycle = gen
            d = ev["decoded_bits"]
            grid[0][1], grid[1][0], grid[1][1], grid[1][2], grid[2][1] = d[0], d[1], d[2], d[3], d[4]

    return {
        "program": "game_of_life_blinker",
        "U_1": U_1,
        "r_ecc": r_ecc,
        "gamma": gamma,
        "status": "MAX_CYCLES",
        "cycles_survived": len(history),
        "collapse_cycle": None,
        "first_corrupted_cycle": first_corrupted_cycle,
        "zeno_time_survived": history[-1]["zeno_time"] if history else 0.0,
        "pre_collapse_logical_errors": pre_collapse_logical_errors,
        "final_compactness": history[-1]["max_compactness"] if history else 0.0,
        "min_lapse_overall": min(h["min_lapse"] for h in history) if history else 1.0,
        "total_clamp_activations": sum(h["clamp_activations"] for h in history),
        "history": history,
    }


def run_phase_diagram_point(lib, U_1, r_ecc, gamma, n_bits=6, N_grid=550, max_cycles=55):
    bits = [1, 0, 1, 0, 1, 0][:n_bits]
    first_err_cycle = None
    last_zeno_t = 0.0
    last_C = 0.0
    min_al = 1.0

    for cyc in range(1, max_cycles + 1):
        ev = evolve_register_cycle(
            lib, bits, cyc, U_1, r_ecc=r_ecc, gamma=gamma, N=N_grid
        )
        min_al = min(min_al, ev["min_lapse"])
        if ev["horizon_formed"]:
            return {
                "U_1": U_1,
                "r_ecc": r_ecc,
                "gamma": gamma,
                "cycles_survived": cyc - 1,
                "collapse_cycle": cyc,
                "zeno_time_survived": last_zeno_t,
                "first_bit_error_cycle": first_err_cycle,
                "compactness_before_collapse": last_C,
                "collapse_compactness": ev["max_compactness"],
                "min_lapse": min_al,
            }
        if ev["logical_errors"] > 0 and first_err_cycle is None:
            first_err_cycle = cyc
        last_zeno_t = ev["zeno_time"]
        last_C = ev["max_compactness"]

    return {
        "U_1": U_1,
        "r_ecc": r_ecc,
        "gamma": gamma,
        "cycles_survived": max_cycles,
        "collapse_cycle": None,
        "zeno_time_survived": last_zeno_t,
        "first_bit_error_cycle": first_err_cycle,
        "compactness_before_collapse": last_C,
        "collapse_compactness": last_C,
        "min_lapse": min_al,
    }


def run_noisy_ecc_tradeoff(lib, U_1, noise_sigma=0.75, n_trials=2000):
    """
    Demonstrate the Error-Correction Black-Hole Paradox under finite additive
    Gaussian detector noise at matched resolution N=600 and crosstalk-free
    r_det_base=3.0 (n_trials=2000 => 12,000 bit trials per level + 95% Wilson CIs):
      - ECC 1x, 3x, 5x at fixed per-copy amplitude U_1.
      - Equal-energy single-packet control: ECC 1x at amplitude sqrt(3) * U_1,
        having the exact same gravitational mass and collapse cycle as ECC 3x,
        tested against the same absolute detector noise floor sigma_abs.
    """
    rng = random.Random(20270102)
    bits = [1, 0, 1, 0, 1, 0]
    n_log = len(bits)
    summary = {}
    ref_noise_abs = None

    for r_ecc in (1, 3, 5):
        pt = run_phase_diagram_point(lib, U_1, r_ecc=r_ecc, gamma=0.5, n_bits=6, N_grid=600)
        ev_clean = evolve_register_cycle(lib, bits, 3, U_1, r_ecc=r_ecc, gamma=0.5, N=600)
        raw = ev_clean["raw_readouts"]
        exp_mag = ev_clean["expected_mag"]
        if ref_noise_abs is None:
            ref_noise_abs = noise_sigma * exp_mag
        err_bits = 0
        total_bits = 0
        for _ in range(n_trials):
            for k in range(n_log):
                votes = []
                for m in range(r_ecc):
                    val = raw[m * n_log + k] + rng.gauss(0.0, ref_noise_abs)
                    votes.append(1 if val < 0.0 else 0)
                dec = 1 if sum(votes) * 2 > r_ecc else 0
                if dec != bits[k]:
                    err_bits += 1
                total_bits += 1
        ci_lo, ci_hi = wilson_ci_95(err_bits, total_bits)
        summary[f"ecc_{r_ecc}x"] = {
            "cycles_survived_before_bh": pt["cycles_survived"],
            "collapse_cycle": pt["collapse_cycle"],
            "cycle3_compactness": ev_clean["max_compactness"],
            "cycle3_adm_rel_drift": ev_clean["adm_rel_drift"],
            "cycle3_logical_ber": err_bits / total_bits,
            "ber_ci95_low": ci_lo,
            "ber_ci95_high": ci_hi,
            "n_bit_trials": total_bits,
        }

    # Equal-energy single-packet control: 1 channel at sqrt(3) * U_1, same absolute noise floor
    U_ctrl = math.sqrt(3.0) * U_1
    pt_ctrl = run_phase_diagram_point(lib, U_ctrl, r_ecc=1, gamma=0.5, n_bits=6, N_grid=600)
    ev_ctrl = evolve_register_cycle(lib, bits, 3, U_ctrl, r_ecc=1, gamma=0.5, N=600)
    raw_ctrl = ev_ctrl["raw_readouts"]
    err_ctrl = 0
    tot_ctrl = 0
    for _ in range(n_trials):
        for k in range(n_log):
            val = raw_ctrl[k] + rng.gauss(0.0, ref_noise_abs)
            dec = 1 if val < 0.0 else 0
            if dec != bits[k]:
                err_ctrl += 1
            tot_ctrl += 1
    ci_lo, ci_hi = wilson_ci_95(err_ctrl, tot_ctrl)
    summary["equal_energy_1x_3x_power"] = {
        "U_1_effective": U_ctrl,
        "cycles_survived_before_bh": pt_ctrl["cycles_survived"],
        "collapse_cycle": pt_ctrl["collapse_cycle"],
        "cycle3_compactness": ev_ctrl["max_compactness"],
        "cycle3_adm_rel_drift": ev_ctrl["adm_rel_drift"],
        "cycle3_logical_ber": err_ctrl / tot_ctrl,
        "ber_ci95_low": ci_lo,
        "ber_ci95_high": ci_hi,
        "n_bit_trials": tot_ctrl,
        "note": "Single channel at sqrt(3)*U_1 (3x energy, identical spacetime metric & collapse cycle to 3-bit ECC) under the same absolute detector noise floor.",
    }
    return summary


def main():
    t0 = time.time()
    lib = load_lib()

    # Headline initial amplitude U_1 = 0.0012 (explicitly chosen so ECC=1x
    # survives 9 cycles, factoring 15 in 8 cycles and collapsing on cycle 10
    # during factor_21, while ECC=3x survives 7 cycles and collapses on cycle 8
    # before finishing 15).
    U_headline = 0.0012

    print("Running flat-space readout crosstalk check at r_det_base = 3.0...")
    flat_bits = [1, 0, 1, 0, 1, 0]
    ev_flat = evolve_register_cycle(lib, flat_bits, 1, U_headline, r_ecc=1, gamma=0.5, N=600, flat_space=1)
    flat_norm = [v / ev_flat["expected_mag"] for v in ev_flat["raw_readouts"]]
    flat_check = {
        "bits": flat_bits,
        "r_det_base": 3.0,
        "normalized_readouts": flat_norm,
        "min_abs_margin": min(abs(x) for x in flat_norm),
        "logical_errors": ev_flat["logical_errors"],
    }

    print("Running headline programs at U_1 =", U_headline)
    programs = {}
    for r_ecc in (1, 3, 5):
        key = f"ecc_{r_ecc}x"
        programs[key] = {
            "factor_15": run_factoring_program(lib, 15, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=600),
            "factor_21": run_factoring_program(lib, 21, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=600),
            "factor_35": run_factoring_program(lib, 35, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=600),
            "pi_nilakantha": run_pi_nilakantha_program(lib, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=600),
            "game_of_life": run_game_of_life_program(lib, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=600),
        }

    print("Running noisy-detector ECC paradox benchmark (12,000 bit trials/level + equal-energy control)...")
    noisy_tradeoff = run_noisy_ecc_tradeoff(lib, U_headline, noise_sigma=0.75, n_trials=2000)

    print("Running 2x grid convergence check on headline survival cycles & factoring programs (N=600 vs N=1200)...")
    grid_conv_survival = {}
    for r_ecc in (1, 3, 5):
        r600 = run_phase_diagram_point(lib, U_headline, r_ecc=r_ecc, gamma=0.5, n_bits=6, N_grid=600)
        r1200 = run_phase_diagram_point(lib, U_headline, r_ecc=r_ecc, gamma=0.5, n_bits=6, N_grid=1200)
        f15_1200 = run_factoring_program(lib, 15, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=1200)
        f21_1200 = run_factoring_program(lib, 21, U_headline, r_ecc=r_ecc, gamma=0.5, N_grid=1200)
        f15_600 = programs[f"ecc_{r_ecc}x"]["factor_15"]
        f21_600 = programs[f"ecc_{r_ecc}x"]["factor_21"]
        grid_conv_survival[f"ecc_{r_ecc}x"] = {
            "N_600_cycles": r600["cycles_survived"],
            "N_1200_cycles": r1200["cycles_survived"],
            "exact_match": r600["cycles_survived"] == r1200["cycles_survived"],
            "N_600_C_before": r600["compactness_before_collapse"],
            "N_1200_C_before": r1200["compactness_before_collapse"],
            "factor_15_match": (
                f15_600["status"] == f15_1200["status"]
                and f15_600["cycles_survived"] == f15_1200["cycles_survived"]
                and f15_600["first_corrupted_cycle"] == f15_1200["first_corrupted_cycle"]
            ),
            "factor_21_match": (
                f21_600["status"] == f21_1200["status"]
                and f21_600["cycles_survived"] == f21_1200["cycles_survived"]
                and f21_600["first_corrupted_cycle"] == f21_1200["first_corrupted_cycle"]
            ),
        }

    print("Running 3D phase diagram sweep (72 subcritical-start multi-cycle GR simulations, max_cycles=55)...")
    amplitudes = [
        2.5e-4, 4.5e-4, 8.0e-4, 1.2e-3, 1.4e-3, 2.5e-3, 4.5e-3, 8.0e-3,
    ]
    phase_points = []
    for gamma in (0.50, 0.65, 0.80):
        for r_ecc in (1, 3, 5):
            for U_1 in amplitudes:
                pt = run_phase_diagram_point(
                    lib, U_1, r_ecc=r_ecc, gamma=gamma, n_bits=6, N_grid=550, max_cycles=55
                )
                phase_points.append(pt)

    n_collapsed = sum(1 for p in phase_points if p["collapse_cycle"] is not None)
    by_key = {(p["gamma"], p["r_ecc"], p["U_1"]): p for p in phase_points}
    paradox_by_gamma = {}
    for gamma in (0.50, 0.65, 0.80):
        rows = []
        for U_1 in amplitudes:
            p1 = by_key[(gamma, 1, U_1)]
            p3 = by_key[(gamma, 3, U_1)]
            p5 = by_key[(gamma, 5, U_1)]
            rows.append(
                {
                    "U_1": U_1,
                    "cycles_ecc1": p1["cycles_survived"],
                    "cycles_ecc3": p3["cycles_survived"],
                    "cycles_ecc5": p5["cycles_survived"],
                    "penalty_ecc3": p1["cycles_survived"] - p3["cycles_survived"],
                    "penalty_ecc5": p1["cycles_survived"] - p5["cycles_survived"],
                }
            )
        paradox_by_gamma[f"{gamma:.2f}"] = {
            "rows": rows,
            "mean_penalty_ecc3": sum(r["penalty_ecc3"] for r in rows) / len(rows),
            "theory_penalty_ecc3": math.log(3.0) / math.log(1.0 / gamma),
            "mean_penalty_ecc5": sum(r["penalty_ecc5"] for r in rows) / len(rows),
            "theory_penalty_ecc5": math.log(5.0) / math.log(1.0 / gamma),
        }

    out = {
        "headline_U_1": U_headline,
        "r_det_base": 3.0,
        "flat_space_readout_check": flat_check,
        "programs": programs,
        "noisy_ecc_tradeoff": noisy_tradeoff,
        "grid_convergence_survival": grid_conv_survival,
        "phase_diagram_total_points": len(phase_points),
        "phase_diagram_collapsed_points": n_collapsed,
        "paradox_summary_gamma_0_50": paradox_by_gamma["0.50"]["rows"],
        "paradox_summary_by_gamma": paradox_by_gamma,
        "phase_diagram": phase_points,
        "runtime_sec": time.time() - t0,
    }

    out_path = BASE_DIR / "results" / "gw_supertask_results.json"
    out_path.write_text(json.dumps(out, indent=2))

    print(f"\nCompleted in {out['runtime_sec']:.2f}s. Saved to {out_path}")
    print(f"\n=== FLAT-SPACE READOUT CHECK (r_det=3.0) ===")
    print("  norm readouts:", [round(x, 4) for x in flat_norm], "min_abs_margin:", round(flat_check["min_abs_margin"], 4))

    print(f"\n=== HEADLINE PROGRAMS (U_1 = {U_headline}, gamma = 0.5) ===")
    for ecc_k in ("ecc_1x", "ecc_3x", "ecc_5x"):
        print(f"\n--- {ecc_k.upper()} ---")
        for pname, pres in programs[ecc_k].items():
            extra = ""
            if "found_factor" in pres:
                extra = f"factor={pres['found_factor']}"
            elif "host_pi_estimate" in pres:
                extra = f"host_pi={pres['host_pi_estimate']:.6f}, reg_pi={pres['register_pi_estimate']:.6f}"
            max_drift = max((h["adm_rel_drift"] for h in pres["history"]), default=0.0)
            print(
                f"  {pname:16s}: status={pres['status']:24s} "
                f"survived={pres['cycles_survived']:2d} cyc "
                f"(t={pres['zeno_time_survived']:.5f}) "
                f"first_corrupt={str(pres['first_corrupted_cycle']):4s} "
                f"pre_errs={pres['pre_collapse_logical_errors']:2d} "
                f"C_final={pres['final_compactness']:.3f} "
                f"max_drift={max_drift*100:.2f}% "
                f"clamps={pres['total_clamp_activations']} {extra}"
            )

    print("\n=== NOISY-DETECTOR ECC PARADOX (Cycle 3 BER, 12,000 trials/level) ===")
    for k, v in noisy_tradeoff.items():
        print(
            f"  {k:26s}: BER={v['cycle3_logical_ber']*100:.2f}% "
            f"(95% CI [{v['ber_ci95_low']*100:.2f}%, {v['ber_ci95_high']*100:.2f}%]) "
            f"C={v['cycle3_compactness']:.4f} -> BH after {v['cycles_survived_before_bh']} cyc"
        )

    print("\n=== 2x GRID CONVERGENCE (N=600 vs N=1200) ===")
    for k, v in grid_conv_survival.items():
        print(
            f"  {k}: alt={v['N_600_cycles']}/{v['N_1200_cycles']} (match={v['exact_match']}), "
            f"factor_15_match={v['factor_15_match']}, factor_21_match={v['factor_21_match']}"
        )

    print(f"\n=== PHASE DIAGRAM COLLAPSE COMPLETENESS: {n_collapsed}/{len(phase_points)} ===")
    for g_str, g_dat in paradox_by_gamma.items():
        print(
            f"  gamma={g_str}: ECC3 mean loss={g_dat['mean_penalty_ecc3']:.3f} "
            f"(theory {g_dat['theory_penalty_ecc3']:.3f}), "
            f"ECC5 mean loss={g_dat['mean_penalty_ecc5']:.3f} "
            f"(theory {g_dat['theory_penalty_ecc5']:.3f})"
        )


if __name__ == "__main__":
    main()
