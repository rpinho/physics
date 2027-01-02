# Real Fusion Plasma Physics on the GOLEM Tokamak: Empirical Breakdown Boundary, Inter-Shot Hysteresis, and 1-2 ms Causal Quench Prediction

**Instrument:** CTU Prague GOLEM Tokamak Open HTTP Shot API (`http://golem.fjfi.cvut.cz/shots/<shot_no>/`)
**Dataset:** 1,130 consecutive real tokamak discharges (`#54649`-`#55791`, 73 experimental sessions, Nov 2 - Dec 21, 2026) plus 240 full 1-MHz plasma waveform records (`Ip.csv`, `U_loop.csv`, `Bt.csv`)
**Independent Red-Team Referee:** `gpt-6.3-astra` (high reasoning effort; full audit in [redteam/gpt63_astra_referee.md](redteam/gpt63_astra_referee.md))

![GOLEM Tokamak Plasma Audit](figures/golem_tokamak_plasma_audit_v2.png)

---

## 1. Executive Summary

We queried live historical fusion discharge data directly from CTU Prague's GOLEM Tokamak (`R_0 = 0.40 m`, `a = 0.085 m`) without accounts or synthetic simulations, assembling **1,130 real discharges** across **73 sessions** (`1,113` with complete pre-shot controls and plasma detection flags: `1,023` plasma ignitions, `90` breakdown failures) and **240 chronological 1-MHz waveform records** (`Ip`, `U_loop`, `Bt`, binned to 50 us with sub-50 us detrended fluctuation RMS envelopes).

Two empirical questions were tested under strict session-grouped and chronological train/test splits:

1. **Tokamak Breakdown Boundary vs. Wall-Conditioning Memory / Inter-Shot Hysteresis (`N = 1,113` shots; `1,013` Hydrogen):**
   - **Empirical operating boundary:** Hydrogen discharges exhibit a sharp two-sided breakdown window in `(p_pre, U_CD)` space: low-pressure cutoff (`p <= 5 mPa`, `0%-25%` ignition), a `10-20 mPa` operating sweet spot (`93%-97%` ignition; median plasma duration up to `45.9 ms`), and a high-pressure collisional edge (`p > 20 mPa` at `U_CD = 350-450 V`, dropping to `40%-67%` ignition until `U_CD > 450 V` restores `100%` ignition across `127/127` shots). Trigger synchronization (`t_CD - t_Bt`) is the single strongest univariate breakdown discriminator (`200 us` median on ignitions vs. `426 us` on failures, Mann-Whitney `p = 3.19e-6`).
   - **Controls dominate global breakdown predictability; wall-conditioning hysteresis is not a primary global driver:** Out-of-session 5-fold `GroupKFold` ROC-AUC reaches **0.825** (Random Forest) and **0.815** (HistGradientBoosting) using pre-shot controls alone. Adding 10 causal inter-shot history and base-vacuum features yields **zero global ROC-AUC lift**: RF `Delta AUC = -0.0003` (`95%` session-cluster bootstrap CI `[-0.040, +0.037]`, `p = 0.961`), HGB `Delta AUC = -0.0018` (`[-0.038, +0.029]`, `p = 0.896`), Logistic Regression `Delta AUC = +0.011` (`[-0.022, +0.056]`, `p = 0.583`).
   - **Why naive failure clustering misleads:** Unadjusted failure rates jump `3.0x` after a failed shot (`20.0%` vs. `6.6%`). Much of this reflects operator parameter sweeps near the breakdown boundary. In pooled exact rounded `(U_Bt_req, U_CD_req, p_req)` Hydrogen strata (`33` strata), failure remains `13.0%` (`6/46`) after a failure vs. `4.5%` (`17/376`) after plasma (`OR = 3.17`, nominal Fisher `p = 0.029`), but restricting to within-session matched strata leaves small counts (`5/31` vs. `7/80` across 13 sessions), so history effects remain statistically uncertain and cannot by themselves establish causal wall conditioning.

2. **Real-Time Early Plasma Termination / Quench Warning (`1.0 ms` and `2.0 ms` Ahead):**
   - Following our `gpt-6.3-astra` red-team audit, we uncovered a critical instrumentation finding: GOLEM's catalog `DetectPlasma.ipynb` threshold changed between `#54656` (`100 A`) and `#55634` (`400 A`), and **97 of 240** recorded waveforms were right-censored or had post-quench baseline offset (`>= 0.50 kA` tail current at record end, including shots still burning at `8-11 kA` when the oscilloscope window closed).
   - Enforcing a **single uniform causal waveform detector** (`Ip >= 0.40 kA` for `0.20 ms` onset; `Ip < 0.25 kA` for `0.50 ms` physical termination after peak `>= 1.0 kA`), excluding right-censored records, shifting timestamps to **bin-end** (`+25 us`, zero lookahead), and evaluating strictly on **unseen future chronological sessions** (`N = 127` clean shots across `40` sessions at `1.0 ms`; `122` shots / `37` sessions at `2.0 ms`):
     - **1.0 ms horizon (`36` held-out future shots across `12` sessions):** Real-time magnetics + fluctuation RMS achieve **ROC-AUC = 0.960** (`AP = 0.732`; 5-fold session CV `0.969`; linear LogReg `0.953`), decisively beating both the **Clock-Only** baseline (`0.716`, `Delta = +0.244`, 95% session-bootstrap CI `[+0.082, +0.342]`, `p = 0.0005`) and the **Voltage-Aware Capacitor + Clock** baseline (`0.823`, `Delta = +0.137`, CI `[+0.030, +0.224]`, `p = 0.0025`).
     - **Strict single-window `[1.0, 3.0 ms]` shot-level alarm (train-calibrated 5% frame FAR -> 2.0% test frame FAR):** **27/36 (`75.0%`) timely alarms** with median lead time **1.85 ms**, only **3/36 (`8.3%`) premature alarms**, **5/36 (`13.9%`) late**, and **1/36 (`2.8%`) missed**.
     - **2.0 ms horizon (`43` held-out future shots across `12` sessions):** Magnetics + fluctuation RMS achieve **ROC-AUC = 0.916** (`AP = 0.521`; 5-fold session CV `0.955`; linear LogReg `0.932`) vs. `0.822` for Capacitor + Clock (`Delta = +0.094`, CI `[-0.067, +0.184]`, `p = 0.285`), with **17/43 (`39.5%`) timely alarms** in `[2.0, 4.0 ms]` (median lead `2.90 ms`) and `15/43` (`34.9%`) premature.
     - **Honest ablation on sub-50 us detrended fluctuation RMS:** On clean non-censored terminations, slow magnetics alone (`I_p`, `dI_p/dt`, `d^2I_p/dt^2`, `U_loop`, `B_t`, apparent impedance `Z_app = U_loop / |I_p|`, apparent EM power `U_loop * I_p`, circular `q_a = 90.31 B_t / I_p`) already achieve `0.953` AUC at `1.0 ms` and `0.918` at `2.0 ms`. Adding sub-50 us detrended RMS adds `+0.006` AUC at `1.0 ms` (`[-0.005, +0.018]`, `p = 0.53`) and `-0.002` at `2.0 ms` (`p = 0.90`). The larger `+0.021` HF-RMS lift seen in v1 before censoring cleanup was largely an artifact of mixing censored and detector-era-shifted traces.

---

## 2. Data Acquisition & Quality Control

| Stage | Script | Output | Exact Counts |
| :--- | :--- | :--- | :--- |
| Catalog Metadata | `scripts/fetch_golem_catalog.py` | `data/golem_shots_54649_55791.csv` | `1,143` queried (`#54649`-`#55791`), `1,130` HTTP 200 (`mode=real`), `13` HTTP 404, `0` errors; `1,113` complete breakdown records across `73` sessions (`1,013` H2, `54` D2, `36` He) |
| 1-MHz Waveforms | `scripts/fetch_golem_waveforms.py` | `data/golem_waveforms_20khz.npz` | `240/240` chronological plasma discharges (`#54656`-`#55791`), `0` errors; 1-MHz `Ip.csv`, `U_loop.csv`, `Bt.csv` aggregated to 50 us (20 kHz) mean + linear-detrended residual RMS |
| Uniform Causal QC | `scripts/analyze_disruption_prediction.py` | `results/disruption_prediction_results.json` | `97` right-censored / residual-offset waveforms excluded (`tail_med >= 0.50 kA` or never `< 0.25 kA`); `127` clean physically terminated shots (`40` sessions) at `1.0 ms`; `122` shots (`37` sessions) at `2.0 ms` |

---

## 3. Physics Findings & Quantitative Tables

### 3.1 Empirical Hydrogen Breakdown Operating Window (`n = 1,013`)

In a tokamak, Townsend avalanche gain is governed by the toroidal electric field `E_phi ~ U_loop / (2 * pi * R_0)` integrated along magnetic field lines of effective connection length `L_eff` set by toroidal field `B_t`, stray error fields, and trigger timing, rather than a simple parallel-plate Paschen gap. Nevertheless, GOLEM's empirical `(p_pre, U_CD)` operating map clearly exhibits both low-pressure and high-pressure breakdown edges:

| Pre-discharge `p_pre` (mPa) | `U_CD` Bank (V) | Shots `n` | Ignition Rate | Median Duration (ms) | Median `I_p,max` (kA) |
| :--- | :--- | ---: | ---: | ---: | ---: |
| `(0, 5]` | `(0, 350]` | 3 | 0.0% | 0.0 | 0.0 |
| `(0, 5]` | `(450, 550]` | 4 | 25.0% | 2.9 | 1.7 |
| `(5, 10]` | `(0, 350]` | 40 | 60.0% | 27.7 | 8.0 |
| `(5, 10]` | `(350, 450]` | 227 | 97.4% | 21.3 | 8.4 |
| `(10, 15]` | `(0, 350]` | 207 | 93.2% | 45.9 | 8.4 |
| `(10, 15]` | `(350, 450]` | 163 | 96.9% | 24.2 | 9.1 |
| `(15, 20]` | `(0, 350]` | 84 | 92.9% | 41.2 | 7.6 |
| `(20, 30]` | `(350, 450]` | 18 | 66.7% | 23.5 | 8.7 |
| `(20, 30]` | `(450, 550]` | 85 | 100.0% | 19.2 | 8.4 |
| `(30, 60]` | `(350, 450]` | 5 | 40.0% | 20.4 | 7.9 |
| `(30, 60]` | `(450, 550]` | 42 | 100.0% | 18.9 | 8.5 |

### 3.2 Controls vs. Inter-Shot History (5-Fold Session-Grouped CV, `N = 1,113`)

| Model | Controls-Only AUC | History-Only AUC | Controls + History AUC | `Delta AUC` (95% Session-Bootstrap CI) | Two-Sided `p` |
| :--- | ---: | ---: | ---: | :--- | ---: |
| Random Forest | 0.825 | 0.692 | 0.824 | `-0.0003 [-0.040, +0.037]` | 0.961 |
| HistGradientBoosting | 0.815 | 0.622 | 0.813 | `-0.0018 [-0.038, +0.029]` | 0.896 |
| Logistic Regression | 0.776 | 0.686 | 0.787 | `+0.0110 [-0.022, +0.056]` | 0.583 |

In the strict chronological split (`70%` earliest sessions train, `30%` latest sessions test; `356` test shots containing only `13` failures across `5` of `22` future sessions), HistGradientBoosting history increment is `-0.071` (`[-0.155, +0.066]`), confirming that inter-shot history does not improve out-of-session breakdown discrimination over pre-shot hardware controls.

### 3.3 Causal Early Quench / Termination Prediction (Strictly Held-Out Future Sessions)

All models use strictly causal bin-end timestamps, uniform waveform onset/termination bounds, zero right-censored traces, `early_stopping=False` (preventing internal within-shot frame mixing), and whole-session clustered paired bootstrap (2,000 draws).

| Horizon | Test Shots / Sessions | Clock-Only AUC (AP) | Cap + Clock AUC (AP) | Slow Magnetics AUC (AP) | Mag + HF RMS AUC (AP) | `Delta(Phys - Cap+Clk)` [95% CI, `p`] | Strict `[h, h+2 ms]` Timely / Premature / Late / Missed |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- | :--- |
| **1.0 ms** | 36 / 12 | 0.716 (0.239) | 0.823 (0.454) | 0.953 (0.719) | **0.960 (0.732)** | `+0.137 [+0.030, +0.224], p=0.0025` | **27 (75.0%)** / 3 (8.3%) / 5 (13.9%) / 1 (2.8%), med lead `1.85 ms` |
| **2.0 ms** | 43 / 12 | 0.743 (0.247) | 0.822 (0.361) | 0.918 (0.558) | **0.916 (0.521)** | `+0.094 [-0.067, +0.184], p=0.285` | **17 (39.5%)** / 15 (34.9%) / 9 (20.9%) / 2 (4.7%), med lead `2.90 ms` |

Across 5-fold session-grouped CV on all non-censored waveforms, `Mag + HF RMS` reaches **0.969** (`AP = 0.779`) at `1.0 ms` and **0.955** (`AP = 0.677`) at `2.0 ms`.

---

## 4. Independent Red-Team Audit & Mandatory Caveats

Our independent `gpt-6.3-astra` referee (`redteam/gpt63_astra_referee.md`) returned `MAJOR_REVISION` on v1 and caught three P0 flaws that we resolved in v2:
1. **Detector-era drift and right-censoring:** Resolved by replacing GOLEM's era-dependent catalog `t_plasma_start`/`t_plasma_end` with one uniform causal waveform detector and excluding all 97 right-censored or residual-offset traces.
2. **Offline onset & 24.5 us bin-center lookahead:** Resolved by shifting all timestamps to bin-end (`+25 us`) and computing causal onset (`Ip >= 0.40 kA` for `0.20 ms`) strictly from past samples.
3. **Incompatible alarm windows:** Resolved by unifying the positive class and credited alarm window to `[h, h + 2.0 ms]` and scoring every test shot through physical termination into mutually exclusive Timely / Premature / Late / Missed outcomes.

**Remaining Physical & Methodological Caveats (preserved verbatim from referee guidance):**
- We predict GOLEM's catalog plasma flag (`b_plasma`) for breakdown, whose upstream detection rules changed across the Nov-Dec 2026 campaign, and physical current termination (`Ip < 0.25 kA`) on non-censored waveforms. The `(p_pre, U_CD)` map describes observed tokamak operation, not a parallel-plate Paschen curve; history effects remain uncertain and cannot establish causal wall conditioning.
- In a fixed-inductance approximation, `U_loop ~ R_p * I_p + L_p * dI_p/dt`, so `Z_app = U_loop / |I_p|` and `P_app = U_loop * I_p` mix resistive and inductive terms during current ramp and decay and should not be interpreted as pure Spitzer resistance or ohmic heating outside quasi-steady flat-top intervals.
- Sub-50 us linear-detrended residual RMS has no sharp 20 kHz cutoff and may include digitizer noise, pickup, or waveform curvature; attributing fluctuations to specific MHD tearing or kink modes requires multi-coil Mirnov coherence and phase analysis.
- Because GOLEM discharges naturally terminate as capacitor banks decay, all non-censored test shots end in termination; operational false-alarm rates on independently adjudicated non-disruptive flat-top shots and disruption-vs-routine-termination separation remain unmeasured here.

---

## 5. Reproducibility

```bash
uv venv .venv --python 3.12
uv pip install --python .venv/bin/python numpy scipy scikit-learn pandas matplotlib requests pillow
.venv/bin/python scripts/fetch_golem_catalog.py
.venv/bin/python scripts/fetch_golem_waveforms.py
.venv/bin/python scripts/analyze_breakdown_hysteresis.py
.venv/bin/python scripts/analyze_disruption_prediction.py
.venv/bin/python scripts/make_figure.py
```
