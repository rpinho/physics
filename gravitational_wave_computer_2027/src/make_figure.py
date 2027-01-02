#!/usr/bin/env python3
"""
make_figure.py

Render the 2400x1800 Warm Editorial figure for the Gravitational-Wave Supertask
Computer study (figures/gw_supertask_paradox_v2_raw.png -> pal256 via ffmpeg).
"""

import json
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = Path(__file__).resolve().parent.parent
RES_PATH = BASE_DIR / "results" / "gw_supertask_results.json"
VER_PATH = BASE_DIR / "results" / "gr_solver_verification.json"
FIG_DIR = BASE_DIR / "figures"


def main():
    data = json.loads(RES_PATH.read_text())
    ver = json.loads(VER_PATH.read_text())

    # Warm Editorial palette
    BG = "#FBF8F3"
    PANEL_BG = "#FFFDF9"
    INK = "#1E1B18"
    MUTED = "#5E574E"
    GRID = "#E6DFD3"
    NAVY = "#1F4E79"
    AMBER = "#C87D14"
    CRIMSON = "#B83227"
    SAGE = "#2E7D5B"
    SLATE = "#5B6C7D"

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#C9BFB0",
        "axes.linewidth": 0.9,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
    })

    fig, axes = plt.subplots(2, 2, figsize=(8.0, 6.0), dpi=300, facecolor=BG)
    fig.subplots_adjust(left=0.085, right=0.96, top=0.825, bottom=0.115, wspace=0.31, hspace=0.40)

    # Main editorial title & subtitle (zero em dashes, wrapped cleanly within canvas)
    fig.text(
        0.045, 0.955,
        "The Error-Correction Black-Hole Paradox in a Zeno Wave Computer",
        fontsize=12.4, fontweight="bold", color=INK, ha="left", va="top",
    )
    fig.text(
        0.045, 0.912,
        "1+1D spherical Einstein-scalar toy GR (2m/r >= 0.90 proxy, r_det = 3.0, zero crosstalk). Adding 3x or 5x\n"
        "error correction cuts early bit errors 3x to 9x, then triggers collapse 1 to 3 Zeno cycles sooner.",
        fontsize=7.3, color=MUTED, ha="left", va="top", linespacing=1.35,
    )

    # ------------------------------------------------------------------
    # PANEL A: Survival Cycles vs Initial Wave Amplitude (gamma = 0.50)
    # ------------------------------------------------------------------
    ax = axes[0, 0]
    ax.set_facecolor(PANEL_BG)
    rows = data["paradox_summary_gamma_0_50"]
    us = [r["U_1"] for r in rows]
    c1 = [r["cycles_ecc1"] for r in rows]
    c3 = [r["cycles_ecc3"] for r in rows]
    c5 = [r["cycles_ecc5"] for r in rows]

    ax.plot(us, c1, "o-", color=NAVY, lw=1.9, ms=4.4, label="No ECC (1x wave energy)")
    ax.plot(us, c3, "s-", color=AMBER, lw=1.7, ms=4.1, label="3-bit ECC (3x energy, -1 to -2 cyc)")
    ax.plot(us, c5, "^-", color=CRIMSON, lw=1.7, ms=4.2, label="5-bit ECC (5x energy, -2 to -3 cyc)")
    ax.fill_between(us, c5, c1, color=CRIMSON, alpha=0.09)

    ax.axvline(data["headline_U_1"], color=MUTED, ls="--", lw=0.9, alpha=0.75)
    ax.text(
        data["headline_U_1"] * 1.12, 12.8,
        "Benchmark\nU1 = 0.0012\n(9, 7, 6 cyc)",
        fontsize=6.1, color=MUTED, ha="left", va="top",
    )

    ax.set_xscale("log")
    ax.set_xticks([3e-4, 1e-3, 3e-3, 8e-3])
    ax.set_xticklabels(["3e-4", "1e-3", "3e-3", "8e-3"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylim(-0.5, 14.5)
    ax.set_xlabel("Initial wave-packet amplitude U1 (log scale)", fontsize=7.5)
    ax.set_ylabel("Zeno cycles before collapse", fontsize=7.5)
    ax.set_title("A. Gravitational Collapse Limit (gamma = 0.5)", fontsize=8.4, fontweight="bold", loc="left", pad=6)
    ax.grid(True, which="major", color=GRID, lw=0.6)
    ax.legend(fontsize=6.0, frameon=True, facecolor=PANEL_BG, edgecolor=GRID, loc="lower left")
    ax.tick_params(labelsize=6.8)

    # ------------------------------------------------------------------
    # PANEL B: Concrete Programs at U_1 = 0.0012 (Factor 15, 21, pi, GoL)
    # ------------------------------------------------------------------
    ax = axes[0, 1]
    ax.set_facecolor(PANEL_BG)

    prog_labels = ["Factor 15\n(needs 8 cyc)", "Factor 21\n(needs 10 cyc)", "Nilakantha pi\n(host series)", "Game of Life\n(3x3 Blinker)"]
    y_pos = np.arange(len(prog_labels))
    h = 0.25

    def get_cyc(ecc_key, pname):
        return data["programs"][ecc_key][pname]["cycles_survived"]

    vals_1 = [get_cyc("ecc_1x", p) for p in ("factor_15", "factor_21", "pi_nilakantha", "game_of_life")]
    vals_3 = [get_cyc("ecc_3x", p) for p in ("factor_15", "factor_21", "pi_nilakantha", "game_of_life")]
    vals_5 = [get_cyc("ecc_5x", p) for p in ("factor_15", "factor_21", "pi_nilakantha", "game_of_life")]

    ax.barh(y_pos - h, vals_1, height=h, color=NAVY, label="ECC 1x")
    ax.barh(y_pos,     vals_3, height=h, color=AMBER, label="ECC 3x")
    ax.barh(y_pos + h, vals_5, height=h, color=CRIMSON, label="ECC 5x")

    ax.plot([8, 8], [-0.45, 0.45], color=SAGE, lw=1.6, ls="--")
    ax.plot([10, 10], [0.55, 1.45], color=SAGE, lw=1.6, ls="--")

    ax.text(8.18, -h, "SOLVED 3x5 (0 err)", fontsize=5.7, fontweight="bold", color=SAGE, va="center")
    ax.text(7.18, 0.0, "corrupt c7, BH c8", fontsize=5.5, color=CRIMSON, va="center")
    ax.text(9.18, 1 - h, "corrupt c8, BH c10", fontsize=5.5, color=CRIMSON, va="center")
    ax.text(9.18, 2 - h, "host 3.1418 (9 cyc)", fontsize=5.5, color=NAVY, va="center")
    ax.text(7.18, 2.0, "host 3.1421 (7 cyc)", fontsize=5.5, color=AMBER, va="center")
    ax.text(9.18, 3 - h, "corrupt c8", fontsize=5.5, color=NAVY, va="center")

    ax.set_yticks(y_pos)
    ax.set_yticklabels(prog_labels, fontsize=6.8)
    ax.invert_yaxis()
    ax.set_xlim(0, 17.2)
    ax.set_xlabel("Zeno cycles survived before 2m/r >= 0.90", fontsize=7.5)
    ax.set_title("B. Real Programs in the Wave Register", fontsize=8.3, fontweight="bold", loc="left", pad=6)
    ax.grid(True, axis="x", color=GRID, lw=0.6)
    ax.legend(fontsize=6.0, frameon=True, facecolor=PANEL_BG, edgecolor=GRID, loc="lower right")
    ax.tick_params(labelsize=6.8)

    # ------------------------------------------------------------------
    # PANEL C: Energy-Gravity Tradeoff (12,000 trials/level + 3x Power Control)
    # ------------------------------------------------------------------
    ax = axes[1, 0]
    ax.set_facecolor(PANEL_BG)
    nt = data["noisy_ecc_tradeoff"]
    keys = ["ecc_1x", "ecc_3x", "ecc_5x", "equal_energy_1x_3x_power"]
    ecc_labels = ["No ECC\n(1x E)", "3-Bit ECC\n(3x E)", "5-Bit ECC\n(5x E)", "1-Ch Boost\n(3x E ctrl)"]
    x = np.arange(len(keys))
    bers = [nt[k]["cycle3_logical_ber"] * 100.0 for k in keys]
    survs = [nt[k]["cycles_survived_before_bh"] for k in keys]

    w = 0.35
    bars1 = ax.bar(x - w / 2, bers, width=w, color=[SAGE, SAGE, SAGE, SLATE], alpha=0.90, label="Cycle-3 BER (%, N=12k)")
    ax.set_ylabel("Early bit error rate (%)", fontsize=7.5, color=SAGE)
    ax.set_ylim(0, 13.5)
    ax.set_xticks(x)
    ax.set_xticklabels(ecc_labels, fontsize=6.4)
    ax.tick_params(axis="y", labelcolor=SAGE, labelsize=6.8)
    ax.grid(True, axis="y", color=GRID, lw=0.6)

    ax2 = ax.twinx()
    bars2 = ax2.bar(x + w / 2, survs, width=w, color=CRIMSON, alpha=0.85, label="Cycles before collapse")
    ax2.set_ylabel("Cycles survived before BH", fontsize=7.5, color=CRIMSON)
    ax2.set_ylim(0, 12.5)
    ax2.tick_params(axis="y", labelcolor=CRIMSON, labelsize=6.8)
    ax2.spines["top"].set_visible(False)

    for b, val in zip(bars1, bers):
        ax.text(b.get_x() + b.get_width() / 2, val + 0.3, f"{val:.1f}%", ha="center", va="bottom", fontsize=5.9, color=SAGE, fontweight="bold")
    for b, val in zip(bars2, survs):
        ax2.text(b.get_x() + b.get_width() / 2, val + 0.25, f"{val}c", ha="center", va="bottom", fontsize=6.0, color=CRIMSON, fontweight="bold")

    ax.set_title("C. Energy-Gravity Tradeoff (Clean Readout)", fontsize=8.3, fontweight="bold", loc="left", pad=6)
    lines1, labels1 = ax.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax.legend(lines1 + lines2, labels1 + labels2, fontsize=5.8, frameon=True, facecolor=PANEL_BG, edgecolor=GRID, loc="upper right")

    # ------------------------------------------------------------------
    # PANEL D: Compression Factor Phase Diagram (72/72 Collapsed)
    # ------------------------------------------------------------------
    ax = axes[1, 1]
    ax.set_facecolor(PANEL_BG)
    phase = data["phase_diagram"]
    by_g = {}
    for p in phase:
        by_g.setdefault((p["gamma"], p["r_ecc"]), []).append((p["U_1"], p["cycles_survived"]))

    styles = [
        (0.50, 1, NAVY, "-", "o", "gamma=0.50, 1x"),
        (0.50, 3, NAVY, "--", "s", "gamma=0.50, 3x"),
        (0.65, 1, AMBER, "-", "o", "gamma=0.65, 1x"),
        (0.65, 3, AMBER, "--", "s", "gamma=0.65, 3x"),
        (0.80, 1, CRIMSON, "-", "o", "gamma=0.80, 1x"),
        (0.80, 3, CRIMSON, "--", "s", "gamma=0.80, 3x"),
    ]
    for g, ecc, col, ls, mk, lab in styles:
        pts = sorted(by_g[(g, ecc)])
        ax.plot([p[0] for p in pts], [p[1] for p in pts], ls=ls, marker=mk, color=col, lw=1.4, ms=3.2, label=lab)

    ax.set_xscale("log")
    ax.set_xticks([3e-4, 1e-3, 3e-3, 8e-3])
    ax.set_xticklabels(["3e-4", "1e-3", "3e-3", "8e-3"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylim(-1.0, 44.5)
    ax.set_xlabel("Initial wave-packet amplitude U1 (log scale)", fontsize=7.5)
    ax.set_ylabel("Zeno cycles before collapse", fontsize=7.5)
    ax.set_title("D. Compression Phase Diagram (72/72 Collapsed)", fontsize=8.1, fontweight="bold", loc="left", pad=6)
    ax.grid(True, which="major", color=GRID, lw=0.6)
    ax.legend(fontsize=5.5, ncol=2, frameon=True, facecolor=PANEL_BG, edgecolor=GRID, loc="upper right")
    ax.tick_params(labelsize=6.8)

    # Footer & subtle watermark
    u_star = ver["critical_collapse_consistency"]["U_star_M1_N600"]
    mf_ord = ver["grid_convergence"]["richardson_order_final_adm_mass"]
    ro_ord = ver["grid_convergence"]["richardson_order_readout_integral"]
    fig.text(
        0.045, 0.020,
        f"Verification: evolved ADM order={mf_ord:.2f}, readout order={ro_ord:.2f}, U*(M=1)={u_star:.4f}, 72/72 collapsed. "
        f"1+1D spherical Einstein-scalar toy GR (not 3+1D Weyl vacuum).",
        fontsize=5.5, color=MUTED, ha="left", va="bottom",
    )
    fig.text(
        0.96, 0.020,
        "@rpinho_sci",
        fontsize=7.0, fontweight="bold", color=MUTED, alpha=0.65, ha="right", va="bottom",
    )

    raw_png = FIG_DIR / "gw_supertask_paradox_v2_raw.png"
    pal_png = FIG_DIR / "gw_supertask_paradox_v2_pal256.png"
    palette_png = FIG_DIR / "_palette_tmp.png"
    jpg_tmp = FIG_DIR / "_q85_tmp.jpg"

    fig.savefig(raw_png, dpi=300, facecolor=BG)
    plt.close(fig)

    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_png), "-vf", "palettegen=max_colors=256:stats_mode=full", str(palette_png)],
        check=True,
    )
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw_png), "-i", str(palette_png), "-lavfi", "paletteuse=dither=none", str(pal_png)],
        check=True,
    )

    subprocess.run(
        ["sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(raw_png), "--out", str(jpg_tmp)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    pal_bytes = pal_png.stat().st_size
    jpg_bytes = jpg_tmp.stat().st_size
    ratio = pal_bytes / jpg_bytes

    for p in (raw_png, palette_png, jpg_tmp):
        if p.exists():
            p.unlink()

    print(f"Saved {pal_png}: {pal_bytes:,} bytes (Q85 JPG: {jpg_bytes:,} bytes, ratio={ratio:.3f} < 0.50: {ratio < 0.50})")


if __name__ == "__main__":
    main()
