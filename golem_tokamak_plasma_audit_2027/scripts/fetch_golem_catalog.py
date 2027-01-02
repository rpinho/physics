#!/usr/bin/env python3
"""Fetch real historical tokamak discharge metadata from CTU Prague GOLEM HTTP Shot API."""

from __future__ import annotations

import concurrent.futures
import json
import re
import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

BASE_URL = "http://golem.fjfi.cvut.cz/shots/{shot}/"
START_SHOT = 54649
END_SHOT = 55791
MAX_WORKERS = 10
TIMEOUT_S = 15

OUT_DIR = Path(__file__).resolve().parent.parent / "data"
OUT_CSV = OUT_DIR / "golem_shots_54649_55791.csv"
OUT_META = OUT_DIR / "fetch_summary.json"


def _extract_float(pattern: str, text: str) -> float | None:
    m = re.search(pattern, text, re.S)
    if not m:
        return None
    try:
        val = float(m.group(1))
        if val != val:  # NaN check
            return None
        return val
    except ValueError:
        return None


def _extract_str(pattern: str, text: str) -> str | None:
    m = re.search(pattern, text, re.S)
    return m.group(1).strip() if m else None


def parse_shot_html(shot_no: int, html: str) -> dict[str, Any]:
    ts = _extract_str(r"Time stamp</th><td[^>]*>([^<]+)", html)
    session_id = _extract_str(r"href=session_id>([^<]+)", html)

    cmd_match = re.search(r"Discharge command</a></th><td[^>]*title=\"([^\"]+)\"", html, re.S)
    cmd = cmd_match.group(1) if cmd_match else ""
    mode_match = re.search(r"--mode\s+(\S+)", cmd)
    mode = mode_match.group(1) if mode_match else "unknown"

    pos_stab_on = int("position_stabilization.main_switch=on" in cmd)
    cur_stab_on = int("current_stabilization.main_switch=on" in cmd)
    rad_stab_on = int("position_stabilization.radial_switch=on" in cmd)
    vert_stab_on = int("position_stabilization.vertical_switch=on" in cmd)

    # Plasma detection checkbox: &#9745 = YES, &#9744 = NO
    b_plasma: int | None = None
    m_pl = re.search(r"b_plasma[^>]*>yes or no:\s*(&#\d+)", html, re.S)
    if m_pl:
        code = m_pl.group(1)
        if code == "&#9745":
            b_plasma = 1
        elif code == "&#9744":
            b_plasma = 0

    gas = _extract_str(r"X_working_gas_discharge_request[^>]*>[^=]+=([^<]+)", html)

    rec: dict[str, Any] = {
        "shot_no": shot_no,
        "timestamp": ts,
        "session_id": int(session_id) if session_id and session_id.isdigit() else None,
        "mode": mode,
        "gas": gas,
        "pos_stab_on": pos_stab_on,
        "cur_stab_on": cur_stab_on,
        "rad_stab_on": rad_stab_on,
        "vert_stab_on": vert_stab_on,
        "p_before_mpa": _extract_float(
            r"p_chamber_pressure_before_discharge[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "p_pre_mpa": _extract_float(
            r"p_chamber_pressure_predischarge[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "p_req_mpa": _extract_float(
            r"p_working_gas_discharge_request[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "U_Bt_final_V": _extract_float(r"U_Bt_final[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "U_Bt_req_V": _extract_float(
            r"U_bt_discharge_request[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "t_Bt_req_us": _extract_float(
            r"t_bt_discharge_request[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "U_CD_final_V": _extract_float(r"U_CD_final[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "U_CD_req_V": _extract_float(
            r"U_cd_discharge_request[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "t_CD_req_us": _extract_float(
            r"t_cd_discharge_request[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "b_plasma": b_plasma,
        "t_plasma_duration_ms": _extract_float(
            r"t_plasma_duration[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "t_plasma_start_ms": _extract_float(
            r"t_plasma_start[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "t_plasma_end_ms": _extract_float(
            r"t_plasma_end[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "t_plasma_qs_duration_ms": _extract_float(
            r"t_plasma_qs_duration[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "U_loop_mean_V": _extract_float(
            r"U_loop_mean[^>]*>[^=]+=([0-9.eE+-]+)", html
        ),
        "U_loop_max_V": _extract_float(r"U_loop_max[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "Bt_mean_T": _extract_float(r"Bt_mean[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "Bt_max_T": _extract_float(r"Bt_max[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "Ip_mean_kA": _extract_float(r"Ip_mean[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "Ip_max_kA": _extract_float(r"Ip_max[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "ne_lav_mean": _extract_float(r"ne_lav_mean[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "ne_lav_max": _extract_float(r"ne_lav_max[^>]*>[^=]+=([0-9.eE+-]+)", html),
        "is_vacuum_flag": int(
            "vacuum" in html.lower() and "p_working_gas_discharge_request" not in html
        ),
    }
    return rec


def fetch_one(shot_no: int) -> tuple[int, dict[str, Any] | None, str]:
    url = BASE_URL.format(shot=shot_no)
    for attempt in range(3):
        try:
            r = requests.get(url, timeout=TIMEOUT_S)
            if r.status_code == 200:
                return shot_no, parse_shot_html(shot_no, r.text), "ok"
            if r.status_code == 404:
                return shot_no, None, "404"
        except requests.RequestException:
            time.sleep(0.5 * (attempt + 1))
    return shot_no, None, "err"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    shots = list(range(START_SHOT, END_SHOT + 1))
    t0 = time.time()
    rows: list[dict[str, Any]] = []
    status_counts = {"ok": 0, "404": 0, "err": 0}

    with concurrent.futures.ThreadPoolExecutor(max_workers=MAX_WORKERS) as ex:
        for idx, (shot_no, rec, st) in enumerate(ex.map(fetch_one, shots), start=1):
            status_counts[st] = status_counts.get(st, 0) + 1
            if rec is not None:
                rows.append(rec)
            if idx % 200 == 0 or idx == len(shots):
                elapsed = time.time() - t0
                print(
                    f"[{idx}/{len(shots)}] ok={status_counts['ok']} "
                    f"404={status_counts['404']} err={status_counts['err']} "
                    f"({elapsed:.1f}s)",
                    flush=True,
                )

    df = pd.DataFrame(rows).sort_values("shot_no").reset_index(drop=True)
    df.to_csv(OUT_CSV, index=False)

    summary = {
        "start_shot": START_SHOT,
        "end_shot": END_SHOT,
        "total_queried": len(shots),
        "status_counts": status_counts,
        "rows_saved": int(len(df)),
        "elapsed_s": round(time.time() - t0, 2),
        "mode_counts": df["mode"].value_counts(dropna=False).to_dict() if len(df) else {},
        "gas_counts": df["gas"].value_counts(dropna=False).to_dict() if len(df) else {},
        "b_plasma_counts": (
            df["b_plasma"].value_counts(dropna=False).to_dict() if len(df) else {}
        ),
    }
    OUT_META.write_text(json.dumps(summary, indent=2))
    print("SUMMARY:", json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
