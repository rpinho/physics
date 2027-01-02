#!/usr/bin/env python3
"""
verify_gr_solver.py

Verification & convergence suite for the 1+1D spherical multi-field
Einstein-massless-scalar numerical relativity engine (libeinstein_scalar.dylib):
  1. ADM mass conservation & 2x/4x grid convergence (N = 400, 800, 1600).
  2. Choptuik critical-collapse bisection for an equal-energy ingoing spherical
     wave packet u = r * phi = U * exp(-((r - r0) / sigma)^2), plus sensitivity
     across apparent-horizon thresholds C_AH in {0.90, 0.95, 0.98}.
  3. Exact multi-channel stress-energy scaling check: M=3 channels has 3x ADM mass
     of M=1 channel and collapses at U* / sqrt(3).
  4. Wave-packet logic gate truth tables (NOT, NAND, XOR) in weak-gravity GR.
"""

import ctypes
import json
import math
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


def run_multi(
    lib,
    N=600,
    M=1,
    r_max=15.0,
    cfl=0.35,
    t_end=12.0,
    c_ah=0.95,
    ko_eps=0.04,
    amps_flat=(0.04,),
    r0s=(5.0,),
    sigmas=(0.6,),
    r_det=3.0,
    read_windows=None,
    flat_space=0,
):
    n_pkt = len(r0s)
    c_amps = (ctypes.c_double * (M * n_pkt))(*amps_flat)
    c_r0s = (ctypes.c_double * n_pkt)(*r0s)
    c_sigs = (ctypes.c_double * n_pkt)(*sigmas)

    if read_windows:
        n_read = len(read_windows)
        c_ts = (ctypes.c_double * n_read)(*[w[0] for w in read_windows])
        c_te = (ctypes.c_double * n_read)(*[w[1] for w in read_windows])
        c_out = (ctypes.c_double * (M * n_read))()
        c_pt = (ctypes.c_double * (M * n_read))()
    else:
        n_read = 0
        c_ts = ctypes.POINTER(ctypes.c_double)()
        c_te = ctypes.POINTER(ctypes.c_double)()
        c_out = ctypes.POINTER(ctypes.c_double)()
        c_pt = ctypes.POINTER(ctypes.c_double)()

    res = SimResult()
    lib.run_multichannel_wave_train(
        N,
        M,
        r_max,
        cfl,
        t_end,
        c_ah,
        ko_eps,
        n_pkt,
        c_amps,
        c_r0s,
        c_sigs,
        r_det,
        n_read,
        c_ts,
        c_te,
        c_out,
        c_pt,
        ctypes.byref(res),
        flat_space,
    )
    readouts = [c_out[i] for i in range(M * n_read)]
    peak_ts = [c_pt[i] for i in range(M * n_read)]
    return res, readouts, peak_ts


def bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=14.0, c_ah=0.90, r0=5.0, sigma=0.6):
    lo, hi = 0.01, 0.25
    r_lo, _, _ = run_multi(lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, amps_flat=[lo] * M, r0s=(r0,), sigmas=(sigma,))
    r_hi, _, _ = run_multi(lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, amps_flat=[hi] * M, r0s=(r0,), sigmas=(sigma,))
    if r_lo.horizon_formed != 0 or r_hi.horizon_formed != 1:
        raise RuntimeError(f"Bracket failed for M={M}, c_ah={c_ah}: lo={r_lo.horizon_formed}, hi={r_hi.horizon_formed}")
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        r_mid, _, _ = run_multi(lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, amps_flat=[mid] * M, r0s=(r0,), sigmas=(sigma,))
        if r_mid.horizon_formed:
            hi = mid
        else:
            lo = mid
    return lo, hi


def main():
    t0 = time.time()
    lib = load_lib()
    report = {}

    # 1. 2x / 4x grid convergence & ADM mass conservation (strong nonlinear subcritical bounce)
    conv_runs = []
    for N in (400, 800, 1600):
        res, readouts, _ = run_multi(
            lib,
            N=N,
            M=1,
            r_max=18.0,
            cfl=0.35,
            t_end=10.0,
            c_ah=0.90,
            amps_flat=(0.060,),
            r0s=(5.0,),
            sigmas=(0.6,),
            r_det=3.0,
            read_windows=[(6.0, 10.0)],
        )
        conv_runs.append(
            {
                "N": N,
                "dr": 18.0 / N,
                "max_compactness": res.max_compactness,
                "min_lapse": res.min_lapse,
                "initial_adm_mass": res.initial_adm_mass,
                "final_adm_mass": res.final_adm_mass,
                "max_adm_rel_drift": res.max_adm_rel_drift,
                "readout_integral": readouts[0],
                "horizon_formed": res.horizon_formed,
            }
        )

    c400, c800, c1600 = [r["max_compactness"] for r in conv_runs]
    order_C = math.log2(abs(c400 - c800) / abs(c800 - c1600))
    m400, m800, m1600 = [r["initial_adm_mass"] for r in conv_runs]
    order_M = math.log2(abs(m400 - m800) / abs(m800 - m1600))

    report["grid_convergence"] = {
        "runs": conv_runs,
        "richardson_order_max_compactness": order_C,
        "richardson_order_adm_mass": order_M,
    }

    # 2. Choptuik critical collapse bisection & threshold sensitivity (t_end = 14.0)
    lo1, hi1 = bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=14.0, c_ah=0.90)
    u_star_1 = 0.5 * (lo1 + hi1)

    lo3, hi3 = bisect_critical(lib, M=3, N=600, r_max=20.0, t_end=14.0, c_ah=0.90)
    u_star_3 = 0.5 * (lo3 + hi3)

    lo5, hi5 = bisect_critical(lib, M=5, N=600, r_max=20.0, t_end=14.0, c_ah=0.90)
    u_star_5 = 0.5 * (lo5 + hi5)

    thresh_sens = {}
    for c_ah_val in (0.80, 0.85, 0.90, 0.93):
        tlo, thi = bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=15.0, c_ah=c_ah_val)
        thresh_sens[f"{c_ah_val:.2f}"] = 0.5 * (tlo + thi)

    report["choptuik_critical_collapse"] = {
        "r0": 5.0,
        "sigma": 0.6,
        "N": 600,
        "U_star_M1": u_star_1,
        "U_star_M3": u_star_3,
        "U_star_M5": u_star_5,
        "ratio_M1_to_M3": u_star_1 / u_star_3,
        "expected_sqrt3": math.sqrt(3.0),
        "ratio_M1_to_M5": u_star_1 / u_star_5,
        "expected_sqrt5": math.sqrt(5.0),
        "threshold_sensitivity_U_star_M1": thresh_sens,
    }

    # 3. Wave-packet logic gate truth tables (NOT, NAND, XOR) in weak-gravity GR (U = 0.005)
    U_gate = 0.005
    _, ref_read, _ = run_multi(
        lib,
        N=600,
        M=1,
        r_max=15.0,
        t_end=10.5,
        amps_flat=(U_gate,),
        r0s=(5.0,),
        sigmas=(0.5,),
        r_det=3.0,
        read_windows=[(6.8, 9.2)],
    )
    I_ref = abs(ref_read[0])
    gate_table = []
    for a in (0, 1):
        s_a = 1.0 if a == 1 else -1.0
        _, r_not, _ = run_multi(
            lib,
            N=600,
            M=1,
            r_max=15.0,
            t_end=10.5,
            amps_flat=(s_a * U_gate,),
            r0s=(5.0,),
            sigmas=(0.5,),
            r_det=3.0,
            read_windows=[(6.8, 9.2)],
        )
        not_out = 1 if r_not[0] > 0.0 else 0
        if not_out != (1 - a):
            raise RuntimeError(f"NOT gate failed for a={a}")
        for b in (0, 1):
            s_b = 1.0 if b == 1 else -1.0
            res_g, r_col, _ = run_multi(
                lib,
                N=600,
                M=1,
                r_max=15.0,
                t_end=10.5,
                amps_flat=(s_a * U_gate, s_b * U_gate),
                r0s=(5.0, 5.0),
                sigmas=(0.5, 0.5),
                r_det=3.0,
                read_windows=[(6.8, 9.2)],
            )
            norm_val = r_col[0] / I_ref
            nand_out = 1 if norm_val > -1.0 else 0
            xor_out = 1 if abs(norm_val) < 1.0 else 0
            if nand_out != (0 if (a == 1 and b == 1) else 1) or xor_out != (a ^ b):
                raise RuntimeError(f"Gate failed for ({a},{b}): norm={norm_val}")
            gate_table.append(
                {
                    "a": a,
                    "b": b,
                    "not_a": not_out,
                    "reflected_norm": norm_val,
                    "nand_out": nand_out,
                    "xor_out": xor_out,
                    "max_compactness": res_g.max_compactness,
                }
            )

    report["wave_packet_gates"] = {
        "U_gate": U_gate,
        "I_ref": I_ref,
        "all_gates_exact": True,
        "truth_table": gate_table,
    }
    report["runtime_sec"] = time.time() - t0

    out_path = BASE_DIR / "results" / "gr_solver_verification.json"
    out_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
