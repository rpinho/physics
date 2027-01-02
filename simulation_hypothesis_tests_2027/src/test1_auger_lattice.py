#!/usr/bin/env python3
"""Test 1: Spacetime Cubic-Lattice Anisotropy in UHECRs (Pierre Auger Open Data Release 3).

Searches for a phenomenological l=4 octahedral (O_h) cubic-harmonic angular modulation
in deduplicated Pierre Auger Observatory Release 3 UHECR arrival directions using exact
Sommers (2001) geometric exposure weighting, a 9-DOF Mahalanobis exposed-moment omnibus
statistic Q4, Monte Carlo calibration over a fixed 1,000-orientation SO(3) bank
(10,000 isotropic + 2,000 Auger-dipole-modulated skies), and independent Haar-orientation
both-sign synthetic injection-recovery reporting CLs 95% limits, expected median limits,
and 90% discovery-power thresholds.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np
from scipy import stats


AUGER_LAT_DEG = -35.2067
AUGER_LAT_RAD = math.radians(AUGER_LAT_DEG)

# Published Auger E >= 8 EeV extragalactic dipole (Science 357, 1266 (2017))
AUGER_DIPOLE_AMP = 0.065
AUGER_DIPOLE_RA_DEG = 100.0
AUGER_DIPOLE_DEC_DEG = -24.0


def sommers_exposure(dec_rad: np.ndarray, theta_max_deg: float, lat_rad: float = AUGER_LAT_RAD) -> np.ndarray:
    """Exact Sommers (2001) relative geometric exposure omega(dec) for zenith <= theta_max."""
    theta_max = math.radians(theta_max_deg)
    cos_a = math.cos(lat_rad)
    sin_a = math.sin(lat_rad)
    cos_d = np.cos(dec_rad)
    sin_d = np.sin(dec_rad)
    denom = np.maximum(cos_a * cos_d, 1e-12)
    xi = (math.cos(theta_max) - sin_a * sin_d) / denom
    alpha_m = np.where(xi > 1.0, 0.0, np.where(xi < -1.0, math.pi, np.arccos(np.clip(xi, -1.0, 1.0))))
    omega = cos_a * cos_d * np.sin(alpha_m) + alpha_m * sin_a * sin_d
    return np.maximum(omega, 0.0)


def sommers_exposure_band(
    dec_rad: np.ndarray, theta_min_deg: float, theta_max_deg: float, lat_rad: float = AUGER_LAT_RAD
) -> np.ndarray:
    """Exact geometric exposure in zenith annulus [theta_min, theta_max]."""
    return np.maximum(
        sommers_exposure(dec_rad, theta_max_deg, lat_rad) - sommers_exposure(dec_rad, theta_min_deg, lat_rad),
        0.0,
    )


def build_clean_cdf(z_grid: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Build exact trapezoid CDF starting strictly at 0.0 and deduplicating flat upper segments."""
    dz = np.diff(z_grid)
    trap = 0.5 * (weights[:-1] + weights[1:]) * dz
    cdf = np.concatenate(([0.0], np.cumsum(trap)))
    cdf /= cdf[-1]
    # Remove trailing flat segments where cdf == 1.0 so inverse interpolation never piles up
    keep = np.ones(len(cdf), dtype=bool)
    keep[1:] = np.diff(cdf) > 0.0
    keep[0] = True
    # Ensure last point reaches exactly 1.0
    z_clean = z_grid[keep]
    c_clean = cdf[keep]
    if c_clean[-1] < 1.0:
        z_clean = np.append(z_clean, z_grid[np.searchsorted(cdf, 1.0)])
        c_clean = np.append(c_clean, 1.0)
    return z_clean, c_clean


def radec_to_unit(ra_deg: np.ndarray, dec_deg: np.ndarray) -> np.ndarray:
    ra = np.deg2rad(ra_deg)
    dec = np.deg2rad(dec_deg)
    cd = np.cos(dec)
    return np.column_stack([cd * np.cos(ra), cd * np.sin(ra), np.sin(dec)])


def real_y4_basis(u: np.ndarray) -> np.ndarray:
    """Evaluate all 9 orthonormal real l=4 spherical harmonics Y_{4m}(u) on unit vectors (N, 3)."""
    x, y, z = u[:, 0], u[:, 1], u[:, 2]
    x2, y2, z2 = x * x, y * y, z * z
    y4_0 = (3.0 / 16.0) * math.sqrt(1.0 / math.pi) * (35.0 * z2 * z2 - 30.0 * z2 + 3.0)
    y4_1c = (3.0 / 4.0) * math.sqrt(5.0 / (2.0 * math.pi)) * z * (7.0 * z2 - 3.0) * x
    y4_1s = (3.0 / 4.0) * math.sqrt(5.0 / (2.0 * math.pi)) * z * (7.0 * z2 - 3.0) * y
    y4_2c = (3.0 / 8.0) * math.sqrt(5.0 / math.pi) * (7.0 * z2 - 1.0) * (x2 - y2)
    y4_2s = (3.0 / 8.0) * math.sqrt(5.0 / math.pi) * (7.0 * z2 - 1.0) * (2.0 * x * y)
    y4_3c = (3.0 / 4.0) * math.sqrt(35.0 / (2.0 * math.pi)) * z * x * (x2 - 3.0 * y2)
    y4_3s = (3.0 / 4.0) * math.sqrt(35.0 / (2.0 * math.pi)) * z * y * (3.0 * x2 - y2)
    y4_4c = (3.0 / 16.0) * math.sqrt(35.0 / math.pi) * (x2 * x2 - 6.0 * x2 * y2 + y2 * y2)
    y4_4s = (3.0 / 16.0) * math.sqrt(35.0 / math.pi) * (4.0 * x * y * (x2 - y2))
    return np.column_stack([y4_0, y4_1c, y4_1s, y4_2c, y4_2s, y4_3c, y4_3s, y4_4c, y4_4s])


def random_haar_rotations(rng: np.random.Generator, n_rot: int) -> np.ndarray:
    """Generate uniform Haar-distributed SO(3) rotation matrices (n_rot, 3, 3) via unit quaternions."""
    q = rng.normal(size=(n_rot, 4))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q[:, 0], q[:, 1], q[:, 2], q[:, 3]
    R = np.empty((n_rot, 3, 3), dtype=np.float64)
    R[:, 0, 0] = 1 - 2 * (y * y + z * z)
    R[:, 0, 1] = 2 * (x * y - z * w)
    R[:, 0, 2] = 2 * (x * z + y * w)
    R[:, 1, 0] = 2 * (x * y + z * w)
    R[:, 1, 1] = 1 - 2 * (x * x + z * z)
    R[:, 1, 2] = 2 * (y * z - x * w)
    R[:, 2, 0] = 2 * (x * z - y * w)
    R[:, 2, 1] = 2 * (y * z + x * w)
    R[:, 2, 2] = 1 - 2 * (x * x + y * y)
    return R


def generate_so3_bank(n_rot: int, seed: int = 20270102) -> np.ndarray:
    """Generate fixed 1,000-orientation SO(3) search bank (Equatorial, orthonormalized Galactic, + 998 Haar)."""
    rng = np.random.default_rng(seed)
    R = random_haar_rotations(rng, n_rot)
    R[0] = np.eye(3)
    # J2000 Equatorial -> Galactic rotation matrix, SVD-orthonormalized to machine precision
    gal_raw = np.array(
        [
            [-0.0548755604, -0.8734370902, -0.4838350155],
            [0.4941094279, -0.4448296300, 0.7469822445],
            [-0.8676661490, -0.1980763734, 0.4559837762],
        ],
        dtype=np.float64,
    )
    U, _, Vt = np.linalg.svd(gal_raw)
    R[1] = U @ Vt
    return R


def build_cubic_coefficients_in_y4(rotations: np.ndarray) -> np.ndarray:
    """Project f4(R u) = sum (R u)_i^4 - 3/5 onto the 9-dim real Y_4m basis and verify ALL frames < 1e-12."""
    z_nodes, z_weights = np.polynomial.legendre.leggauss(12)
    phi_nodes = np.linspace(0.0, 2.0 * math.pi, 24, endpoint=False)
    phi_weight = 2.0 * math.pi / 24.0
    zz, pp = np.meshgrid(z_nodes, phi_nodes, indexing="ij")
    ww = np.repeat(z_weights[:, None] * phi_weight, 24, axis=1).ravel()
    sin_t = np.sqrt(np.maximum(1.0 - zz * zz, 0.0))
    u_grid = np.column_stack([(sin_t * np.cos(pp)).ravel(), (sin_t * np.sin(pp)).ravel(), zz.ravel()])
    Y4_grid = real_y4_basis(u_grid)

    ru = np.einsum("rij,nj->rni", rotations, u_grid)
    f4_vals = np.sum(ru ** 4, axis=2) - 0.6
    C = (f4_vals * ww[None, :]) @ Y4_grid

    # Verify exactness across ALL rotations (no assert)
    recon = C @ Y4_grid.T
    max_err = float(np.max(np.abs(recon - f4_vals)))
    if max_err > 1e-12:
        raise RuntimeError(f"Spherical harmonic projection error too large across bank: {max_err}")
    return C


def exposure_y4_moments(exposure_fn) -> tuple[np.ndarray, np.ndarray]:
    """Compute exact exposure-weighted mean mu_Y4 (9,) and covariance Sigma_Y4 (9, 9) over S^2."""
    z_nodes, z_weights = np.polynomial.legendre.leggauss(256)
    dec_nodes = np.arcsin(z_nodes)
    w_dec = exposure_fn(dec_nodes) * z_weights
    w_dec /= np.sum(w_dec)

    phi_nodes = np.linspace(0.0, 2.0 * math.pi, 32, endpoint=False)
    phi_w = 1.0 / 32.0
    zz, pp = np.meshgrid(z_nodes, phi_nodes, indexing="ij")
    ww = np.repeat(w_dec[:, None] * phi_w, len(phi_nodes), axis=1).ravel()
    sin_t = np.sqrt(np.maximum(1.0 - zz * zz, 0.0))
    u_grid = np.column_stack([(sin_t * np.cos(pp)).ravel(), (sin_t * np.sin(pp)).ravel(), zz.ravel()])
    Y4 = real_y4_basis(u_grid)

    mu = ww @ Y4
    Y4_c = Y4 - mu[None, :]
    cov = (Y4_c * ww[:, None]).T @ Y4_c
    return mu, cov


def sample_exposure_sky(
    rng: np.random.Generator,
    n_events: int,
    cdf_z: np.ndarray,
    z_grid: np.ndarray,
    dipole_vec: np.ndarray | None = None,
    cubic_eps: float = 0.0,
    cubic_R: np.ndarray | None = None,
) -> np.ndarray:
    """Draw n_events unit vectors from exposure omega(dec) * [1 + d.u + eps * f4(R u)]."""
    if dipole_vec is None and cubic_eps == 0.0:
        u_rand = rng.random(n_events)
        z = np.interp(u_rand, cdf_z, z_grid)
        phi = rng.uniform(0.0, 2.0 * math.pi, n_events)
        st = np.sqrt(np.maximum(1.0 - z * z, 0.0))
        return np.column_stack([st * np.cos(phi), st * np.sin(phi), z])

    max_mod = 1.0 + (float(np.linalg.norm(dipole_vec)) if dipole_vec is not None else 0.0) + 0.4 * abs(cubic_eps)
    out = np.empty((n_events, 3), dtype=np.float64)
    filled = 0
    while filled < n_events:
        batch = max(int((n_events - filled) * max_mod * 1.4), 512)
        z = np.interp(rng.random(batch), cdf_z, z_grid)
        phi = rng.uniform(0.0, 2.0 * math.pi, batch)
        st = np.sqrt(np.maximum(1.0 - z * z, 0.0))
        u = np.column_stack([st * np.cos(phi), st * np.sin(phi), z])
        weight = np.ones(batch, dtype=np.float64)
        if dipole_vec is not None:
            weight += u @ dipole_vec
        if cubic_eps != 0.0 and cubic_R is not None:
            ru = u @ cubic_R.T
            weight += cubic_eps * (np.sum(ru ** 4, axis=1) - 0.6)
        weight = np.maximum(weight, 0.0)
        keep = rng.random(batch) * max_mod < weight
        kept = u[keep]
        take = min(len(kept), n_events - filled)
        out[filled : filled + take] = kept[:take]
        filled += take
    return out


def load_auger_csv_dedup(path: Path) -> dict[str, Any]:
    """Load Auger summary CSV, collapsing repeated multi-eye records for identical shower `id`."""
    seen: dict[str, tuple[float, float, float, float, str, str]] = {}
    n_valid_rows = 0
    n_duplicates = 0
    with path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if not (r["sd_energy"] and r["sd_ra"] and r["sd_dec"] and r["sd_theta"]):
                continue
            n_valid_rows += 1
            ev_id = r["id"]
            rec = (
                float(r["sd_energy"]),
                float(r["sd_ra"]),
                float(r["sd_dec"]),
                float(r["sd_theta"]),
                r["sdid"],
                r["gpstime"],
            )
            if ev_id in seen:
                prev = seen[ev_id]
                if prev[:4] != rec[:4] or prev[4] != rec[4]:
                    raise RuntimeError(f"Conflicting SD fields for duplicate event id {ev_id}: {prev} vs {rec}")
                n_duplicates += 1
            else:
                seen[ev_id] = rec

    rows = list(seen.values())
    arr = np.array([[x[0], x[1], x[2], x[3]] for x in rows], dtype=np.float64)
    return {
        "n_valid_rows": n_valid_rows,
        "n_unique_showers": len(rows),
        "n_duplicate_rows_removed": n_duplicates,
        "ids": set(seen.keys()),
        "energy": arr[:, 0],
        "ra": arr[:, 1],
        "dec": arr[:, 2],
        "theta": arr[:, 3],
    }


def evaluate_sample(
    u_obs: np.ndarray,
    C_rot: np.ndarray,
    mu_Y4: np.ndarray,
    cov_inv: np.ndarray,
    sigma_f4: np.ndarray,
    cdf_z: np.ndarray,
    z_grid: np.ndarray,
    n_mc: int,
    dipole_vec: np.ndarray,
    seed: int,
) -> dict[str, Any]:
    n_ev = len(u_obs)
    Y4_obs = real_y4_basis(u_obs)
    v_obs = np.mean(Y4_obs, axis=0) - mu_Y4

    Q4_obs = float(n_ev * (v_obs @ cov_inv @ v_obs))
    p_Q4_chi2 = float(stats.chi2.sf(Q4_obs, df=9))

    diff_obs = C_rot @ v_obs
    eps_hat_obs = diff_obs / (sigma_f4 ** 2)
    z_obs = math.sqrt(n_ev) * diff_obs / sigma_f4
    best_idx = int(np.argmax(np.abs(z_obs)))
    T_max_obs = float(np.abs(z_obs[best_idx]))
    eps_best_obs = float(eps_hat_obs[best_idx])

    rng = np.random.default_rng(seed)
    Q4_iso = np.empty(n_mc, dtype=np.float64)
    Tmax_iso = np.empty(n_mc, dtype=np.float64)
    for i in range(n_mc):
        u_mc = sample_exposure_sky(rng, n_ev, cdf_z, z_grid)
        v_mc = np.mean(real_y4_basis(u_mc), axis=0) - mu_Y4
        Q4_iso[i] = n_ev * (v_mc @ cov_inv @ v_mc)
        z_mc = math.sqrt(n_ev) * (C_rot @ v_mc) / sigma_f4
        Tmax_iso[i] = np.max(np.abs(z_mc))

    p_Q4_iso = float((np.sum(Q4_iso >= Q4_obs) + 1) / (n_mc + 1))
    p_Tmax_iso = float((np.sum(Tmax_iso >= T_max_obs) + 1) / (n_mc + 1))
    F0_Tobs = float(np.mean(Tmax_iso <= T_max_obs))

    n_mc_dip = min(2000, n_mc)
    Q4_dip = np.empty(n_mc_dip, dtype=np.float64)
    Tmax_dip = np.empty(n_mc_dip, dtype=np.float64)
    for i in range(n_mc_dip):
        u_mc = sample_exposure_sky(rng, n_ev, cdf_z, z_grid, dipole_vec=dipole_vec)
        v_mc = np.mean(real_y4_basis(u_mc), axis=0) - mu_Y4
        Q4_dip[i] = n_ev * (v_mc @ cov_inv @ v_mc)
        z_mc = math.sqrt(n_ev) * (C_rot @ v_mc) / sigma_f4
        Tmax_dip[i] = np.max(np.abs(z_mc))

    p_Q4_dip = float((np.sum(Q4_dip >= Q4_obs) + 1) / (n_mc_dip + 1))
    p_Tmax_dip = float((np.sum(Tmax_dip >= T_max_obs) + 1) / (n_mc_dip + 1))

    return {
        "n_events": n_ev,
        "Q4_obs": Q4_obs,
        "p_Q4_chi2": p_Q4_chi2,
        "p_Q4_mc_iso": p_Q4_iso,
        "p_Q4_mc_dipole": p_Q4_dip,
        "T_max_obs": T_max_obs,
        "F0_Tobs_lower_tail": F0_Tobs,
        "eps_hat_at_Tmax": eps_best_obs,
        "p_Tmax_mc_iso_lee": p_Tmax_iso,
        "p_Tmax_mc_dipole_lee": p_Tmax_dip,
        "Tmax_null_median": float(np.median(Tmax_iso)),
        "Tmax_null_95_crit": float(np.quantile(Tmax_iso, 0.95)),
        "Q4_null_95_crit": float(np.quantile(Q4_iso, 0.95)),
        "equatorial_frame": {"z": float(z_obs[0]), "eps_hat": float(eps_hat_obs[0]), "p_local": float(2 * stats.norm.sf(abs(z_obs[0])))},
        "galactic_frame": {"z": float(z_obs[1]), "eps_hat": float(eps_hat_obs[1]), "p_local": float(2 * stats.norm.sf(abs(z_obs[1])))},
    }


def run_injection_recovery(
    n_events: int,
    C_rot: np.ndarray,
    mu_Y4: np.ndarray,
    sigma_f4: np.ndarray,
    cdf_z: np.ndarray,
    z_grid: np.ndarray,
    Tmax_obs: float,
    F0_Tobs: float,
    Tmax_null_med: float,
    Tmax_crit_95: float,
    eps_grid: list[float],
    n_trials: int = 1200,
    seed: int = 20270202,
) -> dict[str, Any]:
    """Independent Haar-orientation, random-sign (+/-eps) injection-recovery reporting CLs, expected, and 90% power."""
    rng = np.random.default_rng(seed)
    curve = []
    for eps in eps_grid:
        rots = random_haar_rotations(rng, n_trials)
        signs = rng.choice([-1.0, 1.0], size=n_trials)
        t_vals = np.empty(n_trials, dtype=np.float64)
        for j in range(n_trials):
            u_inj = sample_exposure_sky(rng, n_events, cdf_z, z_grid, cubic_eps=float(signs[j] * eps), cubic_R=rots[j])
            v_inj = np.mean(real_y4_basis(u_inj), axis=0) - mu_Y4
            z_inj = math.sqrt(n_events) * (C_rot @ v_inj) / sigma_f4
            t_vals[j] = np.max(np.abs(z_inj))
        f_eps_obs = float(np.mean(t_vals <= Tmax_obs))
        cls_val = f_eps_obs / max(F0_Tobs, 1e-6)
        f_eps_med = float(np.mean(t_vals <= Tmax_null_med))
        power_05 = float(np.mean(t_vals >= Tmax_crit_95))
        curve.append(
            {
                "eps_true": eps,
                "peak_to_valley_contrast": round((2.0 / 3.0) * eps, 4),
                "F_eps_Tobs": f_eps_obs,
                "CLs": cls_val,
                "F_eps_Tmed_expected": f_eps_med,
                "power_at_alpha05": power_05,
                "median_Tmax": float(np.median(t_vals)),
            }
        )

    def bracketed_crossing(xs: list[float], ys: list[float], target: float, descending: bool) -> float:
        for i in range(len(xs) - 1):
            y0, y1 = ys[i], ys[i + 1]
            if descending and y0 >= target >= y1 and y0 != y1:
                return float(xs[i] + (xs[i + 1] - xs[i]) * (target - y0) / (y1 - y0))
            if (not descending) and y0 <= target <= y1 and y0 != y1:
                return float(xs[i] + (xs[i + 1] - xs[i]) * (target - y0) / (y1 - y0))
        return float("nan")

    eps_vals = [c["eps_true"] for c in curve]
    eps_95_cls = bracketed_crossing(eps_vals, [c["CLs"] for c in curve], 0.05, descending=True)
    eps_95_expected_med = bracketed_crossing(eps_vals, [c["F_eps_Tmed_expected"] for c in curve], 0.05, descending=True)
    eps_90_power = bracketed_crossing(eps_vals, [c["power_at_alpha05"] for c in curve], 0.90, descending=False)

    return {
        "n_events": n_events,
        "n_trials_per_eps": n_trials,
        "orientation_model": "independent Haar SO(3) + symmetric +/-eps sign",
        "eps_95_CLs_upper_bound": eps_95_cls,
        "peak_to_valley_95_CLs": (2.0 / 3.0) * eps_95_cls if math.isfinite(eps_95_cls) else float("nan"),
        "eps_95_expected_median_limit": eps_95_expected_med,
        "peak_to_valley_95_expected_median": (2.0 / 3.0) * eps_95_expected_med if math.isfinite(eps_95_expected_med) else float("nan"),
        "eps_90_discovery_power": eps_90_power,
        "peak_to_valley_90_discovery_power": (2.0 / 3.0) * eps_90_power if math.isfinite(eps_90_power) else float("nan"),
        "curve": curve,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Test 1: Pierre Auger cubic-lattice l=4 anisotropy audit.")
    parser.add_argument("--data-dir", type=Path, default=Path("data/auger"))
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "results" / "test1_auger_lattice.json",
    )
    args = parser.parse_args()

    t0 = time.time()
    sd1500 = load_auger_csv_dedup(args.data_dir / "summary" / "dataSummarySD1500.csv")
    inclined = load_auger_csv_dedup(args.data_dir / "summary" / "dataSummaryInclined.csv")
    cross_overlap = len(sd1500["ids"].intersection(inclined["ids"]))
    print(
        f"Deduplicated SD1500: {sd1500['n_unique_showers']} unique ({sd1500['n_duplicate_rows_removed']} multi-eye dupes removed) | "
        f"Inclined: {inclined['n_unique_showers']} unique ({inclined['n_duplicate_rows_removed']} dupes) | cross-overlap={cross_overlap}"
    )

    z_raw = np.linspace(-1.0, 1.0, 4001)
    dec_raw = np.arcsin(z_raw)
    z_vert, cdf_vert = build_clean_cdf(z_raw, sommers_exposure(dec_raw, 60.0))

    dec_4 = np.deg2rad(sd1500["dec"][sd1500["energy"] >= 4.0])
    ks_stat, ks_p = stats.kstest(np.sin(dec_4), lambda x: np.interp(x, z_vert, cdf_vert))
    print(f"Auger SD1500 (unique E>=4 EeV, N={len(dec_4)}) Sommers exposure KS test: D={ks_stat:.4f}, p={ks_p:.4f}")

    rotations = generate_so3_bank(1000, seed=20270102)
    C_rot = build_cubic_coefficients_in_y4(rotations)

    mu_vert, cov_vert = exposure_y4_moments(lambda d: sommers_exposure(d, 60.0))
    cov_inv_vert = np.linalg.inv(cov_vert)
    sigma_f4_vert = np.sqrt(np.einsum("ri,ij,rj->r", C_rot, cov_vert, C_rot))

    d_unit = radec_to_unit(np.array([AUGER_DIPOLE_RA_DEG]), np.array([AUGER_DIPOLE_DEC_DEG]))[0]
    dipole_vec = AUGER_DIPOLE_AMP * d_unit

    bands: dict[str, Any] = {}
    for label, e_cut, n_mc in [
        ("SD1500_vertical_E10EeV_primary", 10.0, 10000),
        ("SD1500_vertical_E8EeV", 8.0, 5000),
        ("SD1500_vertical_E20EeV", 20.0, 5000),
    ]:
        mask = sd1500["energy"] >= e_cut
        u_obs = radec_to_unit(sd1500["ra"][mask], sd1500["dec"][mask])
        res = evaluate_sample(
            u_obs, C_rot, mu_vert, cov_inv_vert, sigma_f4_vert, cdf_vert, z_vert, n_mc, dipole_vec, seed=100 + int(e_cut)
        )
        res["energy_cut_EeV"] = e_cut
        bands[label] = res
        print(
            f"[{label}] N={res['n_events']} | Q4={res['Q4_obs']:.2f} (p_iso={res['p_Q4_mc_iso']:.4f}, p_dip={res['p_Q4_mc_dipole']:.4f}) "
            f"| Tmax={res['T_max_obs']:.2f} (p_LEE_iso={res['p_Tmax_mc_iso_lee']:.4f}, p_LEE_dip={res['p_Tmax_mc_dipole_lee']:.4f})"
        )

    with (args.data_dir / "sd1500exposure.csv").open() as f:
        vert_exp_total = float(list(csv.DictReader(f))[-1]["sd_exposure"])
    with (args.data_dir / "sd1500exposureInclined.csv").open() as f:
        inc_exp_total = float(list(csv.DictReader(f))[-1]["sd_exposure"])

    def combined_exposure(d: np.ndarray) -> np.ndarray:
        ev = sommers_exposure(d, 60.0)
        ei = sommers_exposure_band(d, 60.0, 80.0)
        int_v = float(np.trapezoid(sommers_exposure(dec_raw, 60.0), z_raw))
        int_i = float(np.trapezoid(sommers_exposure_band(dec_raw, 60.0, 80.0), z_raw))
        return (vert_exp_total / int_v) * ev + (inc_exp_total / int_i) * ei

    z_comb, cdf_comb = build_clean_cdf(z_raw, combined_exposure(dec_raw))
    mu_comb, cov_comb = exposure_y4_moments(combined_exposure)
    cov_inv_comb = np.linalg.inv(cov_comb)
    sigma_f4_comb = np.sqrt(np.einsum("ri,ij,rj->r", C_rot, cov_comb, C_rot))

    mask_v10 = sd1500["energy"] >= 10.0
    mask_i10 = inclined["energy"] >= 10.0
    u_comb10 = np.vstack(
        [
            radec_to_unit(sd1500["ra"][mask_v10], sd1500["dec"][mask_v10]),
            radec_to_unit(inclined["ra"][mask_i10], inclined["dec"][mask_i10]),
        ]
    )
    res_comb10 = evaluate_sample(
        u_comb10, C_rot, mu_comb, cov_inv_comb, sigma_f4_comb, cdf_comb, z_comb, 10000, dipole_vec, seed=8010
    )
    res_comb10["energy_cut_EeV"] = 10.0
    res_comb10["vert_exp_km2_sr_yr"] = vert_exp_total
    res_comb10["inc_exp_km2_sr_yr"] = inc_exp_total
    bands["SD1500_plus_Inclined_E10EeV"] = res_comb10
    print(
        f"[Combined E>=10 EeV] N={res_comb10['n_events']} | Q4={res_comb10['Q4_obs']:.2f} "
        f"(p_iso={res_comb10['p_Q4_mc_iso']:.4f}) | Tmax={res_comb10['T_max_obs']:.2f} "
        f"(p_LEE_iso={res_comb10['p_Tmax_mc_iso_lee']:.4f})"
    )

    eps_grid = [0.0, 0.15, 0.25, 0.35, 0.42, 0.50, 0.58, 0.68, 0.80]
    p1 = bands["SD1500_vertical_E10EeV_primary"]
    inj_primary = run_injection_recovery(
        p1["n_events"], C_rot, mu_vert, sigma_f4_vert, cdf_vert, z_vert,
        p1["T_max_obs"], p1["F0_Tobs_lower_tail"], p1["Tmax_null_median"], p1["Tmax_null_95_crit"],
        eps_grid, n_trials=1200, seed=20270202,
    )
    inj_comb = run_injection_recovery(
        res_comb10["n_events"], C_rot, mu_comb, sigma_f4_comb, cdf_comb, z_comb,
        res_comb10["T_max_obs"], res_comb10["F0_Tobs_lower_tail"], res_comb10["Tmax_null_median"], res_comb10["Tmax_null_95_crit"],
        eps_grid, n_trials=1200, seed=20270203,
    )
    print(
        f"Vertical E>=10: CLs_95 <= {inj_primary['eps_95_CLs_upper_bound']:.3f} (PV<={inj_primary['peak_to_valley_95_CLs']*100:.1f}%) | "
        f"Expected_med <= {inj_primary['eps_95_expected_median_limit']:.3f} | 90%_power = {inj_primary['eps_90_discovery_power']:.3f}"
    )
    print(
        f"Combined E>=10: CLs_95 <= {inj_comb['eps_95_CLs_upper_bound']:.3f} (PV<={inj_comb['peak_to_valley_95_CLs']*100:.1f}%) | "
        f"Expected_med <= {inj_comb['eps_95_expected_median_limit']:.3f} | 90%_power = {inj_comb['eps_90_discovery_power']:.3f}"
    )

    out = {
        "test": "Test 1: Phenomenological l=4 Cubic-Lattice Anisotropy in UHECRs",
        "dataset": "Pierre Auger Observatory Open Data Release 3 (Zenodo 10.5281/zenodo.10488964)",
        "deduplication": {
            "sd1500_valid_rows": sd1500["n_valid_rows"],
            "sd1500_unique_showers": sd1500["n_unique_showers"],
            "sd1500_multi_eye_dupes_removed": sd1500["n_duplicate_rows_removed"],
            "inclined_unique_showers": inclined["n_unique_showers"],
            "cross_catalog_overlap": cross_overlap,
        },
        "n_so3_bank_orientations": len(rotations),
        "exposure_validation_ks_E4EeV": {"D": float(ks_stat), "p": float(ks_p), "n_unique_events": int(len(dec_4))},
        "bands": bands,
        "injection_recovery_vertical_E10": inj_primary,
        "injection_recovery_combined_E10": inj_comb,
        "runtime_sec": round(time.time() - t0, 2),
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Saved Test 1 results -> {args.out} in {out['runtime_sec']}s")


if __name__ == "__main__":
    main()
