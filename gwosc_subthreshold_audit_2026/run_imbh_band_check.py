#!/usr/bin/env python3
"""Secondary IMBH short-burst sensitivity check (30-150 Hz, W = 80 ms)
using the exact same out-of-sample PSD whitening, strict eroded-support 200
unphysical time slides, and the exact same pre-registered classifier.
"""
import json
import numpy as np
import run_audit as ra


def main():
    ra.F_LOW = 30.0
    ra.F_HIGH = 150.0
    ra.W_SEC = 0.08

    manifest = json.loads(ra.MANIFEST_PATH.read_text())
    rows = []
    n_marg = sum(1 for e in manifest["events"] if e["role"] == "marginal_trigger")
    for ev in manifest["events"]:
        short = ev["short_name"]
        t_gps = float(ev["gps"])
        sh, gps_h, fs_h, _, _ = ra.load_strain_hdf5(ra.RAW_DIR / ev["files"]["H1"]["filename"])
        sl, gps_l, fs_l, _, _ = ra.load_strain_hdf5(ra.RAW_DIR / ev["files"]["L1"]["filename"])
        wh_4k = ra.whiten_and_bandpass(sh, gps_h, t_gps, fs_h)
        wl_4k = ra.whiten_and_bandpass(sl, gps_l, t_gps, fs_l)
        wh_1k, wl_1k, ons = ra.compute_onsource_exact(wh_4k, wl_4k, gps_h, t_gps)
        bg_scoh, bg_sveto = ra.run_time_slides(wh_1k, wl_1k, gps_h, t_gps)
        n_bg = len(bg_sveto)
        n_exc_sv = int(np.sum(bg_sveto >= ons["s_veto_1k"]))
        n_exc_sc = int(np.sum(bg_scoh >= ons["s_coh_1k"]))
        p_sv = (1.0 + n_exc_sv) / (1.0 + n_bg)
        p_sc = (1.0 + n_exc_sc) / (1.0 + n_bg)
        z_sv = (ons["s_veto_1k"] - float(np.mean(bg_sveto))) / max(float(np.std(bg_sveto)), 1e-12)

        # Apply exact same pre-registered classification rule as primary broadband audit
        if p_sv < 0.01 and ons["cc_4k"] >= 0.35 and ons["asym_db"] < 6.0 and ons["chi2_null_opt"] < 2.5:
            cls = "COHERENT_CANDIDATE"
        elif ons["asym_db"] >= 6.0:
            cls = "SINGLE_DET_DOMINATED"
        else:
            cls = "BACKGROUND_CONSISTENT_NOISE"

        rows.append({
            "role": ev["role"],
            "catalog": ev["catalog"],
            "short_name": short,
            "z_sveto": round(z_sv, 2),
            "p_sveto": p_sv,
            "p_bonf_22": min(1.0, p_sv * n_marg) if ev["role"] == "marginal_trigger" else None,
            "p_bonf_44_2band": min(1.0, p_sv * 2 * n_marg) if ev["role"] == "marginal_trigger" else None,
            "p_scoh": p_sc,
            "n_exc_sveto": n_exc_sv,
            "n_bg": n_bg,
            "t_bg_sec": n_bg * 0.5,
            "cc": round(ons["cc_4k"], 3),
            "r_hl": round(ons["r_hl_4k"], 3),
            "dt_ms": round(ons["dt_ms"], 2),
            "chi2_null_opt": round(ons["chi2_null_opt"], 2),
            "chi2_null_eq": round(ons["chi2_null_eq"], 2),
            "asym_db": round(ons["asym_db"], 2),
            "pkH": round(ons["peak_abs_h"], 2),
            "pkL": round(ons["peak_abs_l"], 2),
            "classification": cls,
        })

    out = ra.REPO_DIR / "results" / "imbh_band_check.json"
    out.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"Wrote {out} ({len(rows)} events)")
    for r in rows:
        if r["role"] == "positive_control" or r["p_sveto"] < 0.05 or r["short_name"] in ("200114_020818-v1", "200219_201407-v1"):
            print(f"  {r['short_name']:20s} Z={r['z_sveto']:6.2f} p_v={r['p_sveto']:.5f} (exc={r['n_exc_sveto']}/{r['n_bg']}) p44={r['p_bonf_44_2band']} asym={r['asym_db']}dB chi2_eq={r['chi2_null_eq']} -> {r['classification']}")


if __name__ == "__main__":
    main()
