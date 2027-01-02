#!/usr/bin/env python3
"""Real-time early plasma termination / quench prediction on GOLEM Tokamak 1-MHz waveforms.

Revision v2 addressing independent GPT-6.3 Astra referee P0/P1 findings:
- Uniform causal waveform-derived onset (Ip >= 0.40 kA for 0.20 ms) and physical termination
  (Ip drops < 0.25 kA for 0.50 ms after reaching >= 1.0 kA) across all detector eras.
- Explicit exclusion and reporting of right-censored discharges (Ip >= 0.50 kA at record end).
- Strictly causal bin-end timestamps (t_bin_end = t_bin_mean + 0.025 ms; zero lookahead).
- HistGradientBoosting with early_stopping=False (no internal within-shot frame mixing).
- Whole-session clustered paired bootstrap (2,000 draws; p reported as <0.001 when 0/2000).
- Single unified actionable alarm window [h, h+2.0 ms] calibrated on training sessions only,
  scored through recording end into mutually exclusive outcomes: Timely, Premature, Late, Missed.
- Accurate plasma physics nomenclature: apparent impedance Z_app = U_loop / |I_p|, apparent
  EM power P_app = U_loop * I_p, circular edge safety factor q_a = 90.31 * B_t / I_p, and
  sub-50 us detrended fluctuation RMS (not attributed to Mirnov MHD modes without coil phase).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_CSV = BASE_DIR / "data" / "golem_shots_54649_55791.csv"
WAVEFORM_NPZ = BASE_DIR / "data" / "golem_waveforms_20khz.npz"
OUT_JSON = BASE_DIR / "results" / "disruption_prediction_results.json"

DT_MS = 0.05  # 50 us bins (20 kHz)
HALF_BIN_MS = 0.025  # shift bin-center -> bin-end for strict causality
STEP_BINS = 5  # evaluate every 0.25 ms

ONSET_KA = 0.40
ONSET_PERSIST_BINS = 4  # 0.20 ms
PEAK_MIN_KA = 1.00
END_KA = 0.25
END_PERSIST_BINS = 10  # 0.50 ms
CENSOR_END_KA = 0.50


def _causal_window_stats(arr: np.ndarray, idx: int, win_bins: int) -> tuple[float, float, float]:
    lo = max(0, idx - win_bins + 1)
    seg = arr[lo : idx + 1]
    mean_v = float(np.mean(seg))
    std_v = float(np.std(seg))
    slope = float((seg[-1] - seg[0]) / max(DT_MS * (len(seg) - 1), DT_MS)) if len(seg) > 1 else 0.0
    return mean_v, std_v, slope


def detect_uniform_causal_bounds(
    t_end_bin: np.ndarray, ip: np.ndarray
) -> tuple[int | None, int | None, bool]:
    """Uniform waveform-only plasma onset and physical termination detector.

    Returns (onset_idx, end_idx, is_right_censored).
    - onset_idx: first bin completing ONSET_PERSIST_BINS consecutive bins with Ip >= ONSET_KA.
    - is_right_censored: True if plasma never terminated (tail median Ip >= CENSOR_END_KA).
    - end_idx: first bin after peak>=PEAK_MIN_KA where Ip stays < END_KA for END_PERSIST_BINS.
    """
    n = len(ip)
    above_onset = ip >= ONSET_KA
    onset_idx = None
    run = 0
    for i in range(n):
        if above_onset[i]:
            run += 1
            if run >= ONSET_PERSIST_BINS:
                onset_idx = i
                break
        else:
            run = 0
    if onset_idx is None:
        return None, None, False

    if float(np.max(ip[onset_idx:])) < PEAK_MIN_KA:
        return None, None, False

    # Right-censoring check: recording ends while significant plasma current is still flowing
    if float(np.median(ip[-min(10, n):])) >= CENSOR_END_KA:
        return onset_idx, None, True

    # Find first physical termination AFTER Ip has reached PEAK_MIN_KA
    reached_peak = False
    low_run = 0
    end_idx = None
    for i in range(onset_idx, n):
        if ip[i] >= PEAK_MIN_KA:
            reached_peak = True
        if reached_peak:
            if ip[i] < END_KA:
                low_run += 1
                if low_run >= END_PERSIST_BINS:
                    # Physical termination timestamp = start of the <END_KA drop
                    end_idx = i - END_PERSIST_BINS + 1
                    break
            else:
                low_run = 0

    if end_idx is None:
        return onset_idx, None, True
    return onset_idx, end_idx, False


def extract_causal_frames(
    npz: Any, catalog: pd.DataFrame, horizon_ms: float, window_ms: float = 2.0
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Build strictly causal bin-end frames with uniform onset/termination across all eras.

    Returns (frames_df, qc_counts).
    Note: frames are extracted ALL THE WAY to end_idx so alarm evaluation can count
    late alarms (< h) and never hides post-cutoff triggers; classification metrics
    strictly evaluate frames with time_to_end >= horizon_ms.
    """
    cat_idx = catalog.set_index("shot_no")
    shot_nos = [int(s) for s in npz["shot_nos"]]
    rows: list[dict[str, Any]] = []
    qc = {
        "total_waveforms": len(shot_nos),
        "right_censored_excluded": 0,
        "no_valid_onset_or_peak": 0,
        "too_short_for_horizon": 0,
        "included_shots": 0,
    }

    for s in shot_nos:
        if s not in cat_idx.index:
            continue
        meta = cat_idx.loc[s]
        t_center = npz[f"s{s}_t_ms"].astype(np.float64)
        t_end_bin = t_center + HALF_BIN_MS  # strictly causal bin-completion timestamp
        ip = npz[f"s{s}_ip_ka"].astype(np.float64)
        ip_hf = npz[f"s{s}_ip_hf_ka"].astype(np.float64)
        ul = npz[f"s{s}_ul_v"].astype(np.float64)
        ul_hf = npz[f"s{s}_ul_hf_v"].astype(np.float64)
        bt = npz[f"s{s}_bt_t"].astype(np.float64)
        bt_hf = npz[f"s{s}_bt_hf_t"].astype(np.float64)

        onset_i, end_i, is_censored = detect_uniform_causal_bounds(t_end_bin, ip)
        if is_censored:
            qc["right_censored_excluded"] += 1
            continue
        if onset_i is None or end_i is None:
            qc["no_valid_onset_or_peak"] += 1
            continue

        t_start = float(t_end_bin[onset_i])
        t_end = float(t_end_bin[end_i])
        dur = t_end - t_start
        if dur < (horizon_ms + 4.5):
            qc["too_short_for_horizon"] += 1
            continue

        # Extract frames from causal onset + 2.0 ms up to physical termination t_end
        valid_idx = np.where((t_end_bin >= t_start + 2.0) & (t_end_bin <= t_end))[0]
        if len(valid_idx) < 4:
            qc["too_short_for_horizon"] += 1
            continue

        qc["included_shots"] += 1
        for i in valid_idx[::STEP_BINS]:
            t_cur = float(t_end_bin[i])
            time_to_end = t_end - t_cur
            # Scoring eligibility: strictly >= horizon_ms before physical termination
            in_eval = int(time_to_end >= horizon_ms)
            y = int((time_to_end >= horizon_ms) and (time_to_end <= (horizon_ms + window_ms)))

            ip_run_max = float(np.max(ip[onset_i : i + 1]))
            ip_now = float(ip[i])
            ul_now = float(ul[i])

            ip_m05, ip_s05, dip_05 = _causal_window_stats(ip, i, 10)
            ip_m15, _, dip_15 = _causal_window_stats(ip, i, 30)
            ul_m05, ul_s05, dul_05 = _causal_window_stats(ul, i, 10)
            ul_m15, _, dul_15 = _causal_window_stats(ul, i, 30)
            bt_m05, _, dbt_05 = _causal_window_stats(bt, i, 10)
            _, _, dbt_15 = _causal_window_stats(bt, i, 30)

            d2ip = dip_05 - dip_15
            ip_safe = max(abs(ip_m05), 0.15)
            # Apparent impedance ratio Z_app = U_loop / |I_p| (mixes resistive R_p and inductive L dI_p/dt)
            z_app = ul_m05 / ip_safe
            z_app_15 = ul_m15 / max(abs(ip_m15), 0.15)
            dz_app = z_app - z_app_15
            # Apparent electromagnetic input power P_app = U_loop * I_p (kW)
            p_app = ul_m05 * ip_m05

            # Circular edge safety factor q_a = 2*pi*a^2*B_t / (mu_0*R_0*I_p) ~= 90.31 * B_t[T] / I_p[kA]
            q_a = 90.31 * max(abs(bt_m05), 0.01) / ip_safe
            ip_frac_peak = ip_now / max(ip_run_max, 0.2)

            # Sub-50 us linear-detrended residual fluctuation RMS
            ip_hf_05, _, dip_hf_05 = _causal_window_stats(ip_hf, i, 10)
            ip_hf_15, _, _ = _causal_window_stats(ip_hf, i, 30)
            ul_hf_05, _, dul_hf_05 = _causal_window_stats(ul_hf, i, 10)
            ul_hf_15, _, _ = _causal_window_stats(ul_hf, i, 30)
            bt_hf_05, _, _ = _causal_window_stats(bt_hf, i, 10)
            hf_ratio_ip = ip_hf_05 / max(ip_hf_15, 1e-5)
            hf_ratio_ul = ul_hf_05 / max(ul_hf_15, 1e-5)

            rows.append(
                {
                    "shot_no": s,
                    "session_id": int(meta["session_id"]),
                    "U_Bt_final_V": float(meta["U_Bt_final_V"]) if pd.notna(meta["U_Bt_final_V"]) else np.nan,
                    "U_CD_final_V": float(meta["U_CD_final_V"]) if pd.notna(meta["U_CD_final_V"]) else np.nan,
                    "p_pre_mpa": float(meta["p_pre_mpa"]) if pd.notna(meta["p_pre_mpa"]) else np.nan,
                    "pos_stab_on": int(meta["pos_stab_on"]),
                    "cur_stab_on": int(meta["cur_stab_on"]),
                    "t_end_bin_ms": t_cur,
                    "t_elapsed_ms": t_cur - t_start,
                    "time_to_end_ms": time_to_end,
                    "in_eval": in_eval,
                    "y": y,
                    # Slow magnetics
                    "ip_now": ip_now,
                    "ip_m05": ip_m05,
                    "ip_s05": ip_s05,
                    "dip_05": dip_05,
                    "dip_15": dip_15,
                    "d2ip": d2ip,
                    "ip_frac_peak": ip_frac_peak,
                    "ul_now": ul_now,
                    "ul_m05": ul_m05,
                    "ul_s05": ul_s05,
                    "dul_05": dul_05,
                    "dul_15": dul_15,
                    "bt_m05": bt_m05,
                    "dbt_05": dbt_05,
                    "dbt_15": dbt_15,
                    "z_app": z_app,
                    "dz_app": dz_app,
                    "p_app": p_app,
                    "q_a": q_a,
                    # Sub-50 us detrended fluctuation RMS
                    "ip_hf_05": ip_hf_05,
                    "ul_hf_05": ul_hf_05,
                    "bt_hf_05": bt_hf_05,
                    "dip_hf_05": dip_hf_05,
                    "dul_hf_05": dul_hf_05,
                    "hf_ratio_ip": hf_ratio_ip,
                    "hf_ratio_ul": hf_ratio_ul,
                }
            )

    return pd.DataFrame(rows), qc


def session_cluster_bootstrap_auc(
    y: np.ndarray,
    p_a: np.ndarray,
    p_b: np.ndarray,
    sessions: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    uniq = np.unique(sessions)
    s2i = {s: np.where(sessions == s)[0] for s in uniq}
    auc_a, auc_b, deltas = [], [], []
    for _ in range(n_boot):
        picked = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([s2i[s] for s in picked])
        yb = y[idx]
        if len(np.unique(yb)) < 2:
            continue
        aa = float(roc_auc_score(yb, p_a[idx]))
        ab = float(roc_auc_score(yb, p_b[idx]))
        auc_a.append(aa)
        auc_b.append(ab)
        deltas.append(ab - aa)
    arr = np.array(deltas)
    n_le0 = int(np.sum(arr <= 0.0))
    n_ge0 = int(np.sum(arr >= 0.0))
    p_boot = float((2 * min(n_le0, n_ge0) + 1) / (len(arr) + 1))
    return {
        "n_sessions_resampled": int(len(uniq)),
        "auc_a_point": float(roc_auc_score(y, p_a)),
        "auc_a_ci95": [float(np.percentile(auc_a, 2.5)), float(np.percentile(auc_a, 97.5))],
        "auc_b_point": float(roc_auc_score(y, p_b)),
        "auc_b_ci95": [float(np.percentile(auc_b, 2.5)), float(np.percentile(auc_b, 97.5))],
        "delta_point": float(roc_auc_score(y, p_b) - roc_auc_score(y, p_a)),
        "delta_ci95": [float(np.percentile(arr, 2.5)), float(np.percentile(arr, 97.5))],
        "p_value_two_sided": min(1.0, p_boot),
    }


def strict_shot_alarm_audit(
    df_te_all: pd.DataFrame,
    probs_te_all: np.ndarray,
    df_tr_eval: pd.DataFrame,
    probs_tr_oof: np.ndarray,
    horizon_ms: float,
    window_ms: float = 2.0,
    target_far: float = 0.05,
) -> dict[str, Any]:
    """Single unified actionable alarm window [h, h+window_ms] scored through physical termination.

    Threshold is calibrated strictly on training-set session-OOF safe frames
    (time_to_end > h + window_ms). First 2-consecutive-frame (0.5 ms) trigger is scored into
    four mutually exclusive outcomes:
      - timely:    h <= lead <= h + window_ms
      - premature: lead > h + window_ms
      - late:      0 <= lead < h
      - missed:    no trigger before physical termination
    """
    safe_tr = df_tr_eval["time_to_end_ms"].to_numpy() > (horizon_ms + window_ms)
    thr = float(np.quantile(probs_tr_oof[safe_tr], 1.0 - target_far)) if np.any(safe_tr) else 0.5

    d = df_te_all[["shot_no", "time_to_end_ms"]].copy()
    d["prob"] = probs_te_all
    safe_te = d["time_to_end_ms"].to_numpy() > (horizon_ms + window_ms)
    achieved_te_far = float(np.mean(d["prob"].to_numpy()[safe_te] >= thr)) if np.any(safe_te) else 0.0

    timely = 0
    premature = 0
    late = 0
    missed = 0
    timely_leads: list[float] = []
    total_shots = 0

    for _, g in d.groupby("shot_no"):
        total_shots += 1
        g = g.sort_values("time_to_end_ms", ascending=False)
        above = (g["prob"].to_numpy() >= thr).astype(int)
        trig_idx = None
        for k in range(1, len(above)):
            if above[k] == 1 and above[k - 1] == 1:
                trig_idx = k
                break
        if trig_idx is None:
            missed += 1
            continue
        lead = float(g["time_to_end_ms"].iloc[trig_idx])
        if lead > (horizon_ms + window_ms):
            premature += 1
        elif lead >= horizon_ms:
            timely += 1
            timely_leads.append(lead)
        else:
            late += 1

    return {
        "actionable_window_ms": [horizon_ms, horizon_ms + window_ms],
        "threshold_train_calibrated": thr,
        "target_train_frame_far": target_far,
        "achieved_test_frame_far": achieved_te_far,
        "n_test_shots": total_shots,
        "timely_shots": timely,
        "timely_rate": float(timely / total_shots) if total_shots else 0.0,
        "premature_shots": premature,
        "premature_rate": float(premature / total_shots) if total_shots else 0.0,
        "late_shots": late,
        "late_rate": float(late / total_shots) if total_shots else 0.0,
        "missed_shots": missed,
        "missed_rate": float(missed / total_shots) if total_shots else 0.0,
        "median_timely_lead_ms": float(np.median(timely_leads)) if timely_leads else None,
        "iqr_timely_lead_ms": [
            float(np.percentile(timely_leads, 25)),
            float(np.percentile(timely_leads, 75)),
        ]
        if timely_leads
        else None,
    }


def _make_hgb() -> HistGradientBoostingClassifier:
    return HistGradientBoostingClassifier(
        max_depth=4,
        learning_rate=0.05,
        max_iter=150,
        min_samples_leaf=40,
        l2_regularization=2.0,
        early_stopping=False,
        random_state=42,
    )


def run_horizon(npz: Any, catalog: pd.DataFrame, horizon_ms: float) -> dict[str, Any]:
    df_all, qc = extract_causal_frames(npz, catalog, horizon_ms=horizon_ms, window_ms=2.0)
    df_eval = df_all[df_all["in_eval"] == 1].copy().reset_index(drop=True)

    clock_cols = ["t_elapsed_ms"]
    cap_clock_cols = [
        "t_elapsed_ms",
        "U_Bt_final_V",
        "U_CD_final_V",
        "p_pre_mpa",
        "pos_stab_on",
        "cur_stab_on",
    ]
    slow_cols = [
        "ip_now",
        "ip_m05",
        "ip_s05",
        "dip_05",
        "dip_15",
        "d2ip",
        "ip_frac_peak",
        "ul_now",
        "ul_m05",
        "ul_s05",
        "dul_05",
        "dul_15",
        "bt_m05",
        "dbt_05",
        "dbt_15",
        "z_app",
        "dz_app",
        "p_app",
        "q_a",
    ]
    hf_cols = [
        "ip_hf_05",
        "ul_hf_05",
        "bt_hf_05",
        "dip_hf_05",
        "dul_hf_05",
        "hf_ratio_ip",
        "hf_ratio_ul",
    ]
    phys_cols = slow_cols + hf_cols

    # Strict chronological session split: earliest 70% sessions train, latest 30% test
    sess_order = df_eval.groupby("session_id")["shot_no"].min().sort_values().index.to_numpy()
    cut = int(0.70 * len(sess_order))
    tr_sess = set(sess_order[:cut])

    tr_mask = df_eval["session_id"].isin(tr_sess).to_numpy()
    te_mask = ~tr_mask
    te_all_mask = ~df_all["session_id"].isin(tr_sess).to_numpy()

    y = df_eval["y"].to_numpy(dtype=int)
    y_tr, y_te = y[tr_mask], y[te_mask]
    sess_te = df_eval.loc[te_mask, "session_id"].to_numpy()

    def fit_predict(cols: list[str], kind: str = "hgb") -> tuple[np.ndarray, np.ndarray]:
        X_tr = df_eval.loc[tr_mask, cols].to_numpy(dtype=float)
        X_te = df_eval.loc[te_mask, cols].to_numpy(dtype=float)
        X_te_all = df_all.loc[te_all_mask, cols].to_numpy(dtype=float)
        if kind == "logreg":
            clf = Pipeline(
                [
                    ("imp", SimpleImputer(strategy="median")),
                    ("sc", StandardScaler()),
                    ("lr", LogisticRegression(max_iter=1000, class_weight="balanced")),
                ]
            )
        else:
            clf = _make_hgb()
        clf.fit(X_tr, y_tr)
        return clf.predict_proba(X_te)[:, 1], clf.predict_proba(X_te_all)[:, 1]

    p_clock, _ = fit_predict(clock_cols, "hgb")
    p_cap_clock, _ = fit_predict(cap_clock_cols, "hgb")
    p_slow, _ = fit_predict(slow_cols, "hgb")
    p_phys, p_phys_all = fit_predict(phys_cols, "hgb")
    p_phys_lr, _ = fit_predict(phys_cols, "logreg")

    # Training-only session-OOF probabilities for leak-free threshold calibration
    df_tr_eval = df_eval.loc[tr_mask].copy().reset_index(drop=True)
    gkf_tr = GroupKFold(n_splits=5)
    oof_tr_phys = np.zeros(len(df_tr_eval))
    X_tr_p = df_tr_eval[phys_cols].to_numpy(dtype=float)
    y_tr_p = df_tr_eval["y"].to_numpy(dtype=int)
    g_tr_p = df_tr_eval["session_id"].to_numpy()
    for itr, ite in gkf_tr.split(X_tr_p, y_tr_p, g_tr_p):
        c_oof = _make_hgb()
        c_oof.fit(X_tr_p[itr], y_tr_p[itr])
        oof_tr_phys[ite] = c_oof.predict_proba(X_tr_p[ite])[:, 1]

    boot_phys_vs_clock = session_cluster_bootstrap_auc(y_te, p_clock, p_phys, sess_te, n_boot=2000)
    boot_phys_vs_cap = session_cluster_bootstrap_auc(y_te, p_cap_clock, p_phys, sess_te, n_boot=2000)
    boot_hf_vs_slow = session_cluster_bootstrap_auc(y_te, p_slow, p_phys, sess_te, n_boot=2000)

    # 5-fold Session-Grouped CV across all eligible non-censored shots
    gkf = GroupKFold(n_splits=5)
    groups = df_eval["session_id"].to_numpy()
    oof_clock = np.zeros(len(df_eval))
    oof_cap = np.zeros(len(df_eval))
    oof_slow = np.zeros(len(df_eval))
    oof_phys = np.zeros(len(df_eval))
    for tr, te in gkf.split(df_eval, y, groups):
        for cols, oof in [
            (clock_cols, oof_clock),
            (cap_clock_cols, oof_cap),
            (slow_cols, oof_slow),
            (phys_cols, oof_phys),
        ]:
            clf = _make_hgb()
            clf.fit(df_eval[cols].to_numpy(dtype=float)[tr], y[tr])
            oof[te] = clf.predict_proba(df_eval[cols].to_numpy(dtype=float)[te])[:, 1]

    boot_cv_phys_vs_cap = session_cluster_bootstrap_auc(y, oof_cap, oof_phys, groups, n_boot=2000)

    df_te_all = df_all.loc[te_all_mask].copy().reset_index(drop=True)
    alarm_stats = strict_shot_alarm_audit(
        df_te_all, p_phys_all, df_tr_eval, oof_tr_phys, horizon_ms=horizon_ms, window_ms=2.0, target_far=0.05
    )

    return {
        "horizon_ms": horizon_ms,
        "waveform_qc": qc,
        "n_shots_total": int(df_eval["shot_no"].nunique()),
        "n_sessions_total": int(df_eval["session_id"].nunique()),
        "n_frames_total": int(len(df_eval)),
        "pos_rate_total": float(y.mean()),
        "chrono_split": {
            "n_train_sessions": int(len(tr_sess)),
            "n_test_sessions": int(len(sess_order) - len(tr_sess)),
            "n_train_shots": int(df_eval.loc[tr_mask, "shot_no"].nunique()),
            "n_test_shots": int(df_eval.loc[te_mask, "shot_no"].nunique()),
            "n_train_frames": int(tr_mask.sum()),
            "n_test_frames": int(te_mask.sum()),
            "clock_only_auc": float(roc_auc_score(y_te, p_clock)),
            "clock_only_ap": float(average_precision_score(y_te, p_clock)),
            "cap_clock_auc": float(roc_auc_score(y_te, p_cap_clock)),
            "cap_clock_ap": float(average_precision_score(y_te, p_cap_clock)),
            "slow_magnetics_auc": float(roc_auc_score(y_te, p_slow)),
            "slow_magnetics_ap": float(average_precision_score(y_te, p_slow)),
            "physics_plus_hf_auc": float(roc_auc_score(y_te, p_phys)),
            "physics_plus_hf_ap": float(average_precision_score(y_te, p_phys)),
            "physics_logreg_auc": float(roc_auc_score(y_te, p_phys_lr)),
            "bootstrap_phys_vs_clock": boot_phys_vs_clock,
            "bootstrap_phys_vs_cap_clock": boot_phys_vs_cap,
            "bootstrap_hf_vs_slow": boot_hf_vs_slow,
        },
        "group_cv_5fold": {
            "clock_only_auc": float(roc_auc_score(y, oof_clock)),
            "cap_clock_auc": float(roc_auc_score(y, oof_cap)),
            "slow_magnetics_auc": float(roc_auc_score(y, oof_slow)),
            "physics_plus_hf_auc": float(roc_auc_score(y, oof_phys)),
            "physics_plus_hf_ap": float(average_precision_score(y, oof_phys)),
            "bootstrap_phys_vs_cap_clock": boot_cv_phys_vs_cap,
        },
        "strict_shot_alarm_5pct_far": alarm_stats,
    }


def main() -> None:
    catalog = pd.read_csv(CATALOG_CSV)
    npz = np.load(WAVEFORM_NPZ)
    out = {
        "horizon_1ms": run_horizon(npz, catalog, horizon_ms=1.0),
        "horizon_2ms": run_horizon(npz, catalog, horizon_ms=2.0),
    }
    OUT_JSON.write_text(json.dumps(out, indent=2))
    for k in ("horizon_1ms", "horizon_2ms"):
        r = out[k]
        cs = r["chrono_split"]
        cv = r["group_cv_5fold"]
        al = r["strict_shot_alarm_5pct_far"]
        qc = r["waveform_qc"]
        print(
            f"\n=== HORIZON {r['horizon_ms']:.1f} ms (N={r['n_shots_total']} shots, {r['n_sessions_total']} sessions, censored_excl={qc['right_censored_excluded']}) ===\n"
            f"  Chrono Split (test={cs['n_test_shots']} shots / {cs['n_test_sessions']} future sessions):\n"
            f"    Clock-Only AUC   = {cs['clock_only_auc']:.3f} (AP {cs['clock_only_ap']:.3f})\n"
            f"    Cap+Clock AUC    = {cs['cap_clock_auc']:.3f} (AP {cs['cap_clock_ap']:.3f})\n"
            f"    Slow-Mag AUC     = {cs['slow_magnetics_auc']:.3f} (AP {cs['slow_magnetics_ap']:.3f})\n"
            f"    Phys+HF AUC      = {cs['physics_plus_hf_auc']:.3f} (AP {cs['physics_plus_hf_ap']:.3f}) | LogReg={cs['physics_logreg_auc']:.3f}\n"
            f"    Delta(Phys-Clk)  = {cs['bootstrap_phys_vs_clock']['delta_point']:+.3f} "
            f"{cs['bootstrap_phys_vs_clock']['delta_ci95']} p={cs['bootstrap_phys_vs_clock']['p_value_two_sided']:.4g}\n"
            f"    Delta(Phys-Cap)  = {cs['bootstrap_phys_vs_cap_clock']['delta_point']:+.3f} "
            f"{cs['bootstrap_phys_vs_cap_clock']['delta_ci95']} p={cs['bootstrap_phys_vs_cap_clock']['p_value_two_sided']:.4g}\n"
            f"    Delta(HF-Slow)   = {cs['bootstrap_hf_vs_slow']['delta_point']:+.3f} "
            f"{cs['bootstrap_hf_vs_slow']['delta_ci95']} p={cs['bootstrap_hf_vs_slow']['p_value_two_sided']:.4g}\n"
            f"  5-Fold Session-Group CV:\n"
            f"    Clock={cv['clock_only_auc']:.3f} | Cap+Clk={cv['cap_clock_auc']:.3f} | Slow={cv['slow_magnetics_auc']:.3f} | Phys+HF={cv['physics_plus_hf_auc']:.3f}\n"
            f"  Strict Shot Alarm [h, h+2 ms] (train 5% FAR -> test FAR {al['achieved_test_frame_far']:.1%}):\n"
            f"    Timely={al['timely_shots']}/{al['n_test_shots']} ({al['timely_rate']:.1%}), "
            f"Premature={al['premature_shots']} ({al['premature_rate']:.1%}), "
            f"Late={al['late_shots']} ({al['late_rate']:.1%}), "
            f"Missed={al['missed_shots']} ({al['missed_rate']:.1%}), "
            f"median timely lead={al['median_timely_lead_ms']} ms"
        )


if __name__ == "__main__":
    main()
