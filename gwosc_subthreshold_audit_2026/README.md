# LIGO GWOSC Open Strain Sub-Threshold Coincident Trigger & Glitch-Morphology Audit (O1-O3b)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25703081.svg)](https://doi.org/10.5281/zenodo.25703081)

![LIGO GWOSC Sub-Threshold Coincident Audit](assets/gwosc_subthreshold_audit_v1.png)

## Headline Finding

We audited all **22 H1+L1 open-strain marginal triggers** across the four official GWOSC marginal catalogs (`GWTC-1-marginal`, `GWTC-2.1-marginal`, `GWTC-3-marginal`, and `O3_IMBH_marginal`) alongside **2 positive controls** (`GW150914-v3`, `GW190521-v3`), using out-of-sample median-Welch PSD whitening, physical H1-L1 light-travel delays (`|dt| <= 10.01 ms`), and **200 unphysical time slides** (`|Delta| >= 100.59 ms`, strictly eroded support yielding `N_bg = 5,800-5,965` broadband and `5,998-6,018` IMBH-band matched `0.50 s` local background windows per event).

1. **Positive Controls Recovered Cleanly:** Both known events sit at the 200-slide empirical floor (`0` background exceedances) and pass every pre-specified coherent-candidate criterion:
   - `GW150914-v3` (O1 BBH): broadband `Z_veto = +69.31`, `p_emp = 1.68e-4` (`0 / 5,945`), `cc = 0.748`, `r_HL = -0.773`, `dt = +7.32 ms`, `asym = 2.2 dB`, fitted null mean-square `0.91`.
   - `GW190521-v3` (O3a short IMBH merger): broadband `Z_veto = +16.91` (`0 / 5,945`); IMBH-band (`30-150 Hz`, `80 ms`) `Z_veto = +35.13`, `p_emp = 1.67e-4` (`0 / 5,998`), `cc = 0.822`, `r_HL = -0.872`, `dt = +1.71 ms`, `asym = 3.0 dB`, fitted null mean-square `0.76`.
2. **Honest Null Across All 22 Marginal Triggers:** **0 / 22** marginal triggers survive **both** two-band Bonferroni correction (`p_bonf_44 < 0.05`) and our pre-specified coherent amplitude-consistency criterion (`asym_dB < 6.0`):
   - **Broadband (`30-350 Hz`, `150 ms`):** `0 / 22` survive (`min p_veto = 0.0422`, `min q_BH = 0.327`).
   - **IMBH-band (`30-150 Hz`, `80 ms`):** `170412-v1` reaches nominal single-trigger `p_veto = 0.00465` (`27 / 6,018`, `asym = 0.32 dB`) but fails two-band Bonferroni (`p_bonf_44 = 0.205`).
3. **Glitch Veto in Action (`200219_201407-v1`, `GWTC-3-marginal`):** A naive raw cross-correlation statistic `S_coh` fires at the 200-slide floor (`0 / 5,945` broadband, `0 / 5,998` IMBH-band). Our diagnostics expose a strong **H1-dominated transient** (`peak_abs_H = 14.81` vs. `peak_abs_L = 3.63`, Q-map correlation `r_Q = +0.072`, consistent with GWTC-3's report of nearby Hanford glitches and nonstationarity). The `cc` coherence weighting cleanly demotes it to background noise (`p_veto = 0.0802` broadband; `p_veto = 0.0255`, `p_bonf_44 = 1.0` IMBH-band).
4. **Sole Two-Band Time-Slide Outlier (`200114_020818-v1`, `O3_IMBH_marginal`) Fails Our Amplitude-Consistency Rule:** In the `30-150 Hz`, `80 ms` IMBH band, `200114_020818-v1` is the sole marginal trigger crossing the nominal 5% two-band Bonferroni threshold (`Z_veto = +5.48`, `2 / 5,998` exceedances, `p_veto = 5.00e-4`, `p_bonf_22 = 0.0110`, `p_bonf_44 = 0.0220`, `r_HL = -0.646`, `dt = +7.57 ms`, nominal local exposure `2 / 2,999 s = 2.10e4 yr^-1`). Crucially, it **fails our pre-specified `asym_dB < 6.0` coherent-candidate criterion** (`asym = 7.78 dB`, `peak_abs_L = 9.26` vs. `peak_abs_H = 3.58`, equal-amplitude null mean-square `2.91` vs. fitted `0.92`, broadband ridge slope `-255.6 Hz/s`) and is classified **`SINGLE_DET_DOMINATED`**. While amplitude asymmetry alone does not prove non-astrophysical origin (unfavorable H1 antenna pattern remains possible without injection calibration), this independently echoes the LVK O3 IMBH analysis (`LIGO-P2100025`), which notes a possible Livingston Tomte glitch and leaves astrophysical origin unconfirmed.

## Sample Selection (Complete Census, Zero Cherry-Picking)

We queried the official GWOSC API v2 (`https://gwosc.org/api/v2/`) across all four marginal catalogs (`GWTC-1-marginal`, `GWTC-2.1-marginal`, `GWTC-3-marginal`, `O3_IMBH_marginal`). Every unique trigger with both `H1` and `L1` 32-second 4096 Hz HDF5 open strain files was audited (`N = 22`). Five single-LIGO+Virgo marginal triggers (`200121_031748-v1`, `GW200105_162426-v2`, `GW191118_212859-v1`, `191225_215715-v1`, `190924_232654-v1`) lack H1 or L1 strain and are logged in `data/gwosc_manifest.json`. (`GWTC-4.0` O4a event-versions returned `0` 32 s event strain files on GWOSC API v2 at query time.)

## Method & Statistical Caveats

1. **Out-of-Sample PSD & Bandpass:** For each 32 s 4096 Hz HDF5 file, we verify finite strain and GWOSC `DQmask` data-present bits, exclude `[t_gps - 1.5 s, t_gps + 1.5 s]` and `1.0 s` file edges, estimate the one-sided PSD via `scipy.signal.welch(..., nperseg=8192, average='median')` averaged over left and right off-source segments, whiten in the frequency domain with a Tukey taper (`alpha = 0.08`), apply a zero-phase 4th-order Butterworth bandpass filter (`30-350 Hz` primary; `30-150 Hz` IMBH check), and normalize by the off-source robust standard deviation (`MAD / 0.67449`). Note: because FFT whitening and bidirectional `sosfiltfilt` operate on the full 32 s record, small filter-tail coupling to the off-source MAD exists (up to `0.26%` broadband and `0.58%` IMBH-band in independent tapered-gating checks).
2. **Coherent Statistics (`|dt| <= 10.01 ms` at 4096 Hz; `|dt| <= 9.77 ms` matched at 1024 Hz):** Using convention `dt = t_H - t_L` (`GW150914` recovers `+7.32 ms` broadband / `+7.57 ms` IMBH-band, matching the published `+6.9 (+0.5/-0.4) ms` L1-first arrival), we compute `X_HL(t0, dt) = sum w_H(t) w_L(t - dt)`, `cc = |2 X_HL| / (E_H + E_L)`, `S_coh = max |X_HL|`, and `S_veto = max (|X_HL| * cc)` over `[t_gps - 0.25 s, t_gps + 0.25 s]` (`0.50 s`).
3. **200 Unphysical Time Slides (Eroded Support & Non-Independence Caveat):** After anti-aliased 4x downsampling (`4096 -> 1024 Hz`, Nyquist `512 Hz > 350 Hz`), we shift `L1` relative to `H1` by 200 shifts (`|Delta| >= 100.59 ms` up to `10.0 s`; note `audit_results.json` metadata retains the nominal `100.0 ms` config label), masking `[t_gps - 1.5 s, t_gps + 1.5 s]`, `2.5 s` file edges, and `np.roll` wrap-around boundaries, and requiring the discrete integration + lag support (`half_w + max_lag`) of every `0.50 s` background window to lie inside the discrete valid mask (discrete index rounding allows sub-sample `<= 0.391 ms` boundary overlap on 160 windows/band; independent removal of all 358 boundary-touching windows preserves the exact headline conclusion). Because all 200 slides reuse the same 32 s records (Was et al. 2010, `arXiv:0906.2120`) and catalog triggers are preselected on the same data, `N_bg` and `p_emp = (1 + N_exceed) / (1 + N_bg)` represent a **local quasi-independent empirical background calibration**, not independent livetime or exact unconditional Poisson FAR, and `Z_veto` is a standardized empirical score rather than a Gaussian detection significance.
4. **Glitch-Morphology Diagnostics:** At 4096 Hz optimal `(t0, dt)`, we report amplitude-fitted and equal-amplitude null-stream mean-square energies (`chi2_null_opt`, `chi2_null_eq`, descriptive diagnostics rather than formal chi-squared variates), H1/L1 energy asymmetry `asym_dB = |10 log10(E_H / E_L)|`, 4-band spectral L2 mismatch, and constant-Q (`Q = 8`) spectrogram correlation `r_Q` and ridge slope `df/dt`.

## Summary Table (Positive Controls + Highlighted Marginal Triggers)

| Event | Catalog / Role | Band | `Z_veto` | `p_emp (S_veto)` | `p_bonf_44` | `p_raw (S_coh)` | `cc` | `r_HL` | `dt (ms)` | `asym (dB)` | Classifier Verdict |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `GW150914-v3` | Positive Control (O1) | 30-350 Hz | +69.31 | 0.00017 (0/5945) | - | 0.00017 | 0.748 | -0.773 | +7.32 | 2.2 | `COHERENT_CANDIDATE` |
| `GW190521-v3` | Positive Control (O3a) | 30-150 Hz | +35.13 | 0.00017 (0/5998) | - | 0.00017 | 0.822 | -0.872 | +1.71 | 3.0 | `COHERENT_CANDIDATE` |
| `200114_020818-v1` | `O3_IMBH_marginal` | 30-150 Hz | +5.48 | 0.00050 (2/5998) | 0.022 | 0.00017 | 0.452 | -0.646 | +7.57 | 7.8 | `SINGLE_DET_DOMINATED` |
| `200219_201407-v1` | `GWTC-3-marginal` | 30-350 Hz | +1.51 | 0.08022 (476/5945) | 1.000 | 0.00017 | 0.256 | -0.287 | -9.03 | 4.2 | `BACKGROUND_CONSISTENT_NOISE` (H1 vetoed) |
| `170412-v1` | `GWTC-1-marginal` | 30-150 Hz | +3.55 | 0.00465 (27/6018) | 0.205 | 0.00964 | 0.747 | +0.748 | -4.15 | 0.3 | `COHERENT_CANDIDATE` (pre-Bonf.; fails `p_44`) |
| `161217-v1` | `GWTC-1-marginal` | 30-350 Hz | +2.01 | 0.04221 (250/5945) | 1.000 | 0.03969 | 0.360 | +0.366 | -0.73 | 1.6 | `BACKGROUND_CONSISTENT_NOISE` |
| Remaining 18 triggers | O1-O3b marginal | Broadband / IMBH | <= 1.44 / <= 2.01 | >= 0.0878 / >= 0.0414 | 1.000 | >= 0.0747 / >= 0.00233 | <= 0.397 / <= 0.726 | - | - | - | `BACKGROUND_CONSISTENT_NOISE` (`191223_014159` `SINGLE_DET_DOMINATED` in IMBH at 6.51 dB) |

Full per-event machine-readable results for all 24 events are in `results/audit_results.json` and `results/imbh_band_check.json`.

## Reproducibility

```bash
python3 download_gwosc_strain.py   # Downloads all 48 official GWOSC 32s 4kHz HDF5 files + SHA-256 manifest
python3 run_audit.py               # Primary broadband audit (30-350 Hz, W=150 ms, 200 eroded time slides)
python3 run_imbh_band_check.py     # Secondary IMBH short-burst audit (30-150 Hz, W=80 ms, 200 eroded time slides)
python3 make_figure.py             # Renders raw 4-panel Q-transform + time-slide figure
ffmpeg -y -i assets/gwosc_subthreshold_audit_v1_raw.png -vf "palettegen=max_colors=256:stats_mode=full" /tmp/pal.png
ffmpeg -y -i assets/gwosc_subthreshold_audit_v1_raw.png -i /tmp/pal.png -lavfi "paletteuse=dither=none" assets/gwosc_subthreshold_audit_v1.png
```

## AI Disclosure & Independent Cross-Lab Refereeing

This study was executed with AI assistance under Ricardo Pinho's open-science harness, with independent cross-lab adversarial red-teaming by `GPT-6.3 Astra` (`codex exec`) and `Claude Opus 5.6` (`claude -p`). Round-1 red-teaming by `GPT-6.3 Astra` caught a window-support boundary leak in the initial time-slide mask, an unapplied 6 dB asymmetry rule in the secondary script, and 2-band look-elsewhere + README summary-range discrepancies; all were fixed in code and re-verified in Round 2. See `REFEREE_REPORT.md` for full referee verdicts.

## License

Code and documentation: MIT / CC-BY-4.0. Strain data: LIGO/Virgo/KAGRA Gravitational Wave Open Science Center (GWOSC), public open data.
