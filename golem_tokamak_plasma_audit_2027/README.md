# GOLEM Tokamak Fusion Plasma Audit (2027)

Empirical audit of **1,130 real fusion plasma discharges** (`#54649`-`#55791`, 73 experimental sessions) and **240 1-MHz discharge waveforms** (`Ip`, `U_loop`, `Bt`) pulled directly from CTU Prague's open [GOLEM Tokamak Shot API](http://golem.fjfi.cvut.cz/shots/0/).

![GOLEM Tokamak Plasma Audit](figures/golem_tokamak_plasma_audit_v2.png)

## Headline Findings

1. **Tokamak Breakdown Boundary vs. Wall-Conditioning Hysteresis (`N = 1,113` real shots; `1,013` H2):**
   - Pre-shot hardware controls (`U_Bt`, `U_CD`, `p_pre`, trigger delay `t_CD - t_Bt`, gas species, stabilization switches) govern out-of-session breakdown predictability (**5-fold session-grouped CV ROC-AUC = 0.825** RF / **0.815** HGB).
   - Adding 10 causal inter-shot history and base-vacuum features adds **zero global ROC-AUC lift** (`Delta AUC = -0.0003`, 95% session-bootstrap CI `[-0.040, +0.037]`, `p = 0.961`). Naive `3.0x` post-failure clustering (`20.0%` vs. `6.6%`) is largely explained by operator sweeps near the empirical breakdown edge (`10-20 mPa` sweet spot: `93%-97%` ignition; high-pressure low-voltage edge: `40%-67%` ignition).
2. **Real-Time Causal Quench Warning (`1.0 ms` and `2.0 ms` Ahead):**
   - Independent red-team auditing (`gpt-6.3-astra`) revealed that `97/240` catalog waveforms were right-censored or carried post-quench offset (`>= 0.50 kA` tail current) and that GOLEM's catalog plasma detector changed across eras.
   - Using a **single uniform causal waveform detector** (`Ip >= 0.40 kA` onset; `Ip < 0.25 kA` physical termination), strictly causal bin-end timestamps, and unseen future sessions (`N = 127` non-censored shots across `40` sessions):
     - **1.0 ms ahead (`36` future test shots / `12` sessions):** **ROC-AUC = 0.960** (`AP = 0.732`; 5-fold session CV `0.969`), beating the voltage-aware **Capacitor + Clock** baseline (`0.823`) by **`+0.137` AUC** (`95%` session-bootstrap CI `[+0.030, +0.224]`, `p = 0.0025`).
     - **Strict `[1.0, 3.0 ms]` shot alarm (train-calibrated 5% frame FAR -> 2.0% test FAR):** **27/36 (`75.0%`) timely alarms** (median lead **1.85 ms**), **3/36 (`8.3%`) premature**, **5/36 (`13.9%`) late**, **1/36 (`2.8%`) missed**.
     - **2.0 ms ahead (`43` future test shots / `12` sessions):** **ROC-AUC = 0.916** (`5-fold CV = 0.955`) vs. `0.822` Capacitor + Clock (`+0.094`, `p = 0.285`), `39.5%` timely alarms in `[2.0, 4.0 ms]`.
     - **Honest HF-RMS ablation:** On clean non-censored terminations, slow magnetics alone already reach `0.953` AUC at `1.0 ms`; adding sub-50 us detrended fluctuation RMS adds `+0.006` (`p = 0.53`).

## Repository Contents

- [REPORT.md](REPORT.md): Full technical report, tables, physics definitions, and mandatory caveats.
- [redteam/gpt63_astra_referee.md](redteam/gpt63_astra_referee.md): Independent `gpt-6.3-astra` red-team referee report whose P0/P1 findings drove the v2 causal pipeline.
- [scripts/fetch_golem_catalog.py](scripts/fetch_golem_catalog.py): Polite multi-threaded fetcher for 1,143 GOLEM shot pages (`#54649`-`#55791`).
- [scripts/fetch_golem_waveforms.py](scripts/fetch_golem_waveforms.py): 1-MHz waveform downloader and 50 us bin + detrended RMS aggregator (`240` shots).
- [scripts/analyze_breakdown_hysteresis.py](scripts/analyze_breakdown_hysteresis.py): Breakdown operating boundary, session-grouped CV, and hysteresis audit.
- [scripts/analyze_disruption_prediction.py](scripts/analyze_disruption_prediction.py): Uniform causal 1-2 ms quench prediction benchmark with session-clustered bootstrap and strict shot-alarm scoring.
- [scripts/make_figure.py](scripts/make_figure.py): Generates `figures/golem_tokamak_plasma_audit_v2.png` (`2400x1800` `pal256`).
