#!/usr/bin/env python3
"""
Render publication-grade warm-white Nature-style 4-panel master figure
for Vortices Across 31.03 Orders of Magnitude (v2, post-Red-Team revision).
"""

import json
import subprocess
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
        "Quantum Superfluid He-4": "#00A087",
        "Quantum BEC & He-3B": "#008B8B",
        "Micro-Vortices (Lab & Bio)": "#2E8B57",
        "Bathtub Drain (Lab)": "#7F8C8D",
        "Tornadoes": "#D95F02",
        "Tropical Cyclone Core (RMW)": "#C0392B",
        "Ocean Eddies": "#0072B2",
        "Tropical Cyclone Outer (ROCI)": "#E69F00",
        "Planetary Giant Vortices": "#B8336A",
        "Protoplanetary Disks (ALMA)": "#4A5899",
        "Spiral Galaxies": "#6C3483",
    }
    MARKERS = {
        "Quantum Superfluid He-4": "*",
        "Quantum BEC & He-3B": "P",
        "Micro-Vortices (Lab & Bio)": "X",
        "Bathtub Drain (Lab)": "s",
        "Tornadoes": "o",
        "Tropical Cyclone Core (RMW)": "^",
        "Ocean Eddies": "o",
        "Tropical Cyclone Outer (ROCI)": "v",
        "Planetary Giant Vortices": "p",
        "Protoplanetary Disks (ALMA)": "h",
        "Spiral Galaxies": "D",
    }
    SHORT_LBL = {
        "Quantum Superfluid He-4": "He-4 Core (Lit)",
        "Quantum BEC & He-3B": "BEC / He-3B (Lit)",
        "Micro-Vortices (Lab & Bio)": "Micro / Bio (Lit)",
        "Bathtub Drain (Lab)": "Bathtub Drain (Lit)",
        "Tornadoes": "Tornadoes (SPC)",
        "Tropical Cyclone Core (RMW)": "Cyclone Core (IBTrACS)",
        "Ocean Eddies": "Ocean Eddies (AVISO+)",
        "Tropical Cyclone Outer (ROCI)": "Cyclone Outer (IBTrACS)",
        "Planetary Giant Vortices": "Giant Planets (Lit)",
        "Protoplanetary Disks (ALMA)": "ALMA DSHARP Disks",
        "Spiral Galaxies": "Spiral Galaxies (SPARC)",
    }

    fig, axes = plt.subplots(2, 2, figsize=(15.6, 11.0), dpi=200)
    fig.subplots_adjust(left=0.068, right=0.972, top=0.875, bottom=0.095, wspace=0.23, hspace=0.33)

    t1 = summary["datasets_tier1_public_catalogs"]
    hurr = t1["hurricanes"]
    eddy = t1["ocean_eddies"]
    torn = t1["tornadoes"]
    dsharp = t1["dsharp_protoplanetary_disks"]
    sparc = t1["sparc_galaxies"]

    fig.text(
        0.068, 0.956,
        "Vortices Across 31.03 Orders of Magnitude: From Quantum Superfluid Cores to Spiral Galaxies",
        fontsize=15.0, fontweight="bold", color=INK, ha="left", va="top"
    )
    fig.text(
        0.068, 0.923,
        f"Tier 1 Archives: {torn['valid_rated_n']:,} SPC tornadoes | {hurr['total_unique_ts_main_storms']:,} IBTrACS cyclones | {eddy['total_eddies']:,} AVISO+ eddies | {dsharp['n_disks']} ALMA DSHARP disks | {sparc['valid_vflat_n']} SPARC galaxies  +  Tier 2 Literature Benchmarks (He-4, BEC, Micro, Lab, Planets)",
        fontsize=9.1, color=MUTED, ha="left", va="top"
    )

    med_df = pd.DataFrame(summary["regime_medians"])
    fits_11 = summary["power_law_fits"]["all_11_regimes_31_orders"]
    fits_t1 = summary["power_law_fits"]["tier1_6_regimes_5_archives"]
    fits_cl = summary["power_law_fits"]["classical_and_cosmic_9_regimes_no_quantum"]
    fits_nosp = summary["power_law_fits"]["all_11_drop_sparc_10_regimes"]
    r_line = np.logspace(-10.3, 21.6, 300)

    # =========================================================================
    # PANEL A: Circulation Gamma = 2*pi*R*V vs R (31.03 Orders)
    # =========================================================================
    ax = axes[0, 0]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    for reg, grp in df.groupby("regime"):
        is_lit = grp["tier"].iloc[0] == "literature_benchmark"
        alpha = 0.85 if is_lit else (0.65 if ("Galax" in reg or "ALMA" in reg) else 0.14)
        size = 38 if is_lit else (20 if ("Galax" in reg or "ALMA" in reg) else 6)
        ax.scatter(
            grp["R_m"], grp["Gamma_m2s"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    for _, row in med_df.iterrows():
        reg = row["regime"]
        is_lit = row["tier"] == "literature_benchmark"
        msz = 145 if reg == "Quantum Superfluid He-4" else (100 if is_lit else 92)
        ax.scatter(
            row["R_med_m"], row["Gamma_med_m2s"],
            s=msz, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.25, zorder=5, label=SHORT_LBL[reg]
        )

    gf = fits_11["Gamma_vs_R"]
    g_line = 10 ** (gf["intercept_log10"] + gf["slope"] * np.log10(r_line))
    ax.plot(r_line, g_line, color=INK, lw=1.9, linestyle="-", zorder=4,
            label=f"All 11: $\\Gamma \\propto R^{{{gf['slope']:.3f}}}$ ($R^2={gf['r_squared']:.3f}$)")

    r_ref0 = med_df.loc[med_df["regime"] == "Tropical Cyclone Core (RMW)", "R_med_m"].values[0]
    g_ref0 = med_df.loc[med_df["regime"] == "Tropical Cyclone Core (RMW)", "Gamma_med_m2s"].values[0]
    ax.plot(r_line, g_ref0 * (r_line / r_ref0), color="#9AA5B1", lw=1.2, linestyle="--", zorder=3,
            label="Geometric ref ($\\Gamma \\propto R^{1.0}$, const $V$)")

    ax.set_xlim(2e-11, 1e22)
    ax.set_ylim(1e-10, 1e29)
    ax.set_xlabel("Vortex Radius $R$ (m)", fontsize=10.2, fontweight="bold")
    ax.set_ylabel("Circulation $\\Gamma = 2\\pi R V$ ($\\mathrm{m^2\\,s^{-1}}$)", fontsize=10.2, fontweight="bold")
    ax.set_title("A. Circulation Across 31.03 Decades ($\\Gamma = 2\\pi R V$)", fontsize=11.3, fontweight="bold", loc="left", pad=7)

    ax.text(
        0.025, 0.96,
        f"All 11 regimes (31.0 dec): $\\Gamma \\propto R^{{{gf['slope']:.3f} \\pm {gf['slope_se']:.3f}}}$\n"
        f"Tier 1 archives only (6 reg): $\\Gamma \\propto R^{{{fits_t1['Gamma_vs_R']['slope']:.3f} \\pm {fits_t1['Gamma_vs_R']['slope_se']:.3f}}}$\n"
        f"SPARC leverage: $0.90 \\rightarrow 0.48$ (balanced by both ends)",
        transform=ax.transAxes, fontsize=7.6, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#FFFFFF", edgecolor="#D4CFC7", alpha=0.95)
    )
    ax.legend(loc="lower right", fontsize=6.6, frameon=True, facecolor="#FFFFFF", edgecolor="#D4CFC7", ncol=2, columnspacing=0.8, handletextpad=0.35)

    # =========================================================================
    # PANEL B: Rotation Period T = 2*pi*R/V vs R (31.03 Orders)
    # =========================================================================
    ax = axes[0, 1]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    for reg, grp in df.groupby("regime"):
        is_lit = grp["tier"].iloc[0] == "literature_benchmark"
        alpha = 0.85 if is_lit else (0.65 if ("Galax" in reg or "ALMA" in reg) else 0.14)
        size = 38 if is_lit else (20 if ("Galax" in reg or "ALMA" in reg) else 6)
        ax.scatter(
            grp["R_m"], grp["T_s"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    for _, row in med_df.iterrows():
        reg = row["regime"]
        is_lit = row["tier"] == "literature_benchmark"
        msz = 145 if reg == "Quantum Superfluid He-4" else (100 if is_lit else 92)
        ax.scatter(
            row["R_med_m"], row["T_med_s"],
            s=msz, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.25, zorder=5
        )

    tf = fits_11["T_vs_R"]
    t_line = 10 ** (tf["intercept_log10"] + tf["slope"] * np.log10(r_line))
    ax.plot(r_line, t_line, color=INK, lw=1.9, linestyle="-", zorder=4)

    time_guides = [
        (1e-11, "10 ps", "right"),
        (1e-3, "1 ms", "right"),
        (1.0, "1 sec", "right"),
        (3600.0, "1 hour", "right"),
        (86400.0 * 30.0, "1 month", "right"),
        (86400.0 * 365.25 * 1000.0, "1,000 yr", "left"),
        (86400.0 * 365.25 * 1e8, "100 Myr", "left"),
    ]
    for t_val, t_lbl, side in time_guides:
        ax.axhline(t_val, color="#BDB7AC", lw=0.8, linestyle=":", zorder=1)
        if side == "right":
            ax.text(4.0e21, t_val * 1.45, t_lbl, fontsize=7.2, color=MUTED, ha="right", va="bottom")
        else:
            ax.text(5.0e-11, t_val * 1.45, t_lbl, fontsize=7.2, color=MUTED, ha="left", va="bottom")

    annots_b = [
        ("Quantum Superfluid He-4", (4.0e-7, 1.5e-11), "He-4 Core\n~6.5 ps"),
        ("Quantum BEC & He-3B", (3.0e-9, 2.0e-2), "BEC / He-3B\n~91 us"),
        ("Micro-Vortices (Lab & Bio)", (1.5e-2, 4.0e-7), "Micro / Bio\n~5.6 ms"),
        ("Tornadoes", (2.5e3, 3.0e-4), "Tornado\n~3.3 s"),
        ("Ocean Eddies", (3.0e0, 2.5e9), "Ocean Eddy\n~29 days"),
        ("Planetary Giant Vortices", (2.0e10, 4.0e2), "Giant Planets\n~3.2 days"),
        ("Protoplanetary Disks (ALMA)", (1.5e8, 3.0e13), "ALMA Disks\n~900 yr"),
        ("Spiral Galaxies", (6.0e13, 4.0e16), "Spiral Galaxies\n~405 Myr"),
    ]
    for reg_name, xy_txt, lbl in annots_b:
        row = med_df.loc[med_df["regime"] == reg_name].iloc[0]
        ax.annotate(
            lbl, xy=(row["R_med_m"], row["T_med_s"]), xytext=xy_txt,
            fontsize=7.3, fontweight="bold", color=COLORS[reg_name], ha="center",
            arrowprops=dict(arrowstyle="-", color=COLORS[reg_name], lw=0.85, alpha=0.8)
        )

    ax.set_xlim(2e-11, 1e22)
    ax.set_ylim(2e-13, 3e18)
    ax.set_xlabel("Vortex Radius $R$ (m)", fontsize=10.2, fontweight="bold")
    ax.set_ylabel("Rotation Period $T = 2\\pi R / V$ (s)", fontsize=10.2, fontweight="bold")
    ax.set_title(f"B. Turnover Period ($T \\propto R^{{{tf['slope']:.3f}}}$, $R^2 = {tf['r_squared']:.3f}$)", fontsize=11.3, fontweight="bold", loc="left", pad=7)

    # =========================================================================
    # PANEL C: Velocity Regime Decomposition V(R) Across 31 Orders
    # =========================================================================
    ax = axes[1, 0]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    # Shaded physical mechanism zones
    ax.axvspan(2e-11, 2e-6, color="#E0F2F1", alpha=0.50, zorder=0)
    ax.axvspan(2e-6, 1e-1, color="#EDF7ED", alpha=0.45, zorder=0)
    ax.axvspan(1e-1, 1e6, color="#FFF8E7", alpha=0.50, zorder=0)
    ax.axvspan(1e6, 2e7, color="#FCE8F0", alpha=0.45, zorder=0)
    ax.axvspan(1e11, 1e15, color="#E8ECF9", alpha=0.55, zorder=0)
    ax.axvspan(1e18, 1e22, color="#F3E8FA", alpha=0.55, zorder=0)

    for reg, grp in df.groupby("regime"):
        is_lit = grp["tier"].iloc[0] == "literature_benchmark"
        alpha = 0.85 if is_lit else (0.65 if ("Galax" in reg or "ALMA" in reg) else 0.14)
        size = 38 if is_lit else (20 if ("Galax" in reg or "ALMA" in reg) else 6)
        ax.scatter(
            grp["R_m"], grp["V_ms"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    for _, row in med_df.iterrows():
        reg = row["regime"]
        is_lit = row["tier"] == "literature_benchmark"
        msz = 150 if reg == "Quantum Superfluid He-4" else (102 if is_lit else 92)
        ax.scatter(
            row["R_med_m"], row["V_med_ms"],
            s=msz, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.25, zorder=5
        )

    # Classical + Cosmic trend line (9 regimes, R >= 1e-5 m)
    vcl = fits_cl["V_vs_R"]
    r_cl = np.logspace(-5.3, 21.5, 200)
    v_cl_line = 10 ** (vcl["intercept_log10"] + vcl["slope"] * np.log10(r_cl))
    ax.plot(r_cl, v_cl_line, color=INK, lw=1.8, linestyle="-", zorder=4,
            label=f"Classical+Cosmic (9 reg): $V \\propto R^{{{vcl['slope']:.3f}}}$ ($R^2={vcl['r_squared']:.2f}$)")

    # Extrapolation into quantum zone (dashed) to show He-4 departure
    r_q_ext = np.logspace(-10.2, -5.3, 80)
    v_q_ext = 10 ** (vcl["intercept_log10"] + vcl["slope"] * np.log10(r_q_ext))
    ax.plot(r_q_ext, v_q_ext, color="#7F8C8D", lw=1.3, linestyle="--", zorder=3)

    # Annotate key physical mechanisms
    ax.annotate(
        "He-4 core ($\\kappa/2\\pi a_0$)\n124 m/s (+4.7 dex above trend)",
        xy=(1.28e-10, 124.0), xytext=(2.0e-7, 2.2e3),
        fontsize=7.4, fontweight="bold", color="#00796B", ha="left",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFFFF", edgecolor="#00A087", alpha=0.92),
        arrowprops=dict(arrowstyle="->", color="#00A087", lw=1.1)
    )
    ax.annotate(
        "B. subtilis\n12.5 um/s",
        xy=(4.0e-5, 1.25e-5), xytext=(2.0e-3, 2.2e-4),
        fontsize=7.2, fontweight="bold", color="#2E8B57", ha="left",
        arrowprops=dict(arrowstyle="->", color="#2E8B57", lw=0.9)
    )
    ax.annotate(
        "ALMA DSHARP\n$V_K \\propto R^{-1/2}$ (~2.8 km/s)",
        xy=(1.26e13, 2778.0), xytext=(3.0e9, 4.0e4),
        fontsize=7.3, fontweight="bold", color="#4A5899", ha="center",
        arrowprops=dict(arrowstyle="->", color="#4A5899", lw=1.0)
    )
    ax.annotate(
        "SPARC Galaxies\nDM flat $V$ (~113 km/s)",
        xy=(2.44e20, 1.13e5), xytext=(1.5e16, 8.0e5),
        fontsize=7.3, fontweight="bold", color="#6C3483", ha="center",
        arrowprops=dict(arrowstyle="->", color="#6C3483", lw=1.0)
    )

    zone_labels = [
        (3e-9, 3.2e-6, "QUANTUM\n$\\Gamma = h/m$", "#00695C"),
        (3e-4, 3.2e-6, "MICRO\n& LAB", "#2E7D32"),
        (3e2, 3.2e-6, "EARTH\nFLUIDS", "#9A3412"),
        (1.2e13, 3.2e-6, "KEPLERIAN\nDISKS", "#3949AB"),
        (1.5e20, 3.2e-6, "GALAXIES", "#6A1B9A"),
    ]
    for zx, zy, ztxt, zcol in zone_labels:
        ax.text(zx, zy, ztxt, fontsize=6.8, fontweight="bold", color=zcol, ha="center", va="bottom", alpha=0.85)

    vf11 = fits_11["V_vs_R"]
    ax.text(
        0.975, 0.19,
        f"All 11: $V \\propto R^{{{vf11['slope']:.3f} \\pm {vf11['slope_se']:.3f}}}$ ($R^2={vf11['r_squared']:.2f}$, $p={vf11['p_value']:.3f}$)\n"
        f"Drop SPARC (10): slope ${fits_nosp['V_vs_R']['slope']:.3f}$ ($p={fits_nosp['V_vs_R']['p_value']:.2f}$)",
        transform=ax.transAxes, fontsize=7.2, va="bottom", ha="right",
        bbox=dict(boxstyle="round,pad=0.30", facecolor="#FFFFFF", edgecolor="#D4CFC7", alpha=0.93)
    )

    ax.set_xlim(2e-11, 1e22)
    ax.set_ylim(2e-6, 8e6)
    ax.set_xlabel("Vortex Radius $R$ (m)", fontsize=10.2, fontweight="bold")
    ax.set_ylabel("Characteristic Velocity $V$ ($\\mathrm{m\\,s^{-1}}$)", fontsize=10.2, fontweight="bold")
    ax.set_title("C. Velocity Decomposition: Distinct Physical Force Regimes (Not One Law)", fontsize=11.3, fontweight="bold", loc="left", pad=7)
    ax.legend(loc="upper left", fontsize=7.3, frameon=True, facecolor="#FFFFFF", edgecolor="#D4CFC7")

    # =========================================================================
    # PANEL D: Planetary Rossby Transition (Earth + Giant Planets)
    # =========================================================================
    ax = axes[1, 1]
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, which="major", linestyle="-", alpha=0.8)

    ax.axhspan(1e-3, 1.0, color="#DCEEFB", alpha=0.55, zorder=0)
    ax.axvspan(1e4, 1e6, color="#E8F4E8", alpha=0.35, zorder=0)
    ax.axhline(1.0, color="#1F4E79", lw=1.6, linestyle="--", zorder=3)

    terr_df = df[(df["Ro"].notna()) & (df["R_m"] >= 1e-2)].copy()
    for reg, grp in terr_df.groupby("regime"):
        is_lit = grp["tier"].iloc[0] == "literature_benchmark"
        alpha = 0.92 if is_lit else 0.14
        size = 46 if is_lit else 7
        ax.scatter(
            grp["R_m"], grp["Ro"],
            s=size, c=COLORS[reg], marker=MARKERS[reg], alpha=alpha,
            edgecolors="none", zorder=2
        )

    terr_med = med_df[(med_df["Ro_med"].notna()) & (med_df["R_med_m"] >= 1e-2)].copy()
    for _, row in terr_med.iterrows():
        reg = row["regime"]
        ax.scatter(
            row["R_med_m"], row["Ro_med"],
            s=100, c=COLORS[reg], marker=MARKERS[reg],
            edgecolors="#FFFFFF", linewidths=1.25, zorder=5
        )

    # Plot Giant Planet Vortices at their host-planet Rossby numbers!
    p_benches = summary["datasets_tier2_verified_benchmarks"]["planetary_giants"]
    p_short = {
        "Saturn North Polar Cyclone Eyewall (89 N)": ("Saturn NPC\nRo=0.45", (1.2e6, 5.5)),
        "Jupiter Oval BA (Characteristic Scale)": ("Oval BA\nRo=0.12", (2.8e6, 0.015)),
        "Jupiter Great Red Spot (2020.72 Mean Ring)": ("Jupiter GRS\nRo=0.12", (8.5e6, 1.9)),
    }
    for pb in p_benches:
        ax.scatter(
            pb["R_m"], pb["Ro_host_planet"],
            s=115, c=COLORS["Planetary Giant Vortices"], marker="p",
            edgecolors="#FFFFFF", linewidths=1.3, zorder=6
        )
        lbl, xytext = p_short[pb["name"]]
        ax.annotate(
            lbl, xy=(pb["R_m"], pb["Ro_host_planet"]), xytext=xytext,
            fontsize=7.3, fontweight="bold", color="#B8336A", ha="center",
            arrowprops=dict(arrowstyle="-", color="#B8336A", lw=0.9)
        )

    r_cross_m = summary["rossby_crossover"]["R_crossover_Ro_eq_1_m"]
    ro_ratio = summary["rossby_crossover"]["core_to_eddy_Ro_ratio_at_40km"]
    ax.scatter([r_cross_m], [1.0], s=130, c="#1F4E79", marker="*", edgecolors="#FFFFFF", linewidths=1.0, zorder=6)
    ax.annotate(
        f"Earth $R = V/f \\sim O(100\\,\\mathrm{{km}})$\n(Core vs Eddy: {ro_ratio:.0f}x $Ro$ gap at ~40 km)",
        xy=(r_cross_m, 1.0), xytext=(2.5e1, 0.045),
        fontsize=7.7, fontweight="bold", color="#1F4E79",
        bbox=dict(boxstyle="round,pad=0.32", facecolor="#FFFFFF", edgecolor="#1F4E79", alpha=0.95),
        arrowprops=dict(arrowstyle="->", color="#1F4E79", lw=1.2)
    )

    ax.text(0.03, 0.95, "INERTIA-DOMINATED ($Ro > 1$)\nCoriolis negligible at funnel scale",
            transform=ax.transAxes, fontsize=8.0, fontweight="bold", color="#9A3412", va="top")
    ax.text(0.03, 0.04, "CORIOLIS-DOMINATED ($Ro < 1$)\n98.7% Earth Ocean Eddies ($Ro < 0.2$)\nJupiter GRS/Oval BA ($Ro_p \\approx 0.12$) & Saturn NPC ($Ro_p = 0.45$)",
            transform=ax.transAxes, fontsize=7.5, fontweight="bold", color="#1F4E79", va="bottom")

    ax.set_xlim(5e-3, 3.5e7)
    ax.set_ylim(2e-3, 3e6)
    ax.set_xlabel("Planetary Vortex Radius $R$ (m)", fontsize=10.2, fontweight="bold")
    ax.set_ylabel("Rossby Number $Ro = V / (f_p R)$", fontsize=10.2, fontweight="bold")
    ax.set_title("D. Planetary Rossby Transition (Earth & Giant-Planet Host $Ro$)", fontsize=11.3, fontweight="bold", loc="left", pad=7)

    fig.text(
        0.974, 0.010,
        "@rpinho_sci",
        fontsize=9.5, fontweight="bold", color="#8A94A6", ha="right", va="bottom", alpha=0.85
    )
    fig.text(
        0.068, 0.010,
        "Archives: NOAA SPC, IBTrACS v04r01, AVISO+, ALMA DSHARP (Andrews/Huang 2018), SPARC (Lelli 2016). Benchmarks: Rayfield & Reif (1964), Madison (2000), Abo-Shaeer (2001), La Porta (2001), Dunkel (2013), Bomphrey (2005), Wong (2011, 2021), Sayanagi (2017).",
        fontsize=6.9, color=MUTED, ha="left", va="bottom"
    )

    raw_png = FIG_DIR / "vortices_31_orders_scaling_v2_raw.png"
    pal_png = FIG_DIR / "vortices_31_orders_scaling_v2_pal256.png"
    fig.savefig(raw_png, dpi=200, facecolor=BG)
    plt.close(fig)

    # Quantize to lossless 256-color indexed PNG for X lossless upload
    cmd = [
        "ffmpeg", "-y", "-i", str(raw_png),
        "-filter_complex", "[0:v]split[a][b];[a]palettegen=max_colors=256:stats_mode=single[p];[b][p]paletteuse=dither=none",
        str(pal_png),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    raw_png.unlink(missing_ok=True)
    print(f"Saved pal256 PNG: {pal_png} ({pal_png.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
