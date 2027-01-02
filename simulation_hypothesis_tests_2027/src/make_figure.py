#!/usr/bin/env python3
"""Render 2400x1800 Warm Editorial 3-panel summary figure from verified JSON results."""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np


BG = "#FAF7F2"
PANEL_BG = "#FFFDF9"
INK = "#1E1D1A"
MUTED = "#5C584F"
GRID = "#E5DFD3"
ACCENT_BLUE = "#1F5A8A"
ACCENT_TEAL = "#2A7B6F"
ACCENT_AMBER = "#C66B1F"
ACCENT_RED = "#B5382A"
ACCENT_SLATE = "#6C757D"


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    t1 = json.loads((root / "results" / "test1_auger_lattice.json").read_text(encoding="utf-8"))
    t2 = json.loads((root / "results" / "test2_nanograv_clock.json").read_text(encoding="utf-8"))
    t3 = json.loads((root / "results" / "test3_nist_qrng.json").read_text(encoding="utf-8"))

    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.edgecolor": "#C9C1B3",
            "axes.linewidth": 1.1,
            "xtick.color": INK,
            "ytick.color": INK,
            "text.color": INK,
        }
    )

    # 2400x1800 pixels at 200 DPI = 12 x 9 inches
    fig = plt.figure(figsize=(12.0, 9.0), dpi=200, facecolor=BG)
    gs = gridspec.GridSpec(2, 2, height_ratios=[1.05, 0.95], hspace=0.38, wspace=0.25, left=0.07, right=0.96, top=0.84, bottom=0.10)

    # Title banner
    fig.text(
        0.07,
        0.945,
        "Empirical Tests of Three Simulation-Inspired Physical Signatures",
        fontsize=20,
        fontweight="bold",
        color=INK,
    )
    fig.text(
        0.07,
        0.905,
        "Real public data: Pierre Auger Release 3 UHECRs (N=2,108) | NANOGrav 15-yr MSPs (68 pulsars) | NIST Beacon v2.0 (524,288 bits)",
        fontsize=11.5,
        color=MUTED,
    )

    # --- Panel A: Test 1 Pierre Auger Cubic-Lattice CLs & Discovery Power ---
    ax1 = fig.add_subplot(gs[0, 0], facecolor=PANEL_BG)
    c_comb = t1["injection_recovery_combined_E10"]["curve"]
    c_vert = t1["injection_recovery_vertical_E10"]["curve"]
    eps_c = [x["eps_true"] for x in c_comb]
    cls_c = [x["CLs"] for x in c_comb]
    pow_c = [x["power_at_alpha05"] for x in c_comb]
    cls_v = [x["CLs"] for x in c_vert]

    ax1.plot(eps_c, cls_c, "o-", color=ACCENT_BLUE, lw=2.4, ms=5.5, label="Combined E>=10 EeV CLs (N=2,108)")
    ax1.plot(eps_c, cls_v, "s--", color=ACCENT_TEAL, lw=2.0, ms=4.8, label="Vertical E>=10 EeV CLs (N=1,661)")
    ax1.plot(eps_c, pow_c, "^:", color=ACCENT_AMBER, lw=2.0, ms=5.0, label="Combined 90% discovery power")
    ax1.axhline(0.05, color=ACCENT_RED, ls="--", lw=1.3, alpha=0.85)
    ax1.text(0.79, 0.075, "95% CLs (0.05)", fontsize=8.5, color=ACCENT_RED, ha="right", fontweight="bold")
    ax1.axhline(0.90, color=ACCENT_AMBER, ls=":", lw=1.1, alpha=0.7)

    eps_cls_c = t1["injection_recovery_combined_E10"]["eps_95_CLs_upper_bound"]
    pv_cls_c = t1["injection_recovery_combined_E10"]["peak_to_valley_95_CLs"] * 100.0
    p_lee_v = t1["bands"]["SD1500_vertical_E10EeV_primary"]["p_Tmax_mc_iso_lee"]
    p_lee_c = t1["bands"]["SD1500_plus_Inclined_E10EeV"]["p_Tmax_mc_iso_lee"]

    ax1.axvline(eps_cls_c, color=ACCENT_BLUE, ls=":", lw=1.3, alpha=0.8)
    ax1.annotate(
        f"CLs 95%: eps <= {eps_cls_c:.3f}\n(contrast <= {pv_cls_c:.1f}%)",
        xy=(eps_cls_c, 0.05),
        xytext=(0.45, 0.28),
        fontsize=9,
        fontweight="bold",
        color=ACCENT_BLUE,
        arrowprops=dict(arrowstyle="->", color=ACCENT_BLUE, lw=1.2),
        bbox=dict(boxstyle="round,pad=0.3", fc="#EEF4FA", ec=ACCENT_BLUE, lw=0.9),
    )
    ax1.set_title(
        f"Test 1: Auger UHECR l=4 Cubic Anisotropy (p_LEE={p_lee_v:.2f} / {p_lee_c:.2f})",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
        loc="left",
    )
    ax1.set_xlabel("Injected cubic harmonic amplitude eps (independent Haar SO(3))", fontsize=9.5, color=MUTED)
    ax1.set_ylabel("CLs ratio / Discovery power", fontsize=9.5, color=MUTED)
    ax1.set_xlim(-0.02, 0.82)
    ax1.set_ylim(-0.03, 1.08)
    ax1.grid(True, color=GRID, lw=0.8)
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor=PANEL_BG, edgecolor=GRID)

    # --- Panel B: Test 2 NANOGrav Millisecond Pulsars ---
    ax2 = fig.add_subplot(gs[0, 1], facecolor=PANEL_BG)
    toy = t2["subtest_2a_half_span_diff_comb"]["toy_postfit_fullscan_recovery"]
    dts = [x["dt_true_us"] for x in toy]
    med_z2 = [x["median_max_z2"] for x in toy]
    obs_diff_z2 = t2["subtest_2a_half_span_diff_comb"]["max_z2_obs"]
    crit_diff_z2 = t2["subtest_2a_half_span_diff_comb"]["surrogate_95_crit"]
    p_diff = t2["subtest_2a_half_span_diff_comb"]["p_lee_surrogate"]

    ax2.plot(dts, med_z2, "o-", color=ACCENT_TEAL, lw=2.4, ms=6, label="Toy post-fit comb injection (median max Z^2)")
    ax2.axhline(crit_diff_z2, color=ACCENT_RED, ls="--", lw=1.4, label=f"200 red-noise surrogates 95% crit ({crit_diff_z2:.1f})")
    ax2.axhline(obs_diff_z2, color=ACCENT_BLUE, ls="-", lw=2.2, label=f"Observed NANOGrav half-span diff ({obs_diff_z2:.1f}, p={p_diff:.2f})")
    ax2.set_xscale("log")
    ax2.set_xticks([0.25, 0.5, 1.0, 2.0, 3.5])
    ax2.set_xticklabels(["0.25", "0.5", "1.0", "2.0", "3.5"])
    ax2.xaxis.set_minor_formatter(plt.NullFormatter())
    ax2.set_title(
        "Test 2: NANOGrav 15-Yr MSPs (68 Pulsars, 20,235 Rows)",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
        loc="left",
    )
    ax2.set_xlabel("Trial tick spacing Delta_t (microseconds, log scale)", fontsize=9.5, color=MUTED)
    ax2.set_ylabel("Full-scan max Rayleigh Z^2", fontsize=9.5, color=MUTED)
    ax2.set_ylim(0, 520)
    ax2.grid(True, which="both", color=GRID, lw=0.7)
    ax2.legend(loc="upper left", fontsize=8.2, frameon=True, facecolor=PANEL_BG, edgecolor=GRID)

    # Inset text box summarizing LOO diagnostics for direct comb & glitches
    g1 = t2["subtest_2c_common_clock_glitches"]["window_1day_min5psr"]
    g7 = t2["subtest_2c_common_clock_glitches"]["window_7day_min8psr"]
    dr_info = t2["subtest_2a_direct_raw_comb"]
    ax2.text(
        0.97,
        0.06,
        f"Direct comb: p_2comb={dr_info['p_two_comb_bonferroni']:.3f} ({dr_info['dominant_pulsar_at_peak']} = {dr_info['dominant_pulsar_w2_fraction']*100:.1f}% w^2)\n"
        f"Glitches: 1d p={g1['p_global_signflip_lee']:.2f}, 7d p={g7['p_global_signflip_lee']:.2f} (w/o J1713: Z={g1['signed_z_without_dominant_pulsar']:.2f}, {g7['signed_z_without_dominant_pulsar']:.2f})",
        transform=ax2.transAxes,
        fontsize=8.0,
        ha="right",
        va="bottom",
        color=INK,
        bbox=dict(boxstyle="round,pad=0.35", fc="#F5EFE6", ec="#C9C1B3", lw=0.9),
    )

    # --- Panel C: Test 3 NIST Randomness Beacon v2.0 + Positive Controls ---
    ax3 = fig.add_subplot(gs[1, :], facecolor=PANEL_BG)
    order = [
        ("nist_localRandomValue_conditioned", "NIST Beacon\nlocalRandomValue\n(conditioned)"),
        ("nist_outputValue_chained", "NIST Beacon\noutputValue\n(SHA3-512 chain)"),
        ("csprng_os_urandom_control", "OS CSPRNG\nControl\n(os.urandom)"),
        ("pos_ctrl_weak_lcg_lowbyte", "Pos Ctrl A:\nWeak 32-bit LCG\n(low byte)"),
        ("pos_ctrl_subtle_markov_0p51", "Pos Ctrl B:\nSubtle Markov\n(p_stay=0.51)"),
        ("pos_ctrl_subtle_bias_0p505", "Pos Ctrl C:\nSubtle Bit Bias\n(p_1=0.505)"),
    ]
    labels = [x[1] for x in order]
    vals = []
    colors = []
    annots = []
    for key, _ in order:
        st = t3["streams"][key]
        pb = st["min_p_bonferroni_per_stream"]
        if pb <= 0.0:
            score = 52.0  # capped display height for numerical underflow p=0
            annots.append(f"p < 1e-50\n({st['min_p_test']})")
        else:
            score = min(52.0, -math.log10(pb))
            annots.append(f"p_bonf={pb:.2g}\n({st['min_p_test']})")
        vals.append(score)
        colors.append(ACCENT_TEAL if st["no_rejection_bonf_0p05"] else ACCENT_RED)

    x_pos = np.arange(len(labels))
    bars = ax3.bar(x_pos, vals, width=0.56, color=colors, edgecolor=INK, linewidth=0.9, zorder=3)
    ax3.axhline(-math.log10(0.05), color=ACCENT_RED, ls="--", lw=1.5, zorder=4)
    ax3.annotate(
        "Bonferroni alpha = 0.05 (-log10 p = 1.30)",
        xy=(2.48, -math.log10(0.05)),
        xytext=(1.1, 18.0),
        fontsize=8.8,
        fontweight="bold",
        color=ACCENT_RED,
        ha="center",
        arrowprops=dict(arrowstyle="->", color=ACCENT_RED, lw=1.2),
        bbox=dict(boxstyle="round,pad=0.25", fc="#FDF2F0", ec=ACCENT_RED, lw=0.8),
    )
    for bar, txt in zip(bars, annots):
        h = bar.get_height()
        ax3.text(
            bar.get_x() + bar.get_width() / 2.0,
            h + 2.0,
            txt,
            ha="center",
            va="bottom",
            fontsize=8.4,
            fontweight="bold" if h > 2.0 else "normal",
            color=INK,
        )

    cp_bound = t3["bernoulli_bit_bias_95_ci_local"]["abs_bias_95_bound_iid_bernoulli"]
    ax3.set_title(
        f"Test 3: NIST Beacon v2.0 (524,288 Bits) vs CSPRNG & 3 Weak-PRNG Controls | 95% |bias| <= {cp_bound:.5f}",
        fontsize=10.5,
        fontweight="bold",
        pad=10,
        loc="left",
    )
    ax3.set_xticks(x_pos)
    ax3.set_xticklabels(labels, fontsize=9.2)
    ax3.set_ylabel("-log10(Bonferroni-adjusted min p)  [capped at 52]", fontsize=9.5, color=MUTED)
    ax3.set_ylim(0, 62)
    ax3.grid(True, axis="y", color=GRID, lw=0.8, zorder=0)

    # Footer & subtle @rpinho_sci watermark
    fig.text(
        0.07,
        0.025,
        "Null results on three specified signatures; no universal simulation probability or lattice-spacing bound is claimed without a full physical model.",
        fontsize=8.8,
        color=MUTED,
        style="italic",
    )
    fig.text(0.96, 0.025, "@rpinho_sci", fontsize=10.5, fontweight="bold", color="#7A7468", ha="right")

    raw_png = root / "figures" / "simulation_hypothesis_tests_v1_raw.png"
    raw_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(raw_png, dpi=200, facecolor=BG)
    plt.close(fig)
    print(f"Saved raw 2400x1800 PNG -> {raw_png}")


if __name__ == "__main__":
    main()
