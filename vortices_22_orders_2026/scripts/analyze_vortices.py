#!/usr/bin/env python3
"""
Vortices Across 22+ Orders of Magnitude:
Empirical Scaling, Regime-Dependent Rossby Transition & Cosmic Spin Symmetry.

Primary observational datasets (unmodified public archives):
  1. NOAA NCEI IBTrACS v04r01 (1980-present tropical cyclones)
  2. NOAA SPC US Tornado Database (1950-2025)
  3. AVISO+ py-eddy-tracker Global Satellite Altimetry Eddies (2019-02-23)
  4. SPARC Galaxy Rotation Curve Catalog (Lelli et al. 2016)
  5. SDSS Galaxy Zoo 1 Data Release Table 2 (Lintott et al. 2011)
  + Illustrative laboratory drain benchmarks (Shapiro 1962; Andersen et al. 2003)
"""

import hashlib
import json
import math
import os
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw_sources"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Physical constants (SI)
OMEGA_EARTH = 7.2921159e-5  # rad/s (Earth sidereal rotation rate)
KPC_TO_M = 3.085677581491367e19  # m
LY_TO_M = 9.4607304725808e15  # m (Julian light-year)
NM_TO_M = 1852.0  # m
KT_TO_MS = 0.5144444444444445  # m/s
YD_TO_M = 0.9144  # m
MPH_TO_MS = 0.44704  # m/s
YEAR_S = 365.25 * 86400.0  # s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def summary_stats(arr: np.ndarray) -> dict:
    arr = np.asarray(arr, dtype=float)
    arr = arr[np.isfinite(arr) & (arr > 0)]
    if len(arr) == 0:
        return {"n": 0}
    log_a = np.log10(arr)
    return {
        "n": int(len(arr)),
        "median": float(np.median(arr)),
        "iqr_low": float(np.percentile(arr, 25)),
        "iqr_high": float(np.percentile(arr, 75)),
        "p05": float(np.percentile(arr, 5)),
        "p95": float(np.percentile(arr, 95)),
        "min": float(np.min(arr)),
        "max": float(np.max(arr)),
        "geom_mean": float(10.0 ** np.mean(log_a)),
        "log10_mean": float(np.mean(log_a)),
        "log10_std": float(np.std(log_a, ddof=1)) if len(arr) > 1 else 0.0,
    }


def analyze_tornadoes() -> tuple[dict, pd.DataFrame]:
    path = RAW_DIR / "1950-2025_actual_tornadoes.csv"
    df = pd.read_csv(path, low_memory=False)
    total_rows = len(df)

    # Filter valid rated tornadoes with positive width and valid start latitude
    # SPC uses mag == -9 for unknown EF rating
    valid = df[(df["mag"] >= 0) & (df["mag"] <= 5) & (df["wid"] > 0) & (df["slat"].abs() > 1.0)].copy()

    # NWS Enhanced Fujita damage-based 3-sec gust midpoints (mph):
    # EF0: 65-85 (75), EF1: 86-110 (98), EF2: 111-135 (123),
    # EF3: 136-165 (150.5), EF4: 166-200 (183), EF5: >200 (215 conservative proxy)
    ef_mph = {0: 75.0, 1: 98.0, 2: 123.0, 3: 150.5, 4: 183.0, 5: 215.0}
    valid["V_ms"] = valid["mag"].map(ef_mph) * MPH_TO_MS
    valid["D_m"] = valid["wid"] * YD_TO_M
    valid["R_m"] = 0.5 * valid["D_m"]
    valid["f_s"] = 2.0 * OMEGA_EARTH * np.sin(np.deg2rad(valid["slat"].abs()))
    valid["Ro"] = valid["V_ms"] / (valid["f_s"] * valid["R_m"])
    valid["T_s"] = 2.0 * np.pi * valid["R_m"] / valid["V_ms"]
    valid["Gamma_m2s"] = 2.0 * np.pi * valid["R_m"] * valid["V_ms"]

    ef_era = valid[valid["yr"] >= 2007].copy()

    res = {
        "source": "NOAA Storm Prediction Center (SPC) 1950-2025 Actual Tornadoes",
        "file": path.name,
        "total_rows": int(total_rows),
        "valid_rated_n": int(len(valid)),
        "ef_era_2007_2025_n": int(len(ef_era)),
        "R_m": summary_stats(valid["R_m"].values),
        "V_ms": summary_stats(valid["V_ms"].values),
        "T_s": summary_stats(valid["T_s"].values),
        "Gamma_m2s": summary_stats(valid["Gamma_m2s"].values),
        "Ro": summary_stats(valid["Ro"].values),
        "ef_era_R_m": summary_stats(ef_era["R_m"].values),
        "ef_era_Ro": summary_stats(ef_era["Ro"].values),
        "frac_Ro_gt_100": float((valid["Ro"] > 100.0).mean()),
        "frac_Ro_gt_10": float((valid["Ro"] > 10.0).mean()),
        "proxy_note": (
            "Wind speeds are NWS damage-based EF/F-scale midpoints (EF5 proxied at 215 mph); "
            "damage path width is a proxy for funnel diameter (average width pre-1995, max width 1995+)."
        ),
    }
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "slat"]].assign(regime="Tornadoes")


def analyze_hurricanes() -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    path = RAW_DIR / "ibtracs.since1980.list.v04r01.csv"
    usecols = [
        "SID", "SEASON", "BASIN", "NATURE", "TRACK_TYPE",
        "LAT", "LON", "USA_WIND", "USA_RMW", "USA_ROCI", "WMO_WIND",
    ]
    df = pd.read_csv(path, skiprows=[1], usecols=usecols, low_memory=False)
    total_obs = len(df)
    total_storms_all = df["SID"].nunique()

    # Exclude provisional spur tracks so genesis & storm counts use main tracks only
    df_main = df[df["TRACK_TYPE"].astype(str).str.strip().isin(["main", "PROVISIONAL"])].copy()
    if len(df_main) == 0:
        df_main = df.copy()
    for col in ["LAT", "LON", "USA_WIND", "USA_RMW", "USA_ROCI", "WMO_WIND"]:
        df_main[col] = pd.to_numeric(df_main[col], errors="coerce")

    # Genesis latitude & hemisphere analysis on main tracks (first valid LAT where NATURE == 'TS')
    ts_only = df_main[df_main["NATURE"].astype(str).str.strip() == "TS"].copy()
    first_ts = ts_only.dropna(subset=["LAT"]).groupby("SID", as_index=False).first()
    nh_storms = int((first_ts["LAT"] > 0).sum())
    sh_storms = int((first_ts["LAT"] < 0).sum())
    eq_gap_5deg = int((first_ts["LAT"].abs() < 5.0).sum())
    eq_gap_3deg = int((first_ts["LAT"].abs() < 3.0).sum())
    eq_gap_frac_5deg = float((first_ts["LAT"].abs() < 5.0).mean())

    # Peak-intensity tropical cyclone core (NATURE == 'TS', USA_WIND >= 34 kt, USA_RMW > 0, |LAT| >= 5 deg)
    # Using strict same-row selection (idxmax / drop_duplicates after sorting) to prevent any column mixing!
    core_obs = ts_only[
        (ts_only["USA_WIND"] >= 34.0)
        & (ts_only["USA_RMW"] > 0.0)
        & (ts_only["LAT"].abs() >= 5.0)
    ].copy()
    core_peak = (
        core_obs.sort_values(["USA_WIND", "USA_RMW"], ascending=[False, True])
        .drop_duplicates(subset=["SID"], keep="first")
        .copy()
    )
    core_peak["R_m"] = core_peak["USA_RMW"] * NM_TO_M
    core_peak["V_ms"] = core_peak["USA_WIND"] * KT_TO_MS
    core_peak["f_s"] = 2.0 * OMEGA_EARTH * np.sin(np.deg2rad(core_peak["LAT"].abs()))
    core_peak["Ro"] = core_peak["V_ms"] / (core_peak["f_s"] * core_peak["R_m"])
    core_peak["T_s"] = 2.0 * np.pi * core_peak["R_m"] / core_peak["V_ms"]
    core_peak["Gamma_m2s"] = 2.0 * np.pi * core_peak["R_m"] * core_peak["V_ms"]

    # Hurricane-strength subset (>= 64 kt) for sensitivity check
    hurr_only_peak = core_peak[core_peak["USA_WIND"] >= 64.0].copy()

    # Outer synoptic circulation: REQUIRE BOTH USA_RMW > 0 and USA_ROCI > 0 on the SAME observation row!
    outer_obs = ts_only[
        (ts_only["USA_WIND"] >= 34.0)
        & (ts_only["USA_RMW"] > 0.0)
        & (ts_only["USA_ROCI"] > 0.0)
        & (ts_only["USA_ROCI"] >= ts_only["USA_RMW"])
        & (ts_only["LAT"].abs() >= 5.0)
    ].copy()
    outer_peak = (
        outer_obs.sort_values(["USA_WIND", "USA_ROCI"], ascending=[False, False])
        .drop_duplicates(subset=["SID"], keep="first")
        .copy()
    )
    outer_peak["R_m"] = outer_peak["USA_ROCI"] * NM_TO_M
    outer_peak["V_max_ms"] = outer_peak["USA_WIND"] * KT_TO_MS
    outer_peak["f_s"] = 2.0 * OMEGA_EARTH * np.sin(np.deg2rad(outer_peak["LAT"].abs()))

    # Sensitivity across modified-Rankine radial decay exponents alpha in [0.4, 0.5, 0.6, 0.7, 0.8]
    rankine_sensitivity = {}
    for alpha in [0.4, 0.5, 0.6, 0.7, 0.8]:
        v_out = outer_peak["V_max_ms"] * np.power(outer_peak["USA_RMW"] / outer_peak["USA_ROCI"], alpha)
        ro_out = v_out / (outer_peak["f_s"] * outer_peak["R_m"])
        rankine_sensitivity[f"alpha_{alpha:.1f}"] = {
            "median_V_ms": float(np.median(v_out)),
            "median_Ro": float(np.median(ro_out)),
            "frac_Ro_lt_1": float((ro_out < 1.0).mean()),
        }

    # Nominal alpha = 0.6
    outer_peak["V_outer_ms"] = outer_peak["V_max_ms"] * np.power(
        outer_peak["USA_RMW"] / outer_peak["USA_ROCI"], 0.6
    )
    outer_peak["Ro_outer_rankine"] = outer_peak["V_outer_ms"] / (outer_peak["f_s"] * outer_peak["R_m"])
    outer_peak["Ro_outer_vmax"] = outer_peak["V_max_ms"] / (outer_peak["f_s"] * outer_peak["R_m"])
    outer_peak["T_s"] = 2.0 * np.pi * outer_peak["R_m"] / outer_peak["V_outer_ms"]
    outer_peak["Gamma_m2s"] = 2.0 * np.pi * outer_peak["R_m"] * outer_peak["V_outer_ms"]

    res = {
        "source": "NOAA NCEI IBTrACS v04r01 (since 1980, main tracks, NATURE=TS)",
        "file": path.name,
        "total_track_observations": int(total_obs),
        "total_unique_storms_all": int(total_storms_all),
        "total_unique_ts_main_storms": int(len(first_ts)),
        "nh_storms": nh_storms,
        "sh_storms": sh_storms,
        "spin_direction_note": (
            "IBTrACS records hemisphere (NH/SH) and equatorial genesis gap, not observed spin sense; "
            "cyclonic rotation (CCW in NH, CW in SH) follows established geostrophic/gradient-wind dynamics."
        ),
        "genesis_within_5deg_equator_n": eq_gap_5deg,
        "genesis_within_5deg_equator_frac": eq_gap_frac_5deg,
        "genesis_within_3deg_equator_n": eq_gap_3deg,
        "core_peak_storms_n": int(len(core_peak)),
        "core_hurricane_ge64kt_n": int(len(hurr_only_peak)),
        "core_hurricane_ge64kt_Ro_med": float(np.median(hurr_only_peak["Ro"])),
        "core_obs_n": int(len(core_obs)),
        "core_R_m": summary_stats(core_peak["R_m"].values),
        "core_V_ms": summary_stats(core_peak["V_ms"].values),
        "core_T_s": summary_stats(core_peak["T_s"].values),
        "core_Gamma_m2s": summary_stats(core_peak["Gamma_m2s"].values),
        "core_Ro": summary_stats(core_peak["Ro"].values),
        "outer_peak_storms_n": int(len(outer_peak)),
        "outer_R_m": summary_stats(outer_peak["R_m"].values),
        "outer_V_ms": summary_stats(outer_peak["V_outer_ms"].values),
        "outer_T_s": summary_stats(outer_peak["T_s"].values),
        "outer_Gamma_m2s": summary_stats(outer_peak["Gamma_m2s"].values),
        "outer_Ro_rankine": summary_stats(outer_peak["Ro_outer_rankine"].values),
        "outer_Ro_vmax": summary_stats(outer_peak["Ro_outer_vmax"].values),
        "outer_frac_Ro_lt_1": float((outer_peak["Ro_outer_rankine"] < 1.0).mean()),
        "outer_rankine_sensitivity": rankine_sensitivity,
    }
    df_core = core_peak[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Tropical Cyclone Core (RMW)")
    df_outer = outer_peak[["R_m", "V_outer_ms", "T_s", "Gamma_m2s", "Ro_outer_rankine"]].rename(
        columns={"V_outer_ms": "V_ms", "Ro_outer_rankine": "Ro"}
    ).assign(regime="Tropical Cyclone Outer (ROCI)")
    return res, df_core, df_outer


def read_cf_var(h5file: h5py.File, key: str) -> np.ndarray:
    ds = h5file[key]
    raw = np.asarray(ds[:], dtype=float)
    fill = ds.attrs.get("_FillValue", None)
    if fill is not None:
        fv = float(fill.flat[0]) if isinstance(fill, np.ndarray) else float(fill)
        raw = np.where(raw == fv, np.nan, raw)
    sf = ds.attrs.get("scale_factor", 1.0)
    ao = ds.attrs.get("add_offset", 0.0)
    if isinstance(sf, np.ndarray):
        sf = float(sf.flat[0])
    if isinstance(ao, np.ndarray):
        ao = float(ao.flat[0])
    return raw * float(sf) + float(ao)


def analyze_ocean_eddies() -> tuple[dict, pd.DataFrame]:
    rows = []
    counts = {}
    for pol, fn in [("Anticyclonic", "Anticyclonic_20190223.nc"), ("Cyclonic", "Cyclonic_20190223.nc")]:
        path = RAW_DIR / fn
        with h5py.File(path, "r") as f:
            lat = read_cf_var(f, "latitude")
            lon = read_cf_var(f, "longitude")
            r_speed = read_cf_var(f, "speed_radius")  # m
            r_eff = read_cf_var(f, "effective_radius")  # m
            v_speed = read_cf_var(f, "speed_average")  # m/s
            amp = read_cf_var(f, "amplitude")  # m
        counts[pol] = int(len(lat))
        sub = pd.DataFrame({
            "polarity": pol,
            "lat": lat,
            "lon": lon,
            "R_m": r_speed,
            "R_eff_m": r_eff,
            "V_ms": v_speed,
            "amp_m": amp,
        })
        rows.append(sub)

    df = pd.concat(rows, ignore_index=True)
    total_n = len(df)
    # Exclude equatorial band |lat| < 5 deg where geostrophic f -> 0
    valid = df[(df["lat"].abs() >= 5.0) & (df["R_m"] > 0) & (df["V_ms"] > 0)].copy()
    valid["f_s"] = 2.0 * OMEGA_EARTH * np.sin(np.deg2rad(valid["lat"].abs()))
    valid["Ro"] = valid["V_ms"] / (valid["f_s"] * valid["R_m"])
    valid["T_s"] = 2.0 * np.pi * valid["R_m"] / valid["V_ms"]
    valid["Gamma_m2s"] = 2.0 * np.pi * valid["R_m"] * valid["V_ms"]

    nh_n = int((valid["lat"] > 0).sum())
    sh_n = int((valid["lat"] < 0).sum())

    res = {
        "source": "AVISO+ py-eddy-tracker Global Satellite Altimetry Snapshot (2019-02-23)",
        "files": ["Anticyclonic_20190223.nc", "Cyclonic_20190223.nc"],
        "total_eddies": int(total_n),
        "anticyclonic_total": counts["Anticyclonic"],
        "cyclonic_total": counts["Cyclonic"],
        "non_equatorial_valid_n": int(len(valid)),
        "nh_valid_n": nh_n,
        "sh_valid_n": sh_n,
        "R_m": summary_stats(valid["R_m"].values),
        "R_eff_m": summary_stats(valid["R_eff_m"].values),
        "V_ms": summary_stats(valid["V_ms"].values),
        "T_s": summary_stats(valid["T_s"].values),
        "Gamma_m2s": summary_stats(valid["Gamma_m2s"].values),
        "Ro": summary_stats(valid["Ro"].values),
        "frac_Ro_lt_0_2": float((valid["Ro"] < 0.2).mean()),
        "frac_Ro_lt_1_0": float((valid["Ro"] < 1.0).mean()),
    }
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Ocean Eddies")


def analyze_sparc_galaxies() -> tuple[dict, pd.DataFrame]:
    path = RAW_DIR / "SPARC_Lelli2016c.mrt"
    with open(path, "r") as f:
        lines = f.readlines()
    sep_indices = [i for i, l in enumerate(lines) if l.startswith("---")]
    data_start = sep_indices[-1] + 1

    records = []
    for line in lines[data_start:]:
        parts = line.split()
        if len(parts) < 18:
            continue
        try:
            records.append({
                "Galaxy": parts[0],
                "Reff_kpc": float(parts[9]),
                "Rdisk_kpc": float(parts[11]),
                "RHI_kpc": float(parts[14]),
                "Vflat_kms": float(parts[15]),
                "Q": int(parts[17]),
            })
        except ValueError:
            continue

    df = pd.DataFrame(records)
    valid = df[(df["Vflat_kms"] > 0) & (df["Rdisk_kpc"] > 0)].copy()
    valid["R_opt_m"] = 3.2 * valid["Rdisk_kpc"] * KPC_TO_M
    valid["R_eff_m"] = valid["Reff_kpc"] * KPC_TO_M
    valid["R_m"] = valid["R_opt_m"]
    valid["V_ms"] = valid["Vflat_kms"] * 1000.0
    valid["T_s"] = 2.0 * np.pi * valid["R_m"] / valid["V_ms"]
    valid["T_Myr"] = valid["T_s"] / (1e6 * YEAR_S)
    valid["Gamma_m2s"] = 2.0 * np.pi * valid["R_m"] * valid["V_ms"]
    valid["Ro"] = np.nan

    r_max_m = float(valid["R_m"].max())
    res = {
        "source": "SPARC Galaxy Rotation Curve Catalog (Lelli, McGaugh & Schombert 2016, AJ 152, 157)",
        "file": path.name,
        "total_galaxies": int(len(df)),
        "valid_vflat_n": int(len(valid)),
        "radius_definition": "R_opt = 3.2 * R_disk (optical disk radius); Reff sensitivity also reported",
        "r_max_kpc": float(r_max_m / KPC_TO_M),
        "r_max_ly": float(r_max_m / LY_TO_M),
        "R_m": summary_stats(valid["R_m"].values),
        "R_eff_m": summary_stats(valid["R_eff_m"].values),
        "V_ms": summary_stats(valid["V_ms"].values),
        "T_s": summary_stats(valid["T_s"].values),
        "T_Myr": summary_stats(valid["T_Myr"].values),
        "Gamma_m2s": summary_stats(valid["Gamma_m2s"].values),
        "note_rossby": "Galaxies are self-gravitating extragalactic disks; Earth Coriolis Rossby number is not physically applicable.",
    }
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Spiral Galaxies")


def parse_sexagesimal_deg(series: pd.Series, is_ra: bool = False) -> np.ndarray:
    parts = series.astype(str).str.strip().str.split(":", expand=True)
    d = parts[0].astype(float)
    m = parts[1].astype(float)
    s = parts[2].astype(float)
    if is_ra:
        return 15.0 * (d + m / 60.0 + s / 3600.0)
    sign = np.where(parts[0].str.startswith("-"), -1.0, 1.0)
    return sign * (np.abs(d) + m / 60.0 + s / 3600.0)


def fit_sky_monopole_dipole(ra_deg: np.ndarray, dec_deg: np.ndarray, y_acw: np.ndarray) -> dict:
    """
    OLS/linear probability monopole + 3D sky dipole fit:
      y_i = b0 + d_x cos(dec)cos(ra) + d_y cos(dec)sin(ra) + d_z sin(dec)
    with Wald chi^2 (3 dof) testing H0: (d_x, d_y, d_z) = (0, 0, 0).
    """
    ra = np.deg2rad(ra_deg)
    dec = np.deg2rad(dec_deg)
    ux = np.cos(dec) * np.cos(ra)
    uy = np.cos(dec) * np.sin(ra)
    uz = np.sin(dec)
    X = np.column_stack([np.ones_like(ux), ux, uy, uz])
    y = y_acw.astype(float)
    n = len(y)

    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    sigma2 = float((resid @ resid) / (n - 4))
    cov = sigma2 * XtX_inv

    d_vec = beta[1:4]
    cov_d = cov[1:4, 1:4]
    chi2_dip = float(d_vec.T @ np.linalg.inv(cov_d) @ d_vec)
    p_dip = float(stats.chi2.sf(chi2_dip, df=3))
    amp = float(np.linalg.norm(d_vec))
    return {
        "n": int(n),
        "monopole_acw": round(float(beta[0]), 6),
        "monopole_se": round(float(math.sqrt(cov[0, 0])), 6),
        "dipole_vec": [round(float(v), 6) for v in d_vec],
        "dipole_amplitude": round(amp, 6),
        "dipole_chi2_3dof": round(chi2_dip, 4),
        "dipole_p_value": round(p_dip, 4),
    }


def analyze_galaxy_zoo() -> dict:
    path = RAW_DIR / "GalaxyZoo1_DR_table2.csv.gz"
    df = pd.read_csv(path)
    total_n = len(df)

    thresholds = {}
    for label, mask_cw, mask_acw in [
        ("clean_80pct (P>=0.8)", df["P_CW"] >= 0.8, df["P_ACW"] >= 0.8),
        ("superclean_95pct (P>=0.95)", df["P_CW"] >= 0.95, df["P_ACW"] >= 0.95),
        ("majority_50pct (P>0.5)", df["P_CW"] > 0.5, df["P_ACW"] > 0.5),
        ("spiral_flag_plurality (SPIRAL=1, P_CW!=P_ACW)", (df["SPIRAL"] == 1) & (df["P_CW"] > df["P_ACW"]), (df["SPIRAL"] == 1) & (df["P_ACW"] > df["P_CW"])),
    ]:
        n_cw = int(mask_cw.sum())
        n_acw = int(mask_acw.sum())
        n_tot = n_cw + n_acw
        f_acw = n_acw / n_tot
        f_cw = n_cw / n_tot
        asym = (n_acw - n_cw) / n_tot
        z_stat = (n_acw - 0.5 * n_tot) / math.sqrt(0.25 * n_tot)
        p_val = float(stats.binomtest(n_acw, n_tot, 0.5).pvalue)
        thresholds[label] = {
            "n_cw": n_cw,
            "n_acw": n_acw,
            "n_total": n_tot,
            "frac_cw": round(f_cw, 6),
            "frac_acw": round(f_acw, 6),
            "asymmetry_acw_minus_cw": round(asym, 6),
            "z_score_raw": round(z_stat, 3),
            "p_value_raw": p_val,
        }

    # Parse RA & DEC for equatorial hemisphere split AND full 3D sky monopole + dipole fit
    df["ra_deg"] = parse_sexagesimal_deg(df["RA"], is_ra=True)
    df["dec_deg"] = parse_sexagesimal_deg(df["DEC"], is_ra=False)

    clean = df[(df["P_CW"] >= 0.8) | (df["P_ACW"] >= 0.8)].copy()
    clean["is_acw"] = (clean["P_ACW"] >= 0.8).astype(int)
    dipole_3d = fit_sky_monopole_dipole(
        clean["ra_deg"].values, clean["dec_deg"].values, clean["is_acw"].values
    )

    hemi = {}
    for h_label, h_mask in [("North_DEC_ge_0", clean["dec_deg"] >= 0), ("South_DEC_lt_0", clean["dec_deg"] < 0)]:
        sub = clean[h_mask]
        n_acw = int(sub["is_acw"].sum())
        n_tot = int(len(sub))
        n_cw = n_tot - n_acw
        hemi[h_label] = {
            "n_cw": n_cw,
            "n_acw": n_acw,
            "n_total": n_tot,
            "frac_acw": round(n_acw / n_tot, 6),
            "asymmetry": round((n_acw - n_cw) / n_tot, 6),
        }
    n1, a1 = hemi["North_DEC_ge_0"]["n_total"], hemi["North_DEC_ge_0"]["n_acw"]
    n2, a2 = hemi["South_DEC_lt_0"]["n_total"], hemi["South_DEC_lt_0"]["n_acw"]
    p_pool = (a1 + a2) / (n1 + n2)
    z_ns = ((a1 / n1) - (a2 / n2)) / math.sqrt(p_pool * (1 - p_pool) * (1 / n1 + 1 / n2))
    p_ns = float(2.0 * stats.norm.sf(abs(z_ns)))

    # Land et al. (2008, MNRAS 388, 1686; arXiv:0803.3247) exact mirrored-image bias study:
    # Mirrored clean counts: 864 Z (CW) vs 905 S (ACW) -> 51.16% ACW (+1.16 pp human click bias)
    # Requiring agreement before & after mirroring: 739 Z vs 739 S (exact 50.00%, 95% upper limit 2.1% intrinsic excess)
    land_mirrored_cw = 864
    land_mirrored_acw = 905
    land_mirrored_frac = land_mirrored_acw / (land_mirrored_cw + land_mirrored_acw)
    raw_c80_frac = thresholds["clean_80pct (P>=0.8)"]["frac_acw"]
    bias_subtracted_acw = raw_c80_frac - (land_mirrored_frac - 0.5)

    return {
        "source": "SDSS Galaxy Zoo 1 Data Release Table 2 (Lintott et al. 2011, MNRAS 410, 166)",
        "file": path.name,
        "total_galaxies_in_catalog": int(total_n),
        "thresholds": thresholds,
        "hemisphere_split_clean80": hemi,
        "north_vs_south_diff_z": round(z_ns, 3),
        "north_vs_south_diff_p": round(p_ns, 4),
        "sky_dipole_3d_clean80": dipole_3d,
        "land_2008_mirrored_control": {
            "citation": "Land et al. (2008, MNRAS 388, 1686; arXiv:0803.3247)",
            "mirrored_clean_cw": land_mirrored_cw,
            "mirrored_clean_acw": land_mirrored_acw,
            "mirrored_clean_frac_acw": round(land_mirrored_frac, 6),
            "joint_agreed_cw": 739,
            "joint_agreed_acw": 739,
            "bias_subtracted_gz1_clean80_acw": round(bias_subtracted_acw, 6),
        },
        "bias_control_note": (
            "Raw GZ1 clean spirals (P>=0.8) show a 3.8% asymmetry (51.91% ACW vs 48.09% CW), "
            "with no significant 3D sky dipole (chi2=0.82, 3 dof, p=0.84) and no North/South difference (p=0.50). "
            "Land et al. (2008, arXiv:0803.3247) found 864 CW vs 905 ACW (51.16% ACW) on mirrored clean images "
            "and 739 vs 739 under joint original+mirrored agreement, consistent with human click bias and 50/50 isotropy."
        ),
    }


def lab_benchmarks() -> list[dict]:
    """
    Illustrative laboratory drain vortex benchmarks from published literature:
      1. Everyday bathtub drain funnel (Andersen et al. 2003 PRL 91, 104502; Shapiro 1962 discussion):
         R = 0.05 m (10 cm funnel diameter), V = 0.30 m/s, mid-latitude f (42.36 N)
      2. Shapiro (1962, Nature 196, 1080) settled basin float peak (~1 turn per 3.5 s at R ~ 0.015 m):
         R = 0.015 m, T = 3.5 s => V = 2*pi*R/T = 0.0269 m/s, MIT lat 42.36 N
    Clearly labeled as illustrative literature benchmarks; all power-law fits are also run without them.
    """
    f_mid = 2.0 * OMEGA_EARTH * math.sin(math.radians(42.36))
    items = [
        {
            "name": "Everyday Bathtub Drain Funnel (illustrative; Andersen et al. 2003 / Shapiro 1962)",
            "regime": "Bathtub Drain (Lab)",
            "R_m": 0.05,
            "V_ms": 0.30,
            "f_s": f_mid,
        },
        {
            "name": "Shapiro (1962) Settled Tank Float Core (illustrative; ~1 rev / 3.5 s at R=1.5 cm)",
            "regime": "Bathtub Drain (Lab)",
            "R_m": 0.015,
            "V_ms": 2.0 * math.pi * 0.015 / 3.5,
            "f_s": f_mid,
        },
    ]
    for it in items:
        R, V, f = it["R_m"], it["V_ms"], it["f_s"]
        it["T_s"] = 2.0 * math.pi * R / V
        it["Gamma_m2s"] = 2.0 * math.pi * R * V
        it["Ro"] = V / (f * R)
    return items


def fit_power_law(R: np.ndarray, Y: np.ndarray) -> dict:
    x = np.log10(np.asarray(R, dtype=float))
    y = np.log10(np.asarray(Y, dtype=float))
    res = stats.linregress(x, y)
    # Leverage of last (largest R) point in log10(R)
    x_bar = np.mean(x)
    sxx = np.sum((x - x_bar) ** 2)
    h_max = float(1.0 / len(x) + ((x[np.argmax(x)] - x_bar) ** 2) / sxx) if sxx > 0 else np.nan
    return {
        "slope": float(res.slope),
        "slope_se": float(res.stderr),
        "intercept_log10": float(res.intercept),
        "r_squared": float(res.rvalue ** 2),
        "p_value": float(res.pvalue),
        "n_points": int(len(x)),
        "max_point_leverage": round(h_max, 4),
    }


def main():
    print("Analyzing 1/5: SPC Tornadoes...")
    torn_res, df_torn = analyze_tornadoes()

    print("Analyzing 2/5: NOAA IBTrACS Tropical Cyclones (NATURE=TS, same-row paired)...")
    hurr_res, df_hurr_core, df_hurr_outer = analyze_hurricanes()

    print("Analyzing 3/5: AVISO+ Global Ocean Eddies...")
    eddy_res, df_eddy = analyze_ocean_eddies()

    print("Analyzing 4/5: SPARC Spiral Galaxies...")
    sparc_res, df_sparc = analyze_sparc_galaxies()

    print("Analyzing 5/5: SDSS Galaxy Zoo 1 Spin Symmetry & 3D Sky Dipole...")
    gz_res = analyze_galaxy_zoo()

    labs = lab_benchmarks()
    df_lab = pd.DataFrame(labs)[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime"]]

    regimes_empirical = [
        ("Tornadoes", df_torn),
        ("Tropical Cyclone Core (RMW)", df_hurr_core),
        ("Ocean Eddies", df_eddy),
        ("Tropical Cyclone Outer (ROCI)", df_hurr_outer),
        ("Spiral Galaxies", df_sparc),
    ]
    regimes_all = [("Bathtub Drain (Lab)", df_lab)] + regimes_empirical

    med_rows_all = []
    for name, d in regimes_all:
        med_rows_all.append({
            "regime": name,
            "n": int(len(d)),
            "R_med_m": float(np.median(d["R_m"])),
            "V_med_ms": float(np.median(d["V_ms"])),
            "T_med_s": float(np.median(d["T_s"])),
            "Gamma_med_m2s": float(np.median(d["Gamma_m2s"])),
            "Ro_med": float(np.nanmedian(d["Ro"])) if d["Ro"].notna().any() else None,
        })
    df_med_all = pd.DataFrame(med_rows_all)
    df_med_emp = df_med_all[df_med_all["regime"] != "Bathtub Drain (Lab)"].copy()
    df_med_no_gal = df_med_all[df_med_all["regime"] != "Spiral Galaxies"].copy()
    df_med_terr_emp = df_med_emp[df_med_emp["regime"] != "Spiral Galaxies"].copy()

    # Exact dynamic-range span checks
    r_min_lab = float(df_lab["R_m"].min())
    r_max_gal = float(df_sparc["R_m"].max())
    r_min_emp = float(df_torn["R_m"].min())
    decades_with_lab = math.log10(r_max_gal / r_min_lab)
    decades_emp_only = math.log10(r_max_gal / r_min_emp)
    decades_reff_with_lab = math.log10(float(sparc_res["R_eff_m"]["max"]) / r_min_lab)

    fits = {
        "regime_medians_all_6": {
            "Gamma_vs_R": fit_power_law(df_med_all["R_med_m"], df_med_all["Gamma_med_m2s"]),
            "T_vs_R": fit_power_law(df_med_all["R_med_m"], df_med_all["T_med_s"]),
            "V_vs_R": fit_power_law(df_med_all["R_med_m"], df_med_all["V_med_ms"]),
        },
        "regime_medians_empirical_5": {
            "Gamma_vs_R": fit_power_law(df_med_emp["R_med_m"], df_med_emp["Gamma_med_m2s"]),
            "T_vs_R": fit_power_law(df_med_emp["R_med_m"], df_med_emp["T_med_s"]),
            "V_vs_R": fit_power_law(df_med_emp["R_med_m"], df_med_emp["V_med_ms"]),
        },
        "terrestrial_only_5_with_lab": {
            "V_vs_R": fit_power_law(df_med_no_gal["R_med_m"], df_med_no_gal["V_med_ms"]),
        },
        "terrestrial_empirical_4_no_lab": {
            "V_vs_R": fit_power_law(df_med_terr_emp["R_med_m"], df_med_terr_emp["V_med_ms"]),
        },
    }

    # Balanced individual-vortex fit (seed=42) — reported with explicit note on clustered SEs
    rng = np.random.default_rng(42)
    n_bal = len(df_sparc)
    bal_parts = [df_sparc]
    for d in [df_torn, df_hurr_core, df_eddy, df_hurr_outer]:
        idx = rng.choice(len(d), size=n_bal, replace=False)
        bal_parts.append(d.iloc[idx])
    df_bal = pd.concat(bal_parts, ignore_index=True)
    fits["balanced_individual_empirical"] = {
        "n_per_regime": int(n_bal),
        "Gamma_vs_R": fit_power_law(df_bal["R_m"], df_bal["Gamma_m2s"]),
        "T_vs_R": fit_power_law(df_bal["R_m"], df_bal["T_s"]),
        "V_vs_R": fit_power_law(df_bal["R_m"], df_bal["V_ms"]),
    }

    # Rossby transition on Earth + explicit leave-one-out (LOO) sensitivity!
    df_terr_med = df_med_all[df_med_all["Ro_med"].notna()].copy()
    ro_fit = fit_power_law(df_terr_med["R_med_m"], df_terr_med["Ro_med"])
    r_cross_m = 10.0 ** (-ro_fit["intercept_log10"] / ro_fit["slope"])
    loo_cross_km = {}
    for reg_drop in df_terr_med["regime"]:
        sub = df_terr_med[df_terr_med["regime"] != reg_drop]
        f_sub = fit_power_law(sub["R_med_m"], sub["Ro_med"])
        rc = 10.0 ** (-f_sub["intercept_log10"] / f_sub["slope"])
        loo_cross_km[f"drop_{reg_drop}"] = round(float(rc / 1000.0), 1)

    # Ratio of Ro between Hurricane Core and Ocean Eddies at similar radii (~37 vs ~47 km)
    ro_core_med = float(df_med_all.loc[df_med_all["regime"] == "Tropical Cyclone Core (RMW)", "Ro_med"].iloc[0])
    ro_eddy_med = float(df_med_all.loc[df_med_all["regime"] == "Ocean Eddies", "Ro_med"].iloc[0])

    manifest = []
    for fn in sorted(os.listdir(RAW_DIR)):
        p = RAW_DIR / fn
        if p.is_file():
            manifest.append({
                "file": fn,
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            })

    summary = {
        "study": "Vortices Across 22 Orders of Magnitude: Empirical Scaling, Rossby Transition & Cosmic Spin Symmetry",
        "span": {
            "r_min_lab_m": r_min_lab,
            "r_min_empirical_m": r_min_emp,
            "r_max_galaxy_m": r_max_gal,
            "r_max_galaxy_kpc": round(r_max_gal / KPC_TO_M, 2),
            "r_max_galaxy_ly": round(r_max_gal / LY_TO_M, 1),
            "decades_with_lab": round(decades_with_lab, 2),
            "decades_empirical_only": round(decades_emp_only, 2),
            "decades_reff_with_lab": round(decades_reff_with_lab, 2),
        },
        "datasets": {
            "tornadoes": torn_res,
            "hurricanes": hurr_res,
            "ocean_eddies": eddy_res,
            "sparc_galaxies": sparc_res,
            "galaxy_zoo_1": gz_res,
            "lab_benchmarks": labs,
        },
        "regime_medians": med_rows_all,
        "power_law_fits": fits,
        "rossby_crossover": {
            "terrestrial_fit": ro_fit,
            "R_crossover_Ro_eq_1_m": float(r_cross_m),
            "R_crossover_Ro_eq_1_km": round(float(r_cross_m / 1000.0), 1),
            "loo_crossover_km": loo_cross_km,
            "core_to_eddy_Ro_ratio_at_40km": round(ro_core_med / ro_eddy_med, 1),
            "note": (
                "Ro = V/(fR) crosses unity along the velocity-dependent locus R = V/f, not a single universal radius. "
                "Across terrestrial catalogs, the transition spans roughly an order-of-magnitude band of 10-1,000 km (median fit ~O(100 km), LOO range 38.4-1,409.4 km)."
            ),
        },
        "raw_sources_manifest": manifest,
    }

    out_json = RESULTS_DIR / "vortices_summary.json"
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2)

    plot_parts = [df_lab, df_sparc]
    for name, d, cap in [
        ("Tornadoes", df_torn, 2500),
        ("Tropical Cyclone Core (RMW)", df_hurr_core, 2500),
        ("Ocean Eddies", df_eddy, 2500),
        ("Tropical Cyclone Outer (ROCI)", df_hurr_outer, 2500),
    ]:
        if len(d) > cap:
            idx = rng.choice(len(d), size=cap, replace=False)
            plot_parts.append(d.iloc[idx][["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime"]])
        else:
            plot_parts.append(d[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime"]])
    df_plot = pd.concat(plot_parts, ignore_index=True)
    df_plot.to_csv(RESULTS_DIR / "vortices_plot_sample.csv", index=False)

    print("\n=== UPDATED SUMMARY ===")
    print(f"Span: {decades_with_lab:.2f} decades (with lab), {decades_emp_only:.2f} decades (empirical only), max galaxy R = {r_max_gal/LY_TO_M:,.0f} ly")
    print(f"IBTrACS main TS storms: {hurr_res['total_unique_ts_main_storms']:,} (NH={hurr_res['nh_storms']}, SH={hurr_res['sh_storms']}, |lat|<5deg={hurr_res['genesis_within_5deg_equator_n']} [{100*hurr_res['genesis_within_5deg_equator_frac']:.2f}%])")
    print(f"  Core peak N={hurr_res['core_peak_storms_n']:,} (hurricanes >=64kt N={hurr_res['core_hurricane_ge64kt_n']:,}, med Ro={hurr_res['core_hurricane_ge64kt_Ro_med']:.2f}); med R={hurr_res['core_R_m']['median']/1e3:.1f} km, med Ro={hurr_res['core_Ro']['median']:.2f}")
    print(f"  Outer paired N={hurr_res['outer_peak_storms_n']:,}; med R={hurr_res['outer_R_m']['median']/1e3:.1f} km, med Ro(a=0.6)={hurr_res['outer_Ro_rankine']['median']:.3f}")
    print(f"  Rankine sensitivity: {hurr_res['outer_rankine_sensitivity']}")
    print(f"GZ1 3D Dipole: amp={gz_res['sky_dipole_3d_clean80']['dipole_amplitude']}, chi2={gz_res['sky_dipole_3d_clean80']['dipole_chi2_3dof']}, p={gz_res['sky_dipole_3d_clean80']['dipole_p_value']}")
    print(f"  Land 2008 mirrored: 864/905 = {100*gz_res['land_2008_mirrored_control']['mirrored_clean_frac_acw']:.2f}% ACW | bias-subtracted GZ1 = {100*gz_res['land_2008_mirrored_control']['bias_subtracted_gz1_clean80_acw']:.2f}% ACW")
    g_fit = fits["regime_medians_all_6"]["Gamma_vs_R"]
    t_fit = fits["regime_medians_all_6"]["T_vs_R"]
    v_fit = fits["regime_medians_all_6"]["V_vs_R"]
    v_nogal = fits["terrestrial_only_5_with_lab"]["V_vs_R"]
    print(f"Power Laws (all 6): Gamma ~ R^{g_fit['slope']:.3f} (R2={g_fit['r_squared']:.4f}), T ~ R^{t_fit['slope']:.3f} (R2={t_fit['r_squared']:.4f}), V ~ R^{v_fit['slope']:.3f} (R2={v_fit['r_squared']:.4f}, gal_lev={v_fit['max_point_leverage']})")
    print(f"Terrestrial-only V(R): slope={v_nogal['slope']:.3f} +/- {v_nogal['slope_se']:.3f} (p={v_nogal['p_value']:.3f})")
    print(f"Rossby crossover: R_cross={r_cross_m/1e3:.1f} km | LOO={loo_cross_km} | Core/Eddy Ro ratio={ro_core_med/ro_eddy_med:.1f}x")


if __name__ == "__main__":
    main()
