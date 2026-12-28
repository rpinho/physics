#!/usr/bin/env python3
"""Render publication-grade 4-panel Q-transform + empirical time-slide FAR figure
for the GWOSC Open Strain Sub-Threshold Coincident Trigger & Glitch-Morphology Audit.
"""
import json
import math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
import run_audit as ra

REPO_DIR = Path(__file__).resolve().parent
RESULTS_PATH = REPO_DIR / "results" / "audit_results.json"
IMBH_PATH = REPO_DIR / "results" / "imbh_band_check.json"
OUT_RAW = REPO_DIR / "assets" / "gwosc_subthreshold_audit_v1_raw.png"
OUT_RAW.parent.mkdir(parents=True, exist_ok=True)


def get_qmap_for_event(ev_short: str, manifest: dict):
    ev = next(e for e in manifest["events"] if e["short_name"] == ev_short)
    t_gps = float(ev["gps"])
    sh, gps_h, fs_h, _, _ = ra.load_strain_hdf5(ra.RAW_DIR / ev["files"]["H1"]["filename"])
    sl, gps_l, fs_l, _, _ = ra.load_strain_hdf5(ra.RAW_DIR / ev["files"]["L1"]["filename"])
    wh = ra.whiten_and_bandpass(sh, gps_h, t_gps, fs_h)
    wl = ra.whiten_and_bandpass(sl, gps_l, t_gps, fs_l)
    t_q, f_q, qh = ra.compute_qtransform(wh, gps_h, t_gps, q=8.0)
    _, _, ql = ra.compute_qtransform(wl, gps_l, t_gps, q=8.0)
    return t_q, f_q, qh, ql


def plot_qpanel(ax, t_q, f_q, q_img, title, subtitle, vmax=None, cmap="magma"):
    m = (t_q >= -0.35) & (t_q <= 0.35)
    t_sub = t_q[m]
    img = q_img[:, m]
    if vmax is None:
        vmax = float(np.percentile(img, 99.6))
    im = ax.pcolormesh(t_sub, f_q, img, shading="auto", cmap=cmap, vmin=0, vmax=vmax)
    ax.set_yscale("log")
    ax.set_ylim(30, 350)
    ax.set_yticks([32, 64, 128, 256])
    ax.set_yticklabels(["32", "64", "128", "256"])
    ax.yaxis.set_minor_formatter(plt.NullFormatter())
    ax.axvline(0.0, color="#FFFFFF", ls="--", lw=0.8, alpha=0.65)
    ax.set_title(title, fontsize=11, fontweight="bold", color="#111827", pad=6, loc="left")
    ax.text(
        0.02, 0.94, subtitle, transform=ax.transAxes, va="top", ha="left",
        fontsize=8.5, color="#FFFFFF",
        bbox=dict(boxstyle="round,pad=0.28", facecolor="#0B1120", alpha=0.78, edgecolor="none"),
    )
    ax.set_ylabel("Frequency (Hz)", fontsize=9.5, color="#1F2937")
    ax.tick_params(colors="#374151", labelsize=8.5)
    return im


def main():
    manifest = json.loads(ra.MANIFEST_PATH.read_text())
    audit = json.loads(RESULTS_PATH.read_text())
    imbh = {r["short_name"]: r for r in json.loads(IMBH_PATH.read_text())}
    by_name = {r["short_name"]: r for r in audit["results"]}

    # Compute fresh Q-maps for the 4 showcase events
    t1, f1, qh_150914, ql_150914 = get_qmap_for_event("GW150914-v3", manifest)
    t2, f2, qh_190521, ql_190521 = get_qmap_for_event("GW190521-v3", manifest)
    t3, f3, qh_200114, ql_200114 = get_qmap_for_event("200114_020818-v1", manifest)
    t4, f4, qh_200219, ql_200219 = get_qmap_for_event("200219_201407-v1", manifest)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
    })

    fig = plt.figure(figsize=(14.5, 9.4), dpi=130, facecolor="#FAFAF8")
    gs = GridSpec(2, 2, figure=fig, left=0.06, right=0.97, top=0.88, bottom=0.09, wspace=0.22, hspace=0.30)

    fig.suptitle(
        "LIGO GWOSC Sub-Threshold Coincident Audit: 2 Positive Controls vs. All 22 H1-L1 Marginal Triggers",
        fontsize=14, fontweight="bold", color="#0F172A", x=0.06, y=0.965, ha="left",
    )
    fig.text(
        0.06, 0.925,
        "Out-of-sample median-Welch PSD | Physical delay |dt| <= 10 ms | 200 unphysical time slides (|Delta| >= 100.6 ms, N_bg = 5,800-6,018 windows/event)",
        fontsize=9.5, color="#475569", ha="left",
    )

    # Panel A: GW150914 positive control
    ax_a = fig.add_subplot(gs[0, 0])
    q_comb_a = np.sqrt(qh_150914 * np.roll(ql_150914, int(round(7.32e-3 / (t1[1] - t1[0]))), axis=1))
    plot_qpanel(
        ax_a, t1, f1, q_comb_a,
        "A. Positive Control: GW150914 (O1 BBH Chirp)",
        "Z_veto = +69.3 | cc = 0.75 | r = -0.77 | dt = +7.32 ms | p = 1.68e-4 (0/5,945)",
        vmax=float(np.percentile(q_comb_a, 99.8)),
    )
    ax_a.set_xlabel("Time relative to GPS 1126259462.4 (s)", fontsize=9, color="#1F2937")

    # Panel B: GW190521 positive control
    ax_b = fig.add_subplot(gs[0, 1])
    q_comb_b = np.sqrt(qh_190521 * np.roll(ql_190521, int(round(1.71e-3 / (t2[1] - t2[0]))), axis=1))
    plot_qpanel(
        ax_b, t2, f2, q_comb_b,
        "B. Positive Control: GW190521 (O3a Short IMBH Merger)",
        "IMBH Z_veto = +35.1 | cc = 0.82 | r = -0.87 | dt = +1.71 ms | p = 1.67e-4 (0/5,998)",
        vmax=float(np.percentile(q_comb_b, 99.8)),
    )
    ax_b.set_xlabel("Time relative to GPS 1242442967.4 (s)", fontsize=9, color="#1F2937")

    # Panel C: Split sub-panel comparing 200114_020818 (IMBH outlier, asym fail) vs 200219_201407 (vetoed H1 transient)
    gs_c = gs[1, 0].subgridspec(1, 2, wspace=0.12)
    ax_c1 = fig.add_subplot(gs_c[0, 0])
    q_comb_c1 = np.sqrt(qh_200114 * np.roll(ql_200114, int(round(7.57e-3 / (t3[1] - t3[0]))), axis=1))
    plot_qpanel(
        ax_c1, t3, f3, q_comb_c1,
        "C1. 200114_020818 (L1-Dominated)",
        "IMBH Z=+5.5, p=5.0e-4\nr=-0.65, dt=+7.57ms\nFails 6dB rule (7.8 dB)",
        vmax=float(np.percentile(q_comb_c1, 99.7)),
    )
    ax_c1.set_xlabel("t - t_gps (s)", fontsize=8.5, color="#1F2937")

    ax_c2 = fig.add_subplot(gs_c[0, 1])
    # Show H1 Q-map of 200219_201407 to expose the 14.8-sigma H1 transient
    plot_qpanel(
        ax_c2, t4, f4, qh_200219,
        "C2. 200219_201407 (H1 Transient)",
        "H1 pk=14.8 vs L1=3.6\nraw p=1.7e-4 -> VETOED\nveto p=0.080 (rQ=0.07)",
        vmax=float(np.percentile(qh_200219, 99.7)),
    )
    ax_c2.set_ylabel("")
    ax_c2.set_yticklabels([])
    ax_c2.set_xlabel("t - t_gps (s)", fontsize=8.5, color="#1F2937")

    # Panel D: Empirical Time-Slide Significance across all 24 events (Broadband vs IMBH band)
    ax_d = fig.add_subplot(gs[1, 1])
    ax_d.set_facecolor("#FFFFFF")
    ax_d.grid(True, linestyle=":", color="#CBD5E1", alpha=0.8)

    # Plot broadband and IMBH-band points
    marg_bb_x, marg_bb_y = [], []
    marg_im_x, marg_im_y = [], []
    for r in audit["results"]:
        sn = r["short_name"]
        z_bb = r["time_slides"]["z_sveto"]
        p_bb = r["time_slides"]["p_emp_sveto"]
        z_im = imbh[sn]["z_sveto"]
        p_im = imbh[sn]["p_sveto"]
        if r["role"] == "marginal_trigger":
            marg_bb_x.append(z_bb)
            marg_bb_y.append(-math.log10(p_bb))
            marg_im_x.append(z_im)
            marg_im_y.append(-math.log10(p_im))

    ax_d.scatter(
        marg_bb_x, marg_bb_y, s=36, color="#64748B", alpha=0.75, edgecolor="#FFFFFF", lw=0.6,
        label="22 Marginal Triggers (30-350 Hz, 150 ms)", zorder=3,
    )
    ax_d.scatter(
        marg_im_x, marg_im_y, s=42, marker="D", color="#2563EB", alpha=0.80, edgecolor="#FFFFFF", lw=0.6,
        label="22 Marginal Triggers (30-150 Hz, 80 ms IMBH)", zorder=4,
    )

    # Highlight 200114_020818 (IMBH band) and 200219_201407 (vetoed)
    r_114 = imbh["200114_020818-v1"]
    ax_d.scatter(
        [r_114["z_sveto"]], [-math.log10(r_114["p_sveto"])], s=110, marker="D",
        color="#D97706", edgecolor="#111827", lw=1.2, zorder=6,
        label="200114_020818 (IMBH outlier; asym=7.8 dB)",
    )
    ax_d.annotate(
        "200114_020818\n(p=5.0e-4, p_44=0.022;\nfails 6 dB asym rule)",
        xy=(r_114["z_sveto"], -math.log10(r_114["p_sveto"])),
        xytext=(-1.35, 3.16),
        fontsize=7.8, fontweight="bold", color="#92400E",
        arrowprops=dict(arrowstyle="->", color="#92400E", lw=1.0),
    )

    r_219 = imbh["200219_201407-v1"]
    ax_d.annotate(
        "200219_201407\n(H1 transient vetoed)",
        xy=(r_219["z_sveto"], -math.log10(r_219["p_sveto"])),
        xytext=(-1.35, 2.02),
        fontsize=7.8, color="#475569",
        arrowprops=dict(arrowstyle="->", color="#64748B", lw=0.9),
    )

    # Positive controls
    ax_d.set_xscale("symlog", linthresh=5.0)
    ctrl_pos = {
        "GW150914-v3": ("GW150914\n(Z=+69.3)", "#059669", (66.0, 3.05)),
        "GW190521-v3": ("GW190521\n(Z=+35.1)", "#10B981", (19.0, 3.05)),
    }
    for sn, (lbl, col, xytext) in ctrl_pos.items():
        z_pt = by_name[sn]["time_slides"]["z_sveto"] if sn == "GW150914-v3" else imbh[sn]["z_sveto"]
        p_pt = by_name[sn]["time_slides"]["p_emp_sveto"] if sn == "GW150914-v3" else imbh[sn]["p_sveto"]
        ax_d.scatter([z_pt], [-math.log10(p_pt)], s=120, marker="*", color=col, edgecolor="#064E3B", lw=0.9, zorder=7)
        ax_d.annotate(
            lbl, xy=(z_pt, -math.log10(p_pt)),
            xytext=xytext,
            fontsize=8, fontweight="bold", color="#065F46", ha="center",
            arrowprops=dict(arrowstyle="->", color="#059669", lw=1.0),
        )

    # Threshold lines
    bonf_y = -math.log10(0.05 / 44.0)
    floor_y = -math.log10(1.0 / 5999.0)
    ax_d.axhline(bonf_y, color="#DC2626", ls="--", lw=1.1, label="2-band Bonferroni p = 0.05/44 (1.14e-3)")
    ax_d.axhline(floor_y, color="#94A3B8", ls=":", lw=1.0, label="200-slide floor (0/5,998 = 1.67e-4)")

    ax_d.set_xlim(-2.0, 110.0)
    ax_d.set_ylim(-0.05, 4.15)
    ax_d.set_title("D. Empirical Time-Slide Calibration (24 Events, 200 Shifts Each)", fontsize=11, fontweight="bold", color="#111827", pad=6, loc="left")
    ax_d.set_xlabel("Coherence-Vetoed Statistic Z_veto (symlog above 5)", fontsize=9.5, color="#1F2937")
    ax_d.set_ylabel("-log10(Empirical p_veto)", fontsize=9.5, color="#1F2937")
    ax_d.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor="#FFFFFF", edgecolor="#CBD5E1")
    ax_d.tick_params(colors="#374151", labelsize=8.5)

    # Watermark bottom-right
    fig.text(0.97, 0.015, "@rpinho_sci  |  GWOSC API v2 (O1-O3b)", fontsize=9, color="#64748B", ha="right", va="bottom", fontweight="bold")

    fig.savefig(OUT_RAW, dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"Saved raw figure: {OUT_RAW}")


if __name__ == "__main__":
    main()
