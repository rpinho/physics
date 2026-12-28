#!/usr/bin/env python3
"""
Vortices Across 31 Orders of Magnitude (v2, post-Red-Team revision):
Empirical Scaling, Regime Decomposition, Rossby Transition & Cosmic Spin Symmetry.

Tier 1 - Unmodified Public Scientific Archives (raw_sources/, SHA-256 verified):
  1. NOAA SPC US Tornado Database (1950-2025) [damage_proxy]
  2. NOAA NCEI IBTrACS v04r01 (1980-present tropical cyclones: Core RMW [measured] & Outer ROCI [model_derived])
  3. AVISO+ py-eddy-tracker Global Satellite Altimetry Eddies (2019-02-23) [measured]
  4. ALMA DSHARP Protoplanetary Disks (Andrews et al. 2018 ApJL 869 L41; Huang et al. 2018 ApJL 869 L42) [model_derived]
  5. SPARC Galaxy Rotation Curve Catalog (Lelli et al. 2016 AJ 152, 157) [measured]
  6. SDSS Galaxy Zoo 1 Data Release Table 2 (Lintott et al. 2011 MNRAS 410, 166) [spin chirality only]

Tier 2 - Primary-Literature Experimental / Physical Benchmarks (explicitly labeled):
  7. Quantum Superfluid He-4 Core (Rayfield & Reif 1964 Phys. Rev. 136, A1194 eq. 12; Donnelly 1991) [theoretical_scale]
  8. Quantum Superfluid He-3B & Atomic BEC Vortices (Thuneberg et al. 1996 / Lounasmaa & Thuneberg 1999;
     Abo-Shaeer et al. 2001 Science 292, 476; Madison et al. 2000 PRL 84, 806 p. 2) [theoretical_scale]
  9. Micro-Vortices: Kolmogorov Water Dissipation Scale (La Porta et al. 2001 Nature 409, 1017) [theoretical_scale],
     Bacterial Active Turbulence (Dunkel et al. 2013 PRL 110, 228102 Table I) [measured],
     and Insect Leading-Edge Vortex (Bomphrey et al. 2005 J. Exp. Biol. 208, 1079) [model_derived]
 10. Bathtub Drain Lab Benchmarks (Shapiro 1962 Nature 196, 1080; Andersen et al. 2003 PRL 91, 104502) [measured/illustrative]
 11. Planetary Giant Vortices: Saturn North Polar Cyclone (Sayanagi et al. 2017 Icarus 285, 68),
     Jupiter Oval BA (Wong et al. 2011 Icarus 215, 211 p. 8),
     Jupiter Great Red Spot (Wong et al. 2021 GRL 48, e2021GL093982 Table 1 epoch 2020.72) [measured]
"""

import hashlib
import json
import math
import os
import re
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy import stats

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "raw_sources"
RESULTS_DIR = BASE_DIR / "results"
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

# Physical constants (CODATA 2018 / IAU 2012 exact SI)
H_PLANCK = 6.62607015e-34       # J*s
AMU_KG = 1.66053906660e-27      # kg
G_NEWTON = 6.67430e-11          # m^3 kg^-1 s^-2
M_SUN = 1.98847e30              # kg
AU_TO_M = 1.495978707e11        # m
OMEGA_EARTH = 7.2921159e-5      # rad/s (Earth sidereal rotation rate)
OMEGA_JUPITER = 1.7585e-4       # rad/s (Jupiter System III, T=9.925 hr)
OMEGA_SATURN = 1.6379e-4        # rad/s (Saturn, T=10.656 hr)
R_SATURN_POLAR_M = 5.4364e7     # m (NASA Saturn Fact Sheet polar radius)
KPC_TO_M = 3.085677581491367e19 # m
LY_TO_M = 9.4607304725808e15    # m (Julian light-year)
NM_TO_M = 1852.0                # m
KT_TO_MS = 0.5144444444444445   # m/s
YD_TO_M = 0.9144                # m
MPH_TO_MS = 0.44704             # m/s
YEAR_S = 365.25 * 86400.0       # s


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sanitize_json(obj):
    """Recursively replace NaN/Inf floats with None for strict RFC 8259 JSON."""
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, dict):
        return {k: sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [sanitize_json(v) for v in obj]
    return obj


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

    valid = df[(df["mag"] >= 0) & (df["mag"] <= 5) & (df["wid"] > 0) & (df["slat"].abs() > 1.0)].copy()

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
        "tier": "public_catalog",
        "v_provenance": "damage_proxy",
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
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Tornadoes", tier="public_catalog")


def analyze_hurricanes() -> tuple[dict, pd.DataFrame, pd.DataFrame]:
    path = RAW_DIR / "ibtracs.since1980.list.v04r01.csv"
    usecols = [
        "SID", "SEASON", "BASIN", "NATURE", "TRACK_TYPE",
        "LAT", "LON", "USA_WIND", "USA_RMW", "USA_ROCI", "WMO_WIND",
    ]
    df = pd.read_csv(path, skiprows=[1], usecols=usecols, low_memory=False)
    total_obs = len(df)
    total_storms_all = df["SID"].nunique()

    df_main = df[df["TRACK_TYPE"].astype(str).str.strip().isin(["main", "PROVISIONAL"])].copy()
    if len(df_main) == 0:
        df_main = df.copy()
    for col in ["LAT", "LON", "USA_WIND", "USA_RMW", "USA_ROCI", "WMO_WIND"]:
        df_main[col] = pd.to_numeric(df_main[col], errors="coerce")

    ts_only = df_main[df_main["NATURE"].astype(str).str.strip() == "TS"].copy()
    first_ts = ts_only.dropna(subset=["LAT"]).groupby("SID", as_index=False).first()
    nh_storms = int((first_ts["LAT"] > 0).sum())
    sh_storms = int((first_ts["LAT"] < 0).sum())
    eq_gap_5deg = int((first_ts["LAT"].abs() < 5.0).sum())
    eq_gap_3deg = int((first_ts["LAT"].abs() < 3.0).sum())
    eq_gap_frac_5deg = float((first_ts["LAT"].abs() < 5.0).mean())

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

    hurr_only_peak = core_peak[core_peak["USA_WIND"] >= 64.0].copy()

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

    rankine_sensitivity = {}
    for alpha in [0.4, 0.5, 0.6, 0.7, 0.8]:
        v_out = outer_peak["V_max_ms"] * np.power(outer_peak["USA_RMW"] / outer_peak["USA_ROCI"], alpha)
        ro_out = v_out / (outer_peak["f_s"] * outer_peak["R_m"])
        rankine_sensitivity[f"alpha_{alpha:.1f}"] = {
            "median_V_ms": float(np.median(v_out)),
            "median_Ro": float(np.median(ro_out)),
            "frac_Ro_lt_1": float((ro_out < 1.0).mean()),
        }

    outer_peak["V_outer_ms"] = outer_peak["V_max_ms"] * np.power(
        outer_peak["USA_RMW"] / outer_peak["USA_ROCI"], 0.6
    )
    outer_peak["Ro_outer_rankine"] = outer_peak["V_outer_ms"] / (outer_peak["f_s"] * outer_peak["R_m"])
    outer_peak["Ro_outer_vmax"] = outer_peak["V_max_ms"] / (outer_peak["f_s"] * outer_peak["R_m"])
    outer_peak["T_s"] = 2.0 * np.pi * outer_peak["R_m"] / outer_peak["V_outer_ms"]
    outer_peak["Gamma_m2s"] = 2.0 * np.pi * outer_peak["R_m"] * outer_peak["V_outer_ms"]

    res = {
        "tier": "public_catalog",
        "v_provenance_core": "measured",
        "v_provenance_outer": "model_derived",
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
    df_core = core_peak[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(
        regime="Tropical Cyclone Core (RMW)", tier="public_catalog"
    )
    df_outer = outer_peak[["R_m", "V_outer_ms", "T_s", "Gamma_m2s", "Ro_outer_rankine"]].rename(
        columns={"V_outer_ms": "V_ms", "Ro_outer_rankine": "Ro"}
    ).assign(regime="Tropical Cyclone Outer (ROCI)", tier="public_catalog")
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
            r_speed = read_cf_var(f, "speed_radius")
            r_eff = read_cf_var(f, "effective_radius")
            v_speed = read_cf_var(f, "speed_average")
            amp = read_cf_var(f, "amplitude")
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
    valid = df[(df["lat"].abs() >= 5.0) & (df["R_m"] > 0) & (df["V_ms"] > 0)].copy()
    valid["f_s"] = 2.0 * OMEGA_EARTH * np.sin(np.deg2rad(valid["lat"].abs()))
    valid["Ro"] = valid["V_ms"] / (valid["f_s"] * valid["R_m"])
    valid["T_s"] = 2.0 * np.pi * valid["R_m"] / valid["V_ms"]
    valid["Gamma_m2s"] = 2.0 * np.pi * valid["R_m"] * valid["V_ms"]

    nh_n = int((valid["lat"] > 0).sum())
    sh_n = int((valid["lat"] < 0).sum())

    res = {
        "tier": "public_catalog",
        "v_provenance": "measured",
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
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Ocean Eddies", tier="public_catalog")


def analyze_dsharp_disks() -> tuple[dict, pd.DataFrame]:
    """
    Parse unmodified author-submitted arXiv LaTeX tables from ALMA DSHARP:
      - DSHARP I (Andrews et al. 2018, ApJL 869, L41; arXiv:1812.04040) Table 1: host star log(M_*/M_sun)
      - DSHARP II (Huang et al. 2018, ApJL 869, L42; arXiv:1812.04041) Table 2: 1.25 mm continuum 95%-flux radius R_dust (au)
    Computes Keplerian orbital speed V_K = sqrt(G * M_* / R_dust) (neglecting gas pressure gradients and disk self-gravity).
    """
    p1 = RAW_DIR / "dsharp_I_andrews2018_arXiv1812.04040.tex"
    p2 = RAW_DIR / "dsharp_II_huang2018_arXiv1812.04041.tex"
    t1 = p1.read_text(encoding="utf-8")
    t2 = p2.read_text(encoding="utf-8")

    m1 = re.search(r"\\label\{table:stars\}.*?\\startdata(.*?)\\enddata", t1, re.S)
    if not m1:
        raise RuntimeError("Could not parse Table 1 from DSHARP I LaTeX")
    stars = {}
    for row in m1.group(1).strip().split(r"\\"):
        if "&" not in row:
            continue
        cols = [c.strip() for c in row.split("&")]
        if len(cols) < 8:
            continue
        name = re.sub(r"\\tablenotemark\{.*?\}", "", cols[0]).strip()
        dist_m = re.search(r"(\d+)", cols[3])
        logm_str = cols[7].replace(r"\phd", "").strip()
        logm_m = re.match(r"([+-]?\d+\.\d+)", logm_str)
        if dist_m and logm_m:
            logm = float(logm_m.group(1))
            stars[name] = {
                "dist_pc": int(dist_m.group(1)),
                "logM": logm,
                "M_msun": 10.0 ** logm,
            }

    m2 = re.search(r"\\label\{tab:orientation\}.*?\\startdata(.*?)\\enddata", t2, re.S)
    if not m2:
        raise RuntimeError("Could not parse Table 2 from DSHARP II LaTeX")
    records = []
    for row in m2.group(1).strip().split(r"\\"):
        if "&" not in row:
            continue
        cols = [c.strip() for c in row.split("&")]
        if len(cols) < 7:
            continue
        name = cols[0].strip()
        rdust_m = re.search(r"(\d+)", cols[6])
        if not rdust_m or name not in stars:
            continue
        r_au = float(rdust_m.group(1))
        st = stars[name]
        r_m = r_au * AU_TO_M
        v_ms = math.sqrt(G_NEWTON * st["M_msun"] * M_SUN / r_m)
        t_s = 2.0 * math.pi * r_m / v_ms
        gamma = 2.0 * math.pi * r_m * v_ms
        records.append({
            "Disk": name,
            "dist_pc": st["dist_pc"],
            "M_msun": round(st["M_msun"], 3),
            "R_dust_au": r_au,
            "R_m": r_m,
            "V_ms": v_ms,
            "T_s": t_s,
            "T_yr": t_s / YEAR_S,
            "Gamma_m2s": gamma,
            "Ro": np.nan,
        })

    df = pd.DataFrame(records)
    res = {
        "tier": "public_catalog",
        "v_provenance": "model_derived",
        "source": "ALMA DSHARP Survey (Andrews et al. 2018 ApJL 869 L41; Huang et al. 2018 ApJL 869 L42)",
        "files": [p1.name, p2.name],
        "n_disks": int(len(df)),
        "radius_definition": "R_dust (1.25 mm continuum 95%-flux outer extent in au from DSHARP II Table 2); V_K = sqrt(G*M_*/R_dust) using DSHARP I Table 1 evolutionary-model stellar masses",
        "R_au": summary_stats(df["R_dust_au"].values),
        "R_m": summary_stats(df["R_m"].values),
        "V_ms": summary_stats(df["V_ms"].values),
        "T_s": summary_stats(df["T_s"].values),
        "T_yr": summary_stats(df["T_yr"].values),
        "Gamma_m2s": summary_stats(df["Gamma_m2s"].values),
        "disks": df[["Disk", "M_msun", "R_dust_au", "R_m", "V_ms", "T_yr", "Gamma_m2s"]].to_dict(orient="records"),
        "note_physics": "Calculated Keplerian orbital anchor (V_K proportional to R^-0.5 within each disk) anchoring the middle of the ~14-decade gap between planetary vortices and spiral galaxies.",
    }
    return res, df[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Protoplanetary Disks (ALMA)", tier="public_catalog")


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
        "tier": "public_catalog",
        "v_provenance": "measured",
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
    return res, valid[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro"]].assign(regime="Spiral Galaxies", tier="public_catalog")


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

    land_mirrored_cw = 864
    land_mirrored_acw = 905
    land_mirrored_frac = land_mirrored_acw / (land_mirrored_cw + land_mirrored_acw)
    raw_c80_frac = thresholds["clean_80pct (P>=0.8)"]["frac_acw"]
    bias_subtracted_acw = raw_c80_frac - (land_mirrored_frac - 0.5)

    return {
        "tier": "public_catalog",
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
    }


def peer_reviewed_benchmarks() -> dict[str, list[dict]]:
    """
    Primary-literature experimental and physical benchmarks (Tier 2).
    Every entry carries an exact primary-paper reference (equation, table, or page)
    and an explicit v_provenance tag (measured / model_derived / theoretical_scale).
    """
    f_mid_earth = 2.0 * OMEGA_EARTH * math.sin(math.radians(42.36))

    # 1. Quantum Superfluid He-4 Core (model-dependent effective core radius from vortex-ring energetics)
    m_he4 = 4.002603254 * AMU_KG
    kappa_he4 = H_PLANCK / m_he4  # 9.9693e-8 m^2/s
    a0_he4 = 1.28e-10             # m (1.28 +/- 0.13 A, Rayfield & Reif 1964 Phys. Rev. 136, A1194, eq. 12)
    v_he4 = kappa_he4 / (2.0 * math.pi * a0_he4)
    q_he4 = [{
        "name": "Superfluid He-4 Quantized Vortex Core",
        "regime": "Quantum Superfluid He-4",
        "tier": "literature_benchmark",
        "v_provenance": "theoretical_scale",
        "citation": "Rayfield & Reif (1964, Phys. Rev. 136, A1194, eq. 12); Donnelly (1991)",
        "R_m": a0_he4,
        "V_ms": v_he4,
        "T_s": 2.0 * math.pi * a0_he4 / v_he4,
        "Gamma_m2s": kappa_he4,
        "Ro": np.nan,
        "physics_note": "Constructed characteristic speed V_a0 = kappa/(2*pi*a_0) using exact Gamma = h/m_He4 = 9.969e-8 m^2/s and model-dependent core parameter a_0 = 1.28 +/- 0.13 A (exceeds Landau critical velocity ~58 m/s; not a directly measured flow speed).",
    }]

    # 2. Quantum Superfluid He-3B & Ultracold Atomic BEC Vortices
    m_he3_pair = 2.0 * 3.016029322 * AMU_KG
    kappa_he3 = H_PLANCK / m_he3_pair  # 6.615e-8 m^2/s
    xi_he3 = 7.7e-8  # 77 nm zero-pressure low-T coherence length (Thuneberg et al. 1996; Lounasmaa & Thuneberg 1999 PNAS)

    m_na23 = 22.98976928 * AMU_KG
    kappa_na23 = H_PLANCK / m_na23     # 1.736e-8 m^2/s
    xi_na23 = 2.0e-7  # 0.2 um healing length (Abo-Shaeer et al. 2001 Science 292, 476)

    m_rb87 = 86.90918053 * AMU_KG
    kappa_rb87 = H_PLANCK / m_rb87     # 4.591e-9 m^2/s
    xi_rb87 = 2.0e-7  # 0.2 um healing length (Madison et al. 2000 PRL 84, 806, p. 2: 2*xi = 0.4 um)

    q_bec = []
    for name, cit, R, kap in [
        ("Superfluid He-3B Cooper-Pair Core", "Thuneberg et al. (1996); Lounasmaa & Thuneberg (1999, PNAS 96, 7760)", xi_he3, kappa_he3),
        ("Ultracold Na-23 BEC Quantized Vortex", "Abo-Shaeer et al. (2001, Science 292, 476)", xi_na23, kappa_na23),
        ("Ultracold Rb-87 BEC Quantized Vortex", "Madison et al. (2000, Phys. Rev. Lett. 84, 806, p. 2: 2*xi=0.4 um)", xi_rb87, kappa_rb87),
    ]:
        V = kap / (2.0 * math.pi * R)
        q_bec.append({
            "name": name,
            "regime": "Quantum BEC & He-3B",
            "tier": "literature_benchmark",
            "v_provenance": "theoretical_scale",
            "citation": cit,
            "R_m": R,
            "V_ms": V,
            "T_s": 2.0 * math.pi * R / V,
            "Gamma_m2s": kap,
            "Ro": np.nan,
        })

    # 3. Micro-Vortices (10^-5 m to 10^-3 m)
    micro = []
    # La Porta et al. (2001, Nature 409, 1017): R_lambda = 970 water turbulence, eta = 18 um, tau_eta = 0.3 ms => u_eta = 0.060 m/s
    r_kol = 1.8e-5
    v_kol = r_kol / 3.0e-4
    # Dunkel et al. (2013, PRL 110, 228102, Table I): Bacillus subtilis active turbulence, R_v = 40 um, fitted speed range 3-22 um/s (midpoint 12.5 um/s)
    r_bac = 4.0e-5
    v_bac = 1.25e-5
    # Bomphrey et al. (2005, J. Exp. Biol. 208, 1079): Manduca sexta hawkmoth LEV, D = 2-3 mm (midpoint R = 1.25 mm), Gamma = 0.011 m^2/s => circular-equivalent V = 1.40 m/s
    r_lev = 1.25e-3
    v_lev = 0.011 / (2.0 * math.pi * r_lev)

    for name, cit, vprov, R, V in [
        ("Kolmogorov Dissipation Scale (Water, R_lambda=970)", "La Porta et al. (2001, Nature 409, 1017)", "theoretical_scale", r_kol, v_kol),
        ("Bacterial Active Turbulence (B. subtilis, Table I midpoint)", "Dunkel et al. (2013, PRL 110, 228102, Table I: 3-22 um/s)", "measured", r_bac, v_bac),
        ("Insect Leading-Edge Vortex (Hawkmoth M. sexta)", "Bomphrey et al. (2005, J. Exp. Biol. 208, 1079: D=2-3 mm, Gamma=0.011 m^2/s)", "model_derived", r_lev, v_lev),
    ]:
        micro.append({
            "name": name,
            "regime": "Micro-Vortices (Lab & Bio)",
            "tier": "literature_benchmark",
            "v_provenance": vprov,
            "citation": cit,
            "R_m": R,
            "V_ms": V,
            "T_s": 2.0 * math.pi * R / V,
            "Gamma_m2s": 2.0 * math.pi * R * V,
            "Ro": V / (f_mid_earth * R),
        })

    # 4. Bathtub Drain (Lab)
    lab = []
    for name, cit, vprov, R, V in [
        ("Everyday Bathtub Drain Funnel (illustrative)", "Andersen et al. (2003, PRL 91, 104502); Shapiro (1962, Nature 196, 1080)", "illustrative_estimate", 0.05, 0.30),
        ("Shapiro (1962) Settled Tank Float Core (~1 rev / 3.5 s)", "Shapiro (1962, Nature 196, 1080)", "measured", 0.015, 2.0 * math.pi * 0.015 / 3.5),
    ]:
        lab.append({
            "name": name,
            "regime": "Bathtub Drain (Lab)",
            "tier": "literature_benchmark",
            "v_provenance": vprov,
            "citation": cit,
            "R_m": R,
            "V_ms": V,
            "T_s": 2.0 * math.pi * R / V,
            "Gamma_m2s": 2.0 * math.pi * R * V,
            "Ro": V / (f_mid_earth * R),
        })

    # 5. Planetary Giant Vortices (primary-paper matched R & V pairs)
    # - Saturn NPC: Sayanagi et al. (2017, Icarus 285, 68): Cassini ISS 140 m/s at 89 deg N => R = R_polar * sin(1 deg) = 949 km
    # - Jupiter Oval BA: Wong et al. (2011, Icarus 215, 211, p. 8): L = 3,500 km, V = 80 m/s (Ro ~ 0.12)
    # - Jupiter GRS: Wong et al. (2021, GRL 48, e2021GL093982, Table 1, epoch 2020.72): major-axis width 12,410 km (R=6,205 km), mean ellipse ring speed V = 99 m/s (Ro ~ 0.12)
    r_sat_npc = R_SATURN_POLAR_M * math.sin(math.radians(1.0))  # 948,831 m
    planetary = []
    for name, cit, R, V, omega_p, lat_deg in [
        ("Saturn North Polar Cyclone Eyewall (89 N)", "Sayanagi et al. (2017, Icarus 285, 68)", r_sat_npc, 140.0, OMEGA_SATURN, 89.0),
        ("Jupiter Oval BA (Characteristic Scale)", "Wong et al. (2011, Icarus 215, 211, p. 8: L=3,500 km, V=80 m/s)", 3.5e6, 80.0, OMEGA_JUPITER, 33.0),
        ("Jupiter Great Red Spot (2020.72 Mean Ring)", "Wong et al. (2021, GRL 48, e2021GL093982, Table 1: 12,410 km, 99 m/s)", 6.205e6, 99.0, OMEGA_JUPITER, 22.0),
    ]:
        f_planet = 2.0 * omega_p * math.sin(math.radians(lat_deg))
        planetary.append({
            "name": name,
            "regime": "Planetary Giant Vortices",
            "tier": "literature_benchmark",
            "v_provenance": "measured",
            "citation": cit,
            "R_m": R,
            "V_ms": V,
            "T_s": 2.0 * math.pi * R / V,
            "Gamma_m2s": 2.0 * math.pi * R * V,
            "Ro": np.nan,
            "Ro_host_planet": round(V / (f_planet * R), 3),
        })

    return {
        "quantum_he4": q_he4,
        "quantum_bec_he3": q_bec,
        "micro_vortices": micro,
        "lab_bathtub": lab,
        "planetary_giants": planetary,
    }


def fit_power_law(R: np.ndarray, Y: np.ndarray, labels: list[str] | None = None) -> dict:
    x = np.log10(np.asarray(R, dtype=float))
    y = np.log10(np.asarray(Y, dtype=float))
    res = stats.linregress(x, y)
    x_bar = np.mean(x)
    sxx = np.sum((x - x_bar) ** 2)
    h_vec = (1.0 / len(x) + ((x - x_bar) ** 2) / sxx) if sxx > 0 else np.full_like(x, np.nan)
    out = {
        "slope": float(res.slope),
        "slope_se": float(res.stderr),
        "intercept_log10": float(res.intercept),
        "r_squared": float(res.rvalue ** 2),
        "p_value": float(res.pvalue),
        "n_points": int(len(x)),
        "max_point_leverage": round(float(np.max(h_vec)), 4),
    }
    if labels is not None:
        out["leverages"] = {lbl: round(float(hv), 4) for lbl, hv in zip(labels, h_vec)}
    return out


def main():
    print("Analyzing 1/6: SPC Tornadoes...")
    torn_res, df_torn = analyze_tornadoes()

    print("Analyzing 2/6: NOAA IBTrACS Tropical Cyclones (NATURE=TS, same-row paired)...")
    hurr_res, df_hurr_core, df_hurr_outer = analyze_hurricanes()

    print("Analyzing 3/6: AVISO+ Global Ocean Eddies...")
    eddy_res, df_eddy = analyze_ocean_eddies()

    print("Analyzing 4/6: ALMA DSHARP Protoplanetary Disks (arXiv LaTeX tables)...")
    dsharp_res, df_dsharp = analyze_dsharp_disks()

    print("Analyzing 5/6: SPARC Spiral Galaxies...")
    sparc_res, df_sparc = analyze_sparc_galaxies()

    print("Analyzing 6/6: SDSS Galaxy Zoo 1 Spin Symmetry & 3D Sky Dipole...")
    gz_res = analyze_galaxy_zoo()

    benches = peer_reviewed_benchmarks()
    df_q_he4 = pd.DataFrame(benches["quantum_he4"])[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]]
    df_q_bec = pd.DataFrame(benches["quantum_bec_he3"])[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]]
    df_micro = pd.DataFrame(benches["micro_vortices"])[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]]
    df_lab = pd.DataFrame(benches["lab_bathtub"])[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]]
    df_planet = pd.DataFrame(benches["planetary_giants"])[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]]

    regimes_ordered = [
        ("Quantum Superfluid He-4", df_q_he4, "literature_benchmark", "sub_bathtub", "theoretical_scale"),
        ("Quantum BEC & He-3B", df_q_bec, "literature_benchmark", "sub_bathtub", "theoretical_scale"),
        ("Micro-Vortices (Lab & Bio)", df_micro, "literature_benchmark", "sub_bathtub", "mixed"),
        ("Bathtub Drain (Lab)", df_lab, "literature_benchmark", "terrestrial_macro", "measured/illustrative"),
        ("Tornadoes", df_torn, "public_catalog", "terrestrial_macro", "damage_proxy"),
        ("Tropical Cyclone Core (RMW)", df_hurr_core, "public_catalog", "terrestrial_macro", "measured"),
        ("Ocean Eddies", df_eddy, "public_catalog", "terrestrial_macro", "measured"),
        ("Tropical Cyclone Outer (ROCI)", df_hurr_outer, "public_catalog", "terrestrial_macro", "model_derived"),
        ("Planetary Giant Vortices", df_planet, "literature_benchmark", "cosmic", "measured"),
        ("Protoplanetary Disks (ALMA)", df_dsharp, "public_catalog", "cosmic", "model_derived"),
        ("Spiral Galaxies", df_sparc, "public_catalog", "cosmic", "measured"),
    ]

    med_rows = []
    for name, d, tier, domain, vprov in regimes_ordered:
        med_rows.append({
            "regime": name,
            "tier": tier,
            "domain": domain,
            "v_provenance": vprov,
            "n": int(len(d)),
            "R_med_m": float(np.median(d["R_m"])),
            "V_med_ms": float(np.median(d["V_ms"])),
            "T_med_s": float(np.median(d["T_s"])),
            "Gamma_med_m2s": float(np.median(d["Gamma_m2s"])),
            "Ro_med": float(np.nanmedian(d["Ro"])) if d["Ro"].notna().any() else None,
        })
    df_med = pd.DataFrame(med_rows)
    df_med_cat = df_med[df_med["tier"] == "public_catalog"].copy()
    df_med_sub = df_med[df_med["R_med_m"] <= 0.1].copy()
    df_med_terr = df_med[df_med["domain"] == "terrestrial_macro"].copy()
    df_med_cosmic = df_med[df_med["domain"] == "cosmic"].copy()
    df_med_no_quantum = df_med[df_med["R_med_m"] >= 1e-5].copy()
    df_med_no_sparc = df_med[df_med["regime"] != "Spiral Galaxies"].copy()
    df_med_no_he4 = df_med[df_med["regime"] != "Quantum Superfluid He-4"].copy()

    # Sensitivity: individual Tier 2 systems (12 points) + 6 Tier 1 catalog medians = 18 points
    tier2_indiv = pd.concat([df_q_he4, df_q_bec, df_micro, df_lab, df_planet], ignore_index=True)
    tier1_meds_df = df_med_cat.rename(columns={
        "R_med_m": "R_m", "V_med_ms": "V_ms", "T_med_s": "T_s", "Gamma_med_m2s": "Gamma_m2s"
    })[["R_m", "V_ms", "T_s", "Gamma_m2s"]]
    df_18 = pd.concat([tier2_indiv[["R_m", "V_ms", "T_s", "Gamma_m2s"]], tier1_meds_df], ignore_index=True)

    # Paired-median reconstruction check (Gamma* = 2*pi*R_med*V_med, T* = 2*pi*R_med/V_med)
    gamma_paired = 2.0 * np.pi * df_med["R_med_m"] * df_med["V_med_ms"]
    t_paired = 2.0 * np.pi * df_med["R_med_m"] / df_med["V_med_ms"]

    # Incremental SPARC leverage decomposition (v1 6 regimes -> +cosmic -> +sub-bathtub -> full v2)
    v1_names = ["Bathtub Drain (Lab)", "Tornadoes", "Tropical Cyclone Core (RMW)", "Ocean Eddies", "Tropical Cyclone Outer (ROCI)", "Spiral Galaxies"]
    cosmic_new = ["Planetary Giant Vortices", "Protoplanetary Disks (ALMA)"]
    sub_new = ["Quantum Superfluid He-4", "Quantum BEC & He-3B", "Micro-Vortices (Lab & Bio)"]
    lev_decomp = {}
    for lbl, subset in [
        ("v1_6_regimes", v1_names),
        ("v1_plus_planetary_and_alma", v1_names + cosmic_new),
        ("v1_plus_sub_bathtub", v1_names + sub_new),
        ("v2_all_11_regimes", df_med["regime"].tolist()),
    ]:
        sub_df = df_med[df_med["regime"].isin(subset)]
        f_tmp = fit_power_law(sub_df["R_med_m"], sub_df["V_med_ms"], sub_df["regime"].tolist())
        lev_decomp[lbl] = f_tmp["leverages"]["Spiral Galaxies"]

    # Exact dynamic-range spans
    r_min_quantum = float(df_q_he4["R_m"].min())
    r_min_lab = float(df_lab["R_m"].min())
    r_min_cat = float(df_torn["R_m"].min())
    r_max_gal = float(df_sparc["R_m"].max())

    decades_total_31 = math.log10(r_max_gal / r_min_quantum)
    decades_v1_lab = math.log10(r_max_gal / r_min_lab)
    decades_catalogs_only = math.log10(r_max_gal / r_min_cat)

    def fit_bundle(sub_df: pd.DataFrame) -> dict:
        lbls = sub_df["regime"].tolist()
        return {
            "regimes": lbls,
            "Gamma_vs_R": fit_power_law(sub_df["R_med_m"], sub_df["Gamma_med_m2s"], lbls),
            "T_vs_R": fit_power_law(sub_df["R_med_m"], sub_df["T_med_s"], lbls),
            "V_vs_R": fit_power_law(sub_df["R_med_m"], sub_df["V_med_ms"], lbls),
        }

    fits = {
        "all_11_regimes_31_orders": fit_bundle(df_med),
        "all_11_paired_median_check": {
            "Gamma_vs_R": fit_power_law(df_med["R_med_m"], gamma_paired),
            "T_vs_R": fit_power_law(df_med["R_med_m"], t_paired),
        },
        "tier1_6_regimes_5_archives": fit_bundle(df_med_cat),
        "classical_and_cosmic_9_regimes_no_quantum": fit_bundle(df_med_no_quantum),
        "all_11_drop_sparc_10_regimes": fit_bundle(df_med_no_sparc),
        "all_11_drop_he4_10_regimes": fit_bundle(df_med_no_he4),
        "sub_bathtub_4_regimes": fit_bundle(df_med_sub),
        "terrestrial_macro_5_regimes": fit_bundle(df_med_terr),
        "cosmic_3_regimes": fit_bundle(df_med_cosmic),
        "individual_tier2_plus_catalog_medians_18": {
            "Gamma_vs_R": fit_power_law(df_18["R_m"], df_18["Gamma_m2s"]),
            "T_vs_R": fit_power_law(df_18["R_m"], df_18["T_s"]),
            "V_vs_R": fit_power_law(df_18["R_m"], df_18["V_ms"]),
        },
    }

    # Leave-one-regime-out sensitivity on the 11-regime V, Gamma, T slopes
    loo_11 = {}
    for reg_drop in df_med["regime"]:
        sub = df_med[df_med["regime"] != reg_drop]
        fg = fit_power_law(sub["R_med_m"], sub["Gamma_med_m2s"])
        ft = fit_power_law(sub["R_med_m"], sub["T_med_s"])
        fv = fit_power_law(sub["R_med_m"], sub["V_med_ms"])
        loo_11[f"drop_{reg_drop}"] = {
            "Gamma_slope": round(fg["slope"], 4),
            "T_slope": round(ft["slope"], 4),
            "V_slope": round(fv["slope"], 4),
            "V_p": round(fv["p_value"], 4),
        }

    # Terrestrial Rossby transition (Earth regimes with Ro defined, R >= 0.01 m)
    df_terr_ro = df_med[(df_med["Ro_med"].notna()) & (df_med["R_med_m"] >= 0.01)].copy()
    ro_fit = fit_power_law(df_terr_ro["R_med_m"], df_terr_ro["Ro_med"])
    r_cross_m = 10.0 ** (-ro_fit["intercept_log10"] / ro_fit["slope"])
    loo_cross_km = {}
    for reg_drop in df_terr_ro["regime"]:
        sub = df_terr_ro[df_terr_ro["regime"] != reg_drop]
        f_sub = fit_power_law(sub["R_med_m"], sub["Ro_med"])
        rc = 10.0 ** (-f_sub["intercept_log10"] / f_sub["slope"])
        loo_cross_km[f"drop_{reg_drop}"] = round(float(rc / 1000.0), 1)

    ro_core_med = float(df_med.loc[df_med["regime"] == "Tropical Cyclone Core (RMW)", "Ro_med"].iloc[0])
    ro_eddy_med = float(df_med.loc[df_med["regime"] == "Ocean Eddies", "Ro_med"].iloc[0])

    manifest = []
    for fn in sorted(os.listdir(RAW_DIR)):
        p = RAW_DIR / fn
        if p.is_file():
            manifest.append({
                "file": fn,
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            })

    summary = sanitize_json({
        "study": "Vortices Across 31 Orders of Magnitude (v2): From Quantum Superfluid Cores to Spiral Galaxies",
        "version": "v2",
        "span": {
            "r_min_quantum_he4_m": r_min_quantum,
            "r_min_lab_m": r_min_lab,
            "r_min_public_catalog_m": r_min_cat,
            "r_max_galaxy_m": r_max_gal,
            "r_max_galaxy_kpc": round(r_max_gal / KPC_TO_M, 2),
            "r_max_galaxy_ly": round(r_max_gal / LY_TO_M, 1),
            "decades_total_31_orders": round(decades_total_31, 2),
            "decades_v1_lab_to_galaxy": round(decades_v1_lab, 2),
            "decades_public_catalogs_only": round(decades_catalogs_only, 2),
        },
        "datasets_tier1_public_catalogs": {
            "tornadoes": torn_res,
            "hurricanes": hurr_res,
            "ocean_eddies": eddy_res,
            "dsharp_protoplanetary_disks": dsharp_res,
            "sparc_galaxies": sparc_res,
            "galaxy_zoo_1": gz_res,
        },
        "datasets_tier2_verified_benchmarks": benches,
        "regime_medians": med_rows,
        "power_law_fits": fits,
        "sparc_leverage_decomposition": lev_decomp,
        "leave_one_regime_out_11": loo_11,
        "rossby_crossover": {
            "terrestrial_fit": ro_fit,
            "R_crossover_Ro_eq_1_m": float(r_cross_m),
            "R_crossover_Ro_eq_1_km": round(float(r_cross_m / 1000.0), 1),
            "loo_crossover_km": loo_cross_km,
            "core_to_eddy_Ro_ratio_at_40km": round(ro_core_med / ro_eddy_med, 1),
            "planetary_giants_host_Ro": {
                item["name"]: item["Ro_host_planet"] for item in benches["planetary_giants"]
            },
        },
        "raw_sources_manifest": manifest,
    })

    out_json = RESULTS_DIR / "vortices_summary.json"
    with open(out_json, "w") as f:
        json.dump(summary, f, indent=2, allow_nan=False)

    rng = np.random.default_rng(42)
    plot_parts = [df_q_he4, df_q_bec, df_micro, df_lab, df_planet, df_dsharp, df_sparc]
    for name, d, cap in [
        ("Tornadoes", df_torn, 2000),
        ("Tropical Cyclone Core (RMW)", df_hurr_core, 2000),
        ("Ocean Eddies", df_eddy, 2000),
        ("Tropical Cyclone Outer (ROCI)", df_hurr_outer, 2000),
    ]:
        if len(d) > cap:
            idx = rng.choice(len(d), size=cap, replace=False)
            plot_parts.append(d.iloc[idx][["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]])
        else:
            plot_parts.append(d[["R_m", "V_ms", "T_s", "Gamma_m2s", "Ro", "regime", "tier"]])
    df_plot = pd.concat(plot_parts, ignore_index=True)
    df_plot.to_csv(RESULTS_DIR / "vortices_plot_sample.csv", index=False)

    print("\n=== V2 POST-RED-TEAM 31-ORDER SUMMARY ===")
    print(f"Total span: {decades_total_31:.2f} decades ({r_min_quantum:.2e} m to {r_max_gal:.2e} m)")
    print("SPARC leverage decomposition:", lev_decomp)
    for k in [
        "all_11_regimes_31_orders",
        "tier1_6_regimes_5_archives",
        "classical_and_cosmic_9_regimes_no_quantum",
        "all_11_drop_sparc_10_regimes",
        "all_11_drop_he4_10_regimes",
        "sub_bathtub_4_regimes",
        "terrestrial_macro_5_regimes",
        "cosmic_3_regimes",
        "individual_tier2_plus_catalog_medians_18",
    ]:
        fb = fits[k]
        print(f"\n[{k}] (n={fb['Gamma_vs_R']['n_points']}):")
        print(f"  Gamma ~ R^{fb['Gamma_vs_R']['slope']:.3f} +/- {fb['Gamma_vs_R']['slope_se']:.3f} (R2={fb['Gamma_vs_R']['r_squared']:.4f})")
        print(f"  T     ~ R^{fb['T_vs_R']['slope']:.3f} +/- {fb['T_vs_R']['slope_se']:.3f} (R2={fb['T_vs_R']['r_squared']:.4f})")
        print(f"  V     ~ R^{fb['V_vs_R']['slope']:.3f} +/- {fb['V_vs_R']['slope_se']:.3f} (R2={fb['V_vs_R']['r_squared']:.4f}, p={fb['V_vs_R']['p_value']:.4f}, max_lev={fb['V_vs_R']['max_point_leverage']})")
    print("\nPlanetary Ro:", summary["rossby_crossover"]["planetary_giants_host_Ro"])
    print("\nRegime Medians:")
    for r in med_rows:
        print(f"  {r['regime']:32s} [{r['tier'][:3]}|{r['v_provenance'][:4]}] N={r['n']:6d}  R={r['R_med_m']:.2e} m  V={r['V_med_ms']:.2e} m/s  T={r['T_med_s']:.2e} s  Gamma={r['Gamma_med_m2s']:.2e} m2/s")


if __name__ == "__main__":
    main()
