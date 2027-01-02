# Referee report on three empirical searches for simulation signatures

**Verdict**  MAJOR_REVISION

The strongest result is a null search for a specified angular pattern in a public cosmic-ray sample. The strongest apparent timing signal is almost entirely one pulsar. The strongest claimed timing exclusion disappears once the measurement process is specified. The Beacon tests describe two processed bit streams. None of the three experiments supplies a likelihood for the unrestricted Simulation Hypothesis.

I would consider a revision framed as three exploratory searches with explicit observation models. Withdraw the universal clock exclusions, the present headline lattice limits and the zero compressibility bound before circulation. Keep the observed statistics, including the nominally interesting ones, with their calibration limits.

## Scope and notation

I read all six files in full. References below use one-based lines in the reviewed snapshot.

| Key | Analysis | Key | Output |
|---|---|---|---|
| S1 | `src/test1_auger_lattice.py` | J1 | `results/test1_auger_lattice.json` |
| S2 | `src/test2_nanograv_clock.py` | J2 | `results/test2_nanograv_clock.json` |
| S3 | `src/test3_nist_qrng.py` | J3 | `results/test3_nist_qrng.json` |

I also checked the local input files referenced by the scripts, reran the primary sky statistics and a deduplicated analysis, reproduced the timing searches and surrogate count, reconstructed the J1909-3744 averages, and recomputed both Beacon streams' statistics and compression metrics. I did not reconstruct the original unsaved OS-random draws or authenticate every pulse. Additional calculations below are referee diagnostics. The source and result files remain the reference snapshot. Neither `REPORT.md` nor `README.md` was present at review. The last section supplies text for both.

**P0** findings block the stated conclusions. **P1** findings require analysis changes for publication. **P2** findings concern precision, labeling and reproducibility.

## P0 findings

### P0.1 The Auger analysis counts repeated observations of the same shower

S1 lines 210-229 discard identifiers and append every populated row. Lines 391-418 and 450-459 treat those rows as independent directions. In `summary/dataSummarySD1500.csv` lines 2285-2286, event 71344648400 has the same SD ID 3437160, GPS time, 16.886 EeV, RA 246.59° and declination −56.28° twice. The fluorescence eye IDs are 4 and 2. Seven other pairs above 10 EeV start at lines 3093, 4234, 5744, 15926, 17150, 19295 and 22948. Each pair represents a single SD measurement repeated in multi-eye records.

| Sample | Rows reported | Unique showers | Evidence |
|---|---:|---:|---|
| Vertical ≥4 EeV | 8,336 | 8,319 | J1 lines 6-10 |
| Vertical ≥8 EeV | 2,465 | 2,454 | J1 lines 36-45 |
| Vertical ≥10 EeV | 1,669 | 1,661 | J1 lines 12-22 |
| Vertical ≥20 EeV | 367 | 366 | J1 lines 60-69 |
| Combined ≥10 EeV | 2,116 | 2,108 | J1 lines 84-94 |

Keeping one record per `id` with the original seeds and all other analysis choices fixed gave primary Q₄ = 3.56991, isotropic p = 0.9362, T = 1.52572, scan p = 0.9425 and dipole scan p = 0.9525. Combined T was about 1.86 with isotropic scan p = 0.8305. The null interpretation survives. The primary routine's interpolated limit moved from 0.160 to 0.075 and its 90% power point from 0.635 to 0.620. The combined values moved from 0.245 to 0.262 and 0.541 to 0.579. Changing N also changes the simulated draws. The shifts show instability and cannot be attributed solely to duplicate directions.

**Required action.** Retain event keys, confirm identical SD fields before collapsing repeated IDs, check cross-catalog overlaps and assert unique selected GPS time pairs. Report the selection flow, rerun every null and injection, and regenerate figures and JSON. Do not promote 0.075 to a new physical limit.

### P0.2 J1909-3744 provides no irreducible 229.9 ns clock bound

S2 lines 15-17, 34-75, 392-400 and 447-452 turn the smallest of 68 weighted whitened RMS values into a deterministic exclusion. J2 lines 99-111 and 162-165 give 830 averages, 303.35 ns unwhitened RMS, 66.3615 ns whitened RMS and 229.9 ns after multiplication by √12. The multiplication is correct. The inference is invalid.

For nearest-grid rounding, uniform fractional tick phase gives a zero-mean error with **population** variance Δt²/12. This already requires an assumption about the incident phases. Phase locking can give zero variance. If the epoch estimate averages errors with normalized weights aᵢ, then

    Var(q_epoch) = aᵀ Cov(q) a
                 = (Δt²/12) Σ aᵢ²             for independent uniform errors
    N_eff = 1 / Σ aᵢ²
    RMS(q_epoch) = Δt / √(12 N_eff).

Equal independent contributions give exactly the requested 1/√N reduction in RMS. With equal pairwise correlation ρ the variance multiplier becomes ρ + (1−ρ)/N_eff. A single shared offset survives intact. Rounding after averaging is another distinct model. Frequency channels from the same observation need not have independent tick phases.

**Direct verification with the release.** See [NANOGrav v2.1.0](https://zenodo.org/records/16051178), local `residuals/README.residuals` lines 4-9 and 26-43, and the J1909-3744 `*_nb.full.res` and `*_nb.avg.res` headers at lines 1-3. Matching each full row to the nearest averaged MJD within one second assigned 35,036 of 35,037 rows. The unmatched row at MJD 58623.33635766 is at full-file line 31798. Inverse-full-variance means reproduce **all 830** listed whitened residuals within 10⁻¹² μs. For example, full lines 4-17 give the first chronological average at avg line 99 from 14 contributions with N_eff ≈ 10.80.

* Counts range from 2 to 60 with median 49. Effective counts range from 1.44 to 46.24 with median 17.24. The 830 averages are the output sample size, never the divisor for a single epoch.
* With S2's epoch weights Wₑ = 1/σₑ², the effective count for the expected weighted mean square is ΣWₑ / Σ(Wₑ/N_eff,ₑ) = 16.122. Independent errors would reduce RMS by a factor 4.015. Equating the resulting RMS to 66.36 ns would give **0.923 μs**. This is an illustrative scale under independent rounding and unchanged processing. The reconstruction verifies the averaging weights only. It cannot determine rounding covariance.
* Even 0.923 μs and the shared-error scale 0.230 μs are **not confidence limits**. A finite RMS fluctuates, the selected minimum is biased low, and timing fits, red-noise subtraction, fitted uncertainty parameters and shared epoch noise alter the response. A coherent perturbation can be absorbed by the model. See the [NANOGrav noise analysis](https://arxiv.org/abs/2306.16218).

**Required action.** Delete the exclusion through and beyond 1 ms. Specify the clock frame and point of quantization. Propagate a covariance through the actual linearized observation operator L as L Cov(q) Lᵀ, or inject before timing conversion, fitting, noise estimation and averaging. Repeat the minimum selection in every realization. Test independent, shared and partially correlated rounding with a coverage study. Until then report only residual scatter.

### P0.3 The 1.111 MHz exclusion measures a different experiment

S2 lines 346-390 and 433-436, J2 lines 21-85. The surrogate already contains measurement noise. Calling it a true astrophysical signal, rounding the **post-fit epoch residual**, then adding independent Gaussian errors again mixes noise stages. A grid on arrival times generally leaves phases that depend on the subtracted timing model, propagation delays, barycentric conversion and the averaging weights. Even a perfect grid on times need not leave a grid on residuals.

Recovery evaluates only `[dt_true]` against a threshold from a full scan. This misses scan gains and off-grid losses. It also omits the direct-comb pipeline. The reported 0.90 μs is a linear interpolation between 30/40 at 0.75 μs and 40/40 at 1 μs. Neither 0.75 nor 0.90 μs is an exact trial in the search grid. The 95% exact binomial intervals for those two recovery probabilities are about [0.588, 0.873] and [0.912, 1]. Power at a discovery threshold does not invert the observed statistic.

**Required action.** Remove `max_excluded_clock_rate_MHz`. Label these results as toy recoveries at a supplied spacing. Simulate latent TOAs and noise once, sample unknown clock phases and spacings between grid points, process through both pipelines, and rerun all selections and maxima. Define detection and correct-spacing recovery separately. An exclusion needs a calibrated confidence construction for the stated physical model.

### P0.4 A zero zlib bound and a raw quantum entropy claim are unsupported

S3 lines 2-13, 274-285, 303-320 and 360-383, J3 lines 15-40, 100-125 and 584-588. All 200 zlib null sizes equal the data size after compression, 65,562 bytes for 65,536 input bytes. Plugging a zero sample SD into the proposed formula produces exactly zero. It conveys no 95% coverage for possible compression gains. LZMA and zstd also have zero observed null spread. Dividing by an arbitrary 10⁻¹² produces fictitious standardized effects near −10¹² for the periodic control (J3 lines 370-395).

The [NIST Beacon design](https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=926413) describes a hash combining local RNG outputs. The [version 2 protocol, fields F9-F21](https://nvlpubs.nist.gov/nistpubs/ir/2019/NIST.IR.8213-draft.pdf) describes further chaining and hashing. The published local field is already conditioned. The cached fields cannot establish which hardware or quantum devices contributed to these particular pulses. Neither field is a record of photodetector counts. They share a generation process and cannot count as independent replications.

**Required action.** Remove the zlib confidence bound, return an undefined standardized score for zero variance, rename the local stream and narrow the title. Report byte counts and calibrated ranks. Bounds on specific defects require a stated alternative and power or interval inversion. A deterministic generator can produce outputs consistent with all these finite diagnostics. These tests cannot certify physical randomness, establish the absence of PRNGs, or distinguish a simulated universe from an unsimulated one.

## P1 findings

### P1.1 Separate the observed Auger inversion, detection power and CLs

S1 lines 312-373 and 471-510, J1 lines 12-23, 84-95, 111-187 and 190-266. Write T = maxᵣ |Zᵣ| and Fε(t) = Pε(T ≤ t). For continuous T the code estimates a lower-tail inversion Fε(Tobs) = 0.05. Its power curve instead estimates 1 − Fε(c₀.₉₅), where c₀.₉₅ is the null 95th percentile. A small Tobs legitimately separates these quantities. The difference alone does not invalidate the inversion.

| Original row-based run | Tobs | c₀.₉₅ | Approx. F₀(Tobs) | Nominal ε₉₅ | ε at 90% power | Corresponding contrasts |
|---|---:|---:|---:|---:|---:|---:|
| Vertical ≥10 EeV | 1.5924 | 3.5097 | 0.0770 | 0.160 | 0.635 | 10.7%, 42.3% |
| Combined ≥10 EeV | 1.9080 | 3.4986 | 0.1935 | 0.245 | 0.541 | 16.3%, 36.1% |

These are historical diagnostics, superseded by the event-count issue. The primary statistic fell near the 7.7th null percentile. Its unusually tight inversion is fluctuation-assisted. At ε = 0.15 and 0.20 the fractions above Tobs are 284/300 and 289/300, yet only 32/300 and 36/300 clear the discovery threshold (J1 lines 133-144). Exact 95% binomial intervals on those first two fractions are [0.915, 0.969] and [0.935, 0.982]. Both include 0.95.

* **Numerical inversion.** The abscissae given to `np.interp` decrease from 0.94 to 0.93 and later from 1 to 0.9967. Combined they drop from 0.84 to 0.8033. Power also fluctuates. Include ε = 0, bracket crossings, increase trials adaptively, validate monotonicity before fitting a monotone response, and propagate Monte Carlo uncertainty. If monotonicity fails physically, invert the acceptance set directly. Do not interpolate through an unbracketed crossing.
* **Orientation and sign.** S1 lines 335-339 draw positive signals on the search bank itself, without the dipole. This targets a discrete mixture with a guaranteed matching template. Inject independent Haar orientations and both signs. The negative of the cubic pattern is not a rotation of it. For a random-axis model report the averaging distribution. For an unknown fixed axis demonstrate coverage across orientations and nuisance parameters, for example by using the largest lower-tail p across the allowed nuisance values. Include realistic dipole, source and exposure variations.
* **Reporting.** Publish the observed inversion alongside median expected limits and 68% and 95% null bands, plus the 90% discovery-power point at global α = 0.05. A modified frequentist option for this ordering is CLs(ε) = Fε(Tobs)/F₀(Tobs). Exclude for CLs ≤ 0.05 using consistent tails. In the original primary run this requires Fε ≲ 0.00385, about one count in 300. At the nominal crossing CLs ≈ 0.65, nowhere near 0.05. A 300/300 exceedance cannot resolve this tail. No CLs limit was computed. A prespecified [power-constrained limit](https://arxiv.org/abs/1105.3166) is a separate construction. Substituting the 90% discovery-power point for an observed confidence limit implements neither.

**Independent stress test.** I retained the S1 sampler, fixed template bank and isotropic moments. I used N = 1,661, Tobs = 1.525724 and c = 3.524511, and drew 6,000 skies per row. For reproducibility, I used NumPy 2.6.0 and SciPy 1.18.1, one `default_rng(25043)`, drawing `Rotation.random(6000, random_state=rng)` before the sky loop at each ε in the order below, including zero.

| ε | T ≤ Tobs | T ≥ c |
|---:|---:|---:|
| 0 | 317 | 283 |
| 0.075 | 292 | 300 |
| 0.16 | 217 | 563 |
| 0.30 | 63 | 1,423 |
| 0.40 | 19 | 2,722 |
| 0.635 | 0 | 5,466 |

At 0.075 the lower tail is 4.87% while discovery power is only 5.00%. At 0.40 the illustrative CLs ratio is 19/317 ≈ 0.060, still imprecise. These checks illustrate weak sensitivity near the nominal limit. They do not establish a replacement exclusion.

### P1.2 Audit of the sky statistic, exposure and physics

**Harmonics and Q₄.** S1 lines 58-82 and 115-143 pass the normalization check. An independent 18 by 41 Gauss-Legendre/azimuth grid gives max |∫YᵢYⱼ dΩ − δᵢⱼ| < 10⁻¹⁴. The homogeneous extension Σxᵢ⁴ − 3r⁴/5 has zero Laplacian. Its sphere mean is zero, mean square 16/525 and range [−4/15, 2/5]. Thus the peak-to-valley change relative to the unmodulated intensity is 2|ε|/3, distinct from a max/min ratio. The projection agrees to about 3 × 10⁻¹⁵ for the random rotations. The rounded Galactic matrix gives about 1.9 × 10⁻¹⁰ error. S1 lines 138-142 check only identity. Orthonormalize the matrix and test all frames.

S1 lines 146-165 and 245-279 correctly use the covariance of one exposed draw in Q₄ = N vᵀΣ⁻¹v. The vertical covariance has condition number ≈1.09. With independent draws and accurate centering the asymptotic law is χ² with nine degrees of freedom. I reproduce Q₄ = 3.57878 before deduplication, pχ² = 0.93689 versus MC 0.93281 (J1 lines 13-17). Invariance requires transforming data, mean and covariance together. This measures nine exposed moments. A partial sky mixes multipoles. It cannot isolate intrinsic full-sky ℓ = 4 power. At fixed orientation with density proportional to ω(1+εf), the expected shift is ε Varω(f)/(1+ε Eω[f]). S1 line 256 gives a linearized estimator, further selection-biased at the winning orientation.

**Exposure.** S1 lines 34-55 implement the [Sommers formula](https://arxiv.org/pdf/astro-ph/0004016) correctly for uniform sidereal coverage, full efficiency and projected area proportional to cos θ. The measure is dRA d(sin δ). Subtracting caps gives the inclined annulus. S1 lines 427-446 correctly normalize the two geometric shapes to 6,040.84 and 1,769.12 km² sr yr using the released exposure column (J1 lines 106-108). The corresponding all-data entries in the last rows of the two exposure CSVs are ten times larger. Test sensitivity to relative energy scales, efficiencies and event counts, including simulations conditional on the vertical and inclined counts. Explicitly validate zenith and quality cuts instead of relying on filenames.

The numerical implementation is approximate. At S1 lines 384-393 and 443-446 the cumulative sum starts at 0.0007684 vertically. Inverse interpolation puts this mass exactly at the south pole, about 1.28 expected artificial pole events per primary sky. The separate 128-node moment quadrature gives μ₄₀ ≈ 0.01796062 versus 0.01796145 by adaptive integration. Use a cumulative trapezoid starting at zero, remove flat CDF segments and demonstrate convergence against common moments. The reported KS p = 0.709 at ≥4 EeV checks one marginal in overlapping data. It cannot validate RA uniformity, downtime, array tilt, weather, energy dependence or the inclined mixture.

**Trials and dipole.** S1 lines 85-112, 266-308 and 396-419 use 998 Haar draws plus equatorial and Galactic frames. Taking the same absolute maximum on every null sky handles both signs and all 1,000 templates for each specified band. It is a finite scan. Demonstrate convergence with larger banks or local optimization repeated on nulls. The fixed-frame p values are local. The result does not correct selection among four overlapping samples, Q₄ and T, or across experiments. Document the primary choice or calibrate joint selection with the same simulated events at all cuts.

The [published ≥8 EeV dipole](https://arxiv.org/abs/1709.07321) is reproduced correctly at 6.5% toward (100°, −24°). S1 lines 185-205 and 281-293 simulate this modulation and keep the isotropically centered statistic. That is a valid comparison to one specified alternate sky, with only 2,000 draws per band. It neither fits out the dipole nor propagates its uncertainty or energy dependence. Include those effects in injections. The 10,000 isotropic draws apply only to the two 10 EeV samples. The other cuts use 5,000 each.

**Physical scope.** S1 lines 2-8 and 512-516 overattribute this specific statistic. [Beane, Davoudi and Savage, especially pp. 11-12](https://arxiv.org/pdf/1210.1847) discuss unimproved Wilson discretization and possible cubic symmetry near a cutoff in the lattice rest frame. Their order-of-magnitude inverse-spacing argument near 10¹¹ GeV comes from the high-energy spectrum. They do not supply a universal constant-ε intensity law. Only 28 unique vertical events here have E ≥ 50 EeV. A 10 EeV threshold strongly dilutes an effect confined to the extreme tail. Model source spectra and distribution, maximum rigidity, composition, [propagation losses and magnetic transport](https://arxiv.org/abs/1111.3290), the preferred frame, dispersion relation and detector response before attempting any conversion to lattice spacing.

### P1.3 The direct comb has a nominal p of 0.0397 and essentially one contributing pulsar

S2 lines 104-181 and 301-344, J2 lines 4-20, 88-98 and 137-147. The 68 pulsars supply 20,235 averaged measurements. The 907 grid points span 0.05 to 10 μs. Only 608 survive for differences (0.1744 to 6.0239 μs) and 727 for direct residuals (0.1196 to 8.3302 μs). The difference peak is Z² = 21.186 at 5.48184 μs, p = 0.8013. The direct peak is Z² = 122.327 at 2.07301 μs against a surrogate 95th percentile of 101.763.

**Multiplicity.** I reproduced five exceedances in 150 direct scans. The plus-one p = 6/151 = 0.039735 includes the tick search within that one statistic. Do not multiply by 907 again. An exact 95% binomial interval for the underlying surrogate tail is roughly 0.011 to 0.076. Bonferroni over the two combs gives 0.07947, or 0.15894 for a family also including the two glitch windows. Neither correction requires independence. No across-analysis correction appears in S2. Prespecify the family and use joint simulations or a valid familywise procedure. Study-wide claims need study-wide control.

**Influence check.** At the winning spacing only four pulsars pass the RMS cut. B1937+21 contributes 454.936 of 456.977 total squared weight, **99.55%**. Removing it gives Z² = 13.32 at that spacing and a maximum of 13.88 over the rescanned bank. This is a diagnostic selected after inspection, without a new significance claim. The reported effective count criterion counts weighted measurements. It does not require independent pulsars. Require distributed support, show phasors by pulsar and repeat leave-one-out diagnostics under the null.

**Signal and null.** The Gaussian factor exp[−2π²(σ/Δt)²] is correct for independent additive Gaussian phase smearing. Quadrature addition of pair errors requires zero covariance. The Rayleigh normalization has its familiar χ²₂ limit for independent uniform phases with suitable weights. A large RMS cannot guarantee wrapped uniformity. The 10,101 disjoint index pairs cancel a constant per-pulsar residual offset, while retaining nonconstant model terms and temporal correlation. Half the sample count is not half a physical time span. Direct coherent summation assumes compatible residual phase origins.

The FFT preserves unweighted row-index Fourier magnitudes, variance and circular index autocovariance. It never uses actual time lags. B1937+21 has successive gaps from about 26 seconds to 238 days. Randomizing phases loses the match to heteroscedastic errors, backend changes, nonstationary red noise, transients, timing-fit constraints and common processes. S2 lines 314-316 recompute the difference RMS mask, whereas lines 334-336 freeze the observed direct weighted RMS although randomization need not preserve it. Simulate at the actual MJDs with per-backend noise, chromatic and achromatic red processes, shared correlations and timing fits. Recompute selection symmetrically or justify explicit conditioning. Verify false-positive rates including nonstationarity and increase simulation counts. The 0.0397 is exploratory even before multiplicity.

### P1.4 The two glitch maxima trace the same pulsar in adjacent windows

S2 lines 184-276 and 402-414, J2 lines 166-261. The statistic is an inverse-variance mean within fixed bins. A permanent clock step would require a change-point template. The two maxima use disjoint intervals, [57519,57520) and [57512,57519) MJD. They do not establish simultaneous events.

| Bin | Qualifying bins | Pulsars at peak | Shift ± nominal SE (μs) | Signed Z | Sign-flip p | Z without J1713+0747 at same bin |
|---|---:|---:|---:|---:|---:|---:|
| 1 day | 821 | 9 | −0.3859 ± 0.0411 | −9.393 | 0.1249 | −1.250 |
| 7 days | 373 | 14 | −0.3272 ± 0.0364 | −8.987 | 0.2647 | −0.826 |

J1713+0747 has 71.9% and 71.0% of the two bins' weight. See its avg file lines 273-274, 734-735, 1108 and 1330-1332. Both bins lie near a [documented chromatic event around MJD 57510](https://arxiv.org/abs/1712.03651). Check frequency dependence and refit that transient. Proximity alone does not prove its cause.

Sign flips preserve large individual magnitudes, which helps with symmetric heavy tails. The within-window null 95th percentiles are 9.487 and 9.164. These Z values cannot be read as Gaussian discovery significances. Independent signs per pulsar per bin require joint sign symmetry under those flips. They break time and cross-pulsar dependence. Whitened residuals and quoted measurement errors do not guarantee independent standardized noise. Test robust or covariance-weighted statistics, per-pulsar influence and time-correlated nulls with common noise. Calibrate both windows and any bin-origin search together.

The 1.143 and 0.481 μs values interpolate 200 trials per amplitude. S2 lines 246-261 shift all pulsar means in one uniformly sampled qualifying bin and test only that bin against a fixed global threshold. This estimates conditional recovery of an aligned offset. Simulate random start times, signs, durations, missing coverage, persistent steps, timing-fit attenuation and the full search. Report efficiency versus duration and epoch. No universal amplitude or event-rate bound follows.

### P1.5 The Beacon suite is a subset with one DFT error and several calibration issues

Compare S3 lines 62-220 against [NIST SP 800-22 Rev. 1a, §§2.1-2.6, 2.11-2.13 and 3.6](https://nvlpubs.nist.gov/nistpubs/legacy/sp/nistspecialpublication800-22r1a.pdf). Each field supplies one concatenated sequence of 524,288 bits. Neither the complete 15-test suite nor a multi-sequence assessment of pass proportions and p-value distributions was performed.

| Implementation | Referee check and action |
|---|---|
| Monobit, block frequency, runs, S3 lines 64-89 | The ±1 conversion and formulas agree. M = 128 gives 4,096 blocks, outside §2.2.7 guidance M > 0.01n and N < 100. Add M = 8,192 with 64 blocks or calibrate the chosen scale. When the runs prerequisite fails, record inapplicability separately from a computed runs tail. |
| Longest run, lines 91-112 | The seven categories, probabilities and six degrees of freedom agree. There are 52 full blocks and 4,288 unused bits. Several expected counts fall below five, including 3.51 for length 15. Check the tail by multinomial simulation. |
| Spectral, lines 114-120 | The slice drops DC while N₀ assumes n/2 entries. Use `np.abs(np.fft.rfft(pm1))[:n//2]`, including DC and excluding Nyquist. Both DC magnitudes are below threshold. Corrected local and output p values are 0.31550 and 0.21052 versus 0.32165 and 0.20594 (J3 lines 63-66 and 153-156). The overall result is unchanged. |
| Serial, approximate entropy, forward cusum, lines 122-170 | Circular counts and gamma shapes agree for serial m = 4 and ApEn m = 3. The forward cusum uses the normal-CDF series, an asymptotic calibration. Add reverse cusum if claiming both directions and count it in the family. |
| Auxiliary diagnostics, lines 172-219 | Byte χ² has 255 df. The lag statistic uses uncentered ±1 products, appropriate under the fair iid null. Adjacent XOR totals are binomial under that null because the first pulse plus all successive XORs bijectively encode the input sequence. A normal-tail check of their total detects only aggregate mismatch imbalance. It cannot certify inter-pulse independence. |

**Multiplicity.** S3 lines 322-353 apply Bonferroni to 17 entries per stream, comprising nine SP-derived p values, three additional diagnostics and five compression ranks. The code first corrects the lag family over 64 lags. This nested allocation is conservative with valid marginal p values even under dependence. For the output field, lag 31 has |r| = 0.004824, raw p = 0.00047794, lag-adjusted p = 0.030588 and stream-adjusted p = 0.5200 (J3 lines 178-184, 217-221). The local minimum entering the outer family is LZ76 p = 0.19403, adjusted to 1 (J3 lines 121-131). Report the lag finding transparently. For either-stream discovery, split α between fields or apply the outer factor 34, yielding adjusted p = 1 for the output minimum. Controls are validation data. There is no BH-FDR or Fisher implementation despite S3 lines 13 and 322.

**Compression resolution.** S3 lines 42-59, 223-244 and 284-320. zlib level 9, bz2 level 9, LZMA preset 6 and zstd level 19 use the whole 65,536 bytes. The ratios include headers and framing. LZ76 uses just the first 4,096 bytes, or 64 pulses. Its prefix search permits overlapping matches and counts the terminal phrase. A separate exhaustive parser reproduced 2,225 and 2,229 phrases, normalized to 1.01852 and 1.02036. Normalization by n/log₂n has finite-length bias. Values above one are plausible. Publish prefix sensitivity or prespecify segments and calibrate their aggregate.

The inclusive lower rank with a plus-one correction is conservative for ties under exchangeability. Its best possible p is 1/201 = 0.004975, above 0.05/17 = 0.002941. **No compression test can reject in this design**, even for the periodic control. The best 17-fold adjusted value is 0.08458. Use thousands of replicates or more for tail precision, retain counts and ties, and demonstrate power against prespecified alternatives. The 200 draws calibrate compression alone. The single OS-random stream at J3 lines 223-312 cannot validate the full suite's false-alarm rate.

**Positive controls.** S3 lines 247-269 and J3 lines 313-401, 403-492 and 493-582. The mask implements a modulo-2³¹ LCG whose low byte repeats every 256 bytes. Its exact byte balance passes χ², while spectral, lag and XOR statistics detect structure. Its zlib ratio is 0.00893. The p-stay 0.51 sample has lag-one product 0.02069 and runs p ≈ 9.67 × 10⁻⁵¹. The p-one 0.505 sample has monobit p ≈ 2.12 × 10⁻¹⁴. Its reported runs p = 0 is the prerequisite sentinel. Both subtle controls tie the null zlib size. These single realizations validate specific responses, with no general detection guarantee. Use replicated controls and distinguish numerical underflow from exact probabilities.

**Bias and lag claims.** S3 lines 360-367 and 379-383, J3 lines 43-49, 88-94 and 584-587. The local count is 262,333 ones. The stated 0.00171394 is an approximate absolute deviation plus 1.96 null standard errors. An exact two-sided Clopper-Pearson interval under constant iid Bernoulli sampling is [0.4990061, 0.5017149], implying a conservative 95% absolute-bias bound of 0.0017149 for that model alone. The maximum 0.003203 occurs at lag 37. It is a point statistic selected over 64 lags. No lag-one Markov interval was calculated. Either remove the interval claim or specify and fit a transition model and account for selection.

### P1.6 Resolve a Beacon timestamp discrepancy before publication

J3 lines 3-14, S3 lines 274-282 and `src/fetch_nist_beacon.py` lines 20-39 and 56-85. I verified sequential chain-2 indices 2088819 through 2089842, all status codes zero, and 1,024 distinct 64-byte values per field. The cache `nist_beacon_1024.json` lines 2349-2374 gives 13:09, 13:10, 13:09 and 13:12 UTC on 2027-01-01 for indices 2089111 through 2089114. There are 1,023 distinct cached timestamps. A direct check of those four records returned 13:11 for [pulse 2089113](https://beacon.nist.gov/beacon/2.0/chain/2/pulse/2089113). Both hex fields agreed with the cache. This discrepancy does not change the index-ordered calculations. Preserve the original cache, reconcile the metadata against archived full responses and document the comparison. Validate indices, lengths, cadence and status in code. The reduced cache omits the fields needed for independent signature and chain verification.

## P2 findings and reproducibility requirements

1. **Make the input selection reproducible.** S1 lines 376-382, S2 lines 280-285 and S3 lines 272-280 embed machine-specific paths. Accept configurable data and output roots, pin releases and dependency versions, and save input checksums. The fetcher defaults to the latest 1,200 pulses (lines 46-62). Add explicit chain and inclusive index arguments to reproduce the 1,024-pulse sample. Save null metric arrays, software versions, seeds and exceedance counts. OS-random baselines cannot be recovered from their means and SDs.
2. **Correct names and sample descriptions.** S2 lines 4-17, 52-56 and 301-304 describe 200 surrogates and 10 ns to 1 ms. The code uses 150 and the narrower ranges above. Of 68 avg files, 45 have four columns and reuse the residual as the white channel, consistent with the no-red-noise release format. The other 23 provide separate columns. Minimum quoted uncertainty 17.96 ns is neither a tick measurement nor a typical precision. Distinguish measurement rows from independent observing epochs.
3. **Record the actual tests.** Replace “exact SO(3)” in S1 line 7 with “Monte Carlo calibration over a fixed 1,000-orientation bank.” Store the winning rotation, grid, active masks, null sample sizes, individual pulsar contributions and uncertainty on recovery points. Distinguish unadjusted p values from family inputs such as `autocorr_bonf`. Replace PASS language in S3 lines 345-358 with “no rejection at the specified threshold.” Add regression tests for repeated shower IDs, the CDF endpoint, off-grid injections, correlated averaging, spectral bin count and constant-size compression outputs.

## Required wording for both REPORT.md and README.md

Include the following statements in **each** document, including the limitations in any summary of bounds. Numerical reruns should be documented separately.

> **Scope.** We tested three specified observational signatures. The unrestricted Simulation Hypothesis supplies no unique prediction for these statistics. A null result cannot rule out simulation or assign it a probability. A positive result would also require investigation of conventional physical, instrumental and statistical explanations.

> **Cosmic rays.** We searched for a phenomenological ℓ = 4 cubic modulation of arrival directions in the [Pierre Auger Release 3 public 10% sample](https://opendata.auger.org/data.php). The analysis uses partial sky coverage and a geometric exposure model. It does not have the full Observatory exposure. The scan accounts for a finite orientation bank within each sample. An observed upper limit can be unusually tight after a downward fluctuation. We distinguish it from the amplitude needed for 90% detection power at a 5% false-alarm rate. Any limit depends on the injected sky, orientation, sign and exposure assumptions.

> **Lattice physics.** A cubic discretization can produce directional effects near a model-dependent high-energy cutoff in its rest frame. Our energy-independent template is one possible signature. Proton photopion losses on the cosmic microwave background contribute to GZK suppression. Heavy nuclei can photodisintegrate on background light and generally undergo larger magnetic deflections at fixed energy because their rigidity E/Z is lower. Source distributions, acceleration limits, composition and magnetic transport can reshape or obscure an angular pattern. We derive no lattice spacing bound. Such a conversion requires a specified lattice action, dispersion relation, preferred frame and a quantitative prediction for the detected energy- and species-dependent anisotropy.

> **Pulsar timing.** We analyze epoch-averaged post-fit residuals. An underlying grid in physical time need not survive time conversion, fitting, averaging or noise subtraction as a comb in these residuals. Independent uniform rounding errors average down as Δt/√(12 N_eff), while a common error can survive. J1909-3744's 66.36 ns whitened RMS does not exclude ticks above 229.9 ns. Toy recovery at known spacing gives no universal clock-rate exclusion. The direct-comb p = 0.0397 includes the spacing scan alone, rises to 0.0795 for two combs by Bonferroni, depends on an unvalidated red-noise null and is dominated by B1937+21. Both binned peaks are dominated by J1713+0747. We find no established common clock signal.

> **Randomness Beacon.** We examined 1,024 indexed pulses, with 524,288 bits in each of two related fields. The local value is conditioned RNG output. The chained output undergoes further processing. Neither gives access to raw quantum photodetector counts or establishes the physical entropy sources active during this interval. No diagnostic crossed the specified per-stream familywise rejection threshold. The compression ranks had insufficient resolution to reject at that threshold. These finite tests cannot certify randomness, exclude deterministic generation or constrain generic simulations. Any bit-bias interval assumes a specified sampling model.
