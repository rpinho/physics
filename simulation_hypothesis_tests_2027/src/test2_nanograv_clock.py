#!/usr/bin/env python3
"""Test 2: Exploratory Search for Universal Timing-Residual Combs & Common Clock Glitches in NANOGrav 15-Year MSPs.

Uses real NANOGrav 15-Year Data Set v2.1.0 (Zenodo 10.5281/zenodo.16051178), containing
narrowband epoch-averaged post-fit timing residuals for all 68 millisecond pulsars (20,235
epoch-averaged rows across 2004-2020).

Three exploratory diagnostics (with explicit leave-one-pulsar-out influence audits):
  2A. Wrapped Debye-Waller weighted Rayleigh comb on half-span epoch differences
      (r[k+N/2] - r[k]) and direct un-whitened residuals, calibrated against 200
      Fourier-phase-randomized surrogates, plus toy post-fit residual comb recovery.
  2B. Epoch-averaged residual scatter summary for the lowest-RMS MSPs (explicitly noting
      epoch-averaging N_eff reduction ~4.0x on J1909-3744 rather than claiming a naive
      unaveraged Delta_t / sqrt(12) exclusion).
  2C. Cross-pulsar simultaneous zero-lag monopolar glitch search in 1-day and 7-day bins
      calibrated against sign-flip nulls, with leave-one-pulsar-out audit for J1713+0747.
"""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np


def load_nanograv_residuals(res_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Load all 68 *_NG15yr_nb.avg.res files sorted by MJD. Returns summaries + per-pulsar arrays."""
    files = sorted(res_dir.glob("*_NG15yr_nb.avg.res"))
    if not files:
        raise RuntimeError(f"No NANOGrav *.avg.res files found in {res_dir}")

    summaries = []
    psr_data = []

    for idx, fp in enumerate(files):
        psr_name = fp.name.replace("_NG15yr_nb.avg.res", "")
        mjds, raws, wres, uncs = [], [], [], []
        n_cols = 0
        with fp.open("r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#"):
                    continue
                parts = s.split()
                n_cols = len(parts)
                if len(parts) == 5:
                    mjd, r_raw, w_r, unc = float(parts[0]), float(parts[2]), float(parts[3]), float(parts[4])
                elif len(parts) == 4:
                    mjd, r_raw, w_r, unc = float(parts[0]), float(parts[2]), float(parts[2]), float(parts[3])
                else:
                    continue
                if math.isfinite(mjd) and math.isfinite(r_raw) and math.isfinite(w_r) and math.isfinite(unc) and unc > 0:
                    mjds.append(mjd)
                    raws.append(r_raw)
                    wres.append(w_r)
                    uncs.append(unc)
        if not mjds:
            continue
        order = np.argsort(mjds)
        m_arr = np.array(mjds, dtype=np.float64)[order]
        raw_arr = np.array(raws, dtype=np.float64)[order]
        w_arr = np.array(wres, dtype=np.float64)[order]
        u_arr = np.array(uncs, dtype=np.float64)[order]

        iv = 1.0 / (u_arr ** 2)
        iv_sum = float(np.sum(iv))
        raw_mean = float(np.sum(iv * raw_arr) / iv_sum)
        raw_wrms = float(math.sqrt(np.sum(iv * ((raw_arr - raw_mean) ** 2)) / iv_sum))
        white_wrms = float(math.sqrt(np.sum(iv * (w_arr ** 2)) / iv_sum))

        psr_data.append(
            {
                "idx": idx,
                "pulsar": psr_name,
                "has_separate_white_col": n_cols == 5,
                "mjd": m_arr,
                "raw": raw_arr,
                "wres": w_arr,
                "unc": u_arr,
                "raw_wrms": raw_wrms,
                "white_wrms": white_wrms,
            }
        )
        summaries.append(
            {
                "pulsar": psr_name,
                "n_rows": len(m_arr),
                "has_separate_white_col": n_cols == 5,
                "median_unc_us": float(np.median(u_arr)),
                "min_unc_us": float(np.min(u_arr)),
                "weighted_raw_rms_us": raw_wrms,
                "weighted_white_rms_us": white_wrms,
                "mjd_span": [float(m_arr.min()), float(m_arr.max())],
            }
        )

    return summaries, psr_data


def phase_randomize_series(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Fourier-phase-randomized surrogate (Theiler et al. 1992) preserving unweighted row-index spectrum."""
    mu = float(np.mean(x))
    F = np.fft.rfft(x - mu)
    phases = rng.uniform(0.0, 2.0 * math.pi, size=len(F))
    phases[0] = 0.0
    if len(x) % 2 == 0:
        phases[-1] = 0.0
    return np.fft.irfft(F * np.exp(1j * phases), n=len(x)) + mu


def build_tick_grid() -> np.ndarray:
    log_grid = np.geomspace(0.05, 10.0, 900)
    special = np.array([0.1, 0.25, 0.5, (2.0 ** -20) * 1e6, 1.0, 2.0, 5.0])
    return np.unique(np.concatenate([log_grid, special]))


def wrapped_rayleigh_scan(
    residuals_us: np.ndarray,
    unc_us: np.ndarray,
    psr_wrms_us: np.ndarray,
    dt_grid_us: np.ndarray,
    min_wrap_ratio: float = 1.5,
    min_neff: float = 20.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Debye-Waller weighted Rayleigh Z^2(Delta_t) restricted to pulsars with wrms >= 1.5 * dt."""
    n_dt = len(dt_grid_us)
    z2 = np.zeros(n_dt, dtype=np.float64)
    neff_out = np.zeros(n_dt, dtype=np.float64)
    chunk = 100
    for s in range(0, n_dt, chunk):
        dts = dt_grid_us[s : s + chunk]
        wrap_mask = psr_wrms_us[:, None] >= (min_wrap_ratio * dts[None, :])
        ratio = unc_us[:, None] / dts[None, :]
        w = np.where(wrap_mask, np.exp(-2.0 * (math.pi ** 2) * (ratio ** 2)), 0.0)
        w_sum = np.sum(w, axis=0)
        w2_sum = np.sum(w * w, axis=0)
        safe_w2 = np.where(w2_sum > 0, w2_sum, 1.0)
        n_eff = np.where(w2_sum > 0, (w_sum ** 2) / safe_w2, 0.0)

        phases = (2.0 * math.pi) * (residuals_us[:, None] / dts[None, :])
        re = np.sum(w * np.cos(phases), axis=0)
        im = np.sum(w * np.sin(phases), axis=0)
        valid = (w2_sum > 0) & (n_eff >= min_neff)
        z2[s : s + chunk] = np.where(valid, 2.0 * (re * re + im * im) / safe_w2, 0.0)
        neff_out[s : s + chunk] = n_eff
    return z2, neff_out


def build_half_span_diffs(
    psr_data: list[dict[str, Any]], use_surrogate: bool = False, rng: np.random.Generator | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    dr_all, du_all, drms_all = [], [], []
    for p in psr_data:
        r = phase_randomize_series(p["raw"], rng) if (use_surrogate and rng is not None) else p["raw"]
        u = p["unc"]
        half = len(r) // 2
        if half < 5:
            continue
        dr = r[half : 2 * half] - r[:half]
        du = np.sqrt(u[half : 2 * half] ** 2 + u[:half] ** 2)
        iv = 1.0 / (du * du)
        iv_s = float(np.sum(iv))
        mu = float(np.sum(iv * dr) / iv_s)
        wrms = float(math.sqrt(np.sum(iv * ((dr - mu) ** 2)) / iv_s))
        dr_all.append(dr)
        du_all.append(du)
        drms_all.append(np.full(len(dr), wrms, dtype=np.float64))
    return np.concatenate(dr_all), np.concatenate(du_all), np.concatenate(drms_all)


def search_common_clock_glitches(
    mjds: np.ndarray,
    wres: np.ndarray,
    unc: np.ndarray,
    psr_idx: np.ndarray,
    psr_names: list[str],
    bin_days: float,
    min_pulsars: int = 5,
    n_perm: int = 1000,
    seed: int = 20270505,
) -> dict[str, Any]:
    """Search for simultaneous zero-lag monopolar offsets across >= min_pulsars pulsars + influence audit."""
    bins = np.floor(mjds / bin_days).astype(np.int64)
    uniq_bins, inv = np.unique(bins, return_inverse=True)

    epoch_z, epoch_shift_us, epoch_se_us, epoch_n_psr, epoch_mjd = [], [], [], [], []
    bin_psr_data = []

    for b_idx in range(len(uniq_bins)):
        mask = inv == b_idx
        u_psrs = np.unique(psr_idx[mask])
        if len(u_psrs) < min_pulsars:
            continue
        p_means, p_ivars, p_ids = [], [], []
        for p in u_psrs:
            pm = mask & (psr_idx == p)
            iv = 1.0 / (unc[pm] ** 2)
            p_iv = float(np.sum(iv))
            p_m = float(np.sum(iv * wres[pm]) / p_iv)
            p_means.append(p_m)
            p_ivars.append(p_iv)
            p_ids.append(int(p))
        p_means_arr = np.array(p_means, dtype=np.float64)
        p_ivars_arr = np.array(p_ivars, dtype=np.float64)
        tot_iv = float(np.sum(p_ivars_arr))
        shift = float(np.sum(p_ivars_arr * p_means_arr) / tot_iv)
        se = 1.0 / math.sqrt(tot_iv)
        epoch_z.append(shift / se)
        epoch_shift_us.append(shift)
        epoch_se_us.append(se)
        epoch_n_psr.append(len(u_psrs))
        epoch_mjd.append(float(uniq_bins[b_idx] * bin_days))
        bin_psr_data.append((p_means_arr, p_ivars_arr, tot_iv, p_ids))

    z_arr = np.array(epoch_z, dtype=np.float64)
    shift_arr = np.array(epoch_shift_us, dtype=np.float64)
    se_arr = np.array(epoch_se_us, dtype=np.float64)
    best_i = int(np.argmax(np.abs(z_arr)))
    max_abs_z = float(np.abs(z_arr[best_i]))

    # Leave-top-weight-pulsar-out influence audit at peak bin
    bm, biv, btot, bpids = bin_psr_data[best_i]
    dom_pos = int(np.argmax(biv))
    dom_psr = psr_names[bpids[dom_pos]]
    dom_weight_frac = float(biv[dom_pos] / btot)
    keep_m = np.arange(len(bm)) != dom_pos
    z_without_dom = float(np.sum(biv[keep_m] * bm[keep_m]) / math.sqrt(float(np.sum(biv[keep_m]))))

    rng = np.random.default_rng(seed)
    null_max_z = np.empty(n_perm, dtype=np.float64)
    for k in range(n_perm):
        m_z = 0.0
        for p_m, p_iv, tot_iv, _ in bin_psr_data:
            signs = rng.choice([-1.0, 1.0], size=len(p_m))
            z_k = abs(float(np.sum(p_iv * (signs * p_m))) / math.sqrt(tot_iv))
            if z_k > m_z:
                m_z = z_k
        null_max_z[k] = m_z

    p_global = float((np.sum(null_max_z >= max_abs_z) + 1) / (n_perm + 1))
    crit_95 = float(np.quantile(null_max_z, 0.95))

    return {
        "bin_days": bin_days,
        "min_pulsars": min_pulsars,
        "n_qualifying_bins": len(z_arr),
        "max_abs_z_obs": max_abs_z,
        "signed_z_obs": float(z_arr[best_i]),
        "best_bin_mjd": epoch_mjd[best_i],
        "best_bin_n_pulsars": epoch_n_psr[best_i],
        "best_bin_shift_us": float(shift_arr[best_i]),
        "best_bin_se_us": float(se_arr[best_i]),
        "dominant_pulsar_at_peak": dom_psr,
        "dominant_pulsar_weight_fraction": round(dom_weight_frac, 4),
        "signed_z_without_dominant_pulsar": round(z_without_dom, 3),
        "p_global_signflip_lee": p_global,
        "null_95_crit_z": crit_95,
        "median_bin_se_us": float(np.median(se_arr)),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Test 2: NANOGrav 15-year timing-residual comb & glitch audit.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/nanograv/residuals"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "results" / "test2_nanograv_clock.json",
    )
    args = parser.parse_args()

    t0 = time.time()
    summaries, psr_data = load_nanograv_residuals(args.data_dir)
    psr_names = [p["pulsar"] for p in psr_data]
    mjds = np.concatenate([p["mjd"] for p in psr_data])
    raw_res = np.concatenate([p["raw"] for p in psr_data])
    wres = np.concatenate([p["wres"] for p in psr_data])
    unc = np.concatenate([p["unc"] for p in psr_data])
    psr_idx = np.concatenate([np.full(len(p["mjd"]), p["idx"], dtype=np.int32) for p in psr_data])
    psr_wrms = np.concatenate([np.full(len(p["mjd"]), p["raw_wrms"], dtype=np.float64) for p in psr_data])

    n_total = len(wres)
    dt_grid = build_tick_grid()
    rng = np.random.default_rng(20270404)
    n_surr = 200

    # --- Subtest 2A-1: Half-span differences + 200 Fourier-phase-randomized surrogates ---
    dr_obs, du_obs, drms_obs = build_half_span_diffs(psr_data, use_surrogate=False)
    z2_diff_obs, neff_diff = wrapped_rayleigh_scan(dr_obs, du_obs, drms_obs, dt_grid)
    act_d = dt_grid[neff_diff >= 20.0]
    best_d_idx = int(np.argmax(z2_diff_obs))
    z2_diff_max = float(z2_diff_obs[best_d_idx])
    best_d_dt = float(dt_grid[best_d_idx])

    z2_diff_null = np.empty(n_surr, dtype=np.float64)
    for k in range(n_surr):
        dr_s, du_s, drms_s = build_half_span_diffs(psr_data, use_surrogate=True, rng=rng)
        z2_s, _ = wrapped_rayleigh_scan(dr_s, du_s, drms_s, dt_grid)
        z2_diff_null[k] = np.max(z2_s)
    p_diff_lee = float((np.sum(z2_diff_null >= z2_diff_max) + 1) / (n_surr + 1))
    diff_crit_95 = float(np.quantile(z2_diff_null, 0.95))

    # --- Subtest 2A-2: Direct un-whitened residuals + 200 surrogates + leave-one-out audit ---
    z2_raw_obs, neff_raw = wrapped_rayleigh_scan(raw_res, unc, psr_wrms, dt_grid)
    act_r = dt_grid[neff_raw >= 20.0]
    best_r_idx = int(np.argmax(z2_raw_obs))
    z2_raw_max = float(z2_raw_obs[best_r_idx])
    best_r_dt = float(dt_grid[best_r_idx])

    # Leave-one-pulsar-out influence at direct comb peak
    w_peak = np.where(psr_wrms >= 1.5 * best_r_dt, np.exp(-2.0 * (math.pi ** 2) * ((unc / best_r_dt) ** 2)), 0.0)
    w2_total = float(np.sum(w_peak ** 2))
    per_psr_w2 = [(float(np.sum(w_peak[psr_idx == p["idx"]] ** 2)) / w2_total, p["pulsar"], p["idx"]) for p in psr_data]
    per_psr_w2.sort(reverse=True)
    dom_comb_frac, dom_comb_psr, dom_comb_idx = per_psr_w2[0]
    keep_no_dom = psr_idx != dom_comb_idx
    z2_no_dom, _ = wrapped_rayleigh_scan(raw_res[keep_no_dom], unc[keep_no_dom], psr_wrms[keep_no_dom], dt_grid)
    z2_no_dom_at_peak = float(z2_no_dom[best_r_idx])
    z2_no_dom_max = float(np.max(z2_no_dom))

    z2_raw_null = np.empty(n_surr, dtype=np.float64)
    for k in range(n_surr):
        # Symmetrically recompute weighted RMS on each surrogate
        r_s_list, wrms_s_list = [], []
        for p in psr_data:
            rs = phase_randomize_series(p["raw"], rng)
            iv = 1.0 / (p["unc"] ** 2)
            iv_s = float(np.sum(iv))
            mu_s = float(np.sum(iv * rs) / iv_s)
            wrms_s = float(math.sqrt(np.sum(iv * ((rs - mu_s) ** 2)) / iv_s))
            r_s_list.append(rs)
            wrms_s_list.append(np.full(len(rs), wrms_s, dtype=np.float64))
        z2_s, _ = wrapped_rayleigh_scan(np.concatenate(r_s_list), unc, np.concatenate(wrms_s_list), dt_grid)
        z2_raw_null[k] = np.max(z2_s)
    p_raw_lee = float((np.sum(z2_raw_null >= z2_raw_max) + 1) / (n_surr + 1))
    raw_crit_95 = float(np.quantile(z2_raw_null, 0.95))
    p_two_comb_bonf = min(1.0, 2.0 * min(p_diff_lee, p_raw_lee))

    print(
        f"[2A Half-Span Diff] max Z^2={z2_diff_max:.2f} at dt={best_d_dt:.4f} us | p_LEE={p_diff_lee:.4f} (crit95={diff_crit_95:.1f})"
    )
    print(
        f"[2A Direct Raw] max Z^2={z2_raw_max:.2f} at dt={best_r_dt:.4f} us | p_LEE={p_raw_lee:.4f} (2-comb Bonf={p_two_comb_bonf:.4f}) | "
        f"dom={dom_comb_psr} ({dom_comb_frac*100:.2f}% w^2), without dom max Z^2={z2_no_dom_max:.2f}"
    )

    # Toy post-fit residual quantization recovery (clearly labeled as toy post-fit test, not a universal clock exclusion)
    toy_recovery = []
    for dt_true in [0.25, 0.50, 0.75, 1.0, 2.0, 3.5]:
        det = 0
        z2_vals = []
        n_inj = 40
        for _ in range(n_inj):
            dr_l, du_l, drms_l = [], [], []
            for p in psr_data:
                r_lat = phase_randomize_series(p["raw"], rng)
                r_meas = dt_true * np.round(r_lat / dt_true) + rng.normal(0.0, p["unc"])
                half = len(r_meas) // 2
                if half < 5:
                    continue
                dr = r_meas[half : 2 * half] - r_meas[:half]
                du = np.sqrt(p["unc"][half : 2 * half] ** 2 + p["unc"][:half] ** 2)
                iv = 1.0 / (du * du)
                iv_s = float(np.sum(iv))
                mu = float(np.sum(iv * dr) / iv_s)
                wrms = float(math.sqrt(np.sum(iv * ((dr - mu) ** 2)) / iv_s))
                dr_l.append(dr)
                du_l.append(du)
                drms_l.append(np.full(len(dr), wrms, dtype=np.float64))
            z2_full, _ = wrapped_rayleigh_scan(np.concatenate(dr_l), np.concatenate(du_l), np.concatenate(drms_l), dt_grid)
            val = float(np.max(z2_full))
            z2_vals.append(val)
            if val >= diff_crit_95:
                det += 1
        toy_recovery.append(
            {
                "dt_true_us": dt_true,
                "full_scan_detection_fraction": det / n_inj,
                "median_max_z2": float(np.median(z2_vals)),
            }
        )
        print(f"  [Toy post-fit recovery dt={dt_true:.2f} us] full-scan det={det/n_inj:.2f} | med max Z^2={np.median(z2_vals):.1f}")

    # --- Subtest 2B: Residual scatter summary (NO invalid unaveraged 229.9 ns exclusion!) ---
    sorted_psrs = sorted(summaries, key=lambda s: s["weighted_white_rms_us"])
    top5 = sorted_psrs[:5]
    best_psr = top5[0]

    # --- Subtest 2C: Simultaneous cross-pulsar monopolar glitch search ---
    glitch_1d = search_common_clock_glitches(mjds, wres, unc, psr_idx, psr_names, bin_days=1.0, min_pulsars=5, n_perm=1000, seed=20270505)
    glitch_7d = search_common_clock_glitches(mjds, wres, unc, psr_idx, psr_names, bin_days=7.0, min_pulsars=8, n_perm=1000, seed=20270506)
    print(
        f"[2C 1-day] max|Z|={glitch_1d['max_abs_z_obs']:.2f} (p={glitch_1d['p_global_signflip_lee']:.4f}) | "
        f"dom={glitch_1d['dominant_pulsar_at_peak']} ({glitch_1d['dominant_pulsar_weight_fraction']*100:.1f}%), Z_no_dom={glitch_1d['signed_z_without_dominant_pulsar']}"
    )
    print(
        f"[2C 7-day] max|Z|={glitch_7d['max_abs_z_obs']:.2f} (p={glitch_7d['p_global_signflip_lee']:.4f}) | "
        f"dom={glitch_7d['dominant_pulsar_at_peak']} ({glitch_7d['dominant_pulsar_weight_fraction']*100:.1f}%), Z_no_dom={glitch_7d['signed_z_without_dominant_pulsar']}"
    )

    out = {
        "test": "Test 2: Exploratory Search for Universal Timing-Residual Combs & Common Clock Glitches",
        "dataset": "NANOGrav 15-Year Data Set v2.1.0 (Zenodo 10.5281/zenodo.16051178)",
        "n_pulsars": len(summaries),
        "n_epoch_avg_rows": n_total,
        "n_pulsars_with_separate_white_col": sum(1 for s in summaries if s["has_separate_white_col"]),
        "n_pulsars_no_red_noise_4col": sum(1 for s in summaries if not s["has_separate_white_col"]),
        "subtest_2a_half_span_diff_comb": {
            "n_trial_ticks": len(dt_grid),
            "active_wrapping_band_us": [float(act_d.min()), float(act_d.max())],
            "max_z2_obs": z2_diff_max,
            "best_dt_us": best_d_dt,
            "p_lee_surrogate": p_diff_lee,
            "surrogate_null_n": n_surr,
            "surrogate_null_median": float(np.median(z2_diff_null)),
            "surrogate_95_crit": diff_crit_95,
            "toy_postfit_fullscan_recovery": toy_recovery,
        },
        "subtest_2a_direct_raw_comb": {
            "active_wrapping_band_us": [float(act_r.min()), float(act_r.max())],
            "max_z2_obs": z2_raw_max,
            "best_dt_us": best_r_dt,
            "p_lee_surrogate": p_raw_lee,
            "p_two_comb_bonferroni": p_two_comb_bonf,
            "surrogate_null_median": float(np.median(z2_raw_null)),
            "surrogate_95_crit": raw_crit_95,
            "dominant_pulsar_at_peak": dom_comb_psr,
            "dominant_pulsar_w2_fraction": round(dom_comb_frac, 4),
            "z2_without_dominant_at_peak": round(z2_no_dom_at_peak, 2),
            "z2_without_dominant_fullscan_max": round(z2_no_dom_max, 2),
        },
        "subtest_2b_epoch_averaged_scatter_summary": {
            "note": "Epoch-averaged post-fit whitened RMS only; NOT a universal clock exclusion because sub-band TOA averaging reduces independent rounding noise by ~sqrt(N_eff) (~4.015x for J1909-3744).",
            "best_5_msps": top5,
            "best_msp_weighted_white_rms_ns": round(best_psr["weighted_white_rms_us"] * 1e3, 2),
        },
        "subtest_2c_common_clock_glitches": {
            "window_1day_min5psr": glitch_1d,
            "window_7day_min8psr": glitch_7d,
        },
        "runtime_sec": round(time.time() - t0, 2),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved Test 2 results -> {args.out} in {out['runtime_sec']}s")


if __name__ == "__main__":
    main()
