#!/usr/bin/env python3
"""GWOSC Open Strain Sub-Threshold Coincident Trigger & Glitch-Morphology Audit.

Methodology:
1. Positive controls: GW150914-v3 and GW190521-v3.
2. Complete census of all 22 H1+L1 32s 4kHz HDF5 marginal triggers across
   GWTC-1-marginal, GWTC-2.1-marginal, GWTC-3-marginal, and O3_IMBH_marginal.
3. Out-of-sample Welch median PSD (excluding [t_gps - 1.5s, t_gps + 1.5s]
   and 1s edges) + zero-phase 30-350 Hz Butterworth bandpass + off-source MAD
   normalization.
4. Coherent H1-L1 cross-correlation S_coh and cWB-style consistency-weighted
   S_veto = S_coh * cc over physical light-travel delays (|dt| <= 10.01 ms at
   4096 Hz; matched |dt| <= 9.77 ms at 1024 Hz).
5. Local empirical background calibrated via 200 unphysical time slides
   (|Delta| >= 100.59 ms, eroded support) with matched 0.50 s trial windows
   (~5,800-6,018 windows/event).
6. Signal-based glitch-morphology diagnostics: null-stream mean-square energy,
   4-band spectral mismatch, energy asymmetry, and constant-Q (Q=8) ridge slope.
"""
import json
import math
import os
from pathlib import Path
import h5py
import numpy as np
from scipy import signal

RAW_DIR = Path(os.environ.get(
    "GWOSC_RAW_DIR",
    str(Path(__file__).resolve().parent / "raw_strain"),
))
REPO_DIR = Path(__file__).resolve().parent
MANIFEST_PATH = REPO_DIR / "data" / "gwosc_manifest.json"
OUT_RESULTS = REPO_DIR / "results" / "audit_results.json"
OUT_QMAPS = REPO_DIR / "results" / "qmaps_key_events.npz"
OUT_RESULTS.parent.mkdir(parents=True, exist_ok=True)

FS_RAW = 4096
FS_DS = 1024          # 4x downsample after 30-350 Hz bandpass (Nyquist 512 Hz)
F_LOW = 30.0
F_HIGH = 350.0
W_SEC = 0.15          # coherent integration window (s)
SEARCH_HALF_SEC = 0.25  # on-source search window [t_gps - 0.25, t_gps + 0.25] = 0.50 s
MAX_LAG_MS = 10.0     # H1-L1 light travel time = 10.012 ms
EDGE_PAD_SEC = 2.5    # valid interior excludes 2.5s on each end of 32s file
ONSRC_EXCL_SEC = 1.5  # exclude +/-1.5s around t_gps from PSD, MAD, and time slides
N_SLIDES = 200        # 100 negative (-10.0..-0.1s) + 100 positive (+0.1..+10.0s)
SEC_PER_YEAR = 31557600.0


def load_strain_hdf5(path: Path):
    with h5py.File(path, "r") as f:
        strain = np.asarray(f["strain"]["Strain"][:], dtype=np.float64)
        dt = float(f["strain"]["Strain"].attrs["Xspacing"])
        gps_start = float(f["meta"]["GPSstart"][()])
        dq_mask = np.asarray(f["quality"]["simple"]["DQmask"][:], dtype=np.int64)
    fs = int(round(1.0 / dt))
    assert fs == FS_RAW, f"Unexpected sample rate {fs} in {path}"
    finite_ok = bool(np.all(np.isfinite(strain)))
    # Bit 0 in GWOSC DQmask is DATA present (1)
    dq_data_ok = bool(np.all((dq_mask & 1) == 1))
    return strain, gps_start, fs, finite_ok, dq_data_ok


def whiten_and_bandpass(strain: np.ndarray, gps_start: float, t_gps: float, fs: int = FS_RAW):
    """Out-of-sample median-Welch whitening + zero-phase 30-350 Hz bandpass."""
    n = len(strain)
    t_rel = t_gps - gps_start
    idx_left_start = int(round(1.0 * fs))
    idx_left_end = int(round((t_rel - ONSRC_EXCL_SEC) * fs))
    idx_right_start = int(round((t_rel + ONSRC_EXCL_SEC) * fs))
    idx_right_end = n - int(round(1.0 * fs))

    left_seg = strain[idx_left_start:idx_left_end]
    right_seg = strain[idx_right_start:idx_right_end]
    nperseg = 2 * fs
    noverlap = fs

    freqs_w, psd_l = signal.welch(
        left_seg, fs=fs, window="hann", nperseg=nperseg, noverlap=noverlap, average="median"
    )
    _, psd_r = signal.welch(
        right_seg, fs=fs, window="hann", nperseg=nperseg, noverlap=noverlap, average="median"
    )
    psd = 0.5 * (psd_l + psd_r)

    # Full-record frequency-domain whitening with gentle Tukey taper at file ends
    win = signal.windows.tukey(n, alpha=0.08)
    freqs_fft = np.fft.rfftfreq(n, d=1.0 / fs)
    psd_interp = np.interp(freqs_fft, freqs_w, psd)
    psd_interp = np.maximum(psd_interp, 1e-60)

    hf = np.fft.rfft(strain * win)
    white_f = hf / np.sqrt(psd_interp * (fs / 2.0))
    white_f[freqs_fft < 15.0] = 0.0
    w = np.fft.irfft(white_f, n=n)

    # Zero-phase 4th-order Butterworth bandpass [30, 350] Hz
    sos = signal.butter(4, [F_LOW, F_HIGH], btype="bandpass", fs=fs, output="sos")
    w_bp = signal.sosfiltfilt(sos, w)

    # Strict off-source robust standard deviation (MAD / 0.67448975)
    off_mask = np.zeros(n, dtype=bool)
    off_mask[int(round(EDGE_PAD_SEC * fs)):idx_left_end] = True
    off_mask[idx_right_start:n - int(round(EDGE_PAD_SEC * fs))] = True
    off_vals = w_bp[off_mask]
    mad = float(np.median(np.abs(off_vals - np.median(off_vals))))
    sigma_mad = mad / 0.6744897501960817
    w_norm = w_bp / max(sigma_mad, 1e-12)
    return w_norm


def compute_rolling_stats_fixed_lag(wh: np.ndarray, wl: np.ndarray, lag: int, win_samples: int):
    """Compute rolling X_HL, E_H, E_L, cc, S_coh, S_veto for a single integer lag.
    Convention: lag > 0 means H1 arrives AFTER L1 (t_H - t_L = lag / fs > 0),
    so w_H[i] is correlated with w_L[i - lag].
    """
    n = len(wh)
    if lag > 0:
        a = wh[lag:]
        b = wl[:n - lag]
    elif lag < 0:
        a = wh[:n + lag]
        b = wl[-lag:]
    else:
        a = wh
        b = wl

    prod = a * b
    ea = a * a
    eb = b * b

    # Rolling sums of length win_samples via cumsum
    cs_p = np.concatenate(([0.0], np.cumsum(prod)))
    cs_a = np.concatenate(([0.0], np.cumsum(ea)))
    cs_b = np.concatenate(([0.0], np.cumsum(eb)))

    x_hl = cs_p[win_samples:] - cs_p[:-win_samples]
    e_h = cs_a[win_samples:] - cs_a[:-win_samples]
    e_l = cs_b[win_samples:] - cs_b[:-win_samples]

    abs_x = np.abs(x_hl)
    cc = (2.0 * abs_x) / np.maximum(e_h + e_l, 1e-12)
    s_veto = abs_x * cc
    return x_hl, e_h, e_l, cc, abs_x, s_veto


def window_max_over_lags(wh: np.ndarray, wl: np.ndarray, fs: int, valid_mask: np.ndarray):
    """Compute per-sample max_{lag in [-10ms, +10ms]} of S_coh and S_veto,
    then aggregate into non-overlapping 0.50 s windows where valid_mask is all True.
    """
    max_lag = int(round((MAX_LAG_MS / 1000.0) * fs))
    win_samples = int(round(W_SEC * fs))
    half_w = win_samples // 2
    n = len(wh)

    best_scoh = np.zeros(n, dtype=np.float64)
    best_sveto = np.zeros(n, dtype=np.float64)

    for lag in range(-max_lag, max_lag + 1):
        _, _, _, _, abs_x, s_veto = compute_rolling_stats_fixed_lag(wh, wl, lag, win_samples)
        # Map rolling window index j -> center index in original wh array
        start_idx = (lag if lag > 0 else 0) + half_w
        end_idx = start_idx + len(abs_x)
        best_scoh[start_idx:end_idx] = np.maximum(best_scoh[start_idx:end_idx], abs_x)
        best_sveto[start_idx:end_idx] = np.maximum(best_sveto[start_idx:end_idx], s_veto)

    # Partition into non-overlapping 0.50 s windows (exact match to on-source +/-0.25s)
    # Require COMPLETE integration + lag support inside valid_mask (zero exclusion-zone reach)
    trial_len = int(round(2.0 * SEARCH_HALF_SEC * fs))
    margin = half_w + max_lag
    scoh_wins = []
    sveto_wins = []
    for i0 in range(margin, n - trial_len - margin + 1, trial_len):
        i1 = i0 + trial_len
        if np.all(valid_mask[i0 - margin:i1 + margin]):
            scoh_wins.append(float(np.max(best_scoh[i0:i1])))
            sveto_wins.append(float(np.max(best_sveto[i0:i1])))
    return scoh_wins, sveto_wins


def compute_onsource_exact(wh_4k: np.ndarray, wl_4k: np.ndarray, gps_start: float, t_gps: float):
    """Exact on-source search at full 4096 Hz AND matched 1024 Hz (for exact apples-to-apples
    comparison with the 1024 Hz time-slide background)."""
    # 1. Matched 1024 Hz on-source (for exact FAR comparison)
    wh_1k = signal.resample_poly(wh_4k, 1, 4)
    wl_1k = signal.resample_poly(wl_4k, 1, 4)
    max_lag_1k = int(round((MAX_LAG_MS / 1000.0) * FS_DS))
    win_1k = int(round(W_SEC * FS_DS))
    half_w_1k = win_1k // 2
    idx_gps_1k = int(round((t_gps - gps_start) * FS_DS))
    half_srch_1k = int(round(SEARCH_HALF_SEC * FS_DS))
    s0_1k = idx_gps_1k - half_srch_1k
    s1_1k = idx_gps_1k + half_srch_1k

    best_scoh_1k = -1.0
    best_sveto_1k = -1.0
    for lag in range(-max_lag_1k, max_lag_1k + 1):
        _, _, _, _, abs_x, s_veto = compute_rolling_stats_fixed_lag(wh_1k, wl_1k, lag, win_1k)
        start_idx = (lag if lag > 0 else 0) + half_w_1k
        lo = max(0, s0_1k - start_idx)
        hi = min(len(abs_x), s1_1k - start_idx)
        if hi > lo:
            v_sc = float(np.max(abs_x[lo:hi]))
            v_sv = float(np.max(s_veto[lo:hi]))
            if v_sc > best_scoh_1k:
                best_scoh_1k = v_sc
            if v_sv > best_sveto_1k:
                best_sveto_1k = v_sv

    # 2. Full 4096 Hz on-source for precision dt, null-stream chi2, and morphology
    max_lag_4k = int(round((MAX_LAG_MS / 1000.0) * FS_RAW))
    win_4k = int(round(W_SEC * FS_RAW))
    half_w_4k = win_4k // 2
    idx_gps_4k = int(round((t_gps - gps_start) * FS_RAW))
    half_srch_4k = int(round(SEARCH_HALF_SEC * FS_RAW))
    s0_4k = idx_gps_4k - half_srch_4k
    s1_4k = idx_gps_4k + half_srch_4k

    best_info = {"s_veto_4k": -1.0}
    best_scoh_4k = -1.0
    for lag in range(-max_lag_4k, max_lag_4k + 1):
        x_hl, e_h, e_l, cc, abs_x, s_veto = compute_rolling_stats_fixed_lag(wh_4k, wl_4k, lag, win_4k)
        start_idx = (lag if lag > 0 else 0) + half_w_4k
        lo = max(0, s0_4k - start_idx)
        hi = min(len(abs_x), s1_4k - start_idx)
        if hi <= lo:
            continue
        local_sc = float(np.max(abs_x[lo:hi]))
        if local_sc > best_scoh_4k:
            best_scoh_4k = local_sc
        j_rel = int(np.argmax(s_veto[lo:hi]))
        j = lo + j_rel
        if float(s_veto[j]) > best_info["s_veto_4k"]:
            center_idx = start_idx + j
            best_info = {
                "s_veto_4k": float(s_veto[j]),
                "s_coh_at_best_veto_4k": float(abs_x[j]),
                "x_hl_4k": float(x_hl[j]),
                "e_h_4k": float(e_h[j]),
                "e_l_4k": float(e_l[j]),
                "cc_4k": float(cc[j]),
                "r_hl_4k": float(x_hl[j] / math.sqrt(max(e_h[j] * e_l[j], 1e-12))),
                "lag_samples_4k": int(lag),
                "dt_ms": float(lag * 1000.0 / FS_RAW),
                "center_idx_4k": int(center_idx),
                "t_peak_offset_ms": float((center_idx - idx_gps_4k) * 1000.0 / FS_RAW),
            }

    # Extract optimal aligned window at 4096 Hz for null-stream & 4-band chi2
    lag = best_info["lag_samples_4k"]
    c = best_info["center_idx_4k"]
    i0 = c - half_w_4k
    i1 = i0 + win_4k
    seg_h = wh_4k[i0:i1]
    seg_l = wl_4k[i0 - lag:i1 - lag]

    # Null-stream reduced chi2
    sign_hl = 1.0 if best_info["x_hl_4k"] >= 0 else -1.0
    amp_ratio = math.sqrt(max(best_info["e_h_4k"], 1e-12) / max(best_info["e_l_4k"], 1e-12))
    w_null_opt = (seg_h - sign_hl * amp_ratio * seg_l) / math.sqrt(1.0 + amp_ratio * amp_ratio)
    w_null_eq = (seg_h - sign_hl * seg_l) / math.sqrt(2.0)
    chi2_null_opt = float(np.mean(w_null_opt ** 2))
    chi2_null_eq = float(np.mean(w_null_eq ** 2))

    # Energy asymmetry in dB
    asym_db = float(abs(10.0 * math.log10(max(best_info["e_h_4k"], 1e-12) / max(best_info["e_l_4k"], 1e-12))))
    peak_h = float(np.max(np.abs(seg_h)))
    peak_l = float(np.max(np.abs(seg_l)))

    # 4-band spectral mismatch & low-frequency (<50 Hz) fraction
    freqs_seg = np.fft.rfftfreq(len(seg_h), d=1.0 / FS_RAW)
    ph = np.abs(np.fft.rfft(seg_h * signal.windows.hann(len(seg_h)))) ** 2
    pl = np.abs(np.fft.rfft(seg_l * signal.windows.hann(len(seg_l)))) ** 2
    bands = [(30, 65), (65, 120), (120, 210), (210, 350)]
    bh, bl = [], []
    tot_h = float(np.sum(ph[(freqs_seg >= 30) & (freqs_seg <= 350)])) + 1e-12
    tot_l = float(np.sum(pl[(freqs_seg >= 30) & (freqs_seg <= 350)])) + 1e-12
    for f1, f2 in bands:
        m = (freqs_seg >= f1) & (freqs_seg < f2)
        bh.append(float(np.sum(ph[m])) / tot_h)
        bl.append(float(np.sum(pl[m])) / tot_l)
    band_l2_mismatch = float(math.sqrt(sum((a - b) ** 2 for a, b in zip(bh, bl))))
    m_low50 = (freqs_seg >= 30) & (freqs_seg < 50)
    f_low50_h = float(np.sum(ph[m_low50])) / tot_h
    f_low50_l = float(np.sum(pl[m_low50])) / tot_l

    best_info.update({
        "s_coh_1k": best_scoh_1k,
        "s_veto_1k": best_sveto_1k,
        "s_coh_4k_max": best_scoh_4k,
        "chi2_null_opt": chi2_null_opt,
        "chi2_null_eq": chi2_null_eq,
        "asym_db": asym_db,
        "peak_abs_h": peak_h,
        "peak_abs_l": peak_l,
        "band_frac_h": [round(x, 4) for x in bh],
        "band_frac_l": [round(x, 4) for x in bl],
        "band_l2_mismatch": band_l2_mismatch,
        "f_low50_h": f_low50_h,
        "f_low50_l": f_low50_l,
    })
    return wh_1k, wl_1k, best_info


def compute_qtransform(w_4k: np.ndarray, gps_start: float, t_gps: float, q: float = 8.0):
    """Constant-Q analytic Morlet spectrogram over [t_gps - 0.5, t_gps + 0.5], 28-380 Hz."""
    fs = FS_RAW
    idx_c = int(round((t_gps - gps_start) * fs))
    # Extract +/- 1.5s to avoid wavelet edge effects, then crop to +/- 0.5s
    pad = int(round(1.5 * fs))
    crop = int(round(0.5 * fs))
    seg = w_4k[idx_c - pad:idx_c + pad]
    n = len(seg)
    freqs_fft = np.fft.rfftfreq(n, d=1.0 / fs)
    xf = np.fft.rfft(seg)

    f_grid = np.geomspace(28.0, 380.0, 64)
    qmap = np.zeros((len(f_grid), 2 * crop), dtype=np.float64)
    sl_lo = pad - crop
    sl_hi = pad + crop

    for k, f0 in enumerate(f_grid):
        sigma_f = f0 / q
        g = np.exp(-0.5 * ((freqs_fft - f0) / sigma_f) ** 2)
        # Normalize wavelet energy
        g /= np.sqrt(np.mean(g ** 2) + 1e-18)
        # Analytic signal via 2 * positive-frequency half
        analytic = np.fft.irfft(xf * g, n=n)
        # Hilbert envelope via complex full FFT for exact magnitude
        full_spec = np.zeros(n, dtype=np.complex128)
        full_spec[:len(xf)] = xf * g
        full_spec[1:len(xf) - 1] *= 2.0
        env = np.abs(np.fft.ifft(full_spec))
        qmap[k] = env[sl_lo:sl_hi] ** 2

    # Downsample time axis 8x (4096 -> 512 Hz) for compact storage & ridge fitting
    qmap_ds = qmap.reshape(len(f_grid), -1, 8).mean(axis=2)
    t_grid = np.linspace(-0.5, 0.5, qmap_ds.shape[1], endpoint=False)
    return t_grid, f_grid, qmap_ds


def qmap_morphology(t_grid, f_grid, qh, ql, dt_ms):
    """Measure peak Q-energy, peak frequency, chirp slope df/dt, and H1-L1 Q-correlation."""
    # Shift ql by dt_ms to align with qh
    dt_bins = int(round((dt_ms / 1000.0) / (t_grid[1] - t_grid[0])))
    ql_aligned = np.roll(ql, dt_bins, axis=1)
    # Focus on central [-0.25, +0.25] s
    m_t = (t_grid >= -0.25) & (t_grid <= 0.25)
    qh_c = qh[:, m_t]
    ql_c = ql_aligned[:, m_t]
    t_c = t_grid[m_t]

    # Coherent geometric-mean Q-energy map
    q_comb = np.sqrt(qh_c * ql_c)
    flat_idx = int(np.argmax(q_comb))
    kf, kt = np.unravel_index(flat_idx, q_comb.shape)
    f_peak = float(f_grid[kf])
    q_peak_comb = float(q_comb[kf, kt])
    q_peak_h = float(np.max(qh_c))
    q_peak_l = float(np.max(ql_c))

    # H1-L1 Q-map Pearson correlation in central window
    a = qh_c.ravel() - np.mean(qh_c)
    b = ql_c.ravel() - np.mean(ql_c)
    r_q = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))

    # Ridge slope df/dt over time bins with energy >= 35% of peak in q_comb
    t_profile = np.max(q_comb, axis=0)
    f_ridge = f_grid[np.argmax(q_comb, axis=0)]
    active = t_profile >= 0.35 * np.max(t_profile)
    if np.sum(active) >= 4:
        w = t_profile[active]
        ta = t_c[active]
        fa = f_ridge[active]
        t_mean = np.sum(w * ta) / np.sum(w)
        f_mean = np.sum(w * fa) / np.sum(w)
        denom = float(np.sum(w * (ta - t_mean) ** 2))
        df_dt = float(np.sum(w * (ta - t_mean) * (fa - f_mean)) / denom) if denom > 1e-9 else 0.0
        dur_ms = float((ta[-1] - ta[0]) * 1000.0)
    else:
        df_dt = 0.0
        dur_ms = 0.0

    return {
        "q_peak_comb": q_peak_comb,
        "q_peak_h": q_peak_h,
        "q_peak_l": q_peak_l,
        "f_peak_hz": f_peak,
        "r_qmap": r_q,
        "chirp_df_dt_hz_s": df_dt,
        "core_dur_ms": dur_ms,
    }


def run_time_slides(wh_1k: np.ndarray, wl_1k: np.ndarray, gps_start: float, t_gps: float):
    """Run 200 unphysical time slides (|Delta| in [0.1, 10.0] s, strictly > 50 ms)."""
    n = len(wh_1k)
    idx_gps = int(round((t_gps - gps_start) * FS_DS))
    pad = int(round(EDGE_PAD_SEC * FS_DS))
    excl = int(round(ONSRC_EXCL_SEC * FS_DS))

    base_valid = np.zeros(n, dtype=bool)
    base_valid[pad:n - pad] = True
    base_valid[max(0, idx_gps - excl):min(n, idx_gps + excl)] = False

    # 200 shifts: -10.0..-0.1 s and +0.1..+10.0 s (ceil ensures |sh|/fs >= 100.59 ms > 100 ms)
    shifts_samples = [-int(math.ceil(k * 0.1 * FS_DS)) for k in range(100, 0, -1)] + [
        int(math.ceil(k * 0.1 * FS_DS)) for k in range(1, 101)
    ]
    assert len(shifts_samples) == N_SLIDES
    assert all(abs(sh) / FS_DS >= 0.1 for sh in shifts_samples)

    bg_scoh = []
    bg_sveto = []
    for sh in shifts_samples:
        wl_shifted = np.roll(wl_1k, sh)
        valid_l = np.roll(base_valid, sh)
        # Also exclude wrap-around boundary from np.roll
        if sh > 0:
            valid_l[:sh + pad] = False
        else:
            valid_l[n + sh - pad:] = False
        valid_both = base_valid & valid_l
        sc_w, sv_w = window_max_over_lags(wh_1k, wl_shifted, FS_DS, valid_both)
        bg_scoh.extend(sc_w)
        bg_sveto.extend(sv_w)

    return np.asarray(bg_scoh, dtype=np.float64), np.asarray(bg_sveto, dtype=np.float64)


def classify_event(res: dict) -> str:
    """Transparent, pre-registered glitch vs coherent candidate classification."""
    p_v = res["time_slides"]["p_emp_sveto"]
    cc = res["onsource"]["cc_4k"]
    asym = res["onsource"]["asym_db"]
    chi2_opt = res["onsource"]["chi2_null_opt"]
    f_low50 = max(res["onsource"]["f_low50_h"], res["onsource"]["f_low50_l"])
    f_peak = res["q_morphology"]["f_peak_hz"]

    if p_v < 0.01 and cc >= 0.35 and asym < 6.0 and chi2_opt < 2.5:
        return "COHERENT_CANDIDATE"
    if asym >= 6.0:
        return "SINGLE_DET_DOMINATED"
    if f_low50 > 0.65 and f_peak < 50.0:
        return "LOW_FREQ_SCATTERED_LIGHT"
    return "BACKGROUND_CONSISTENT_NOISE"


def main():
    manifest = json.loads(MANIFEST_PATH.read_text())
    results = []
    saved_qmaps = {}

    for ev in manifest["events"]:
        short = ev["short_name"]
        t_gps = float(ev["gps"])
        h_path = RAW_DIR / ev["files"]["H1"]["filename"]
        l_path = RAW_DIR / ev["files"]["L1"]["filename"]

        sh, gps_h, fs_h, fin_h, dq_h = load_strain_hdf5(h_path)
        sl, gps_l, fs_l, fin_l, dq_l = load_strain_hdf5(l_path)
        assert abs(gps_h - gps_l) < 1e-6, f"GPS start mismatch for {short}: {gps_h} vs {gps_l}"

        wh_4k = whiten_and_bandpass(sh, gps_h, t_gps, fs_h)
        wl_4k = whiten_and_bandpass(sl, gps_l, t_gps, fs_l)

        wh_1k, wl_1k, ons = compute_onsource_exact(wh_4k, wl_4k, gps_h, t_gps)
        bg_scoh, bg_sveto = run_time_slides(wh_1k, wl_1k, gps_h, t_gps)

        n_bg = int(len(bg_scoh))
        t_bg_sec = n_bg * (2.0 * SEARCH_HALF_SEC)
        n_exc_scoh = int(np.sum(bg_scoh >= ons["s_coh_1k"]))
        n_exc_sveto = int(np.sum(bg_sveto >= ons["s_veto_1k"]))

        p_scoh = (1.0 + n_exc_scoh) / (1.0 + n_bg)
        p_sveto = (1.0 + n_exc_sveto) / (1.0 + n_bg)
        z_scoh = (ons["s_coh_1k"] - float(np.mean(bg_scoh))) / max(float(np.std(bg_scoh)), 1e-12)
        z_sveto = (ons["s_veto_1k"] - float(np.mean(bg_sveto))) / max(float(np.std(bg_sveto)), 1e-12)

        far_sveto_yr = (n_exc_sveto / t_bg_sec) * SEC_PER_YEAR if n_exc_sveto > 0 else None
        far_sveto_ul95_yr = (3.0 / t_bg_sec) * SEC_PER_YEAR if n_exc_sveto == 0 else None

        t_q, f_q, qh = compute_qtransform(wh_4k, gps_h, t_gps, q=8.0)
        _, _, ql = compute_qtransform(wl_4k, gps_l, t_gps, q=8.0)
        qmorph = qmap_morphology(t_q, f_q, qh, ql, ons["dt_ms"])

        rec = {
            "role": ev["role"],
            "catalog": ev["catalog"],
            "name": ev["name"],
            "short_name": short,
            "run": ev["run"],
            "gps": t_gps,
            "dq_ok": {"H1_finite": fin_h, "L1_finite": fin_l, "H1_data_bit": dq_h, "L1_data_bit": dq_l},
            "catalog_params": ev["catalog_params"],
            "onsource": ons,
            "time_slides": {
                "n_slides": N_SLIDES,
                "min_shift_ms": 100.0,
                "n_bg_windows": n_bg,
                "t_bg_sec": t_bg_sec,
                "bg_scoh_mean": float(np.mean(bg_scoh)),
                "bg_scoh_std": float(np.std(bg_scoh)),
                "bg_sveto_mean": float(np.mean(bg_sveto)),
                "bg_sveto_std": float(np.std(bg_sveto)),
                "n_exceed_scoh": n_exc_scoh,
                "n_exceed_sveto": n_exc_sveto,
                "p_emp_scoh": p_scoh,
                "p_emp_sveto": p_sveto,
                "z_scoh": z_scoh,
                "z_sveto": z_sveto,
                "far_sveto_yr": far_sveto_yr,
                "far_sveto_ul95_yr": far_sveto_ul95_yr,
            },
            "q_morphology": qmorph,
        }
        rec["classification"] = classify_event(rec)
        results.append(rec)

        # Save Q-maps and background distributions for positive controls and top marginal triggers
        if ev["role"] == "positive_control" or p_sveto < 0.05:
            key = short.replace(".", "_").replace("-", "_")
            saved_qmaps[f"{key}_t"] = t_q
            saved_qmaps[f"{key}_f"] = f_q
            saved_qmaps[f"{key}_qh"] = qh.astype(np.float32)
            saved_qmaps[f"{key}_ql"] = ql.astype(np.float32)
            saved_qmaps[f"{key}_bg_sveto"] = bg_sveto.astype(np.float32)

        tag = "CTRL" if ev["role"] == "positive_control" else "MARG"
        print(
            f"[{tag}] {short:20s} Z_veto={z_sveto:6.2f} p_v={p_sveto:.5f} "
            f"cc={ons['cc_4k']:.3f} r={ons['r_hl_4k']:+.3f} dt={ons['dt_ms']:+5.2f}ms "
            f"chi2n={ons['chi2_null_opt']:.2f} asym={ons['asym_db']:4.1f}dB "
            f"f_pk={qmorph['f_peak_hz']:5.1f}Hz -> {rec['classification']}"
        )

    # Apply Benjamini-Hochberg FDR and Bonferroni across the 22 marginal triggers
    marg = [r for r in results if r["role"] == "marginal_trigger"]
    m = len(marg)
    order = sorted(range(m), key=lambda i: marg[i]["time_slides"]["p_emp_sveto"])
    bh_vals = [0.0] * m
    prev = 1.0
    for rank_rev, idx in enumerate(reversed(order)):
        rank = m - rank_rev
        p = marg[idx]["time_slides"]["p_emp_sveto"]
        val = min(prev, p * m / rank)
        bh_vals[idx] = val
        prev = val
    for idx, r in enumerate(marg):
        p = r["time_slides"]["p_emp_sveto"]
        r["time_slides"]["p_bonf_22"] = min(1.0, p * m)
        r["time_slides"]["q_bh_22"] = bh_vals[idx]

    summary = {
        "pipeline_config": {
            "fs_raw_hz": FS_RAW,
            "fs_timeslide_hz": FS_DS,
            "bandpass_hz": [F_LOW, F_HIGH],
            "coherent_window_sec": W_SEC,
            "onsource_search_window_sec": 2.0 * SEARCH_HALF_SEC,
            "max_physical_lag_ms": MAX_LAG_MS,
            "onsource_psd_exclusion_half_sec": ONSRC_EXCL_SEC,
            "n_time_slides": N_SLIDES,
            "min_time_slide_ms": 100.0,
        },
        "counts": {
            "n_positive_controls": sum(1 for r in results if r["role"] == "positive_control"),
            "n_marginal_audited": m,
            "n_coherent_candidates_marginal": sum(
                1 for r in marg if r["classification"] == "COHERENT_CANDIDATE"
            ),
            "n_bonferroni_005_marginal": sum(
                1 for r in marg if r["time_slides"]["p_bonf_22"] < 0.05
            ),
        },
        "results": results,
    }
    OUT_RESULTS.write_text(json.dumps(summary, indent=2) + "\n")
    np.savez_compressed(OUT_QMAPS, **saved_qmaps)
    print(f"\nSaved {OUT_RESULTS} and {OUT_QMAPS}")
    print("Summary counts:", summary["counts"])


if __name__ == "__main__":
    main()
