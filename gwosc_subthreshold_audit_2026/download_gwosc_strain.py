#!/usr/bin/env python3
"""Download official GWOSC H1+L1 32s 4kHz HDF5 strain files for positive controls
and all H1+L1 marginal catalog triggers (GWTC-1, GWTC-2.1, GWTC-3, O3_IMBH).
"""
import hashlib
import json
import os
import time
from pathlib import Path
import requests

SESSION = requests.Session()


def get_json_retry(url: str, retries: int = 5) -> dict:
    for attempt in range(retries):
        try:
            r = SESSION.get(url, timeout=45)
            if r.status_code == 200 and r.text.strip():
                return r.json()
        except Exception:
            pass
        time.sleep(1.0 * (attempt + 1))
    r = SESSION.get(url, timeout=45)
    r.raise_for_status()
    return r.json()

RAW_DIR = Path(os.environ.get(
    "GWOSC_RAW_DIR",
    str(Path(__file__).resolve().parent / "raw_strain"),
))
RAW_DIR.mkdir(parents=True, exist_ok=True)

OUT_MANIFEST = Path(__file__).resolve().parent / "data" / "gwosc_manifest.json"
OUT_MANIFEST.parent.mkdir(parents=True, exist_ok=True)

POSITIVE_CONTROLS = [
    ("PositiveControl", "GW150914-v3"),
    ("PositiveControl", "GW190521-v3"),
]

MARGINAL_CATALOGS = [
    "GWTC-1-marginal",
    "GWTC-2.1-marginal",
    "GWTC-3-marginal",
    "O3_IMBH_marginal",
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download_file(url: str, dest: Path) -> str:
    if dest.exists() and dest.stat().st_size > 100_000:
        return sha256_file(dest)
    r = SESSION.get(url, timeout=60, stream=True)
    r.raise_for_status()
    tmp = dest.with_suffix(dest.suffix + ".part")
    with open(tmp, "wb") as f:
        for chunk in r.iter_content(chunk_size=1 << 20):
            if chunk:
                f.write(chunk)
    tmp.replace(dest)
    return sha256_file(dest)


def fetch_event_entry(role: str, catalog: str, ev_short: str, detail_url: str):
    d = get_json_retry(detail_url)
    dets = d.get("detectors", [])
    sf = get_json_retry(d["strain_files_url"])
    h5 = {}
    for f in sf.get("results", []):
        if f["file_format"] == "HDF" and f["sample_rate_kHz"] == 4 and f["duration"] == 32:
            h5[f["detector"]] = f
    # Also fetch catalog parameters if available
    params = {}
    if d.get("parameters_url"):
        try:
            pr = get_json_retry(d["parameters_url"])
            for p in pr.get("results", []):
                if p.get("is_preferred"):
                    params = {
                        "network_matched_filter_snr": p.get("network_matched_filter_snr"),
                        "far": p.get("far"),
                        "p_astro": p.get("p_astro"),
                        "chirp_mass_source": p.get("chirp_mass_source"),
                        "total_mass_source": p.get("total_mass_source"),
                        "mass_1_source": p.get("mass_1_source"),
                        "mass_2_source": p.get("mass_2_source"),
                    }
                    break
        except Exception:
            pass
    return d, dets, h5, params


def main():
    records = []
    excluded = []
    seen_names = set()

    # 1. Positive controls
    for role, ev_id in POSITIVE_CONTROLS:
        detail_url = f"https://gwosc.org/api/v2/event-versions/{ev_id}?format=json"
        d, dets, h5, params = fetch_event_entry(role, role, ev_id, detail_url)
        seen_names.add(d["name"])
        files_info = {}
        for det in ("H1", "L1"):
            url = h5[det]["download_url"]
            fname = f"{ev_id}_{det}_{h5[det]['gps_start']}_32s.hdf5"
            dest = RAW_DIR / fname
            sha = download_file(url, dest)
            files_info[det] = {
                "filename": fname,
                "url": url,
                "gps_start": h5[det]["gps_start"],
                "duration": h5[det]["duration"],
                "sample_rate_hz": 4096,
                "sha256": sha,
                "size_bytes": dest.stat().st_size,
            }
        records.append({
            "role": "positive_control",
            "catalog": d.get("catalog"),
            "name": d["name"],
            "short_name": ev_id,
            "run": d.get("run"),
            "gps": float(d["gps"]),
            "detectors": dets,
            "catalog_params": params,
            "files": files_info,
        })
        print(f"[CTRL] {ev_id:22s} gps={d['gps']} run={d.get('run')} OK")

    # 2. All marginal catalogs
    for cat in MARGINAL_CATALOGS:
        r = get_json_retry(
            f"https://gwosc.org/api/v2/catalogs/{cat}/events?format=json&pagesize=100"
        )
        for ev in r.get("results", []):
            name = ev["name"]
            if name in seen_names:
                continue
            d, dets, h5, params = fetch_event_entry("marginal", cat, ev["shortName"], ev["detail_url"])
            if "H1" not in h5 or "L1" not in h5:
                excluded.append({
                    "catalog": cat,
                    "name": name,
                    "short_name": ev["shortName"],
                    "run": d.get("run"),
                    "gps": float(d["gps"]),
                    "detectors": dets,
                    "reason": "missing_H1_or_L1_32s_4kHz_hdf5",
                })
                seen_names.add(name)
                print(f"[SKIP] {ev['shortName']:22s} dets={dets}")
                continue
            seen_names.add(name)
            files_info = {}
            for det in ("H1", "L1"):
                url = h5[det]["download_url"]
                fname = f"{ev['shortName']}_{det}_{h5[det]['gps_start']}_32s.hdf5"
                dest = RAW_DIR / fname
                sha = download_file(url, dest)
                files_info[det] = {
                    "filename": fname,
                    "url": url,
                    "gps_start": h5[det]["gps_start"],
                    "duration": h5[det]["duration"],
                    "sample_rate_hz": 4096,
                    "sha256": sha,
                    "size_bytes": dest.stat().st_size,
                }
            records.append({
                "role": "marginal_trigger",
                "catalog": cat,
                "name": name,
                "short_name": ev["shortName"],
                "run": d.get("run"),
                "gps": float(d["gps"]),
                "detectors": dets,
                "catalog_params": params,
                "files": files_info,
            })
            print(f"[MARG] {cat:18s} {ev['shortName']:22s} gps={d['gps']} run={d.get('run')} OK")

    manifest = {
        "source": "GWOSC API v2 (https://gwosc.org/api/v2/)",
        "n_positive_controls": sum(1 for r in records if r["role"] == "positive_control"),
        "n_marginal_audited": sum(1 for r in records if r["role"] == "marginal_trigger"),
        "n_excluded_no_hl": len(excluded),
        "events": records,
        "excluded_events": excluded,
    }
    OUT_MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"\nWrote manifest: {OUT_MANIFEST} ({len(records)} audited, {len(excluded)} excluded)")


if __name__ == "__main__":
    main()
