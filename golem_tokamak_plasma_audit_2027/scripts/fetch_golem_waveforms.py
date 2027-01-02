#!/usr/bin/env python3
"""Download 1 MHz GOLEM waveforms (Ip, U_loop, Bt) for chronological plasma shots
and aggregate to 20 kHz (50 us) with high-frequency MHD fluctuation RMS envelopes."""

from __future__ import annotations

import concurrent.futures
import io
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parent.parent
CATALOG_CSV = BASE_DIR / "data" / "golem_shots_54649_55791.csv"
OUT_NPZ = BASE_DIR / "data" / "golem_waveforms_20khz.npz"
OUT_META = BASE_DIR / "data" / "waveforms_summary.json"

BIN_US = 50  # 50 samples at 1 MHz = 50 us (20 kHz)
MAX_WORKERS = 8
TIMEOUT_S = 25
TARGET_N = 240


def _fetch_csv_array(session: requests.Session, url: str) -> np.ndarray | None:
    for attempt in range(3):
        try:
            r = session.get(url, timeout=TIMEOUT_S)
            if r.status_code == 200:
                arr = np.loadtxt(io.StringIO(r.text), delimiter=",", dtype=np.float64)
                if arr.ndim == 2 and arr.shape[1] == 2 and arr.shape[0] >= 1000:
                    return arr
                return None
            if r.status_code == 404:
                return None
        except Exception:
            time.sleep(0.5 * (attempt + 1))
    return None


def _bin_signal(t_s: np.ndarray, y: np.ndarray, bin_n: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    n_bins = len(y) // bin_n
    n_use = n_bins * bin_n
    tb = t_s[:n_use].reshape(n_bins, bin_n).mean(axis=1)
    yb = y[:n_use].reshape(n_bins, bin_n)
    y_mean = yb.mean(axis=1)
    # High-frequency fluctuation RMS: detrend linear slope within each 50 us bin
    x = np.linspace(-0.5, 0.5, bin_n)
    x_var = float(np.sum(x * x))
    slopes = (yb @ x) / x_var
    resid = yb - y_mean[:, None] - slopes[:, None] * x[None, :]
    y_hf_rms = np.sqrt(np.mean(resid * resid, axis=1))
    y_max = yb.max(axis=1)
    return tb, y_mean, y_hf_rms, y_max


def fetch_shot_waveforms(shot_no: int) -> tuple[int, dict[str, np.ndarray] | None]:
    sess = requests.Session()
    base = f"http://golem.fjfi.cvut.cz/shots/{shot_no}/Diagnostics/BasicDiagnostics/Results"
    ip_arr = _fetch_csv_array(sess, f"{base}/Ip.csv")
    if ip_arr is None:
        return shot_no, None
    ul_arr = _fetch_csv_array(sess, f"{base}/U_loop.csv")
    if ul_arr is None:
        return shot_no, None
    bt_arr = _fetch_csv_array(sess, f"{base}/Bt.csv")
    if bt_arr is None:
        return shot_no, None

    n_min = min(len(ip_arr), len(ul_arr), len(bt_arr))
    ip_arr = ip_arr[:n_min]
    ul_arr = ul_arr[:n_min]
    bt_arr = bt_arr[:n_min]

    # Time in GOLEM BasicDiagnostics CSVs is already in milliseconds!
    # Verify scale: if max(t) < 1.0, convert seconds -> ms; else already ms.
    t_raw = ip_arr[:, 0]
    t_ms = t_raw * 1000.0 if float(np.max(t_raw)) < 1.0 else t_raw

    tb, ip_m, ip_hf, ip_mx = _bin_signal(t_ms, ip_arr[:, 1], BIN_US)
    _, ul_m, ul_hf, ul_mx = _bin_signal(t_ms, ul_arr[:, 1], BIN_US)
    _, bt_m, bt_hf, _ = _bin_signal(t_ms, bt_arr[:, 1], BIN_US)

    # Convert Ip from A to kA if max > 100
    ip_scale = 1e-3 if float(np.max(np.abs(ip_m))) > 100.0 else 1.0

    return shot_no, {
        "t_ms": tb.astype(np.float32),
        "ip_ka": (ip_m * ip_scale).astype(np.float32),
        "ip_hf_ka": (ip_hf * ip_scale).astype(np.float32),
        "ip_max_ka": (ip_mx * ip_scale).astype(np.float32),
        "ul_v": ul_m.astype(np.float32),
        "ul_hf_v": ul_hf.astype(np.float32),
        "ul_max_v": ul_mx.astype(np.float32),
        "bt_t": bt_m.astype(np.float32),
        "bt_hf_t": bt_hf.astype(np.float32),
    }


def main() -> None:
    df = pd.read_csv(CATALOG_CSV)
    cand = df[
        (df["b_plasma"] == 1)
        & (df["t_plasma_duration_ms"] >= 5.0)
        & (df["t_plasma_start_ms"].notna())
        & (df["t_plasma_end_ms"].notna())
        & (df["Ip_max_kA"].notna())
        & (df["Ip_max_kA"] >= 1.0)
    ].sort_values("shot_no").reset_index(drop=True)

    # Uniform chronological stride to get ~TARGET_N shots across all sessions
    idx = np.linspace(0, len(cand) - 1, min(TARGET_N, len(cand)), dtype=int)
    selected = cand.iloc[idx]["shot_no"].astype(int).tolist()
    print(f"Selected {len(selected)} chronological plasma shots from {len(cand)} eligible.", flush=True)

    t0 = time.time()
    arrays: dict[str, np.ndarray] = {}
    ok_shots: list[int] = []
    fail_shots: list[int] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        for i, (shot_no, data) in enumerate(ex.map(fetch_shot_waveforms, selected), start=1):
            if data is not None:
                ok_shots.append(shot_no)
                for k, v in data.items():
                    arrays[f"s{shot_no}_{k}"] = v
            else:
                fail_shots.append(shot_no)
            if i % 30 == 0 or i == len(selected):
                print(
                    f"[{i}/{len(selected)}] ok={len(ok_shots)} fail={len(fail_shots)} ({time.time()-t0:.1f}s)",
                    flush=True,
                )

    arrays["shot_nos"] = np.array(sorted(ok_shots), dtype=np.int32)
    np.savez_compressed(OUT_NPZ, **arrays)

    summary = {
        "eligible_plasma_shots": int(len(cand)),
        "requested_shots": int(len(selected)),
        "downloaded_shots": int(len(ok_shots)),
        "failed_shots": int(len(fail_shots)),
        "bin_us": BIN_US,
        "elapsed_s": round(time.time() - t0, 2),
        "npz_bytes": int(OUT_NPZ.stat().st_size),
        "min_shot": int(min(ok_shots)) if ok_shots else None,
        "max_shot": int(max(ok_shots)) if ok_shots else None,
    }
    OUT_META.write_text(json.dumps(summary, indent=2))
    print("WAVEFORM SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
