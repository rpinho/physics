#!/usr/bin/env python3
"""Fetch real NIST Randomness Beacon v2.0 pulses (chain 2) for Test 3."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path
from typing import Any

import requests


BASE_URL = "https://beacon.nist.gov/beacon/2.0"


def fetch_pulse(session: requests.Session, chain: int, index: int, retries: int = 8) -> dict[str, Any]:
    url = f"{BASE_URL}/chain/{chain}/pulse/{index}"
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            resp = session.get(url, timeout=15)
            if resp.status_code == 429:
                wait_s = min(1.0 * (1.8 ** attempt), 15.0)
                time.sleep(wait_s)
                continue
            resp.raise_for_status()
            payload = resp.json()["pulse"]
            return {
                "chainIndex": payload["chainIndex"],
                "pulseIndex": payload["pulseIndex"],
                "timeStamp": payload["timeStamp"],
                "localRandomValue": payload["localRandomValue"],
                "outputValue": payload["outputValue"],
                "statusCode": payload["statusCode"],
            }
        except Exception as exc:
            last_err = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch pulse {chain}/{index}: {last_err}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch consecutive NIST Beacon v2.0 pulses.")
    parser.add_argument("--count", type=int, default=1200, help="Number of consecutive pulses to fetch.")
    parser.add_argument("--workers", type=int, default=16, help="Concurrent HTTP workers.")
    parser.add_argument("--out", type=Path, required=True, help="Output JSON path.")
    args = parser.parse_args()

    session = requests.Session()
    session.headers.update({"User-Agent": "rpinho-physics-sim-tests/1.0"})

    last_resp = session.get(f"{BASE_URL}/pulse/last", timeout=20)
    last_resp.raise_for_status()
    last_pulse = last_resp.json()["pulse"]
    chain = int(last_pulse["chainIndex"])
    end_idx = int(last_pulse["pulseIndex"])
    start_idx = end_idx - args.count + 1
    indices = list(range(start_idx, end_idx + 1))

    print(f"Fetching {len(indices)} pulses from NIST Beacon chain {chain}: {start_idx}..{end_idx}")
    t0 = time.time()
    pulses: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(fetch_pulse, session, chain, idx): idx for idx in indices}
        for fut in concurrent.futures.as_completed(futures):
            pulses.append(fut.result())

    pulses.sort(key=lambda p: p["pulseIndex"])
    args.out.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "source": "NIST Randomness Beacon v2.0",
        "base_url": BASE_URL,
        "chainIndex": chain,
        "startPulseIndex": start_idx,
        "endPulseIndex": end_idx,
        "count": len(pulses),
        "firstTimeStamp": pulses[0]["timeStamp"],
        "lastTimeStamp": pulses[-1]["timeStamp"],
        "pulses": pulses,
    }
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    elapsed = time.time() - t0
    print(f"Saved {len(pulses)} pulses ({len(pulses) * 512} bits each for localRandomValue and outputValue) in {elapsed:.1f}s -> {args.out}")


if __name__ == "__main__":
    main()
