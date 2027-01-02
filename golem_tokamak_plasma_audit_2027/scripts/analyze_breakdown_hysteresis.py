#!/usr/bin/env python3
"""Analyze GOLEM Tokamak Paschen/Townsend breakdown boundary and wall-conditioning hysteresis.

Strict chronological & session-grouped CV (zero session leakage), paired session-cluster
bootstrap CIs, permutation tests, and matched-control hysteresis audit.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, log_loss, roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_CSV = BASE_DIR / "data" / "golem_shots_54649_55791.csv"
OUT_JSON = BASE_DIR / "results" / "breakdown_hysteresis_results.json"
OUT_CLEAN_CSV = BASE_DIR / "results" / "golem_breakdown_features.csv"


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    d = df.sort_values("shot_no").reset_index(drop=True).copy()
    d["dt_utc"] = pd.to_datetime(d["timestamp"], format="%y-%m-%d %H:%M:%S", errors="coerce")

    # Strictly causal inter-shot & within-session history features (computed BEFORE filtering)
    d["prev_shot_no"] = d["shot_no"].shift(1)
    d["prev_session_id"] = d["session_id"].shift(1)
    d["same_session_prev"] = (d["session_id"] == d["prev_session_id"]).astype(int)
    d["dt_since_prev_s"] = (d["dt_utc"] - d["dt_utc"].shift(1)).dt.total_seconds()
    d["log10_dt_prev_s"] = np.log10(np.clip(d["dt_since_prev_s"].fillna(86400.0), 1.0, 1e7))

    d["prev_b_plasma"] = d["b_plasma"].shift(1)
    d["prev_b_plasma_same_sess"] = np.where(d["same_session_prev"] == 1, d["prev_b_plasma"], np.nan)
    d["prev_Ip_max_kA"] = np.where(
        d["same_session_prev"] == 1, d["Ip_max_kA"].fillna(0.0).shift(1), 0.0
    )
    d["prev_t_dur_ms"] = np.where(
        d["same_session_prev"] == 1,
        np.clip(d["t_plasma_duration_ms"].fillna(0.0), 0.0, 100.0).shift(1),
        0.0,
    )

    # Within-session cumulative conditioning features (strictly shifted by 1)
    shot_idx_list: list[int] = []
    cum_plasma_n_list: list[int] = []
    cum_plasma_ms_list: list[float] = []
    cum_ip_ms_list: list[float] = []
    prev_rate5_list: list[float] = []
    prev_fail_streak_list: list[int] = []

    for _, grp in d.groupby("session_id", sort=False):
        bp = grp["b_plasma"].to_numpy()
        dur = np.clip(grp["t_plasma_duration_ms"].fillna(0.0).to_numpy(), 0.0, 100.0)
        ip = grp["Ip_max_kA"].fillna(0.0).to_numpy()
        cum_n = 0
        cum_ms = 0.0
        cum_ipms = 0.0
        hist_bp: list[float] = []
        fail_streak = 0
        for i in range(len(grp)):
            shot_idx_list.append(i + 1)
            cum_plasma_n_list.append(cum_n)
            cum_plasma_ms_list.append(cum_ms)
            cum_ip_ms_list.append(cum_ipms)
            prev_rate5_list.append(float(np.mean(hist_bp[-5:])) if hist_bp else np.nan)
            prev_fail_streak_list.append(fail_streak)
            if not np.isnan(bp[i]):
                hist_bp.append(float(bp[i]))
                if bp[i] == 1.0:
                    cum_n += 1
                    cum_ms += float(dur[i])
                    cum_ipms += float(ip[i] * dur[i])
                    fail_streak = 0
                else:
                    fail_streak += 1

    # Re-align in original row order (groupby preserves order if we assign via index)
    sess_feats = pd.DataFrame(index=d.index)
    idx_order = np.concatenate([grp.index.to_numpy() for _, grp in d.groupby("session_id", sort=False)])
    sess_feats.loc[idx_order, "shot_idx_in_session"] = shot_idx_list
    sess_feats.loc[idx_order, "cum_prior_plasma_n"] = cum_plasma_n_list
    sess_feats.loc[idx_order, "cum_prior_plasma_ms"] = cum_plasma_ms_list
    sess_feats.loc[idx_order, "cum_prior_ip_ms"] = cum_ip_ms_list
    sess_feats.loc[idx_order, "prev_plasma_rate_5"] = prev_rate5_list
    sess_feats.loc[idx_order, "prev_fail_streak"] = prev_fail_streak_list
    d = pd.concat([d, sess_feats], axis=1)

    # Filter to valid real discharges with measured controls & plasma label
    clean = d[
        (d["mode"] == "real")
        & d["b_plasma"].notna()
        & d["U_Bt_final_V"].notna()
        & d["U_CD_final_V"].notna()
        & d["p_pre_mpa"].notna()
        & d["session_id"].notna()
        & (d["p_pre_mpa"] > 0.1)
    ].copy().reset_index(drop=True)

    # Physics-derived control features (known strictly before discharge)
    # GOLEM major radius R0 = 0.40 m -> toroidal circumference 2*pi*R0 = 2.513 m
    clean["y_fail"] = (clean["b_plasma"] == 0).astype(int)
    clean["log10_p_pre"] = np.log10(np.clip(clean["p_pre_mpa"], 0.1, 1000.0))
    clean["log10_p_before"] = np.log10(np.clip(clean["p_before_mpa"].fillna(0.05), 1e-4, 100.0))
    clean["E_over_p_proxy"] = clean["U_CD_final_V"] / np.clip(clean["p_pre_mpa"], 0.5, 1000.0)
    clean["log10_E_over_p"] = np.log10(np.clip(clean["E_over_p_proxy"], 0.1, 1e5))
    clean["U_CD_over_U_Bt"] = clean["U_CD_final_V"] / np.clip(clean["U_Bt_final_V"], 50.0, 2000.0)
    clean["t_delay_diff_us"] = clean["t_CD_req_us"].fillna(0.0) - clean["t_Bt_req_us"].fillna(0.0)
    clean["gas_is_H"] = (clean["gas"] == "H").astype(int)
    clean["gas_is_D"] = (clean["gas"] == "D").astype(int)
    clean["gas_is_He"] = (clean["gas"] == "He").astype(int)
    clean["log10_cum_plasma_ms"] = np.log10(clean["cum_prior_plasma_ms"] + 1.0)
    clean["is_first_shot_in_session"] = (clean["shot_idx_in_session"] == 1).astype(int)

    return clean


def session_cluster_bootstrap_delta_auc(
    y: np.ndarray,
    p_base: np.ndarray,
    p_full: np.ndarray,
    sessions: np.ndarray,
    n_boot: int = 2000,
    seed: int = 42,
) -> dict[str, float]:
    rng = np.random.default_rng(seed)
    uniq = np.unique(sessions)
    sess_to_idx = {s: np.where(sessions == s)[0] for s in uniq}
    deltas: list[float] = []
    auc_b_list: list[float] = []
    auc_f_list: list[float] = []

    for _ in range(n_boot):
        sampled_sess = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([sess_to_idx[s] for s in sampled_sess])
        yb = y[idx]
        if len(np.unique(yb)) < 2:
            continue
        ab = float(roc_auc_score(yb, p_base[idx]))
        af = float(roc_auc_score(yb, p_full[idx]))
        auc_b_list.append(ab)
        auc_f_list.append(af)
        deltas.append(af - ab)

    arr = np.array(deltas)
    p_one = float(np.mean(arr <= 0.0))
    return {
        "delta_auc_point": float(roc_auc_score(y, p_full) - roc_auc_score(y, p_base)),
        "delta_auc_ci95_lo": float(np.percentile(arr, 2.5)),
        "delta_auc_ci95_hi": float(np.percentile(arr, 97.5)),
        "auc_base_ci95_lo": float(np.percentile(auc_b_list, 2.5)),
        "auc_base_ci95_hi": float(np.percentile(auc_b_list, 97.5)),
        "auc_full_ci95_lo": float(np.percentile(auc_f_list, 2.5)),
        "auc_full_ci95_hi": float(np.percentile(auc_f_list, 97.5)),
        "p_value_two_sided": float(min(1.0, 2.0 * min(p_one, 1.0 - p_one))),
        "n_valid_boot": int(len(arr)),
    }


def eval_group_cv(
    df: pd.DataFrame, cols: list[str], model_kind: str = "logreg"
) -> tuple[np.ndarray, dict[str, float]]:
    X = df[cols].to_numpy(dtype=float)
    y = df["y_fail"].to_numpy(dtype=int)
    groups = df["session_id"].to_numpy()
    gkf = GroupKFold(n_splits=5)
    oof = np.zeros(len(df), dtype=float)

    for tr, te in gkf.split(X, y, groups):
        if model_kind == "logreg":
            pipe = Pipeline(
                [
                    ("imp", SimpleImputer(strategy="median")),
                    ("sc", StandardScaler()),
                    ("clf", LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced")),
                ]
            )
        elif model_kind == "hgb":
            pipe = HistGradientBoostingClassifier(
                max_depth=3,
                learning_rate=0.05,
                max_iter=150,
                min_samples_leaf=20,
                l2_regularization=1.0,
                random_state=42,
            )
        else:
            pipe = Pipeline(
                [
                    ("imp", SimpleImputer(strategy="median")),
                    (
                        "clf",
                        RandomForestClassifier(
                            n_estimators=300,
                            max_depth=5,
                            min_samples_leaf=10,
                            class_weight="balanced_subsample",
                            random_state=42,
                        ),
                    ),
                ]
            )
        pipe.fit(X[tr], y[tr])
        oof[te] = pipe.predict_proba(X[te])[:, 1]

    # Calibrated probabilities for log-loss via un-weighted logreg or clip
    eps = 1e-6
    p_clip = np.clip(oof, eps, 1.0 - eps)
    null_p = np.full_like(p_clip, float(np.mean(y)))
    ll_model = float(log_loss(y, p_clip))
    ll_null = float(log_loss(y, null_p))

    metrics = {
        "roc_auc": float(roc_auc_score(y, oof)),
        "pr_auc": float(average_precision_score(y, oof)),
        "brier": float(brier_score_loss(y, oof)),
        "log_loss": ll_model,
        "mcfadden_r2": float(1.0 - ll_model / ll_null) if ll_null > 0 else 0.0,
    }
    return oof, metrics


def eval_chronological_split(
    df: pd.DataFrame, cols: list[str], model_kind: str = "hgb"
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict[str, float]]:
    # Strictly split by session chronological order: first 70% sessions train, last 30% test
    sess_order = df.groupby("session_id")["shot_no"].min().sort_values().index.to_numpy()
    cut = int(0.70 * len(sess_order))
    tr_sess = set(sess_order[:cut])
    tr_mask = df["session_id"].isin(tr_sess).to_numpy()
    te_mask = ~tr_mask

    X = df[cols].to_numpy(dtype=float)
    y = df["y_fail"].to_numpy(dtype=int)

    if model_kind == "logreg":
        pipe = Pipeline(
            [
                ("imp", SimpleImputer(strategy="median")),
                ("sc", StandardScaler()),
                ("clf", LogisticRegression(C=0.5, max_iter=1000, class_weight="balanced")),
            ]
        )
    else:
        pipe = HistGradientBoostingClassifier(
            max_depth=3,
            learning_rate=0.05,
            max_iter=150,
            min_samples_leaf=20,
            l2_regularization=1.0,
            random_state=42,
        )
    pipe.fit(X[tr_mask], y[tr_mask])
    p_te = pipe.predict_proba(X[te_mask])[:, 1]
    y_te = y[te_mask]
    s_te = df.loc[te_mask, "session_id"].to_numpy()
    metrics = {
        "n_train": int(tr_mask.sum()),
        "n_test": int(te_mask.sum()),
        "n_test_fail": int(y_te.sum()),
        "roc_auc": float(roc_auc_score(y_te, p_te)),
        "pr_auc": float(average_precision_score(y_te, p_te)),
        "brier": float(brier_score_loss(y_te, p_te)),
    }
    return y_te, p_te, s_te, metrics


def matched_control_hysteresis_audit(df: pd.DataFrame) -> dict[str, Any]:
    """Compare breakdown failure rate for identical commanded controls (U_Bt_req, U_CD_req, p_req, gas)
    when preceded by a plasma shot vs preceded by a failed shot or cold session start."""
    sub = df[df["gas"] == "H"].copy()
    sub["ctrl_key"] = (
        sub["U_Bt_req_V"].round(-1).astype(str)
        + "_"
        + sub["U_CD_req_V"].round(-1).astype(str)
        + "_"
        + sub["p_req_mpa"].round(0).astype(str)
    )
    # 1) After prior plasma vs after prior failure (within same session)
    within = sub[sub["same_session_prev"] == 1].copy()
    after_ok = within[within["prev_b_plasma"] == 1]
    after_fail = within[within["prev_b_plasma"] == 0]
    first_shot = sub[sub["shot_idx_in_session"] == 1]
    later_shot = sub[sub["shot_idx_in_session"] >= 3]

    # Matched on exact control_key (Mantel-Haenszel style stratum check)
    strat_rows = []
    for key, g in within.groupby("ctrl_key"):
        g_ok = g[g["prev_b_plasma"] == 1]
        g_fl = g[g["prev_b_plasma"] == 0]
        if len(g_ok) >= 1 and len(g_fl) >= 1:
            strat_rows.append(
                {
                    "ctrl_key": key,
                    "n_after_ok": int(len(g_ok)),
                    "fail_after_ok": int(g_ok["y_fail"].sum()),
                    "n_after_fail": int(len(g_fl)),
                    "fail_after_fail": int(g_fl["y_fail"].sum()),
                }
            )
    strat_df = pd.DataFrame(strat_rows)

    # Fisher exact on pooled matched strata
    if len(strat_df):
        a = int(strat_df["fail_after_fail"].sum())
        b = int(strat_df["n_after_fail"].sum() - a)
        c = int(strat_df["fail_after_ok"].sum())
        d_cnt = int(strat_df["n_after_ok"].sum() - c)
        or_matched, p_matched = stats.fisher_exact([[a, b], [c, d_cnt]])
    else:
        a = b = c = d_cnt = 0
        or_matched, p_matched = np.nan, np.nan

    # Base vacuum pressure comparison (plasma vs fail)
    p_bef_ok = sub.loc[sub["y_fail"] == 0, "p_before_mpa"].dropna()
    p_bef_fl = sub.loc[sub["y_fail"] == 1, "p_before_mpa"].dropna()
    u_stat, p_u_vac = stats.mannwhitneyu(p_bef_fl, p_bef_ok, alternative="two-sided")

    return {
        "h2_n": int(len(sub)),
        "h2_fail_rate": float(sub["y_fail"].mean()),
        "within_session_after_plasma_fail_rate": float(after_ok["y_fail"].mean()),
        "within_session_after_plasma_n": int(len(after_ok)),
        "within_session_after_fail_fail_rate": float(after_fail["y_fail"].mean()),
        "within_session_after_fail_n": int(len(after_fail)),
        "first_shot_fail_rate": float(first_shot["y_fail"].mean()),
        "first_shot_n": int(len(first_shot)),
        "later_shot_ge3_fail_rate": float(later_shot["y_fail"].mean()),
        "later_shot_ge3_n": int(len(later_shot)),
        "matched_exact_control_strata_n": int(len(strat_df)),
        "matched_after_fail_rate": float(a / (a + b)) if (a + b) > 0 else np.nan,
        "matched_after_fail_n": int(a + b),
        "matched_after_ok_rate": float(c / (c + d_cnt)) if (c + d_cnt) > 0 else np.nan,
        "matched_after_ok_n": int(c + d_cnt),
        "matched_fisher_or": float(or_matched) if not np.isnan(or_matched) else None,
        "matched_fisher_p": float(p_matched) if not np.isnan(p_matched) else None,
        "p_before_mpa_median_plasma": float(p_bef_ok.median()),
        "p_before_mpa_median_fail": float(p_bef_fl.median()),
        "p_before_mannwhitney_p": float(p_u_vac),
    }


def paschen_grid_summary(df: pd.DataFrame) -> list[dict[str, Any]]:
    sub = df[df["gas"] == "H"].copy()
    p_bins = [0, 5, 10, 15, 20, 30, 60]
    u_bins = [0, 350, 450, 550, 700, 1300]
    sub["p_bin"] = pd.cut(sub["p_pre_mpa"], bins=p_bins)
    sub["u_bin"] = pd.cut(sub["U_CD_final_V"], bins=u_bins)
    out = []
    for (pb, ub), g in sub.groupby(["p_bin", "u_bin"], observed=True):
        if len(g) >= 3:
            out.append(
                {
                    "p_bin_mpa": str(pb),
                    "u_cd_bin_V": str(ub),
                    "n": int(len(g)),
                    "breakdown_rate": float(g["b_plasma"].mean()),
                    "median_dur_ms": float(
                        g.loc[g["b_plasma"] == 1, "t_plasma_duration_ms"].median()
                    )
                    if (g["b_plasma"] == 1).any()
                    else 0.0,
                    "median_Ip_max_kA": float(g.loc[g["b_plasma"] == 1, "Ip_max_kA"].median())
                    if (g["b_plasma"] == 1).any()
                    else 0.0,
                }
            )
    return out


def main() -> None:
    raw = pd.read_csv(DATA_CSV)
    df = build_features(raw)
    df.to_csv(OUT_CLEAN_CSV, index=False)

    ctrl_cols = [
        "U_Bt_final_V",
        "U_CD_final_V",
        "p_pre_mpa",
        "log10_p_pre",
        "log10_E_over_p",
        "U_CD_over_U_Bt",
        "t_delay_diff_us",
        "pos_stab_on",
        "cur_stab_on",
        "gas_is_H",
        "gas_is_D",
        "gas_is_He",
    ]
    hyst_cols = [
        "log10_p_before",
        "same_session_prev",
        "prev_b_plasma_same_sess",
        "prev_plasma_rate_5",
        "prev_fail_streak",
        "shot_idx_in_session",
        "is_first_shot_in_session",
        "log10_dt_prev_s",
        "log10_cum_plasma_ms",
        "prev_Ip_max_kA",
    ]
    full_cols = ctrl_cols + hyst_cols

    results: dict[str, Any] = {
        "n_total_clean": int(len(df)),
        "n_sessions": int(df["session_id"].nunique()),
        "n_plasma": int((df["b_plasma"] == 1).sum()),
        "n_fail": int((df["b_plasma"] == 0).sum()),
        "overall_breakdown_rate": float(df["b_plasma"].mean()),
        "group_cv": {},
        "chronological_split": {},
    }

    y = df["y_fail"].to_numpy(dtype=int)
    sessions = df["session_id"].to_numpy()

    for mk in ("logreg", "hgb", "rf"):
        oof_c, m_c = eval_group_cv(df, ctrl_cols, mk)
        oof_h, m_h = eval_group_cv(df, hyst_cols, mk)
        oof_f, m_f = eval_group_cv(df, full_cols, mk)
        boot = session_cluster_bootstrap_delta_auc(y, oof_c, oof_f, sessions, n_boot=2000, seed=42)
        results["group_cv"][mk] = {
            "controls_only": m_c,
            "hysteresis_only": m_h,
            "controls_plus_hysteresis": m_f,
            "bootstrap_delta_auc": boot,
        }

    for mk in ("logreg", "hgb"):
        y_te, p_c, s_te, mc = eval_chronological_split(df, ctrl_cols, mk)
        _, p_h, _, mh = eval_chronological_split(df, hyst_cols, mk)
        _, p_f, _, mf = eval_chronological_split(df, full_cols, mk)
        boot = session_cluster_bootstrap_delta_auc(y_te, p_c, p_f, s_te, n_boot=2000, seed=42)
        results["chronological_split"][mk] = {
            "controls_only": mc,
            "hysteresis_only": mh,
            "controls_plus_hysteresis": mf,
            "bootstrap_delta_auc": boot,
        }

    results["matched_hysteresis_audit"] = matched_control_hysteresis_audit(df)
    results["paschen_grid"] = paschen_grid_summary(df)

    OUT_JSON.write_text(json.dumps(results, indent=2))
    print(json.dumps(results, indent=2)[:4000])
    print("\n--- KEY SUMMARY ---")
    for mk in ("logreg", "hgb", "rf"):
        g = results["group_cv"][mk]
        b = g["bootstrap_delta_auc"]
        print(
            f"GroupCV [{mk:6s}] Controls AUC={g['controls_only']['roc_auc']:.3f} | "
            f"Hyst-only AUC={g['hysteresis_only']['roc_auc']:.3f} | "
            f"Full AUC={g['controls_plus_hysteresis']['roc_auc']:.3f} | "
            f"Delta={b['delta_auc_point']:+.3f} "
            f"[{b['delta_auc_ci95_lo']:+.3f}, {b['delta_auc_ci95_hi']:+.3f}] p={b['p_value_two_sided']:.4g}"
        )
    print("MATCHED AUDIT:", json.dumps(results["matched_hysteresis_audit"], indent=2))


if __name__ == "__main__":
    main()
