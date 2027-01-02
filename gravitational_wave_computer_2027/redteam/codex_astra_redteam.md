# Referee report — Gravitational-Wave Supertask Computer

**Verdict: MAJOR_REVISION**

The continuum Einstein–scalar equations are correct. The numerical implementation contains a demonstrable instability that compromises the principal collapse results. The computational experiments are interesting, but the evidence currently supports a conditional scalar-field model of an information–gravity tradeoff. Claims of experimentally established black-hole censorship, Choptuik universality, or gravitational-wave computation are premature.

I reviewed all five requested files, reran selected simulations using the compiled library, and independently analyzed the spatial discretization.

## 1. GR PDE and numerical audit

### 1.1 Continuum equations — PASS

Define \(S=\sum_m(\Phi_m^2+\Pi_m^2)\), with \(G=c=1\) and canonically normalized scalar fields.

| Equation | Implemented expression | Verdict |
|---|---|---|
| Scalar evolution | \(\partial_t\Phi_m=\partial_r[(\alpha/a)\Pi_m]\) | Correct |
| Conjugate evolution | \(\partial_t\Pi_m=r^{-2}\partial_r[r^2(\alpha/a)\Phi_m]\) | Correct |
| Volume-coordinate transformation | \(3\partial_{r^3}[r^2(\alpha/a)\Phi_m]\) | Correct |
| Hamiltonian constraint | \(\partial_r\ln a=(1-a^2)/(2r)+2\pi rS\) | Correct |
| Polar slicing | \(\partial_r\ln(\alpha/a)=(a^2-1)/r\) | Correct |
| Central expansion | \(\ln a=(2\pi/3)S(0)r^2+O(r^4)\) | Correct |
| Exterior normalization | \(\alpha(R)=1/a(R)\) | Correct for vacuum matching |
| Misner–Sharp mass | \(m=r(1-a^{-2})/2\) | Correct |
| Compactness | \(C=2m/r=1-a^{-2}\) | Correct |

Every continuum sign and normalization checks out against the [standard Einstein–scalar formulation](https://link.springer.com/article/10.12942/lrr-1999-4).

The Hamiltonian constraint also implies

\[
m_{,r}=2\pi r^2 S/a^2\geq0.
\]

An independent consistency diagnostic should evaluate the remaining Einstein evolution equation,

\[
a_{,t}=4\pi r\alpha\sum_m\Phi_m\Pi_m,
\]

which is currently unchecked.

### 1.2 Fatal numerical instability — FAIL

**This is the most serious finding.**

I reconstructed the flat-space semi-discrete evolution operator from `einstein_scalar.c:143–194`, including its origin treatment, outer boundary and Kreiss–Oliger dissipation.

At the production settings \(\epsilon_{\rm KO}=0.04\), CFL \(=0.35\), the operator possesses an unstable eigenmode

\[
\lambda\Delta r\simeq0.039653+1.006683i.
\]

The RK4 amplification factor is **1.013954 per timestep**. Approximately 99.1% of this eigenmode's squared amplitude lies in the first eight radial cells. I reproduced the eigenvalue across multiple resolutions.

This instability exists in Minkowski spacetime. Gravity is unnecessary to produce it.

The saved production histories independently expose the problem.

| Headline experiment | Maximum relative mass drift |
|---|---:|
| Factor 15, ECC 1× | **241.53%** |
| Factor 21, ECC 1× | **240.96%** |
| Factor 15, ECC 3× | **250.61%** |
| Factor 15, ECC 5× | **208.71%** |

For an independent alternating-register rerun at \(N=600,\ U_n=0.0096\):

| KO coefficient | Peak compactness | Maximum mass drift |
|---:|---:|---:|
| 0.04 | 0.41077 | 182.64% |
| 0.08 | 0.02798 | 0.74% |

The production result is extraordinarily sensitive to numerical dissipation. Increasing dissipation alone does not establish stability.

One important qualification emerged from rerunning factoring 15, cycle 7. The mass drift was 0.94% through the final detector window and subsequently grew to 241.53%. Thus the decoded answer may survive even when the reported peak compactness is spurious.

**Required repair:** replace or stabilize the origin discretization using an energy-stable spherical scheme, demonstrate flat-space stability, and regenerate the entire verification and production suite.

### 1.3 ADM conservation and convergence — PARTIAL PASS

The supplied single-pulse verification gives:

| \(N\) | \(C_{\max}\) | Maximum mass drift |
|---:|---:|---:|
| 400 | 0.282019 | 2.622% |
| 800 | 0.280472 | 0.618% |
| 1600 | 0.279788 | 0.152% |

- Initial mass Richardson order is 2.006.
- Peak compactness order is only 1.179.
- Detector-integral differences increase under refinement. The observed three-grid order is approximately −0.69.
- RK4 time integration does not confer fourth-order accuracy on the second-order spatial and constraint discretizations.

The reported ADM quantity is actually finite-radius Misner–Sharp mass \(m(R)\). Its identification with ADM mass requires appropriate exterior conditions. Boundary flux must be accounted for whenever radiation escapes.

The successful short single-pulse test cannot validate the unstable multi-packet experiments.

### 1.4 Horizon detection — FAIL as a literal horizon claim

`gw_supertask_computer.py:95` uses \(C_{\rm stop}=0.90\), despite documentation claiming 0.95.

A marginal spherical trapped surface requires \(2m/r=1\). Polar-areal coordinates become singular there, and lapse collapse can freeze evolution in coordinate time. The current flag establishes only a **high-compactness stopping criterion**.

The high-amplitude anomalies are reproducible finite-time artifacts. At \(N=550,\ U_1=0.025,\ R_{\rm ecc}=5\):

- Standard endpoint \(t=13.25\) gives \(C_{\max}=0.89572\).
- Extending the same evolution produces \(C=0.90\) at \(t=13.47675\).

The published sweep instead credits this configuration with two surviving cycles. That apparent reversal of the ECC penalty is artificial.

Additionally, `einstein_scalar.c:72–101` clips \(\ln a\) between −0.5 and 4.5. The lower bound permits negative numerical mass. Every clipping event should invalidate or explicitly flag the run.

### 1.5 Choptuik critical collapse — FAIL

The Richardson and bisection experiments do not establish Choptuik critical phenomena.

| Quantity | Reported value | Expected |
|---|---:|---:|
| \(U_*^{(1)}\) | 0.0671171 | Family-dependent |
| \(U_*^{(3)}\) | 0.0393016 | \(U_*^{(1)}/\sqrt3\) |
| \(U_*^{(5)}\) | 0.0300158 | \(U_*^{(1)}/\sqrt5\) |
| 1×/3× ratio | 1.70775 | 1.73205 |
| 1×/5× ratio | 2.23606 | 2.23607 |

For identical channels, the reduction to one scalar of amplitude \(\sqrt{R_{\rm ecc}}U\) is exact. The 1.40% discrepancy for three channels therefore demands investigation.

I found the immediate failure of the bisection assumption. At \(N=600,\ t_{\rm end}=14\):

| Single-field amplitude | \(C_{\max}\) | Stop triggered |
|---:|---:|---|
| 0.0675 | 0.90031 | Yes |
| 0.0680 | 0.88916 | No |
| 0.068075 | 0.90026 | Yes |

The numerical predicate is nonmonotonic. Twenty bisections provide false precision.

A genuine Choptuik verification should recover the mass-scaling exponent \(\gamma_{\rm crit}\approx0.374\) and/or discrete self-similar echoing period \(\Delta\approx3.44\), with adequate refinement and uncertainty analysis. See [Gundlach's critical-collapse analysis](https://arxiv.org/abs/gr-qc/9604019).

## 2. Physical model and honesty audit

| Claim | Referee assessment |
|---|---|
| Nonlinear gravitational self-focusing | Genuine physics of the continuum model |
| Exact Misner–Sharp mass relation | Yes, evaluated on a numerical metric |
| Lapse collapse and gravitational propagation delay | Present in the equations |
| Universal gravitational coupling | Correct through \(T_{\mu\nu}=\sum_mT_{\mu\nu}^{(m)}\) |
| Choptuik critical collapse | Supported by the underlying theory, unverified here |
| Vacuum spin-2 gravitational waves | Absent |
| Continuous collapsing Zeno spacetime | Absent |
| Dynamical AMR | Absent |
| Exact conserved physical energy per bit | Unestablished |

By [Birkhoff's theorem](https://homepage.univie.ac.at/piotr.chrusciel/SummerSchool2014/Marc_Mars_Introduction_to_GR_ESI.pdf), spherical vacuum gravity has no propagating gravitational radiation. Radiative spin-2 multipoles begin at \(\ell=2\). These experiments evolve spherical scalar **matter** coupled to GR.

Three additional qualifications are essential.

**Energy scaling.** For an isolated weak-field Gaussian,

\[
E_{\rm packet}\simeq4\pi\sqrt{\frac{\pi}{2}}\frac{U^2}{\sigma}.
\]

Consequently, \(U_n=U_1/\sqrt{L_n}\) is appropriate for an imposed constant-energy budget in rescaled coordinates. Packet interference and nonlinear gravitational binding prevent exact additive bit energies. Landauer and quantum-detectability arguments can motivate an energy budget, but neither establishes this particular scaling universally.

**Zeno clock.** Each cycle initializes fresh fields and constraints. No residual radiation, metric history, confinement apparatus or controller stress-energy is carried forward. This is a sequence of rescaled initial-value problems on uniform meshes. Even the advertised resolution is slightly inaccurate: the six-bit \(N=600\) domain has \(\Delta r=0.02125\), approximately 14.12 cells per Gaussian width.

**Shapiro delay.** The code measures window-restricted peak offsets relative to nominal flat arrival times. Incoming packets overlap outgoing packets at the detector. In my flat-space \(N=600\) alternating-register test, the first two normalized readout magnitudes were only 0.139 and 0.081. A matched flat-space subtraction and directional signal separation are necessary before interpreting these offsets as gravitational delays.

## 3. Programs and error-correction paradox

### 3.1 Computational claims

| Experiment | Saved result | Assessment |
|---|---|---|
| Factor 15, 1× | \(3\times5\), eight cycles, zero errors | Correct recorded answer |
| Factor 21, 1× | Nine cycles, stop during cycle ten | Required ten cycles, but corruption begins during cycle eight |
| Factor 35, 1× | Nine cycles, stop during cycle ten | Would require 24 ideal cycles |
| Factor 15, 3×/5× | Seven completed cycles each | Correctly reported for these program histories |
| Nilakantha π | 3/2/2 reported digits | Misleading precision attribution |
| Life blinker | First corruption at generations 7/6/5 | Correct recorded first-error indices |

The restoring-division arithmetic and ideal cycle counts are correct. However:

- Python performs the arithmetic. The PDE transports register encodings.
- Factoring ignores decoded divisor corruption. A corrupted zero remainder could produce a false factor without an independent divisibility check.
- `run_factoring_program` checks its cycle limit before accepting a factor found exactly on the limit.
- The π estimate is accumulated in Python floating point. The six-bit decoded value is never fed back. The best relevant six-bit fraction is \(3+9/64=3.140625\). The reported digit scores measure the host estimate's absolute error on clean cycles.
- Life feeds corruption back only once (`gw_supertask_computer.py:396–399`). Subsequent decoded errors are ignored.
- Truncated or wholly unobserved detector windows are decoded as ordinary bits. They should be recorded as erasures.

The weak-field NOT, NAND and XOR truth tables pass. NAND and XOR depend on coincident packet superposition and externally supplied nonlinear thresholding. The simulations do not establish an autonomous all-wave universal computer.

### 3.2 ECC tradeoff

The numerical records accurately report the following benchmark at \(U_1=0.0012,\ \gamma=0.5\).

| ECC | Cycle-3 errors | BER | Completed cycles \(N=600\) | \(N=1200\) |
|---|---:|---:|---:|---:|
| 1× | 44/240 | 18.33% | 9 | 9 |
| 3× | 32/240 | 13.33% | 7 | 7 |
| 5× | 29/240 | 12.08% | 6 | 7 |

The majority-vote mathematics is sound for independent detector noise. Using the noiseless detector integrals and the specified Gaussian distribution, I obtain expected BERs of approximately **20.88%, 15.33%, and 13.76%**, respectively, consistent with the Monte Carlo observations.

However, the noise Monte Carlo uses \(N=400\), while compactness and survival use \(N=600\). Only 40 six-bit trials are sampled per ECC level. The 3× versus 5× distinction is statistically weak.

The 5× convergence failure is significant. At \(N=1200\), its last completed cycle reaches \(C_{\max}=0.887592\), just below the arbitrary 0.90 cutoff.

### 3.3 Why the logarithmic penalty appears

For identical repeated fields, fixed per-copy energy and a common amplitude threshold,

\[
\sqrt{R_{\rm ecc}}U_1\gamma^{-(n-1)/2}\simeq U_*.
\]

Therefore the predicted continuous cycle penalty is

\[
\boxed{\Delta n=\frac{\ln R_{\rm ecc}}{\ln(1/\gamma)}}.
\]

For halving compression, this gives 1.585 cycles for 3× and 2.322 cycles for 5×. Integer rounding naturally produces losses of 1–2 and 2–3 cycles.

All eight saved \(\gamma=0.5\) sweep points through \(U_1=0.014\) are consistent with those ranges. Above that range the finite-time classification breaks down.

**The logarithmic result is principally an analytical consequence of the imposed scaling and identical-field symmetry.** It is not an independent discovery of a universal gravitational limit on error correction. At fixed total energy, rescaling each copy by \(1/\sqrt{R_{\rm ecc}}\) removes this gravitational penalty, while changing the detector-SNR problem.

## 4. Mandatory wording for REPORT.md and README.md

I would require the following statements in both documents, verbatim or substantively equivalent.

1. **Model identity.** “We simulate spherically symmetric Einstein–massless-scalar gravity with multiple matter fields. Vacuum spin-2 gravitational-wave computation lies outside the model.”

2. **Numerical validity.** “The current discretization exhibits a growing origin-localized numerical mode and order-unity mass drift in some production runs. Quantitative strong-field results remain provisional pending stabilization and convergence testing.”

3. **Horizon criterion.** “Collapse denotes the first numerical crossing of \(\max_r(2m/r)=0.90\), used as a compactness proxy. No apparent or event horizon is explicitly located.”

4. **Coordinate limitations.** “Polar-areal lapse collapse can delay threshold crossings beyond the simulation endpoint. High-amplitude nonmonotonic survival results are unreliable.”

5. **Critical collapse.** “The verification suite explores a finite-resolution compactness threshold. Choptuik scaling, echoing and universality have yet to be demonstrated.”

6. **Cycle independence.** “Each Zeno cycle is a freshly initialized, uniformly discretized, rescaled initial-value problem. Residual field energy and continuous spacetime evolution between cycles are omitted.”

7. **Energy assumption.** “Approximately constant weak-field energy per physical copy is an imposed resource assumption. Classical scale-invariant Einstein–scalar gravity alone supplies no universal minimum bit energy.”

8. **Computation.** “An external classical controller performs program arithmetic, state transitions and decoding. The simulated fields carry register representations through a nonlinear gravitational channel.”

9. **Precision and reliability.** “Reported π precision refers to the host-computed series estimate. Completed cycles can contain decoding errors, and threshold-free survival does not guarantee correct computation.”

10. **ECC scope.** “The observed tradeoff assumes independent additive Gaussian detector noise and fixed energy per redundant copy. The predicted logarithmic cycle penalty depends on those assumptions and a common collapse threshold.”

11. **Resolution uncertainty.** “At the headline amplitude, the alternating-register 5× benchmark completes six cycles at \(N=600\) and seven at \(N=1200\). Its survival count is resolution-sensitive.”

12. **Scope of conclusions.** “These experiments provide no proof that general relativity universally prohibits supertasks, hypercomputation or fault-tolerant gravitational-wave computers.”

---

**Final recommendation: MAJOR_REVISION.** Preserve the analytical ECC scaling argument and the scalar-field computational experiments. Repair the numerical instability before defending any quantitative collapse boundary. No amount of careful wording can substitute for that repair.