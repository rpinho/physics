# GOLEM independent referee report

**Verdict: MAJOR_REVISION**

The waveforms rank proximity to a catalog endpoint well. The evidence does not establish real-time disruption warning or causal wall conditioning. I reproduced the chronological waveform AUCs and both alarm summaries from the saved data. Line references below use B for `analyze_breakdown_hysteresis.py`, D for `analyze_disruption_prediction.py` and W for `fetch_golem_waveforms.py`.

## P0 | Resolve before claiming operational warning

1. **The detector changed and some endpoints are censored.** The [54656 detector](http://golem.fjfi.cvut.cz/shots/54656/Diagnostics/PlasmaDetection/DetectPlasma.ipynb) checks early current against 100 A and adds 0.5 ms to the last selected derivative peak. The [55634 detector](http://golem.fjfi.cvut.cz/shots/55634/Diagnostics/PlasmaDetection/DetectPlasma.ipynb) requires peak current above 400 A and rise above 200 A/ms, searches for a final collapse and can substitute record end. Test shot 55634 ends at 38.999 ms with 11.37 kA in the last bin and no observed collapse. Both `b_plasma` and timing labels need a common definition across eras. Censor unobserved ends, adjudicate abnormal versus routine endings independently and rerun by detector era.

2. **Future information enters the evaluation and timing** (W45-116, D61-106). Full-shot duration, peak current and detected boundaries define 923 eligible shots. A chronological subsample of 240 leaves 238/226 after horizon cuts. Scoring stops at end minus horizon h, hiding late alarms. The later detector uses the eventual peak to locate onset, which anchors the clock, frame grid and running peak. Trailing statistics include the entire bin stamped at its mean, looking ahead about 24.5 µs. Four test frames per horizon fall below nominal lead at bin completion. Replace full-record unit heuristics with fixed units, verify all channel clocks and replay raw prefixes with causal onset, bin-end timestamps and latency. Check [upstream current reconstruction](http://golem.fjfi.cvut.cz/shots/55791/Diagnostics/BasicDiagnostics/StandardDAS.ipynb) for interpolation and adaptive integration effects.

3. **Three incompatible alarm windows** (D84-93, 217-279, 365-382). The training-only session-out-of-fold 95th percentile targets individual frames with lead > h+3 ms. The first consecutive pair triggers at its second frame. Credit extends to h+5, although positives stop at h+2. Six credited triggers per horizon even lie in the “safe” region.

| h | Test safe frames above threshold | Credited | First trigger in [h,h+2] | Extra credit | Premature (>h+5) | No trigger before cutoff |
|---|---:|---:|---:|---:|---:|---:|
| 1 ms | 415/7591 (5.47%) | 42/81 | 25/81 (30.9%) | 17 | 28/81 (34.6%) | 11 |
| 2 ms | 455/7282 (6.25%) | 41/76 | 20/76 (26.3%) | 21 | 21/76 (27.6%) | 14 |

Predefine one actionable window. Calibrate the whole trigger rule on earlier validation sessions and count early, timely, late and missed events through recording end. Measure false alarms on independently confirmed non-disruptive shots and per monitored time.

## P1 | Revise inference and physics

1. **Splits and uncertainty** (B35-95,127-275,385-449, D181-214,285-429). Chronological sessions are disjoint. Feature lists exclude current labels, time to end and terminal slope. Shifted history assumes earlier held-out results arrive before each prediction. GroupKFold can train on future sessions. Boosting's automatic internal validation mixes frames within training shots. Use forward session validation for stopping and calibration.

   B resamples sessions, D only shots. My paired bootstrap of whole test sessions (2,000 draws, seed 42) gives RMS gains in frame AUC of +0.0214 [0.0085, 0.0310] at 1 ms (16 sessions) and +0.0080 [−0.0160, 0.0235] at 2 ms (15 sessions). These 95% intervals condition on fitted scores. Bootstrap sign fractions do not justify p=0.

2. **Invalid null.** Circular shifts wrap a deterministic terminal block to arbitrary phases of nonstationary shots. The clock alone also yields 1/501 at both horizons under D411-424. Compare paired forward-session gains over clock plus controls, including trigger performance. The test-median peak negative current slope over [end−1.5,end+0.5] ms is noisy, post hoc and outcome-derived. Its two groups cannot validate fast disruptions versus soft decays.

3. **Weak hysteresis evidence** (B277-349). Only five of 22 future sessions contain the 13 failures. Boosting's chronological history increment is −0.071 [−0.155, 0.066]. The history bundle includes current base pressure. Pooling 33 rounded hydrogen command strata gives 6/46 versus 17/376, OR 3.17, nominal Fisher p=0.029. Pooling discards strata and ignores correlated transitions. Requiring both histories within session and key leaves 5/31 versus 7/80 across 13 sessions. Use stratified estimates with session uncertainty and account for adaptive retuning, timing and stabilization.

4. **Correct the physical quantities** (B109-116, D109-131). For [tokamak startup](https://bp-pub.pppl.gov/pub_report/2013/PPPL-4836.pdf), use approximately Eφ = Uloop/(2πR₀), pressure in Pa and avalanche gain governed by ∫α(E∥/p) ds along an effective connection length set by field errors and wall losses. A field line can traverse many turns. Bank voltage divided by mPa cannot identify a parallel-plate Paschen minimum. Preionization and burn-through also matter.

   In a fixed-inductance approximation Uloop ≈ RpIp + Lp dIp/dt. Evolving flux and coupling add terms. Uloop/|Ip| (V/kA = mΩ) and Uloop Ip (kW) mix resistive and inductive effects during decay. Avoid Spitzer resistance or pure heating claims outside [quasi-steady conditions](https://golem.fjfi.cvut.cz/wiki/Education/ExperimentMenu/1stLevelBasic/ElectronEnergyConfinementTime/Manual/docum.pdf). The circular estimate qa = 2πa²Bt/(μ₀R₀Ip) ≈ 90.31 Bt[T]/Ip[kA] is correct for 0.40/0.085 m. Fixed radius, displacement and numerical floors limit interpretation.

   Linear detrending in 50 µs bins gives residual RMS with no sharp 20 kHz cutoff. 500 kHz is nominal Nyquist. Check pickup, digitizer noise, aliasing and curvature using vacuum traces and spectra. Require [Mirnov coherence and phase](https://golem.fjfi.cvut.cz/wiki/Education/ExperimentMenu/ToBeCategorized/MagneticMeasurements/instructions/GOLEM_magnetic_instructions.pdf) for mode attribution.

## P2 | Reporting and hygiene

- All five Python scripts parse with zero `ast.Assert` nodes. No direct personal identifiers found in the four requested scripts or saved numeric and tabular results. A repository-wide zero-PII claim fails review because `make_figure.py:272-283` embeds a public account handle. Remove the watermark for anonymous release. Shot IDs and timestamps remain linkable.
- `make_figure.py:187-188` hard-codes a six-control OR 9.5 absent from the reviewed JSON. Generate annotations from verified outputs. B215-228 uses all labels for the null prevalence only. Use training-fold prevalence, call average precision AP and avoid calling clipped scores calibrated. Validate pre-trigger availability of final bank readings. Flag the ten retained same-session transitions across shot-number gaps.

## Exact caveats for REPORT.md

> We predict GOLEM's catalog plasma flag and proximity to its recorded endpoint. Detection rules changed during the study, and a recording can end while current is still flowing. The pressure and bank-voltage map describes observed operation. History effects remain uncertain and cannot establish wall conditioning.
>
> In selected shots, retrospective frame AUC was 0.923 at 1 ms and 0.912 at 2 ms. Onset timing used offline information. First alarms fell inside the labeled windows in 25/81 and 20/76 shots. The 5% target applies to training frames. Premature alarms affected 34.6% and 27.6% of test shots under the wider scoring rule. Median leads describe credited alarms only. Disruption sensitivity and false alarms on normal shots remain unmeasured.
>
> Detrended waveform RMS may include instrumental noise. Its incremental value at 2 ms is uncertain. Neither these features nor the post hoc current-slope groups identify an MHD mode or disruption mechanism.
