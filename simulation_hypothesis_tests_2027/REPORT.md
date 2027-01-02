# Empirical Tests of Three Simulation-Inspired Physical Signatures

## Executive Summary

We executed three independent, reproducible empirical tests on real public physics, astronomy, and randomness archives to search for concrete, falsifiable signatures often discussed in connection with the Simulation Hypothesis:

1. **Test 1 (Ultra-High-Energy Cosmic Rays, Pierre Auger Observatory Open Data Release 3):** Searched 1,661 unique vertical ($E \ge 10\text{ EeV}$) and 2,108 unique combined vertical+inclined ($E \ge 10\text{ EeV}$, covering 85% of the sky) arrival directions for an octahedral ($\ell = 4$) cubic-lattice angular modulation across a 1,000-orientation $SO(3)$ bank. **Result: Null.** Vertical primary $Q_4 = 3.57$ ($p_{\text{iso}} = 0.9367$, $p_{\text{dip}} = 0.9440$), $T_{\max} = 1.53$ ($p_{\text{LEE, iso}} = 0.9423$, $p_{\text{LEE, dip}} = 0.9525$). Combined $Q_4 = 4.95$ ($p_{\text{iso}} = 0.8364$), $T_{\max} = 1.86$ ($p_{\text{LEE, iso}} = 0.8304$). Independent Haar-orientation, symmetric $\pm\epsilon$ injection-recovery sets a modified frequentist **$\text{CL}_s$ 95% upper limit of $\epsilon \le 0.403$** (peak-to-valley flux contrast $\le 26.9\%$) on the combined sample (expected median limit $\epsilon \le 0.401$, 90% discovery power $\epsilon = 0.545$) and $\epsilon \le 0.431$ (peak-to-valley $\le 28.7\%$) on the vertical sample (expected median $\epsilon \le 0.470$, 90% discovery power $\epsilon = 0.639$).
2. **Test 2 (Millisecond Pulsars, NANOGrav 15-Year Data Set v2.1.0):** Searched 20,235 epoch-averaged post-fit timing residual rows across all 68 millisecond pulsars (2004-2020) for (a) a universal periodic modulo-$\Delta t$ timing-residual comb and (b) simultaneous cross-pulsar monopolar clock glitches. **Result: No established common clock signal.** On TZR-offset-invariant half-span differences ($r_{k+N/2} - r_k$, active band $[0.174, 6.024]\,\mu\text{s}$), $\max Z^2 = 21.19$ at $\Delta t = 5.4818\,\mu\text{s}$ ($p_{\text{LEE}} = 0.7662$ vs 200 Fourier-phase-randomized red-noise surrogates). On direct un-whitened residuals, $\max Z^2 = 122.33$ at $\Delta t = 2.0730\,\mu\text{s}$ gives $p_{\text{LEE}} = 0.0348$ ($p_{\text{Bonf, 2-comb}} = 0.0697$) and is **99.55% dominated by a single pulsar (`B1937+21`)**; removing `B1937+21` drops the full-scan maximum to $Z^2 = 13.88$. In simultaneous multi-pulsar bins, 1-day ($N = 821$ bins, $p_{\text{LEE}} = 0.1249$) and 7-day ($N = 373$ bins, $p_{\text{LEE}} = 0.2647$) peaks are both dominated by **`J1713+0747`** (71.9% and 71.0% of bin weight near its documented MJD 57510 chromatic event); removing `J1713+0747` collapses $|Z|$ from $9.39 \to 1.25$ and $8.99 \to 0.83$.
3. **Test 3 (NIST Randomness Beacon v2.0, Chain 2, Pulses 2088819-2089842):** Audited 1,024 consecutive pulses (524,288 bits = 65,536 bytes each) for both conditioned `localRandomValue` and SHA3-512 chained `outputValue` across 18 diagnostics (core NIST SP 800-22 subset with corrected $n/2$ DFT spectral slice, $M = 8,192$ block frequency, forward/reverse Cusum, byte $\chi^2$, lag-1..64 autocorrelation, adjacent-pulse XOR sum, and 5 lossless compressors calibrated against 500 OS CSPRNG null draws). **Result: No rejection at per-stream Bonferroni $\alpha = 0.05$.** Both `localRandomValue` ($\min p = 0.1417$, $p_{\text{Bonf}} = 1.00$, i.i.d. Bernoulli 95% Clopper-Pearson $|\text{bias}| \le 0.001715$) and `outputValue` ($\min p = 0.0306$ at lag 31, $p_{\text{Bonf}} = 0.5506$) are indistinguishable from `os.urandom` ($p_{\text{Bonf}} = 0.914$), whereas all three weak-PRNG positive controls (32-bit LCG low byte, subtle 1% Markov correlation $p_{\text{stay}} = 0.51$, and subtle 0.5% bit bias $p_1 = 0.505$) are decisively rejected ($p_{\text{Bonf}} \le 1.74 \times 10^{-49}$).

![Empirical Tests of Three Simulation-Inspired Physical Signatures](figures/simulation_hypothesis_tests_v1.png)

---

## Scope and Mandatory Methodological Caveats

Following independent adversarial refereeing (`REFEREE_REPORT.md`, GPT-6.3 Astra), all conclusions in this study are strictly bounded by the following physical and statistical scopes:

- **Scope.** We tested three specified observational signatures. The unrestricted Simulation Hypothesis supplies no unique prediction for these statistics. A null result cannot rule out simulation or assign it a probability. A positive result would also require investigation of conventional physical, instrumental, and statistical explanations.
- **Cosmic rays.** We searched for a phenomenological $\ell = 4$ cubic modulation of arrival directions in the [Pierre Auger Release 3 public 10% sample](https://opendata.auger.org/data.php). The analysis uses partial sky coverage and a geometric exposure model. It does not have the full Observatory exposure. The scan accounts for a finite orientation bank within each sample. An observed upper limit can be unusually tight after a downward fluctuation; we distinguish it from the modified frequentist $\text{CL}_s$ limit, the expected median limit, and the amplitude needed for 90% detection power at a 5% false-alarm rate. Any limit depends on the injected sky, orientation, sign, and exposure assumptions.
- **Lattice physics.** A cubic discretization can produce directional effects near a model-dependent high-energy cutoff in its rest frame (Beane, Davoudi & Savage 2014, *EPJA* 50:148). Our energy-independent template is one possible signature. Proton photopion losses on the cosmic microwave background contribute to GZK suppression. Heavy nuclei can photodisintegrate on background light and generally undergo larger magnetic deflections at fixed energy because their rigidity $E/Z$ is lower. Source distributions, acceleration limits, composition, and magnetic transport can reshape or obscure an angular pattern. **We derive no lattice spacing bound.** Such a conversion requires a specified lattice action, dispersion relation, preferred frame, and a quantitative prediction for the detected energy- and species-dependent anisotropy.
- **Pulsar timing.** We analyze epoch-averaged post-fit residuals. An underlying grid in physical time need not survive time conversion, fitting, averaging, or noise subtraction as a comb in these residuals. Independent uniform rounding errors average down as $\Delta t / \sqrt{12 N_{\text{eff}}}$, while a common error can survive. `J1909-3744`'s 66.36 ns epoch-averaged whitened RMS (across 830 averages with effective sub-band averaging factor $\approx 4.015\times$) **does not exclude ticks above 229.9 ns**. Toy recovery on post-fit residuals gives no universal clock-rate exclusion. The direct-comb $p = 0.0348$ (200 surrogates) includes the spacing scan alone, rises to $0.0697$ for two combs by Bonferroni, depends on a row-index red-noise surrogate null, and is 99.55% dominated by `B1937+21`. Both binned glitch peaks are dominated by `J1713+0747`. We find no established common clock signal.
- **Randomness Beacon.** We examined 1,024 indexed pulses, with 524,288 bits in each of two related fields. The `localRandomValue` field is conditioned RNG output; the `outputValue` field undergoes further SHA3-512 chaining. Neither gives access to raw quantum photodetector counts or establishes the physical entropy sources active during this interval. No diagnostic crossed the specified per-stream familywise rejection threshold (with 500 CSPRNG null draws providing empirical rank resolution $1/501 = 0.0020 < 0.05/18 = 0.00278$). These finite tests cannot certify randomness, exclude deterministic generation, or constrain generic simulations. Any bit-bias interval assumes an i.i.d. Bernoulli sampling model.

---

## Detailed Results

### Test 1: Pierre Auger Observatory UHECR $\ell = 4$ Cubic-Lattice Anisotropy

- **Data:** Pierre Auger Observatory Open Data Release 3 ([Zenodo 10.5281/zenodo.10488964](https://doi.org/10.5281/zenodo.10488964)), deduplicated by unique event `id` (20 repeated multi-eye fluorescence records removed from `dataSummarySD1500.csv`, leaving 22,731 unique vertical showers; 2,355 unique inclined showers in `dataSummaryInclined.csv`; 0 cross-catalog overlaps).
- **Exposure validation:** Exact analytic Sommers (2001) geometric exposure ($\lambda_0 = -35.2067^\circ$, $\theta_{\max} = 60^\circ$) validated against the 8,319 unique $E \ge 4\text{ EeV}$ vertical showers via KS test on $\sin\delta$: $D = 0.0070$, $p = 0.8024$.
- **Statistics:** 9-DOF exposed-moment Mahalanobis $Q_4 = N \mathbf{v}_4^T \mathbf{\Sigma}_4^{-1} \mathbf{v}_4$ and orientation-scanned $T_{\max} = \max_{\mathbf{R} \in \mathcal{G}_{1000}} |Z(\mathbf{R})|$ calibrated against 10,000 isotropic MC skies and 2,000 skies modulated by the published Auger $E \ge 8\text{ EeV}$ extragalactic dipole ($d = 6.5\%$ toward $(\alpha, \delta) = (100^\circ, -24^\circ)$).

| Sample (Unique Showers) | $N$ | $Q_4$ | $p_{Q_4}$ (Iso / Dip) | $T_{\max}$ | $p_{\text{LEE}}$ (Iso / Dip) | $\text{CL}_s$ 95% $\epsilon$ (Contrast) | Expected Med $\epsilon$ | 90% Power $\epsilon$ |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Vertical $E \ge 10\text{ EeV}$ (Primary) | 1,661 | 3.57 | 0.9367 / 0.9440 | 1.53 | 0.9423 / 0.9525 | $\le 0.431$ ($\le 28.7\%$) | $\le 0.470$ | 0.639 |
| Combined $E \ge 10\text{ EeV}$ (85% sky) | 2,108 | 4.95 | 0.8364 / 0.8226 | 1.86 | 0.8304 / 0.8206 | $\le 0.403$ ($\le 26.9\%$) | $\le 0.401$ | 0.545 |
| Vertical $E \ge 8\text{ EeV}$ | 2,454 | 8.64 | 0.4797 / 0.4878 | 2.22 | 0.6327 / 0.6307 | - | - | - |
| Vertical $E \ge 20\text{ EeV}$ | 366 | 4.76 | 0.8542 / 0.8496 | 1.64 | 0.9156 / 0.9060 | - | - | - |

### Test 2: NANOGrav 15-Year Millisecond Pulsar Timing Residuals

- **Data:** NANOGrav 15-Year Data Set v2.1.0 ([Zenodo 10.5281/zenodo.16051178](https://doi.org/10.5281/zenodo.16051178)), all 68 millisecond pulsars (`*_NG15yr_nb.avg.res`, 20,235 epoch-averaged rows; 23 pulsars with separate whitened red-noise columns and 45 four-column no-red-noise pulsars).

| Diagnostic | Active Band / Bins | Observed Statistic | Look-Elsewhere $p$ | Influence / Leave-One-Out Audit |
|---|---|---:|---:|---|
| 2A-1: Half-span diff comb ($r_{k+N/2}-r_k$) | $[0.174, 6.024]\,\mu\text{s}$ | $\max Z^2 = 21.19$ at $5.482\,\mu\text{s}$ | $p = 0.7662$ (200 surr.) | Below surrogate median ($33.1$) and 95% crit ($74.3$). |
| 2A-2: Direct un-whitened comb | $[0.120, 8.330]\,\mu\text{s}$ | $\max Z^2 = 122.33$ at $2.073\,\mu\text{s}$ | $p = 0.0348$ ($p_{\text{2-comb}} = 0.0697$) | `B1937+21` supplies **99.55%** of $w^2$; without it, full-scan $\max Z^2 = 13.88$. |
| 2C-1: 1-day multi-pulsar glitches ($\ge 5$ PSRs) | 821 bins | $\max |Z| = 9.39$ (MJD 57519) | $p = 0.1249$ (1,000 flips) | `J1713+0747` supplies **71.9%** weight; without it, $Z = -1.25$. |
| 2C-2: 7-day multi-pulsar glitches ($\ge 8$ PSRs) | 373 bins | $\max |Z| = 8.99$ (MJD 57512) | $p = 0.2647$ (1,000 flips) | `J1713+0747` supplies **71.0%** weight; without it, $Z = -0.83$. |

- **Toy post-fit residual comb recovery:** Injecting rounding on post-fit residuals before half-span differencing yields full-scan detection fractions of 5% ($0.25, 0.50\,\mu\text{s}$), 85% ($0.75\,\mu\text{s}$), and 100% ($1.00, 2.00, 3.50\,\mu\text{s}$). As noted in the caveats above, this is a toy post-fit sensitivity diagnostic rather than a universal physical clock-rate exclusion.
- **Epoch-averaged scatter summary (2B):** Lowest weighted whitened RMS is `J1909-3744` at `66.36 ns` across 830 epoch-averaged rows (each averaging 2 to 60 sub-band TOAs, effective weighted averaging factor $4.015\times$).

### Test 3: NIST Randomness Beacon v2.0 Randomness & Compressibility Audit

- **Data:** 1,024 consecutive chain-2 pulses (`2088819..2089842`, 524,288 bits = 65,536 bytes per field).
- **Calibration:** 18 tests per stream (core NIST SP 800-22 subset + byte $\chi^2$ + lag 1..64 autocorrelation + adjacent-pulse XOR + `zlib`, `bz2`, `lzma`, `zstd`, and exact `LZ76` on first 32,768 bits), with 500 OS CSPRNG null draws for lossless compression empirical ranks (minimum empirical $p = 1/501 = 0.0020$, allowing Bonferroni rejection at $\alpha = 0.05/18 = 0.00278$).

| Stream (524,288 bits) | Min Raw $p$ (Diagnostic) | Per-Stream $p_{\text{Bonf}}$ | `zlib` Size (Bytes) | `LZ76` (32k bits) | Outcome ($\alpha = 0.05$) |
|---|---:|---:|---:|---:|---|
| NIST `localRandomValue` (conditioned) | 0.1417 (`lz76_emp`) | 1.0000 | 65,562 | 1.01852 | No rejection |
| NIST `outputValue` (SHA3-512 chained) | 0.0306 (`autocorr_bonf64`, lag 31) | 0.5506 | 65,562 | 1.02036 | No rejection |
| OS CSPRNG Control (`os.urandom`) | 0.0508 (`byte_chi2`) | 0.9140 | 65,562 | 1.02173 | No rejection |
| Pos Ctrl A: Weak 32-bit LCG (low byte) | 0.0 (`spectral_dft` & all 5 comp.) | 0.0 | 585 | 0.09293 | **Rejected** |
| Pos Ctrl B: Subtle Markov ($p_{\text{stay}} = 0.51$) | $9.67 \times 10^{-51}$ (`runs`) | $1.74 \times 10^{-49}$ | 65,562 | 1.02402 | **Rejected** |
| Pos Ctrl C: Subtle Bit Bias ($p_1 = 0.505$) | $2.12 \times 10^{-14}$ (`monobit`) / 0 (`runs` prereq) | 0.0 | 65,562 | 1.01807 | **Rejected** |

- **Bit-bias interval (`localRandomValue`):** 262,333 ones out of 524,288 bits ($0.500360$). Under an i.i.d. Bernoulli($p$) model, the exact two-sided 95% Clopper-Pearson confidence interval is $[0.499006, 0.501715]$, corresponding to $|\text{bias}| \le 0.001715$.

---

## Reproducibility

All analysis scripts are zero-`assert` (`ast.Assert == 0`), accept configurable `--data-dir` / `--in-file` / `--out` CLI flags, and save complete JSON outputs in `results/`:

```bash
python3 src/test1_auger_lattice.py --data-dir <auger_dir> --out results/test1_auger_lattice.json
python3 src/test2_nanograv_clock.py --data-dir <nanograv_residuals_dir> --out results/test2_nanograv_clock.json
python3 src/fetch_nist_beacon.py --count 1024 --workers 4 --out <nist_json>
python3 src/test3_nist_qrng.py --in-file <nist_json> --out results/test3_nist_qrng.json
python3 src/make_figure.py
```

The independent adversarial referee audit is preserved verbatim in [`REFEREE_REPORT.md`](./REFEREE_REPORT.md). All P0 and P1 findings from that audit were implemented prior to generating the final numbers and figure above.
