# RED TEAM referee report — Vortices v2

## VERDICT — **REVISE**

The **31.03-decade span survives independent verification**. The ALMA DSHARP extraction passes all 18 individual disk checks. The numerical analysis reproduces exactly from the local inputs.

However, the claimed quantum velocity reversal, several supposedly verified literature benchmarks, the statistical interpretation of the regressions, and the reproducibility package have substantive defects.

**I would reject the present manuscript for publication in its current form, while encouraging resubmission after major revision.**

| Severity | Findings |
|---|---:|
| CRITICAL | 4 |
| MAJOR | 12 |
| MINOR | 8 |

I read all three requested files, inspected the underlying LaTeX tables and catalog files, independently executed the analysis in memory, checked primary publications, and performed alternative regressions. No repository files were modified.

---

# 1. CRITICAL defects

## C1. The quantum velocity reversal is statistically unsupported

**Location:** README lines 18, 89, 95 and 103.

The manuscript claims a sharp physical break at the quantum scale. Its own regression provides insufficient evidence for that conclusion.

| Small-scale regression | Velocity exponent | R² | p |
|---|---:|---:|---:|
| Published four medians | −0.3075 | 0.3919 | 0.3740 |
| Remove He-4 | **+0.2035** | 0.9694 | 0.1120 |
| Remove bathtub | −0.6429 | 0.6988 | 0.3698 |
| All nine individual small-scale benchmarks | −0.1828 | 0.0787 | 0.4647 |

The published small-scale slope has a 95% confidence interval of **[−1.473, +0.858]**.

Removing a single helium point reverses its sign. Splitting the heterogeneous groups reduces the explained variance to 7.9%.

Furthermore, the classical and small-scale regressions overlap in their Micro-Vortices and Bathtub points. No independent breakpoint test is conducted.

The physical observation that these selected quantum systems have very different characteristic velocities is defensible. A statistically established reversal or sharp transition is not.

**Required correction:** Remove the discovery claim. Present this as an illustrative comparison of quantum circulation scales, or conduct a properly specified breakpoint analysis with substantially more independent observations.

## C2. The quantum core-edge velocity interpretation is physically incorrect

**Location:** README lines 18, 95 and 103.

The problematic statement is that the quantized velocity field peaks at the healing length, directly analogous to the radius of maximum wind in a Rankine vortex.

For a singly quantized, axisymmetric scalar condensate,

\[
\mathbf v_s=\frac{\hbar}{mr}\mathbf e_\phi.
\]

The healing length characterizes density recovery. The order parameter vanishes on the vortex axis, where its phase is undefined. The phase-gradient velocity and particle-current density have different radial behavior.

There is no universal theorem establishing a velocity maximum precisely at \(r=\xi\).

For strongly interacting helium-4, the effective core parameter inferred through vortex-ring energetics introduces additional microscopic model dependence.

Consequently,

\[
V_\xi\equiv\frac{\kappa}{2\pi\xi}
\]

is a useful **constructed characteristic velocity**, but the manuscript presents it as a physically established peak velocity.

The original [Rayfield and Reif paper](https://doi.org/10.1103/PhysRev.136.A1194) explicitly discusses the dependence of the inferred core radius on the adopted vortex model. [Madison et al.](https://arxiv.org/pdf/cond-mat/9912015) describe the healing length through the condensate density structure.

**Required correction:** Remove the Rankine analogy, the assertion of a guaranteed peak at the core boundary, and the claim that quantization alone forces a measured 124 m/s core-edge speed.

## C3. The assertion of exact primary-source benchmarks is false

**Location:** `scripts/analyze_vortices.py:598–603`.

The function promises exact literature citations, exact derivations, and zero invented numbers.

I found a directly contradicted rubidium healing length, a Saturn measurement attributed to the wrong paper, a bacterial benchmark assembled from incompatible experimental/model parameters, and unsupported Jupiter radius–velocity combinations.

These are documented individually below.

A manuscript cannot advertise this level of provenance certainty while silently constructing representative values from different publications, experimental conditions, or theoretical approximations.

## C4. The advertised reproduction procedure fails

**Location:** README lines 109–116 and `scripts/make_figure.py`.

The repository currently contains only:

```text
figures/vortices_22_orders_scaling_v1_pal256.png
```

The advertised v2 figure is absent.

The rendering script still expects:

```python
summary["datasets"]
summary["power_law_fits"]["regime_medians_all_6"]
```

Neither key exists in the v2 JSON. The script also retains the v1 title, six-regime configuration, lower radius axis limit of \(5\times10^{-3}\) m, and v1 output filename.

The documented reproduction command will fail against the archived v2 summary.

At inspection, both v2 referee transcript files were also empty, and no v2 arbiter transcript was present.

**Required correction:** Regenerate and independently execute the complete v2 reproduction pipeline before claiming that all outputs and referee transcripts are archived.

---

# 2. Primary-paper and SI audit

## 2.1 Quantum systems

| System | Manuscript input | Primary-source finding | Assessment |
|---|---|---|---|
| He-4 | 1.28 Å | \(1.28\pm0.13\) Å under the specified core model | PASS with caveat |
| He-3B | 77 nm | Established zero-pressure coherence length | PASS with caveat |
| Na-23 BEC | 0.2 µm | Approximately 0.2 µm in the cited experimental trap | PASS |
| Rb-87 BEC | 0.3 µm | Cited paper gives \(2\xi=0.4\) µm, hence \(\xi=0.2\) µm | **FAIL** |

### He-4 — verified numerical input

[Rayfield & Reif (1964), Phys. Rev. 136, A1194](https://doi.org/10.1103/PhysRev.136.A1194), equation 12, supports the adopted value. Footnote 16 gives a different result under the hollow-core assumption.

Independent calculation:

\[
a_0=1.28\times10^{-10}\ {\rm m}
\]

\[
\kappa_4=9.969294\times10^{-8}\ {\rm m^2s^{-1}}
\]

\[
V_{a_0}=123.958\ {\rm m/s},\qquad
T_{a_0}=6.48807\times10^{-12}\ {\rm s}.
\]

**Arithmetic passes.** The model interpretation and implied precision require revision.

The alternative \(1.00\) Å core convention would produce approximately 158.7 m/s and a 31.14-decade span.

### He-3B — verified scale, inaccurate table

The adopted 77 nm zero-pressure coherence length is supported by [Thuneberg et al.](https://arxiv.org/pdf/cond-mat/9601148). The [Lounasmaa & Thuneberg review](https://pmc.ncbi.nlm.nih.gov/articles/PMC22135/) provides broader vortex-core context.

The Cooper-pair mass factor is correct.

| Quantity | Independent calculation | README |
|---|---:|---:|
| \(R\) | \(7.70\times10^{-8}\) m | Correct |
| \(\kappa_3\) | \(6.61518\times10^{-8}\) m²/s | \(6.64\times10^{-8}\) |
| \(V\) | 0.136732 m/s | 0.137 |
| \(T\) | \(3.53834\times10^{-6}\) s | \(3.52\times10^{-6}\) |

The script is correct. The README transcription is inaccurate.

The coherence length also varies with pressure, and the internal structure of helium-3B vortices is considerably more complicated than a scalar healing-length model suggests.

### Sodium-23 — passes

[Abo-Shaeer et al. (2001), Science 292, 476](https://homepages.physik.uni-muenchen.de/~vondelft/Lehre/09qm/lec15-16-BoseEinsteinCondensation/Abo-Shaeer2001.pdf) explicitly reports approximately 0.2 µm for the weak-trap condensates.

\[
R=2.00\times10^{-7}\ {\rm m},\quad
V=0.0138122\ {\rm m/s},
\]

\[
\Gamma=1.73569\times10^{-8}\ {\rm m^2/s},\quad
T=9.09803\times10^{-5}\ {\rm s}.
\]

All conversions pass.

### M1. Rubidium-87 — wrong healing length

**Location:** `analyze_vortices.py:633–635`.

[Madison et al. (2000), PRL 84, 806](https://arxiv.org/pdf/cond-mat/9912015), page 2, specifies an initial vortex diameter of \(2\xi=0.4\ \mu{\rm m}\).

The [published PRL version](https://pro.college-de-france.fr/jean.dalibard/publications/vortex00.pdf) agrees.

| Quantity | Manuscript/code | Corrected |
|---|---:|---:|
| Healing length | 300 nm | **200 nm** |
| Velocity | 0.002436 m/s | **0.003654 m/s** |
| Circulation | \(4.5914\times10^{-9}\) | unchanged |
| Period | \(7.7386\times10^{-4}\) s | **\(3.4394\times10^{-4}\) s** |

The radius is overstated by 50%, and the period by 125%.

Interestingly, correcting this error leaves all four component-wise medians of the three-member quantum group unchanged. The aggregation conceals the source error completely.

---

## 2.2 Micro-vortices

### M2. La Porta — correct numbers, questionable physical classification

[La Porta et al. (2001), Nature 409, 1017](https://www.nature.com/articles/35059027), including the [author manuscript](https://arxiv.org/pdf/physics/0011017), supports:

\[
R_\lambda=970,\quad
\eta=18\ \mu{\rm m},\quad
\tau_\eta=0.3\ {\rm ms}.
\]

The conversions pass:

\[
u_\eta=\frac{18\times10^{-6}}{0.3\times10^{-3}}
=0.060\ {\rm m/s}.
\]

\[
2\pi\eta u_\eta=6.78584\times10^{-6}\ {\rm m^2/s}.
\]

\[
2\pi\eta/u_\eta=1.88496\times10^{-3}\ {\rm s}.
\]

The defect is interpretive. Kolmogorov microscales characterize viscous dissipation in turbulence. The experiment does not establish a coherent circular vortex with precisely that radius, tangential velocity, circulation and orbital period.

The reported turnover period is \(2\pi\tau_\eta\) by construction.

**Relabel as a theoretical dissipation-scale benchmark.**

### M3. Dunkel — incompatible radius and velocity sources

[Dunkel et al. (2013), PRL 110, 228102](https://math.mit.edu/~dunkel/Papers/2013DuEtAl_PRL.pdf) supports a characteristic vortex radius near 40 µm through the first zero of the velocity correlation function.

However, its Table I reports a fitted characteristic speed range of **3–22 µm/s**.

The 35 µm/s value can be traced to [Wensink et al. (2012), supporting information, Figure S9](https://math.mit.edu/~dunkel/Papers/2012WeEtAl_PNAS.pdf). There it serves as a continuum-model speed parameter for the quasi-two-dimensional experiments.

The manuscript combines these into one apparently measured vortex.

The arithmetic conditional on that choice passes:

\[
R=4\times10^{-5}\ {\rm m},\quad V=3.5\times10^{-5}\ {\rm m/s},
\]

\[
\Gamma=8.79646\times10^{-9}\ {\rm m^2/s},\quad T=7.18078\ {\rm s}.
\]

The pairing lacks a demonstrated experimental basis. Using Dunkel's fitted range would instead give characteristic periods of approximately 11.4–83.8 seconds.

### M4. Hawkmoth LEV — plausible reconstruction presented too precisely

[Bomphrey et al. (2005), J. Exp. Biol. 208, 1079](https://ora.ox.ac.uk/objects/uuid%3A8ba47971-0b1a-4958-a4ae-5c5de92a973d) supports a core diameter of 2–3 mm.

The reported circulation depends on flight speed and measurement location. The chosen value \(0.011\pm0.001\ {\rm m^2/s}\) is supported for specific conditions.

The script uses the midpoint diameter of 2.5 mm.

\[
R=1.25\times10^{-3}\ {\rm m},\quad
V=\frac{0.011}{2\pi R}=1.40056\ {\rm m/s}.
\]

\[
T=5.60773\times10^{-3}\ {\rm s}.
\]

The dimensional calculation passes.

The unreported midpoint assumption and use of circulation to infer a circular-equivalent speed are the problems. Even holding circulation fixed, the published diameter range yields velocities of approximately **1.17–1.75 m/s**.

This is a defensible illustrative reconstruction if explicitly labeled.

---

## 2.3 Planetary giant vortices

### M5. Saturn NPC — wrong publication and inconsistent radius

**Location:** `analyze_vortices.py:706`.

[Sayanagi et al. (2017), Icarus 285, 68](https://authors.library.caltech.edu/records/d1fp3-sd806) reports approximately **140 m/s at 89°N planetocentric latitude** from Cassini ISS observations.

The manuscript's **136 m/s at 88.3°N** corresponds instead to [Baines et al. (2009), Cassini/VIMS](https://www.sciencedirect.com/science/article/pii/S0032063309001937).

These are different observations at different atmospheric depths.

Using Saturn's [54,364 km polar radius](https://nssdc.gsfc.nasa.gov/planetary/factsheet/saturnfact.html), the approximate cylindrical radius of the 88.3° wind maximum is

\[
R\simeq54,364\sin(1.7^\circ)=1,613\ {\rm km}.
\]

| Choice | Radius | Velocity | Rossby number |
|---|---:|---:|---:|
| Manuscript hybrid | 1,000 km | 136 m/s | 0.415 |
| Baines-consistent approximation | 1,613 km | 136 m/s | **0.258** |
| Sayanagi-consistent approximation | 949 km | 140 m/s | **0.450** |

The published \(Ro=0.42\) is mathematically correct for the selected inputs, but those inputs do not describe one consistently sourced wind maximum.

### M6. Jupiter Oval BA — the cited paper gives a different characteristic speed

[Wong et al. (2011), Icarus 215, 211](https://w.astro.berkeley.edu/~mikewong/papers/wong%2B%2B2011_PROOFS.pdf), page 8, explicitly adopts characteristic scales of

\[
V=80\ {\rm m/s},\qquad L=3,500\ {\rm km},
\]

and obtains \(Ro\approx0.12\).

The manuscript substitutes 130 m/s.

| Quantity | Manuscript | Wong-consistent |
|---|---:|---:|
| Velocity | 130 m/s | 80 m/s |
| Circulation | \(2.859\times10^9\) | \(1.759\times10^9\) m²/s |
| Period | 169,163 s | 274,889 s |
| Rossby number | 0.194 | **0.119** |

I could not establish the exact adopted 130 m/s and 3,500 km pairing from the cited primary measurements. Peak, component and characteristic velocities require explicit distinction.

### M7. Jupiter GRS — unsupported 175 m/s benchmark

[Wong et al. (2021), GRL, Table 1](https://assets.science.nasa.gov/content/dam/science/missions/hubble/releases/2021/09/STScI-01FGM13EEKQPSKP27PS12FG9PP.pdf) gives the following ring measurements.

| Epoch | Major-axis width (km) | Mean ellipse speed (m/s) | Mean spoke-max speed (m/s) |
|---|---:|---:|---:|
| 2018.29 | 13,820 | 95 | 105 |
| 2019.27 | 12,210 | 100 | 108 |
| 2019.48 | 13,960 | 96 | 107 |
| 2020.72 | 12,410 | 99 | 106 |

The authors report a characteristic Rossby number of \(0.127\pm0.002\) for 2016 and later.

The manuscript's 6,700 km radius is a plausible approximate semimajor-axis scale. The adopted 175 m/s is far above the published ring averages.

Local extreme speeds may be greater than ring averages. I could not verify the claimed matched pair from [Simon et al. (2018)](https://iopscience.iop.org/article/10.3847/1538-3881/aaae01) and Wong et al. (2021).

For illustration, using the 2020 major semiaxis and mean ellipse speed gives

\[
R=6.205\times10^6\ {\rm m},\quad V=99\ {\rm m/s},
\]

\[
Ro\approx0.121.
\]

The manuscript's \(Ro=0.198\) is therefore strongly dependent on its selection of a velocity statistic.

**Important result:** The qualitative conclusion \(Ro<1\) for the three planetary systems survives these corrections.

---

# 3. ALMA DSHARP — independent audit

## All 18 disks pass

I independently transcribed the stellar log masses from [Andrews et al. (2018), Table 1](https://arxiv.org/pdf/1812.04040) and radii from [Huang et al. (2018), Table 2](https://arxiv.org/pdf/1812.04041).

I then recomputed the SI radii, velocities, orbital periods and circulation proxies, and compared every record with the archived JSON.

| Disk | \(\log_{10}(M_*/M_\odot)\) | Radius (au) | \(V_K\) (m/s) | Result |
|---|---:|---:|---:|---|
| AS 209 | −0.08 | 139 | 2304.052 | PASS |
| DoAr 25 | −0.02 | 165 | 2265.989 | PASS |
| DoAr 33 | +0.04 | 27 | 6002.301 | PASS |
| Elias 20 | −0.32 | 64 | 2575.785 | PASS |
| Elias 24 | −0.11 | 136 | 2250.247 | PASS |
| Elias 27 | −0.31 | 254 | 1307.925 | PASS |
| GW Lup | −0.34 | 105 | 1965.192 | PASS |
| HD 142666 | +0.20 | 59 | 4881.729 | PASS |
| HD 143006 | +0.25 | 82 | 4386.244 | PASS |
| HD 163296 | +0.31 | 169 | 3273.832 | PASS |
| IM Lup | −0.05 | 264 | 1730.604 | PASS |
| MY Lup | +0.09 | 87 | 3541.931 | PASS |
| RU Lup | −0.20 | 63 | 2980.776 | PASS |
| SR 4 | −0.17 | 31 | 4398.644 | PASS |
| Sz 114 | −0.76 | 58 | 1630.368 | PASS |
| Sz 129 | −0.08 | 76 | 3115.967 | PASS |
| WaOph 6 | −0.17 | 103 | 2413.132 | PASS |
| WSB 52 | −0.32 | 32 | 3642.711 | PASS |

All 18 match within numerical floating-point tolerance.

The median results are correct:

| Quantity | Verified value |
|---|---:|
| Median dust radius | 84.5 au |
| Median SI radius | \(1.2641020\times10^{13}\) m |
| Median Keplerian speed | 2778.281 m/s |
| Median period | 899.836 years |
| Median circulation proxy | \(2.52177\times10^{17}\) m²/s |

I also independently reproduced the proposed \(R_{\rm CO}=2.5R_{\rm dust}\) sensitivity experiment.

| Exponent | Change |
|---|---:|
| Velocity | −0.003301 |
| Circulation | −0.003312 |
| Period | +0.003318 |

The README claim that all three changes remain below 0.005 passes.

### M8. DSHARP is presented as an observational velocity catalog

The velocity is entirely calculated from

\[
V_K=\sqrt{\frac{GM_*}{R_{\rm dust}}}.
\]

The stellar masses are inferred using stellar evolutionary models. The dust radius is defined by the aperture enclosing **95% of the continuum flux**, as specified in Huang et al. and directly in `raw_sources/dsharp_II_huang2018_arXiv1812.04041.tex:423`.

The study therefore combines measured continuum morphology with model-dependent stellar masses and predicted orbital velocities.

The individual disk regression produces

\[
V_K\propto R^{-0.4315},\qquad R^2=0.5023.
\]

This is understandable from the imposed Keplerian formula and variation in stellar masses. It provides no independent confirmation of the positive cross-regime velocity exponent.

The provenance tier is reasonable. The manuscript additionally needs a separate classification for **measured, inferred, modeled, and constructed velocities**.

---

# 4. Statistical adversarial tests

## M9. Component-wise medians manufacture a physically inconsistent representative vortex

**Location:** `analyze_vortices.py:794–806`, README line 80.

The README acknowledges this issue but substantially understates its magnitude.

For Micro-Vortices:

| Median quantity | Value | Actual source |
|---|---:|---|
| Radius | 40 µm | Bacteria |
| Velocity | 0.060 m/s | Water turbulence |
| Period | 0.005608 s | Hawkmoth |
| Circulation | \(6.786\times10^{-6}\) m²/s | Water turbulence |

The reported median point combines three different physical systems.

Reconstructing from its median radius and velocity gives

\[
\Gamma^*=2\pi R_{\rm med}V_{\rm med}
=1.5080\times10^{-5}\ {\rm m^2/s},
\]

which is **122.2% above** the reported median circulation.

Likewise,

\[
T^*=\frac{2\pi R_{\rm med}}{V_{\rm med}}
=0.004189\ {\rm s},
\]

which is **25.3% below** the reported median period.

Other discrepancies are also substantial.

| Regime | Reconstructed Γ relative to reported Γ | Reconstructed T relative to reported T |
|---|---:|---:|
| Micro-Vortices | +122.2% | −25.3% |
| Bathtub | −31.0% | −45.1% |
| Tornadoes | +30.7% | ≈0% |
| Cyclone core | −7.1% | +7.7% |
| DSHARP | −12.5% | +0.7% |
| SPARC | −12.8% | +6.2% |

### Does this destroy the global slopes?

Surprisingly, no.

| Construction | Γ exponent | Γ R² | T exponent | T R² |
|---|---:|---:|---:|---:|
| Published marginal medians | 1.17925 | 0.97925 | 0.82211 | 0.95730 |
| Reconstructed from median R,V | 1.17453 | 0.97953 | 0.82547 | 0.95940 |

The global exponent changes are below 0.005.

**The defect is severe for interpreting individual representative systems, but relatively small for these particular global slopes.**

## M10. Mixing heterogeneous Tier 2 benchmarks with catalogs makes the velocity result weighting-dependent

I repeated the regressions under multiple aggregation rules.

| Analysis | Number of points | Velocity exponent | R² |
|---|---:|---:|---:|
| Published regime medians | 11 | +0.1745 | 0.5137 |
| Tier 1 regime medians | 6 | +0.2438 | 0.7046 |
| Separate all Tier 2 systems | 18 | +0.2235 | 0.5524 |
| Separate Tier 2 systems, equal total regime weight | 18 | +0.1821 | 0.4701 |
| Individual observations, equal total regime weight | 82,158 | +0.1824 | 0.4688 |
| Regime medians weighted by N | 11 | **−0.2621** | 0.2757 |
| All individual rows, equal row weight | 82,158 | **−0.2175** | 0.2127 |

The two negative estimates are dominated by the terrestrial catalogs. They should not automatically replace the published fit. They estimate a different quantity.

Their significance is that **the sign itself depends on the choice of sampling unit**.

An equal-regime regression answers a question about the chosen taxonomy of systems. A pooled regression answers a question about the selected observations, which are overwhelmingly tornadoes.

Neither constitutes a naturally sampled population of vortices across the Universe.

I also enumerated all 54 possible selections of one real benchmark from each literature group while retaining the six catalog medians.

\[
0.1479\leq\gamma\leq0.2210
\]

\[
0.4325\leq R_V^2\leq0.5179.
\]

The positive descriptive trend survives that particular test. Its quantitative magnitude is sensitive to the benchmark choices.

## M11. Leverage reduction is misattributed, and the reported significance is fragile

The manuscript attributes the SPARC leverage reduction almost entirely to ALMA and giant planets.

I reconstructed the regression incrementally.

| Regression composition | SPARC leverage |
|---|---:|
| Original v1 six regimes | 0.9006 |
| v1 plus planetary storms and DSHARP | **0.6753** |
| v1 plus three small-scale regimes | **0.6711** |
| Full v2 | 0.4826 |

Approximately comparable leverage reductions arise from extending the small-scale end and adding the intermediate astrophysical systems.

The attribution in the executive summary is incorrect.

### Endpoint sensitivity

| Regression | Velocity exponent | R² | Nominal p |
|---|---:|---:|---:|
| All 11 | 0.1745 | 0.5137 | 0.0131 |
| Remove SPARC | 0.1339 | 0.2769 | **0.1182** |
| Remove He-4 | 0.2542 | 0.8479 | 0.00016 |
| Remove all three cosmic regimes | 0.0420 | 0.0250 | **0.7083** |
| Tier 1 only | 0.2438 | 0.7046 | 0.0366 |
| Tier 1 without SPARC | 0.2167 | 0.3648 | **0.2807** |
| Tier 1 without ALMA | 0.2358 | 0.6694 | **0.0905** |
| Tier 1 without modeled ROCI | 0.2398 | 0.6936 | **0.0799** |

He-4 has Cook's distance approximately **1.40**, making it particularly influential despite its lower leverage than SPARC.

I also computed an HC3 heteroskedasticity-robust standard error for the full velocity regression.

\[
\gamma=0.17453\pm0.09357
\]

Using a \(t_9\) reference distribution gives

\[
p\simeq0.095,\qquad
95\%\ {\rm CI}=[-0.037,\ 0.386].
\]

HC3 is itself imperfect with eleven selected systems. This sensitivity nevertheless demonstrates that the advertised \(p=0.0131\) depends substantially on the conventional OLS uncertainty assumptions.

## M12. The geometric-identity argument overstates what mathematics guarantees

README line 94 claims that the explicit radius factor guarantees \(R^2>0.95\).

Let

\[
x=\log R,\qquad y=\log V,
\]

and define

\[
q=\frac{\sigma_y}{\sigma_x},\qquad
\rho=\operatorname{corr}(x,y).
\]

For physically paired values,

\[
R^2_{\Gamma}=
\frac{(1+\rho q)^2}{1+q^2+2\rho q},
\]

\[
R^2_T=
\frac{(1-\rho q)^2}{1+q^2-2\rho q}.
\]

Neither expression guarantees a threshold of 0.95.

I randomly permuted the eleven median velocities 200,000 times, preserving all radii and reconstructing Γ and T.

| Null distribution | Median R² | 5th–95th percentile |
|---|---:|---:|
| Γ versus R | 0.9453 | 0.9407–0.9675 |
| T versus R | 0.9456 | 0.9408–0.9672 |

The manuscript's underlying intuition is correct. Large geometric R² values arise even after destroying the radius–velocity association. The specific claimed guarantee is false.

The paper should publish the permutation benchmark and emphasize the velocity regression.

---

# 5. Additional MAJOR defects

## M13. The six-catalog scaling regression actually uses five archives

Galaxy Zoo contributes no radius–velocity point to the scaling analysis.

IBTrACS contributes two.

The six Tier 1 regression points consist of:

- NOAA SPC
- IBTrACS core
- AVISO+
- IBTrACS outer
- ALMA DSHARP
- SPARC

Thus, these are **six regime summaries from five archives**.

Moreover, all 2,125 outer-cyclone storm identifiers also occur in the core analysis. Only 1,581 share the same selected observation row. The remaining 544 use different epochs.

The outer speed is derived from the inner wind through an assumed Rankine exponent. Treating both as independent empirical evidence inflates the apparent number of independent regimes.

## M14. The causal explanation for the classical/cosmic slope is unsupported

README line 96 attributes rising velocities to progressively deeper gravitational potentials.

This is inappropriate for planetary weather vortices. Jupiter's storm winds do not follow a point-mass orbital velocity around the storm center.

The three cosmic points represent fundamentally different dynamics:

- Atmospheric pressure gradients and planetary rotation.
- Circumstellar orbital motion.
- Galactic gravitational potentials and rotation curves.

The cosmic regression has only **one residual degree of freedom**. Its \(R^2=0.9992\) is visually striking but provides weak evidence of generality. An exhaustive permutation of the three velocities produces an absolute-correlation tail probability of \(1/6\).

Remove the proposed common gravitational explanation.

## M15. The terrestrial regression table disagrees with the archived results

README line 90 conflicts with `results/vortices_summary.json:1373–1427`.

| Statistic | README | Reproduced JSON |
|---|---:|---:|
| Γ exponent | 1.132 ± 0.233 | **1.112 ± 0.225** |
| Γ R² | 0.8872 | **0.8906** |
| T exponent | 0.858 ± 0.242 | **0.838 ± 0.245** |
| T R² | 0.8075 | **0.7961** |
| Velocity p | 0.6261 | **0.6259** |
| Maximum leverage | 0.5567 | **0.7662** |

The other five regression rows reproduce to their displayed precision.

## M16. Galaxy Zoo bias subtraction lacks a valid calibration model

The raw counts, fitted dipole, and hemisphere split reproduce.

[Land et al. (2008)](https://arxiv.org/pdf/0803.3247) reports:

- Monochrome classifications of 839 CW and 923 ACW.
- Mirrored classifications of 864 CW and 905 ACW.
- Joint agreement of 739 CW and 739 ACW.

The script performs

\[
0.519056-(0.511588-0.5)=0.507468.
\]

The arithmetic is correct. The statistical interpretation assumes that the mirrored sample's entire departure from 50% is an additive bias transferable to the full Galaxy Zoo release.

That assumption requires justification. Mirroring also reverses the physical handedness signal, and the selection mechanisms differ. The paired monochrome observations contain relevant calibration information that the script discards.

The quoted ±1.2 percentage points approximately matches binomial sampling uncertainty, but the script does not calculate or propagate the calibration uncertainty.

The absence of a detected dipole is defensible. Treating the corrected 50.75% as an established estimate of cosmic isotropy overreaches.

---

# 6. MINOR defects

| ID | Defect | Correction |
|---|---|---|
| m1 | The eleven fitted medians span **30.280 decades**, rather than 31.03. The six Tier 1 medians span 19.028 decades, rather than 21.48. | Distinguish extrema of individual records from regression-domain spans. |
| m2 | The He-3 circulation and period in the README disagree with the script. | Use \(6.6152\times10^{-8}\) m²/s and \(3.5383\times10^{-6}\) s. |
| m3 | The JSON contains seven literal `NaN` values, which violate strict JSON syntax. | Serialize missing Rossby values as `null` and use `allow_nan=False`. |
| m4 | The script computes hashes but never compares them against independently trusted reference hashes. | Describe this as a locally generated checksum manifest and archive the acquisition URLs and versions. |
| m5 | The script maps pre-2007 Fujita ratings onto the same EF velocity midpoints as modern tornadoes. The [original F-scale ranges differ](https://www.weather.gov/oun/efscale). | Use era-specific proxies or label the conversion as an EF-equivalent approximation. |
| m6 | SPARC's selected sample includes 18 irregular galaxies, three blue compact dwarfs and three S0 galaxies. | Replace “135 spiral galaxies” with “135 disk galaxies with positive \(V_{\rm flat}\).” |
| m7 | The quoted factor 634.5 compares entire regime medians, rather than matched 40 km observations. | Label it accordingly. My independent 35–45 km restriction gives a similar factor of **653.2**, supporting the qualitative result. |
| m8 | The DSHARP parser silently skips missing names and malformed numbers, and the VizieR error attribution lacks an archived comparison. | Assert 18 unique matches, preserve source uncertainties, and document the discrepant VizieR records. |

The terrestrial and cosmic radius descriptions in the regression table also need slightly wider upper bounds to include their actual maximum median radii.

---

# 7. What survived the attempted falsification

Several important results withstand the audit.

| Claim | Referee assessment |
|---|---|
| 31.03 decades from selected physical extrema | **PASS** |
| 21.48 decades from public catalog extrema | **PASS** |
| He-4 effective core parameter of 1.28 Å | **PASS**, model-dependent |
| Na-23 healing length | **PASS** |
| La Porta microscale conversions | **PASS** |
| All 18 DSHARP stellar masses and radii | **PASS** |
| All 18 DSHARP calculated velocities, periods and circulations | **PASS** |
| ALMA gas-radius sensitivity below 0.005 | **PASS** |
| Reproduction of archived analysis JSON in memory | **PASS** |
| Local SHA-256 manifest agreement | **PASS** |
| Qualitative hurricane–ocean eddy Rossby contrast | **PASS** |
| Planetary characteristic Rossby numbers below unity | **PASS** |
| Galaxy Zoo raw counts and absence of detected dipole | **PASS** |
| Statistically established quantum reversal | **FAIL** |
| Exact verification of every literature benchmark | **FAIL** |
| Complete v2 figure reproduction | **FAIL** |

The strongest surviving empirical result is arguably the enormous difference in Rossby number between tropical cyclone cores and ocean eddies of comparable size. It persists under direct radius matching and has a straightforward physical interpretation.

---

# 8. Mandatory revisions before acceptance

1. **Correct the Rb-87, bacterial and planetary benchmarks.** Include primary-paper page, equation, table or figure references for every adopted number.
2. **Remove the quantum breakpoint discovery claim** and the universal quantum core-edge maximum assertion.
3. **Separate provenance from measurement type.** Explicitly distinguish measured quantities, inferred quantities, theoretical scales and constructed proxies.
4. **Publish individual literature points alongside regime summaries**, including uncertainties and experimental conditions.
5. **Report the grouping, weighting, endpoint-deletion and robust-error sensitivity tests.**
6. **Correct the terrestrial fit table** and the attribution of leverage reduction.
7. **Qualify the Galaxy Zoo calibration** and restrict conclusions to the actual dipole and hemisphere tests performed.
8. **Repair the figure generator, JSON serialization and archived reproducibility materials.**

## Final assessment

The manuscript has a viable contribution as a comparative, multiscale atlas of rotating physical systems. Its extraordinary numerical range is genuine under the stated endpoint conventions, and the DSHARP ingestion is sound.

The central weakness is the conversion of selected, heterogeneous theoretical and observational scales into apparently comparable empirical measurements, followed by stronger statistical and causal conclusions than those measurements support.

**VERDICT: REVISE — major revision required.**