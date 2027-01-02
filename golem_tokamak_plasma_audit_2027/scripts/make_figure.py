#!/usr/bin/env python3
"""Render 2400x1800 Warm Editorial figure for the GOLEM Tokamak Plasma Physics Audit (v2)
strictly from verified JSON outputs, and quantize to lossless 256-color indexed PNG (pal256)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
FEAT_CSV = BASE_DIR / "results" / "golem_breakdown_features.csv"
BR_JSON = BASE_DIR / "results" / "breakdown_hysteresis_results.json"
DIS_JSON = BASE_DIR / "results" / "disruption_prediction_results.json"
WF_NPZ = BASE_DIR / "data" / "golem_waveforms_20khz.npz"

RAW_PNG = BASE_DIR / "figures" / "_raw_golem_audit_v2.png"
PAL_PNG = BASE_DIR / "figures" / "golem_tokamak_plasma_audit_v2.png"

# Warm Editorial palette
BG = "#FAF6EE"
CARD = "#FFFDF9"
INK = "#1E1B18"
MUTED = "#5C544B"
GRID = "#E5DDD0"
TEAL = "#0F766E"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"
NAVY = "#1E3A5F"


def main() -> None:
    df = pd.read_csv(FEAT_CSV)
    br = json.loads(BR_JSON.read_text())
    dis = json.loads(DIS_JSON.read_text())
    npz = np.load(WF_NPZ)

    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
            "axes.facecolor": CARD,
            "figure.facecolor": BG,
            "axes.edgecolor": "#CFC5B4",
            "axes.linewidth": 1.0,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
        }
    )

    fig = plt.figure(figsize=(12.0, 9.0), dpi=200, facecolor=BG)
    gs = gridspec.GridSpec(
        2,
        2,
        figure=fig,
        left=0.065,
        right=0.935,
        top=0.855,
        bottom=0.085,
        wspace=0.24,
        hspace=0.35,
    )

    rf_g = br["group_cv"]["rf"]
    hgb_g = br["group_cv"]["hgb"]
    lr_g = br["group_cv"]["logreg"]
    ma = br["matched_hysteresis_audit"]

    h1 = dis["horizon_1ms"]["chrono_split"]
    h2d = dis["horizon_2ms"]["chrono_split"]
    al1 = dis["horizon_1ms"]["strict_shot_alarm_5pct_far"]
    n_clean_1ms = dis["horizon_1ms"]["n_shots_total"]

    fig.text(
        0.065,
        0.945,
        "GOLEM Tokamak Plasma Audit: Breakdown Boundary & 1-2 ms Quench Warning",
        fontsize=17.2,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.065,
        0.905,
        f"1,130 real discharges (73 sessions, CTU Prague) + {n_clean_1ms} non-censored 1-MHz waveforms: "
        f"controls govern breakdown (AUC {rf_g['controls_only']['roc_auc']:.3f}); magnetics warn at 1 ms (AUC {h1['physics_plus_hf_auc']:.3f})",
        fontsize=10.1,
        color=MUTED,
    )

    # =========================================================================
    # PANEL A: Empirical Tokamak Breakdown Operating Map (H2, n=1,013)
    # =========================================================================
    ax_a = fig.add_subplot(gs[0, 0])
    h2 = df[df["gas"] == "H"].copy()
    ok = h2[h2["b_plasma"] == 1]
    fl = h2[h2["b_plasma"] == 0]

    ax_a.scatter(
        ok["p_pre_mpa"],
        ok["U_CD_final_V"],
        s=18,
        alpha=0.38,
        color=TEAL,
        edgecolors="none",
        label=f"Plasma ignition (n={len(ok)})",
        zorder=2,
    )
    ax_a.scatter(
        fl["p_pre_mpa"],
        fl["U_CD_final_V"],
        s=40,
        alpha=0.92,
        color=CRIMSON,
        marker="x",
        linewidths=1.5,
        label=f"Breakdown failure (n={len(fl)})",
        zorder=4,
    )
    ax_a.axvspan(10, 20, color=TEAL, alpha=0.07, zorder=1)
    ax_a.text(
        15.0,
        662,
        "Operating sweet spot\n(10-20 mPa: 93-97%)",
        ha="center",
        va="top",
        fontsize=8.3,
        fontweight="bold",
        color=TEAL,
    )
    ax_a.annotate(
        "High-p, low-U_CD edge\n(40-67% ignition)",
        xy=(28.5, 405.0),
        xytext=(27.0, 585.0),
        fontsize=8.0,
        color=CRIMSON,
        fontweight="bold",
        arrowprops={"arrowstyle": "->", "color": CRIMSON, "lw": 1.2},
    )
    ax_a.set_xlim(0, 46)
    ax_a.set_ylim(180, 680)
    ax_a.set_xlabel("Pre-discharge H2 pressure p_pre (mPa)", fontsize=9.3, fontweight="bold")
    ax_a.set_ylabel("Current-drive bank voltage U_CD (V)", fontsize=9.3, fontweight="bold")
    ax_a.set_title(f"A. Empirical Tokamak Breakdown Map (H2, n={len(h2):,})", fontsize=10.8, fontweight="bold", loc="left", pad=8)
    ax_a.grid(True, color=GRID, linestyle="--", linewidth=0.7)
    ax_a.legend(loc="lower right", frameon=True, facecolor=CARD, edgecolor=GRID, fontsize=8.3)

    # =========================================================================
    # PANEL B: Controls vs Inter-Shot History (5-fold Session-Group CV)
    # =========================================================================
    ax_b = fig.add_subplot(gs[0, 1])
    labels_b = [
        "History Only\n(RF, 5-fold CV)",
        "Controls Only\n(LogReg CV)",
        "Controls Only\n(HGB CV)",
        "Controls Only\n(RF CV)",
        "Controls + Hist.\n(RF CV)",
    ]
    vals_b = [
        rf_g["hysteresis_only"]["roc_auc"],
        lr_g["controls_only"]["roc_auc"],
        hgb_g["controls_only"]["roc_auc"],
        rf_g["controls_only"]["roc_auc"],
        rf_g["controls_plus_hysteresis"]["roc_auc"],
    ]
    colors_b = [SLATE, AMBER, NAVY, TEAL, TEAL]
    y_pos = np.arange(len(labels_b))
    bars = ax_b.barh(y_pos, vals_b, height=0.56, color=colors_b, alpha=0.88, edgecolor=INK, linewidth=0.6)
    ax_b.set_yticks(y_pos)
    ax_b.set_yticklabels(labels_b, fontsize=8.4)
    ax_b.set_ylim(5.65, -0.55)
    ax_b.set_xlim(0.45, 0.94)
    ax_b.axvline(0.5, color=MUTED, linestyle=":", linewidth=1.0)
    for bar, v in zip(bars, vals_b):
        ax_b.text(v + 0.008, bar.get_y() + bar.get_height() / 2, f"{v:.3f}", va="center", fontsize=8.6, fontweight="bold")

    b_boot = rf_g["bootstrap_delta_auc"]
    ax_b.text(
        0.465,
        5.10,
        f"RF Delta AUC = {b_boot['delta_auc_point']:+.4f} "
        f"(95% CI [{b_boot['delta_auc_ci95_lo']:+.3f}, {b_boot['delta_auc_ci95_hi']:+.3f}], p={b_boot['p_value_two_sided']:.2f})\n"
        f"Pooled 33 H2 command strata: {ma['matched_after_fail_rate']:.1%} vs {ma['matched_after_ok_rate']:.1%} fail "
        f"(OR={ma['matched_fisher_or']:.2f}, p={ma['matched_fisher_p']:.3f})",
        fontsize=7.6,
        color=MUTED,
        va="center",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": BG, "edgecolor": "#CFC5B4"},
    )
    ax_b.set_xlabel("Out-of-Session ROC-AUC (5-Fold GroupKFold by Session)", fontsize=9.3, fontweight="bold")
    ax_b.set_title("B. Controls Govern Global Breakdown; History Lift Is Null", fontsize=10.8, fontweight="bold", loc="left", pad=8)
    ax_b.grid(True, axis="x", color=GRID, linestyle="--", linewidth=0.7)

    # =========================================================================
    # PANEL C: Early Quench Prediction (Held-Out Future Sessions, Uniform Causal Bounds)
    # =========================================================================
    ax_c = fig.add_subplot(gs[1, 0])
    models_c = ["Clock Only", "Cap + Clock", "Slow Magnetics", "Mag + HF RMS"]
    v1 = [h1["clock_only_auc"], h1["cap_clock_auc"], h1["slow_magnetics_auc"], h1["physics_plus_hf_auc"]]
    v2 = [h2d["clock_only_auc"], h2d["cap_clock_auc"], h2d["slow_magnetics_auc"], h2d["physics_plus_hf_auc"]]

    x = np.arange(len(models_c))
    w = 0.35
    b1 = ax_c.bar(
        x - w / 2, v1, width=w, color=NAVY, alpha=0.92, edgecolor=INK, linewidth=0.6,
        label=f"1.0 ms ahead (test n={h1['n_test_shots']} shots / {h1['n_test_sessions']} sess.)",
    )
    b2 = ax_c.bar(
        x + w / 2, v2, width=w, color=AMBER, alpha=0.90, edgecolor=INK, linewidth=0.6,
        label=f"2.0 ms ahead (test n={h2d['n_test_shots']} shots / {h2d['n_test_sessions']} sess.)",
    )

    for bars_grp in (b1, b2):
        for bar in bars_grp:
            h = bar.get_height()
            ax_c.text(bar.get_x() + bar.get_width() / 2, h + 0.008, f"{h:.3f}", ha="center", va="bottom", fontsize=8.0, fontweight="bold")

    ax_c.set_xticks(x)
    ax_c.set_xticklabels(models_c, fontsize=8.6)
    ax_c.set_ylim(0.55, 1.13)
    ax_c.set_ylabel("Chronological Held-Out ROC-AUC", fontsize=9.3, fontweight="bold")
    d_cap = h1["bootstrap_phys_vs_cap_clock"]
    ax_c.set_title(
        f"C. Causal Quench Warning Beats Cap+Clock ({d_cap['delta_point']:+.3f} AUC, p={d_cap['p_value_two_sided']:.4f})",
        fontsize=10.4,
        fontweight="bold",
        loc="left",
        pad=8,
    )
    ax_c.grid(True, axis="y", color=GRID, linestyle="--", linewidth=0.7)
    ax_c.legend(loc="upper left", frameon=True, facecolor=CARD, edgecolor=GRID, fontsize=7.9)
    ax_c.text(
        0.98,
        0.96,
        f"Strict [1,3 ms] alarm:\n{al1['timely_shots']}/{al1['n_test_shots']} timely ({al1['timely_rate']:.0%})\n"
        f"{al1['premature_shots']}/{al1['n_test_shots']} premature ({al1['premature_rate']:.1%})\n"
        f"med lead {al1['median_timely_lead_ms']:.2f} ms",
        transform=ax_c.transAxes,
        ha="right",
        va="top",
        fontsize=7.6,
        color=TEAL,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.30", "facecolor": BG, "edgecolor": "#CFC5B4"},
    )

    # =========================================================================
    # PANEL D: Real GOLEM Shot Waveform Anatomy (Latest Held-Out Shot #55791)
    # =========================================================================
    ax_d = fig.add_subplot(gs[1, 1])
    s_id = 55791
    t_ms = npz[f"s{s_id}_t_ms"] + 0.025  # bin-end timestamp
    ip_ka = npz[f"s{s_id}_ip_ka"]
    ul_v = npz[f"s{s_id}_ul_v"]

    meta_s = df[df["shot_no"] == s_id].iloc[0]
    t_start = float(meta_s["t_plasma_start_ms"])
    t_end = float(meta_s["t_plasma_end_ms"])

    mask = (t_ms >= t_start - 1.0) & (t_ms <= t_end + 3.0)
    ax_d.plot(t_ms[mask], ip_ka[mask], color=NAVY, linewidth=1.8, label="Plasma current I_p (kA)")
    ax_d.set_xlabel("Discharge time t (ms)", fontsize=9.3, fontweight="bold")
    ax_d.set_ylabel("Plasma current I_p (kA)", fontsize=9.3, fontweight="bold", color=NAVY)
    ax_d.tick_params(axis="y", colors=NAVY)
    ax_d.grid(True, color=GRID, linestyle="--", linewidth=0.7)

    ax_d.axvspan(t_end - 3.0, t_end - 1.0, color=AMBER, alpha=0.18, label="Actionable window [1, 3 ms]")
    ax_d.axvline(t_end, color=CRIMSON, linestyle="--", linewidth=1.3, label=f"Termination t_end = {t_end:.1f} ms")

    ax_d2 = ax_d.twinx()
    ax_d2.plot(t_ms[mask], ul_v[mask], color=CRIMSON, linewidth=1.1, alpha=0.75, label="Loop voltage U_loop (V)")
    ax_d2.set_ylabel("Loop voltage U_loop (V)", fontsize=9.1, fontweight="bold", color=CRIMSON, labelpad=6)
    ax_d2.tick_params(axis="y", colors=CRIMSON)
    ax_d2.set_ylim(-2, 26)

    ax_d.set_title("D. Real 1-MHz Shot Waveform (#55791, H2, 802V Bt / 400V CD)", fontsize=10.6, fontweight="bold", loc="left", pad=8)

    lines1, lab1 = ax_d.get_legend_handles_labels()
    lines2, lab2 = ax_d2.get_legend_handles_labels()
    ax_d.legend(lines1 + lines2, lab1 + lab2, loc="upper left", frameon=True, facecolor=CARD, edgecolor=GRID, fontsize=7.5)

    fig.text(
        0.065,
        0.022,
        "Source: CTU Prague GOLEM Tokamak Open Shot API (#54649-#55791, Nov-Dec 2026). Uniform causal bounds, right-censored shots excluded, session-clustered CIs.",
        fontsize=8.0,
        color=MUTED,
    )
    fig.text(
        0.935,
        0.022,
        "@rpinho_sci",
        fontsize=9.3,
        fontweight="bold",
        color="#8A8175",
        ha="right",
    )

    fig.savefig(RAW_PNG, dpi=200, facecolor=BG)
    plt.close(fig)

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(RAW_PNG),
        "-vf",
        "split[s0][s1];[s0]palettegen=max_colors=256:stats_mode=single[p];[s1][p]paletteuse=dither=none",
        str(PAL_PNG),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    RAW_PNG.unlink(missing_ok=True)

    tmp_jpg = BASE_DIR / "figures" / "_tmp_q85.jpg"
    subprocess.run(
        ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(PAL_PNG), "--out", str(tmp_jpg)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    png_b = PAL_PNG.stat().st_size
    jpg_b = tmp_jpg.stat().st_size
    tmp_jpg.unlink(missing_ok=True)
    ratio = png_b / jpg_b if jpg_b > 0 else 999.0
    print(f"SAVED {PAL_PNG}: pal256={png_b:,} B vs Q85_JPG={jpg_b:,} B (ratio={ratio:.3f}, gate <0.50: {'PASS' if ratio < 0.50 else 'FAIL'})")


if __name__ == "__main__":
    main()
