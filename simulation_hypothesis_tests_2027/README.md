# Empirical Tests of Three Simulation-Inspired Physical Signatures

Three reproducible, hard-data searches for concrete physical signatures often motivated by the Simulation Hypothesis, using real public cosmic-ray, pulsar-timing, and randomness-beacon archives, independently red-teamed (`REFEREE_REPORT.md`).

![Empirical Tests of Three Simulation-Inspired Physical Signatures](figures/simulation_hypothesis_tests_v1.png)

## Summary of Findings

| # | Public Dataset | Specified Signature Tested | Headline Result |
|---|---|---|---|
| **1** | **Pierre Auger Observatory Release 3** (1,661 unique vertical / 2,108 combined $E \ge 10\text{ EeV}$ showers) | Phenomenological $\ell = 4$ cubic-lattice angular modulation across 1,000 $SO(3)$ orientations | **Null.** $p_{\text{LEE}} = 0.942$ (vert) / $0.830$ (comb). $\text{CL}_s$ 95% limit: $\epsilon \le 0.403$ (peak-to-valley contrast $\le 26.9\%$), expected median $\epsilon \le 0.401$, 90% discovery power $\epsilon = 0.545$. |
| **2** | **NANOGrav 15-Year Data Set v2.1.0** (68 millisecond pulsars, 20,235 epoch-averaged rows, 2004-2020) | Periodic modulo-$\Delta t$ timing-residual combs & simultaneous cross-pulsar monopolar glitches | **No established common clock signal.** Half-span diff comb $p_{\text{LEE}} = 0.766$; direct comb $p_{\text{2-comb}} = 0.0697$ (99.55% `B1937+21`); 1-day/7-day glitches $p = 0.125 / 0.265$ (71% `J1713+0747`). |
| **3** | **NIST Randomness Beacon v2.0** (1,024 chain-2 pulses, 524,288 bits per field) | 18-test NIST SP 800-22 subset + 5 lossless compressors vs 500 OS CSPRNG nulls & 3 weak-PRNG controls | **No rejection at Bonferroni $\alpha = 0.05$.** `localRandomValue` $p_{\text{Bonf}} = 1.00$ (i.i.d. Bernoulli 95% $|\text{bias}| \le 0.001715$); `outputValue` $p_{\text{Bonf}} = 0.551$; all 3 weak-PRNG positive controls rejected ($p_{\text{Bonf}} \le 1.74 \times 10^{-49}$). |

## Scope and Limitations

- **Scope.** We tested three specified observational signatures. The unrestricted Simulation Hypothesis supplies no unique prediction for these statistics. A null result cannot rule out simulation or assign it a probability. A positive result would also require investigation of conventional physical, instrumental, and statistical explanations.
- **Cosmic rays.** We searched for a phenomenological $\ell = 4$ cubic modulation of arrival directions in the [Pierre Auger Release 3 public 10% sample](https://opendata.auger.org/data.php). The analysis uses partial sky coverage and a geometric exposure model and does not have the full Observatory exposure. The scan accounts for a finite orientation bank within each sample. We distinguish the modified frequentist $\text{CL}_s$ limit from the expected median limit and the amplitude needed for 90% detection power at a 5% false-alarm rate. Any limit depends on the injected sky, orientation, sign, and exposure assumptions.
- **Lattice physics.** A cubic discretization can produce directional effects near a model-dependent high-energy cutoff in its rest frame. Our energy-independent template is one possible signature. Proton photopion losses on the cosmic microwave background contribute to GZK suppression, and heavy nuclei can photodisintegrate on background light and generally undergo larger magnetic deflections at fixed energy because their rigidity $E/Z$ is lower. Source distributions, acceleration limits, composition, and magnetic transport can reshape or obscure an angular pattern. We derive no lattice spacing bound; such a conversion requires a specified lattice action, dispersion relation, preferred frame, and a quantitative prediction for the detected energy- and species-dependent anisotropy.
- **Pulsar timing.** We analyze epoch-averaged post-fit residuals. An underlying grid in physical time need not survive time conversion, fitting, averaging, or noise subtraction as a comb in these residuals. Independent uniform rounding errors average down as $\Delta t / \sqrt{12 N_{\text{eff}}}$, while a common error can survive. `J1909-3744`'s 66.36 ns whitened RMS does not exclude ticks above 229.9 ns. Toy recovery on post-fit residuals gives no universal clock-rate exclusion. The direct-comb $p = 0.0348$ (200 surrogates) includes the spacing scan alone, rises to $0.0697$ for two combs by Bonferroni, depends on a row-index red-noise surrogate null, and is dominated by `B1937+21`. Both binned glitch peaks are dominated by `J1713+0747`. We find no established common clock signal.
- **Randomness Beacon.** We examined 1,024 indexed pulses, with 524,288 bits in each of two related fields. The local value is conditioned RNG output; the chained output undergoes further SHA3-512 processing. Neither gives access to raw quantum photodetector counts or establishes the physical entropy sources active during this interval. No diagnostic crossed the specified per-stream familywise rejection threshold (calibrated with 500 OS CSPRNG null draws). These finite tests cannot certify randomness, exclude deterministic generation, or constrain generic simulations. Any bit-bias interval assumes an i.i.d. Bernoulli sampling model.

## Files

- [`REPORT.md`](./REPORT.md): Full technical report, tables, and methodology.
- [`REFEREE_REPORT.md`](./REFEREE_REPORT.md): Independent adversarial red-team audit (GPT-6.3 Astra).
- [`src/test1_auger_lattice.py`](./src/test1_auger_lattice.py): Pierre Auger deduplicated $\ell = 4$ cubic-harmonic scan and $\text{CL}_s$ injection-recovery.
- [`src/test2_nanograv_clock.py`](./src/test2_nanograv_clock.py): NANOGrav 15-year comb, red-noise surrogate calibration, and leave-one-out glitch audit.
- [`src/fetch_nist_beacon.py`](./src/fetch_nist_beacon.py) & [`src/test3_nist_qrng.py`](./src/test3_nist_qrng.py): NIST Beacon v2.0 fetcher and 18-diagnostic randomness + compressibility audit.
- [`src/make_figure.py`](./src/make_figure.py): Generates the 2400x1800 Warm Editorial summary figure from `results/*.json`.
- `results/test{1,2,3}_*.json`: Machine-readable verified outputs.
