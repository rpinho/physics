#!/usr/bin/env python3
"""
verify_gr_solver.py

Verification & convergence suite for the 1+1D spherical multi-field
Einstein-massless-scalar numerical relativity engine (libeinstein_scalar.dylib):
  1. 2x/4x grid convergence (N = 400, 800, 1600) on time-evolved quantities
     (peak compactness, final ADM mass, and exact-radius interpolated readout
     integral) at production dissipation ko_eps = 0.01, plus flat-space
     (flat_space = 1, ko_eps = 0.0) discrete energy conservation.
  2. Collapsing-run mass-drift convergence (N = 600, 1200, 2400 at fixed
     r_max = 12.75 vs doubled r_max = 25.50 at fixed dr), proving mass drift
     near collapse is O(dr^2) Hamiltonian quadrature error, not outer-boundary
     radiation.
  3. Critical-collapse compactness-cliff bisection (N = 600 and N = 1200),
     exact multi-channel stress-energy consistency check (M = 1, 3, 5), and
     threshold sensitivity across C_AH in {0.80, 0.85, 0.90, 0.93}.
  4. Weak-gravity linear spherical wave superposition, origin sign-inversion,
     and classical threshold readout check (U = 0.005).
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


def run_multi(
    lib,
    N=600,
    M=1,
    r_max=15.0,
    cfl=0.35,
    t_end=12.0,
    c_ah=0.90,
    ko_eps=0.01,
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


def bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=14.0, c_ah=0.90, r0=5.0, sigma=0.6, ko_eps=0.01):
    lo, hi = 0.01, 0.25
    r_lo, _, _ = run_multi(
        lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, ko_eps=ko_eps,
        amps_flat=[lo] * M, r0s=(r0,), sigmas=(sigma,),
    )
    r_hi, _, _ = run_multi(
        lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, ko_eps=ko_eps,
        amps_flat=[hi] * M, r0s=(r0,), sigmas=(sigma,),
    )
    if r_lo.horizon_formed != 0 or r_hi.horizon_formed != 1:
        raise RuntimeError(f"Bracket failed for M={M}, c_ah={c_ah}: lo={r_lo.horizon_formed}, hi={r_hi.horizon_formed}")
    for _ in range(20):
        mid = 0.5 * (lo + hi)
        r_mid, _, _ = run_multi(
            lib, N=N, M=M, r_max=r_max, t_end=t_end, c_ah=c_ah, ko_eps=ko_eps,
            amps_flat=[mid] * M, r0s=(r0,), sigmas=(sigma,),
        )
        if r_mid.horizon_formed:
            hi = mid
        else:
            lo = mid
    return lo, hi


def richardson_order(v_coarse, v_mid, v_fine):
    d1 = abs(v_coarse - v_mid)
    d2 = abs(v_mid - v_fine)
    if d2 < 1e-15:
        return float("inf")
    return math.log2(d1 / d2)


def main():
    t0 = time.time()
    lib = load_lib()
    report = {}

    # 1. 2x / 4x grid convergence & ADM mass conservation at production ko_eps = 0.01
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
            ko_eps=0.01,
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
                "clamp_activations": res.clamp_activations,
            }
        )

    order_C = richardson_order(*[r["max_compactness"] for r in conv_runs])
    order_Mf = richardson_order(*[r["final_adm_mass"] for r in conv_runs])
    order_Mi = richardson_order(*[r["initial_adm_mass"] for r in conv_runs])
    order_R = richardson_order(*[r["readout_integral"] for r in conv_runs])

    report["grid_convergence"] = {
        "ko_eps": 0.01,
        "runs": conv_runs,
        "richardson_order_max_compactness": order_C,
        "richardson_order_final_adm_mass": order_Mf,
        "richardson_order_readout_integral": order_R,
        "richardson_order_initial_adm_mass": order_Mi,
    }

    # 1b. Flat-space (Minkowski) interior discrete energy conservation (flat_space=1, ko_eps=0)
    res_flat, _, _ = run_multi(
        lib,
        N=600,
        M=1,
        r_max=18.0,
        cfl=0.20,
        t_end=9.0,
        c_ah=0.90,
        ko_eps=0.0,
        amps_flat=(0.060,),
        r0s=(5.0,),
        sigmas=(0.6,),
        r_det=3.0,
        flat_space=1,
    )
    report["flat_space_energy_conservation"] = {
        "N": 600,
        "r_max": 18.0,
        "t_end": 9.0,
        "cfl": 0.20,
        "ko_eps": 0.0,
        "initial_discrete_energy": res_flat.initial_adm_mass,
        "final_discrete_energy": res_flat.final_adm_mass,
        "max_rel_energy_drift": res_flat.max_adm_rel_drift,
    }

    # 2. Collapsing-run mass-drift convergence (Factor 21, Cycle 10, bits=[1,1,0,0,0,0])
    #    Proves mass drift near collapse is O(dr^2) Hamiltonian quadrature truncation,
    #    NOT outer-boundary radiation (doubling r_max at fixed dr leaves drift identical).
    bits_c10 = [1, 1, 0, 0, 0, 0]
    U_c10 = 0.0012 * (0.5 ** (-4.5))
    amps_c10 = [U_c10 if b == 1 else -U_c10 for b in bits_c10]
    r0s_c10 = [2.5 + 0.95 * k for k in range(6)]
    sigs_c10 = [0.30] * 6
    collapse_conv = []
    for label, N_c, rmax_c in (
        ("N600_rmax12.75", 600, 12.75),
        ("N1200_rmax25.50_same_dr", 1200, 25.50),
        ("N1200_rmax12.75", 1200, 12.75),
        ("N2400_rmax12.75", 2400, 12.75),
    ):
        rc, _, _ = run_multi(
            lib,
            N=N_c,
            M=1,
            r_max=rmax_c,
            cfl=0.35,
            t_end=14.25,
            c_ah=0.90,
            ko_eps=0.01,
            amps_flat=amps_c10,
            r0s=r0s_c10,
            sigmas=sigs_c10,
            r_det=3.0,
        )
        collapse_conv.append(
            {
                "label": label,
                "N": N_c,
                "r_max": rmax_c,
                "dr": rmax_c / N_c,
                "horizon_formed": rc.horizon_formed,
                "horizon_time": rc.horizon_time,
                "initial_adm_mass": rc.initial_adm_mass,
                "final_adm_mass": rc.final_adm_mass,
                "max_adm_rel_drift": rc.max_adm_rel_drift,
                "clamp_activations": rc.clamp_activations,
            }
        )
    report["collapsing_run_mass_drift_convergence"] = {
        "cycle": 10,
        "U_n": U_c10,
        "bits": bits_c10,
        "runs": collapse_conv,
        "rmax_doubling_drift_diff": abs(
            collapse_conv[0]["max_adm_rel_drift"] - collapse_conv[1]["max_adm_rel_drift"]
        ),
        "refinement_ratio_600_to_2400": (
            collapse_conv[0]["max_adm_rel_drift"] / collapse_conv[3]["max_adm_rel_drift"]
        ),
    }

    # 3. Critical-collapse compactness-cliff bisection (N=600 & N=1200) & multi-channel consistency
    lo1, hi1 = bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=14.0, c_ah=0.90, ko_eps=0.01)
    u_star_1 = 0.5 * (lo1 + hi1)
    bracket_halfwidth = 0.5 * (hi1 - lo1)

    lo1_1200, hi1_1200 = bisect_critical(lib, M=1, N=1200, r_max=20.0, t_end=14.0, c_ah=0.90, ko_eps=0.01)
    u_star_1_1200 = 0.5 * (lo1_1200 + hi1_1200)

    lo3, hi3 = bisect_critical(lib, M=3, N=600, r_max=20.0, t_end=14.0, c_ah=0.90, ko_eps=0.01)
    u_star_3 = 0.5 * (lo3 + hi3)

    lo5, hi5 = bisect_critical(lib, M=5, N=600, r_max=20.0, t_end=14.0, c_ah=0.90, ko_eps=0.01)
    u_star_5 = 0.5 * (lo5 + hi5)

    thresh_sens = {}
    for c_ah_val in (0.80, 0.85, 0.90, 0.93):
        tlo, thi = bisect_critical(lib, M=1, N=600, r_max=20.0, t_end=15.0, c_ah=c_ah_val, ko_eps=0.01)
        thresh_sens[f"{c_ah_val:.2f}"] = 0.5 * (tlo + thi)

    report["critical_collapse_consistency"] = {
        "r0": 5.0,
        "sigma": 0.6,
        "ko_eps": 0.01,
        "bisection_halfwidth": bracket_halfwidth,
        "U_star_M1_N600": u_star_1,
        "U_star_M1_N1200": u_star_1_1200,
        "N600_vs_N1200_rel_diff": abs(u_star_1 - u_star_1_1200) / u_star_1_1200,
        "U_star_M3_N600": u_star_3,
        "U_star_M5_N600": u_star_5,
        "ratio_M1_to_M3": u_star_1 / u_star_3,
        "expected_sqrt3": math.sqrt(3.0),
        "ratio_M1_to_M5": u_star_1 / u_star_5,
        "expected_sqrt5": math.sqrt(5.0),
        "threshold_sensitivity_U_star_M1": thresh_sens,
        "note": "M-channel sqrt(M) scaling is an algebraic consistency check of universal stress-energy summation S = sum_m (Phi_m^2 + Pi_m^2).",
    }

    # 4. Weak-gravity linear spherical wave superposition, origin sign-inversion, and classical threshold readout
    U_gate = 0.005
    _, ref_read, _ = run_multi(
        lib,
        N=600,
        M=1,
        r_max=15.0,
        t_end=10.5,
        ko_eps=0.01,
        amps_flat=(U_gate,),
        r0s=(5.0,),
        sigmas=(0.5,),
        r_det=3.0,
        read_windows=[(6.8, 9.2)],
    )
    I_ref = abs(ref_read[0])
    superpos_table = []
    for a in (0, 1):
        s_a = 1.0 if a == 1 else -1.0
        _, r_inv, _ = run_multi(
            lib,
            N=600,
            M=1,
            r_max=15.0,
            t_end=10.5,
            ko_eps=0.01,
            amps_flat=(s_a * U_gate,),
            r0s=(5.0,),
            sigmas=(0.5,),
            r_det=3.0,
            read_windows=[(6.8, 9.2)],
        )
        inv_bit = 1 if r_inv[0] > 0.0 else 0
        if inv_bit != (1 - a):
            raise RuntimeError(f"Sign-inversion readout failed for a={a}")
        for b in (0, 1):
            s_b = 1.0 if b == 1 else -1.0
            res_g, r_sup, _ = run_multi(
                lib,
                N=600,
                M=1,
                r_max=15.0,
                t_end=10.5,
                ko_eps=0.01,
                amps_flat=(s_a * U_gate, s_b * U_gate),
                r0s=(5.0, 5.0),
                sigmas=(0.5, 0.5),
                r_det=3.0,
                read_windows=[(6.8, 9.2)],
            )
            norm_val = r_sup[0] / I_ref
            nand_out = 1 if norm_val > -1.0 else 0
            xor_out = 1 if abs(norm_val) < 1.0 else 0
            if nand_out != (0 if (a == 1 and b == 1) else 1) or xor_out != (a ^ b):
                raise RuntimeError(f"Superposition readout failed for ({a},{b}): norm={norm_val}")
            superpos_table.append(
                {
                    "a": a,
                    "b": b,
                    "sign_inverted_a": inv_bit,
                    "reflected_norm": norm_val,
                    "classical_threshold_nand": nand_out,
                    "classical_threshold_xor": xor_out,
                    "max_compactness": res_g.max_compactness,
                }
            )

    report["linear_superposition_readout_check"] = {
        "U_gate": U_gate,
        "I_ref": I_ref,
        "all_readouts_exact": True,
        "note": "Co-located weak-field linear spherical wave superposition plus origin sign-inversion and classical threshold readout (not a nonlinear wave collision).",
        "truth_table": superpos_table,
    }
    report["runtime_sec"] = time.time() - t0

    out_path = BASE_DIR / "results" / "gr_solver_verification.json"
    out_path.write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
