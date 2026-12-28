#!/usr/bin/env python3
"""
Render publication-grade warm-white Nature-style 4-panel master figure
for Vortices Across 22+ Orders of Magnitude (post-Red-Team revision).
"""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
RESULTS_DIR = BASE_DIR / "results"
FIG_DIR = BASE_DIR / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)


def main():
    with open(RESULTS_DIR / "vortices_summary.json") as f:
        summary = json.load(f)
    df = pd.read_csv(RESULTS_DIR / "vortices_plot_sample.csv")

    BG = "#FAF9F6"
    INK = "#14181F"
    MUTED = "#556070"
    GRID = "#E5E2DC"

    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Helvetica Neue", "Arial", "DejaVu Sans"],
        "axes.facecolor": BG,
        "figure.facecolor": BG,
        "axes.edgecolor": "#C7C2B8",
        "axes.linewidth": 0.9,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
    })

    COLORS = {
        "Bathtub Drain (Lab)": "#7F8C8D",
        "Tornadoes": "#D95F02",
        "Tropical Cyclone Core (RMW)": "#C0392B",
        "Ocean Eddies": "#0072B2",
        "Tropical Cyclone Outer (ROCI)": "#E69F00",
        "Spiral Galaxies": "#6C3483",
    }
    MARKERS = {
        "Bathtub Drain (Lab)": "s",
        "Tornadoes": "o",
        "Tropical Cyclone Core (RMW)": "^",
        "Ocean Eddies": "o",
        "Tropical Cyclone Outer (ROCI)": "v",
        "Spiral Galaxies": "D",
    }

    fig, axes = plt.subplots(2, 2, figsize=(15.0, 10.6), dpi=200)
    fig.subplots_adjust(left=0.07, right=0.97, top=0.875, bottom=0.10, wspace=0.25, hspace=0.33)

    hurr = summary["datasets"]["hurricanes"]
    eddy = summary["datasets"]["ocean_eddies"]
    torn = summary["datasets"]["tornadoes"]
    sparc = summary["datasets"]["sparc_galaxies"]
    gz = summary["datasets"]["galaxy_zoo_1"]

    fig.text(
        0.07, 0.955,
        "Vortices Across 22.96 Orders of Magnitude: Empirical Scaling, Rossby Transition & Cosmic Spin Symmetry",
        fontsize=14.8, fontweight="bold", color=INK, ha="left", va="top"
    )
    fig.text(
        0.07, 0.922,
        f"Public catalogs: {torn['valid_rated_n']:,} NOAA SPC tornadoes | {hurr['total_unique_ts_main_storms']:,} IBTrACS cyclones | {eddy['total_eddies']:,} AVISO+ eddies | {sparc['valid_vflat_n']} SPARC & {gz['total_galaxies_in_catalog']:,} SDSS GZ1 galaxies",
        fontsize=10.0, color=MUTED, ha="left", va="top"
    )

    med_df = pd.DataFrame(summary["regime_medians"])
    fits = summary["power_law_fits"]["regime_medians_all_6"]
    r_line = np.logspace(-2.1, 21.5, 200)

    # =========================================================================
    # PANEL A: Circulation Gamma = 2*pi*R*V vs R
    # =========================================================================
    ax = axes[0, 0]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    for reg, grp in df.groupby("regime"):
        alpha = 0.9 if "Lab" in reg else (0.55 if "Galax" in reg else 0.16)
        size = 42 if "Lab" in reg else (18 if "Galax" in reg else 7)
        ax.scatter(
            grp["R_m"], grp["Gamma_m2s"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    for _, row in med_df.iterrows():
        reg = row["regime"]
        ax.scatter(
            row["R_med_m"], row["Gamma_med_m2s"],
            s=95, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.3, zorder=5, label=reg
        )

    gf = fits["Gamma_vs_R"]
    g_line = 10 ** (gf["intercept_log10"] + gf["slope"] * np.log10(r_line))
    ax.plot(r_line, g_line, color=INK, lw=2.0, linestyle="-", zorder=4,
            label=f"Fit: $\\Gamma \\propto R^{{{gf['slope']:.3f}}}$ ($R^2={gf['r_squared']:.3f}$)")

    r_ref0 = med_df.loc[med_df["regime"] == "Tropical Cyclone Core (RMW)", "R_med_m"].values[0]
    g_ref0 = med_df.loc[med_df["regime"] == "Tropical Cyclone Core (RMW)", "Gamma_med_m2s"].values[0]
    ax.plot(r_line, g_ref0 * (r_line / r_ref0), color="#9AA5B1", lw=1.2, linestyle="--", zorder=3,
            label="Geometric baseline ($\\Gamma \\propto R^{1.0}$, const $V$)")

    ax.set_xlim(5e-3, 1e22)
    ax.set_ylim(1e-3, 1e29)
    ax.set_xlabel("Vortex Radius $R$ (m)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Circulation $\\Gamma = 2\\pi R V$ ($\\mathrm{m^2\\,s^{-1}}$)", fontsize=10.5, fontweight="bold")
    ax.set_title("A. Circulation Across 23 Decades ($\\Gamma = 2\\pi R V$)", fontsize=11.5, fontweight="bold", loc="left", pad=8)

    vf = fits["V_vs_R"]
    v_terr = summary["power_law_fits"]["terrestrial_only_5_with_lab"]["V_vs_R"]
    ax.text(
        0.035, 0.94,
        f"Velocity trend (galaxy-leveraged, $h={vf['max_point_leverage']:.2f}$):\n"
        f"All 6: $V \\propto R^{{{vf['slope']:.3f} \\pm {vf['slope_se']:.3f}}}$ ($R^2={vf['r_squared']:.2f}$)\n"
        f"Terrestrial only: slope ${v_terr['slope']:.2f} \\pm {v_terr['slope_se']:.2f}$ ($p={v_terr['p_value']:.2f}$)",
        transform=ax.transAxes, fontsize=8.0, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.38", facecolor="#FFFFFF", edgecolor="#D4CFC7", alpha=0.95)
    )
    ax.legend(loc="lower right", fontsize=7.3, frameon=True, facecolor="#FFFFFF", edgecolor="#D4CFC7", ncol=1)

    # =========================================================================
    # PANEL B: Rotation Period T = 2*pi*R/V vs R
    # =========================================================================
    ax = axes[0, 1]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    for reg, grp in df.groupby("regime"):
        alpha = 0.9 if "Lab" in reg else (0.55 if "Galax" in reg else 0.16)
        size = 42 if "Lab" in reg else (18 if "Galax" in reg else 7)
        ax.scatter(
            grp["R_m"], grp["T_s"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    for _, row in med_df.iterrows():
        reg = row["regime"]
        ax.scatter(
            row["R_med_m"], row["T_med_s"],
            s=95, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.3, zorder=5
        )

    tf = fits["T_vs_R"]
    t_line = 10 ** (tf["intercept_log10"] + tf["slope"] * np.log10(r_line))
    ax.plot(r_line, t_line, color=INK, lw=2.0, linestyle="-", zorder=4)

    time_guides = [
        (1.0, "1 sec", "right"),
        (3600.0, "1 hour", "right"),
        (86400.0 * 30.0, "1 month", "right"),
        (86400.0 * 365.25 * 1e8, "100 Myr", "left"),
    ]
    for t_val, t_lbl, side in time_guides:
        ax.axhline(t_val, color="#BDB7AC", lw=0.85, linestyle=":", zorder=1)
        if side == "right":
            ax.text(2.2e21, t_val * 1.35, t_lbl, fontsize=7.8, color=MUTED, ha="right", va="bottom")
        else:
            ax.text(1.2e-2, t_val * 1.35, t_lbl, fontsize=7.8, color=MUTED, ha="left", va="bottom")

    annots = [
        ("Bathtub Drain (Lab)", (1.5e-1, 6.0e2), "Lab Drain\n~2.3 s"),
        ("Tornadoes", (2.5e2, 1.2e-1), "Tornado\n~3.3 s"),
        ("Tropical Cyclone Core (RMW)", (1.2e8, 3.0e2), "Cyclone Core\n~1.8 hr"),
        ("Ocean Eddies", (8.0e3, 2.5e9), "Ocean Eddy\n~29 days"),
        ("Spiral Galaxies", (1.5e15, 2.0e15), "Spiral Galaxy\n~405 Myr"),
    ]
    for reg_name, xy_txt, lbl in annots:
        row = med_df.loc[med_df["regime"] == reg_name].iloc[0]
        ax.annotate(
            lbl, xy=(row["R_med_m"], row["T_med_s"]), xytext=xy_txt,
            fontsize=8.0, fontweight="bold", color=COLORS[reg_name], ha="center",
            arrowprops=dict(arrowstyle="-", color=COLORS[reg_name], lw=0.9, alpha=0.8)
        )

    ax.set_xlim(5e-3, 1e22)
    ax.set_ylim(3e-2, 5e17)
    ax.set_xlabel("Vortex Radius $R$ (m)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Rotation Period $T = 2\\pi R / V$ (s)", fontsize=10.5, fontweight="bold")
    ax.set_title(f"B. Rotation Period ($T \\propto R^{{{tf['slope']:.2f}}}$, $R^2 = {tf['r_squared']:.3f}$)", fontsize=11.5, fontweight="bold", loc="left", pad=8)

    # =========================================================================
    # PANEL C: Earth Rossby Transition (Terrestrial Regimes Only)
    # =========================================================================
    ax = axes[1, 0]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    ax.axhspan(1e-3, 1.0, color="#DCEEFB", alpha=0.55, zorder=0)
    ax.axvspan(1e4, 1e6, color="#E8F4E8", alpha=0.35, zorder=0)
    ax.axhline(1.0, color="#1F4E79", lw=1.6, linestyle="--", zorder=3)

    terr_df = df[df["Ro"].notna()].copy()
    for reg, grp in terr_df.groupby("regime"):
        alpha = 0.95 if "Lab" in reg else 0.16
        size = 50 if "Lab" in reg else 8
        ax.scatter(
            grp["R_m"], grp["Ro"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    terr_med = med_df[med_df["Ro_med"].notna()].copy()
    for _, row in terr_med.iterrows():
        reg = row["regime"]
        ax.scatter(
            row["R_med_m"], row["Ro_med"],
            s=105, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.3, zorder=5
        )

    r_cross_m = summary["rossby_crossover"]["R_crossover_Ro_eq_1_m"]
    ro_ratio = summary["rossby_crossover"]["core_to_eddy_Ro_ratio_at_40km"]
    ax.scatter([r_cross_m], [1.0], s=130, c="#1F4E79", marker="*", edgecolors="#FFFFFF", linewidths=1.0, zorder=6)
    ax.annotate(
        f"Velocity-dependent transition\n$R = V/f \\sim O(100\\,\\mathrm{{km}})$\n(Core vs Eddy: {ro_ratio:.0f}x $Ro$ gap at ~40 km)",
        xy=(r_cross_m, 1.0), xytext=(3.0e1, 0.055),
        fontsize=8.0, fontweight="bold", color="#1F4E79",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#1F4E79", alpha=0.95),
        arrowprops=dict(arrowstyle="->", color="#1F4E79", lw=1.3)
    )

    ax.text(0.03, 0.95, "INERTIA-DOMINATED ($Ro > 1$)\nCoriolis negligible at funnel scale",
            transform=ax.transAxes, fontsize=8.3, fontweight="bold", color="#9A3412", va="top")
    ax.text(0.03, 0.04, "CORIOLIS-DOMINATED ($Ro < 1$)\n98.7% of Ocean Eddies ($Ro < 0.2$)\n50-91% of Outer Cyclones (Rankine $\\alpha=0.4$-$0.8$)",
            transform=ax.transAxes, fontsize=7.9, fontweight="bold", color="#1F4E79", va="bottom")

    ax.set_xlim(5e-3, 3e6)
    ax.set_ylim(2e-3, 3e6)
    ax.set_xlabel("Terrestrial Vortex Radius $R$ (m)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Rossby Number $Ro = V / (f R)$", fontsize=10.5, fontweight="bold")
    ax.set_title("C. Terrestrial Rossby Transition (Regime-Dependent: ~10-1,000 km)", fontsize=11.5, fontweight="bold", loc="left", pad=8)

    # =========================================================================
    # PANEL D: Spin Symmetry Across Scales
    # =========================================================================
    ax = axes[1, 1]
    ax.grid(True, axis="x", linestyle="-", alpha=0.8)

    nh_gz = gz["hemisphere_split_clean80"]["North_DEC_ge_0"]
    sh_gz = gz["hemisphere_split_clean80"]["South_DEC_lt_0"]
    dip = gz["sky_dipole_3d_clean80"]
    land = gz["land_2008_mirrored_control"]
    eddy_cyc_pct = 100.0 * eddy["cyclonic_total"] / eddy["total_eddies"]

    labels = [
        f"NH Tropical Cyclones\n(IBTrACS N={hurr['nh_storms']:,}; theory)",
        f"SH Tropical Cyclones\n(IBTrACS N={hurr['sh_storms']:,}; theory)",
        f"Ocean Eddies\n(AVISO+, N={eddy['total_eddies']:,})",
        f"GZ1 Galaxies: North Sky\n(DEC>=0, N={nh_gz['n_total']:,})",
        f"GZ1 Galaxies: South Sky\n(DEC<0, N={sh_gz['n_total']:,})",
        "GZ1 Mirrored Control\n(Land et al. 2008)",
    ]
    vals_left = [
        100.0,
        0.0,
        eddy_cyc_pct,
        100.0 * nh_gz["frac_acw"],
        100.0 * sh_gz["frac_acw"],
        100.0 * land["mirrored_clean_frac_acw"],
    ]
    vals_right = [100.0 - v for v in vals_left]

    y_pos = np.arange(len(labels))[::-1]
    bar_colors_l = ["#1F77B4", "#1F77B4", "#0072B2", "#6C3483", "#6C3483", "#8E7CA6"]
    bar_colors_r = ["#E74C3C", "#E74C3C", "#85C1E9", "#D7BDE2", "#D7BDE2", "#E8DAEF"]

    ax.barh(y_pos, vals_left, height=0.58, color=bar_colors_l, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    ax.barh(y_pos, vals_right, left=vals_left, height=0.58, color=bar_colors_r, edgecolor="#FFFFFF", linewidth=1.0, zorder=3)
    ax.axvline(50.0, color=INK, lw=1.4, linestyle="--", zorder=4)

    bar_texts = [
        ("Geostrophic CCW (2.1% within 5 deg eq.)", 50.0, "#FFFFFF"),
        ("Geostrophic CW (mirror hemisphere)", 50.0, "#FFFFFF"),
        (f"{eddy_cyc_pct:.1f}% Cyc  |  {100-eddy_cyc_pct:.1f}% Anti", 50.0, INK),
        (f"{100*nh_gz['frac_acw']:.1f}% ACW  |  {100*(1-nh_gz['frac_acw']):.1f}% CW", 50.0, INK),
        (f"{100*sh_gz['frac_acw']:.1f}% ACW  |  {100*(1-sh_gz['frac_acw']):.1f}% CW", 50.0, INK),
        (f"51.2% ACW (864 CW / 905 ACW; 739/739 joint)", 50.0, INK),
    ]
    for yp, (txt, xpos, col) in zip(y_pos, bar_texts):
        if yp in (5, 4):
            ax.text(xpos, yp, txt, ha="center", va="center", fontsize=8.2, fontweight="bold", color=col, zorder=5)
        else:
            ax.text(xpos, yp, txt, ha="center", va="center", fontsize=7.8, fontweight="bold", color=INK,
                    bbox=dict(boxstyle="round,pad=0.18", facecolor="#FFFFFF", edgecolor="none", alpha=0.87), zorder=5)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=8.4, color=INK)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Counterclockwise / Cyclonic Share (%)   <-- 50/50 -->   Clockwise / Anticyclonic Share (%)", fontsize=8.8, fontweight="bold")
    ax.set_title("D. Spin Symmetry: Planetary Coriolis vs Cosmic 50/50 Isotropy", fontsize=11.5, fontweight="bold", loc="left", pad=8)

    ax.text(
        0.50, -0.20,
        f"GZ1 3D sky dipole: chi2={dip['dipole_chi2_3dof']:.2f} (3 dof), p={dip['dipole_p_value']:.2f} | N/S diff p={gz['north_vs_south_diff_p']:.2f} (consistent with 50/50 isotropy)",
        transform=ax.transAxes, fontsize=7.9, color=MUTED, ha="center", style="italic"
    )

    fig.text(
        0.975, 0.010,
        "@rpinho_sci",
        fontsize=9.5, fontweight="bold", color="#8A94A6", ha="right", va="bottom", alpha=0.85
    )
    fig.text(
        0.07, 0.010,
        "Data: NOAA IBTrACS v04r01, NOAA SPC (1950-2025), AVISO+ py-eddy-tracker (2019-02-23), SPARC (Lelli et al. 2016), SDSS Galaxy Zoo 1 (Lintott et al. 2011); Lab: Shapiro (1962), Andersen et al. (2003).",
        fontsize=7.2, color=MUTED, ha="left", va="bottom"
    )

    raw_png = FIG_DIR / "vortices_22_orders_scaling_v1_raw.png"
    fig.savefig(raw_png, dpi=200, facecolor=BG)
    plt.close(fig)
    print("Saved raw PNG:", raw_png, raw_png.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
