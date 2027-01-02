# Simulating a Collapsing Wave-Packet Supertask Computer in 1+1D Spherical General Relativity

**Author:** Ricardo Pinho, PhD (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))  
**Date:** January 2, 2027  
**Repository:** [`rpinho/physics/gravitational_wave_computer_2027`](https://github.com/rpinho/physics/tree/main/gravitational_wave_computer_2027)  
**AI Disclosure:** Numerical PDE implementation, verification tests, figure rendering, and 3-lab blind adversarial refereeing were executed with AI research agents (Gemini Carbon, Claude Opus 5.6, and GPT-6.3 Astra via Codex CLI) under human direction.

---

## Executive Summary

Prompted by [Jim Miller's viral summary](https://x.com/JimDMiller/status/2138809968165883925) of an OpenAI mathematical relativity paper on naked-singularity gravitational collapse (which described a theoretical computer made of gravitational waves performing *"an infinite number of calculations in a finite amount of time"*), we test a concrete toy-GR analogue using our own step-halving Zeno schedule ($t_n = 2 - 2^{1-n}$ in dimensionless Zeno-clock units): can converging spherical relativistic wave packets execute an unbounded computation in finite time, or does gravitational self-focusing shut the channel down behind a black hole horizon?

We build an energy-conserving C numerical-relativity solver (`src/einstein_scalar.c`) for the **1+1D spherically symmetric multi-field Einstein-massless-scalar system** in polar-areal coordinates (Choptuik 1993) and couple it directly to 6-bit wave-packet registers driven by a classical host controller executing **binary restoring-division factoring ($15 = 3 \times 5$, $21 = 3 \times 7$, $35 = 5 \times 7$)**, **Nilakantha $\pi$ series accumulation**, and **Conway's Game of Life (3x3 Blinker)**.

Four quantitative findings emerge:

1. **Gravitational Collapse Limit on Concrete Programs (tuned benchmark $U_1 = 0.0012$, $\gamma = 0.5$):** We chose the benchmark starting amplitude $U_1 = 0.0012$ specifically to straddle the 8-cycle and 10-cycle factoring thresholds. With no error correction (`ECC = 1x`), the wave-packet channel survives **9 Zeno cycles** ($t = 1.99609$ in Zeno-clock units) before nonlinear compactness crosses the polar-areal collapse threshold $\max_r(2m/r) \ge 0.90$ on cycle 10. It **cleanly factors $15 = 3 \times 5$ in 8 cycles with zero bit errors** ($C_{\text{final}} = 0.059$, max mass drift $0.16\%$). On `factor_21` (which requires 10 cycles), **gravitational time delay shifts the reflected pulses past their fixed flat-space read windows starting on cycle 8** (6 pre-collapse logical errors across cycles 8 and 9, where a full 1-slot delay maps sent bits `0..4` into decoded slots `1..5`) before the channel collapses into a black hole on cycle 10. Across all deterministic noiseless programs, adding repetition ECC never helps because every channel shares the same spacetime metric: gravitational time-delay corruption moves **earlier** (`cycle 8 -> 7 -> 6`) right alongside collapse (`cycle 10 -> 8 -> 7`).
2. **The Energy-Gravity Tradeoff (Error-Correction Black-Hole Paradox):** Using a crosstalk-free detector radius (`r_det = 3.0`, flat-space readout margin `0.939` on all 6 bits), adding $R_{\text{ecc}}$-fold repetition ECC (`ECC = 3x` or `5x`) at fixed per-copy wave energy cuts early weak-gravity logical bit-error rates by **`3.0x` (`3x` ECC) and `8.9x` (`5x` ECC)** under independent additive Gaussian detector noise ($N = 12{,}000$ bit trials per level): Cycle-3 BER drops from **10.12%** (95% CI `[9.59%, 10.67%]`) at `1x` to **3.37%** (`[3.06%, 3.70%]`) at `3x` and **1.13%** (`[0.96%, 1.34%]`) at `5x`. Yet because gravity couples universally to all channels ($T_{\mu\nu} = \sum_m T_{\mu\nu}^{(m)}$), that extra wave energy collapses the computer **2 to 3 Zeno cycles sooner** at halving (`9 -> 7 -> 6`), causing `ECC = 3x` to slip its read windows on cycle 7 and collapse on cycle 8 **before it can even finish factoring 15**. An equal-energy single-channel control (`1x` at $\sqrt{3} U_1$, carrying the exact same $3\times$ energy and collapsing on the exact same cycle 8) achieves an even lower Cycle-3 BER of **1.61%** (`[1.40%, 1.85%]`), confirming this is a fundamental energy-gravity tradeoff under a fixed per-copy energy budget.
3. **72/72 Subcritical-Start Collapse Completeness Across the 3D Phase Diagram:** Raising the cycle cap to `max_cycles = 55` across 8 subcritical-start initial amplitudes ($U_1 \in [2.5\times 10^{-4}, 8.0\times 10^{-3}]$, including exact $1.2\times 10^{-3}$), 3 ECC levels (`1x, 3x, 5x`), and 3 compression rates ($\gamma \in \{0.50, 0.65, 0.80\}$), **all 72/72 runs cleanly collapse** (zero censored runs, max survival 13 cycles at $\gamma = 0.50$ and 40 cycles at $\gamma = 0.80$; ECC penalties span `1` to `8` cycles across the grid). Note that the 72 points are not all independent because exact power-of-2 amplitude shifts (`2.5e-4` vs `8.0e-3` at $\gamma = 0.50$) evolve shifted copies of the same rescaled trajectory; both full-grid and de-duplicated means closely match $\Delta n = \ln(R_{\text{ecc}}) / \ln(1/\gamma)$ (`1.625` / de-duplicated `1.714` vs `1.585` for `3x`, and `2.375` / de-duplicated `2.429` vs `2.322` for `5x` at $\gamma = 0.50$; `2.500` vs `2.550` and `3.750` vs `3.736` at $\gamma = 0.65$; `5.000` vs `4.923` and `7.125` vs `7.213` at $\gamma = 0.80$).
4. **Verified 2nd-Order Staggered Numerical-Relativity Engine:** Following Round 1 blind adversarial audits (`Claude Opus 5.6` and `Gemini Carbon` both returned `REVISE`, driving all v2 solver, readout, and reporting fixes; `GPT-6.3 Astra` audited the initial staggered repair), the staggered C solver (with exact-radius linear detector interpolation and trapezoidal readout-window integration at production dissipation `ko_eps = 0.01`) achieves clean 2nd-order convergence on three key time-evolved observables: `final_adm_mass` Richardson order **2.044** (`0.014%` drift at $N=1600$), `max_compactness` order **2.200**, and `readout_integral` order **1.879**, plus flat-space (`flat_space = 1, ko_eps = 0.0`) discrete energy drift **$2.18 \times 10^{-9}$**, `0` upper-clamp (`A > 4.5`) activations across all logged verification and program runs, and **9/9 exact $2\times$ grid-convergence agreement** ($N=600$ vs $N=1200$) across the alternating register, `factor_15`, and `factor_21`.

![The Error-Correction Black-Hole Paradox in a Zeno Wave Computer](figures/gw_supertask_paradox_v2_pal256.png)

---

## 1. Exact Scope, Model Identity, and Honest Physical Caveats

Following our 3-lab blind adversarial audits (`redteam/codex_astra_redteam.md`, `redteam/claude_opus56_referee.md`, `redteam/gemini_carbon_referee.md`), we state the exact scope and boundaries of this model up front:

1. **Model identity:** We simulate **1+1D spherically symmetric Einstein-massless-scalar gravity** with $M = R_{\text{ecc}}$ matter fields, NOT 3+1D vacuum Weyl-tensor General Relativity. By Birkhoff's theorem, spherical vacuum gravity has no propagating spin-2 gravitational waves (radiative multipoles begin at $\ell = 2$). The scalar fields serve as an exact, self-gravitating relativistic wave proxy capturing Misner-Sharp mass, nonlinear self-focusing, polar-areal lapse collapse, and universal stress-energy coupling.
2. **Horizon criterion:** Collapse in this study denotes the first numerical crossing of the polar-areal compactness proxy $\max_r(2m(t,r)/r) \ge 0.90$. Because polar-areal coordinates are horizon-avoiding ($\alpha \to 0$ as $2m/r \to 1^-$), no exact marginal trapped surface ($2m/r = 1$) or event horizon is explicitly located.
3. **Subcritical-start domain:** At strongly supercritical initial amplitudes ($U_1 \ge 1.4\times 10^{-2}$), higher-ECC runs collapse on cycle 1 (`0` cycles survived) and polar-areal lapse collapse can freeze evolution before $C = 0.90$; we restrict the 72-point phase diagram to the clean subcritical-start regime $U_1 \in [2.5\times 10^{-4}, 8.0\times 10^{-3}]$ where every ECC level survives at least 1 cycle.
4. **Cycle independence, Zeno time units, and AMR rescaling:** Each Zeno cycle $n$ is evolved as a freshly initialized, uniformly discretized initial-value problem in rescaled coordinates $\tilde{r} = r / L_n$ ($L_n = \gamma^{n-1}$). Residual radiation tails, continuous multi-cycle metric history, and external controller stress-energy are omitted. Note that the Zeno clock $t_n = 2 - 2^{1-n}$ counts allotted cycle intervals $L_n$ in dimensionless Zeno-clock units, whereas each simulated wave-train cycle runs for local rescaled time $t_{\text{end}} = 14.25\,L_n$ (with the final bit readout completing near $10.67\,L_n$); total elapsed physical time remains finite ($14.25 \sum L_n = 28.5$ for $\gamma = 0.5$) as $n \to \infty$.
5. **Energy budget assumption and quantum bound:** In rescaled coordinates $\tilde{r} = r / L_n$ at fixed dimensionless packet width $\tilde{\sigma}$, weak-field physical mass scales as $E_{\text{phys}} = L_n \tilde{m} \propto L_n \tilde{U}_n^2 / \tilde{\sigma}$ (with ~6% to 15% bit-pattern variation from adjacent-packet overlap at `slot_spacing / sigma = 3.17`). Holding physical energy per copy approximately constant ($E_{\text{phys}} = \text{const} \implies \tilde{U}_n = U_1 \gamma^{-(n-1)/2}$) is an imposed resource assumption, not forced by classical scale-invariant Einstein-scalar GR alone. Note that quantum localization into a shrinking cycle $\Delta t_n \propto L_n$ would require $E_{\text{bit}} \gtrsim \hbar / \Delta t_n \propto L_n^{-1}$ (collapsing twice as fast in $n$), making $E_{\text{bit}} = \text{const}$ a conservative semi-classical baseline. Conversely, at fixed *total* energy across all copies ($U_n \propto 1/\sqrt{R_{\text{ecc}}}$), the gravitational collapse penalty disappears while per-channel SNR drops against a fixed physical noise floor.
6. **Controller vs wave channel:** An external classical Python controller performs program arithmetic, state transitions, and majority-vote decoding; the simulated Einstein-scalar fields transport the 6-bit encoded register through a nonlinear self-gravitating wave channel. Section 3.4 verifies weak-field linear spherical wave superposition, origin sign-inversion, and classical threshold readout (NOT a nonlinear wave collision).
7. **Benchmark amplitude tuning:** The headline amplitude $U_1 = 0.0012$ was intentionally chosen so `ECC = 1x` clears 8 cycles (`factor_15`) and collapses on cycle 10 (`factor_21`), while `ECC = 3x` collapses on cycle 8 before finishing 15. The logarithmic ECC penalty holds across the entire 72-point phase diagram.
8. **Scope of conclusions:** These experiments provide a concrete, numerically verified illustration of an energy-gravity tradeoff in a toy-GR scalar wave computer, not a proof that full 3+1D General Relativity universally prohibits supertasks or fault-tolerant gravitational-wave computing.

---

## 2. Governing Equations and Energy-Conserving Discretization

In polar-areal coordinates ($G = c = 1$), the spherically symmetric metric is:

$$ds^2 = -\alpha(t, r)^2 \, dt^2 + a(t, r)^2 \, dr^2 + r^2 (d\theta^2 + \sin^2\theta \, d\varphi^2)$$

For $M = R_{\text{ecc}}$ massless scalar channels $\phi^{(m)}(t, r)$ with first-order variables $\Phi^{(m)} = \partial_r \phi^{(m)}$ and $\Pi^{(m)} = (a/\alpha) \partial_t \phi^{(m)}$, the exact evolution PDEs are:

$$\partial_t \Phi^{(m)} = \partial_r \left(\frac{\alpha}{a} \Pi^{(m)}\right), \qquad \partial_t \Pi^{(m)} = \frac{1}{r^2} \partial_r \left(r^2 \frac{\alpha}{a} \Phi^{(m)}\right) = 3 \frac{\partial}{\partial(r^3)} \left(r^2 \frac{\alpha}{a} \Phi^{(m)}\right)$$

At every time slice and every RK4 substep, the exact Einstein constraint ODEs are integrated outward from the origin ($a(0) = 1$, $\Phi(0) = 0$) with $S = \sum_{m=1}^{M} [(\Phi^{(m)})^2 + (\Pi^{(m)})^2]$:

$$\partial_r \ln a = \frac{1 - a^2}{2r} + 2\pi r S, \qquad \partial_r \ln\left(\frac{\alpha}{a}\right) = \frac{a^2 - 1}{r}$$

with Schwarzschild outer boundary normalization $\alpha(R) = 1/a(R)$ and exact Misner-Sharp compactness:

$$m(t, r) = \frac{r}{2}\left(1 - \frac{1}{a(t, r)^2}\right), \qquad C(t, r) = \frac{2m(t, r)}{r} = 1 - \frac{1}{a(t, r)^2}$$

### Staggered Origin Discretization and Exact-Radius Readout

On the staggered spherical grid ($\Pi_i$ at cell centers $r_{c,i} = (i + \tfrac{1}{2})\Delta r$; $\Phi_i$ at cell faces $r_{f,i} = (i+1)\Delta r$ with $\Phi_{-1} = 0$ identically at $r=0$), the semi-discrete Minkowski interior spatial operator (without Kreiss-Oliger dissipation or outer Sommerfeld damping) is **exactly skew-adjoint** with respect to the shell-volume inner product $W_i = (r_{f,i}^3 - r_{f,i-1}^3)/3$.

To eliminate both detector-position grid jitter and full-duplex ingoing/outgoing wave crosstalk:
- `phi_det` is evolved at the **exact** target radius `r_det` via linear interpolation between adjacent cell centers, and readout windows `[t_a, t_b]` are integrated with an exact-endpoint trapezoidal rule.
- Setting `r_det = 3.0` separates the latest ingoing packet crossing ($t = 4.25$, bit 5) from the earliest outgoing reflected packet center ($t = 5.50$, bit 0) by `1.25 = 4.2 sigma` (and from the readout window edge `t = 5.082` by `0.832 = 2.8 sigma`). In flat space (`flat_space = 1`), all 6 bits of `[1, 0, 1, 0, 1, 0]` read out cleanly with normalized magnitudes `0.939` to `0.948` (`min_abs_margin = 0.9393`, zero crosstalk).

---

## 3. Solver Verification and Convergence Results

All verification tests are reproduced by `python3 src/verify_gr_solver.py` (`results/gr_solver_verification.json`) at production dissipation `ko_eps = 0.01`:

### 3.1 Spatial Grid Convergence on Time-Evolved Observables ($U = 0.060$, $r_0 = 5.0$, $\sigma = 0.6$, `ko_eps = 0.01`)

| Grid $N$ | $\Delta r$ | Peak Compactness $C_{\max}$ | Final $m(R)$ | Max Rel. Mass Drift | Readout Integral $I_{\text{det}}$ | Clamps |
|---:|---:|---:|---:|---:|---:|---:|
| 400 | 0.04500 | 0.276239 | 0.0926077 | 0.223% | -0.0246164 | 0 |
| 800 | 0.02250 | 0.278795 | 0.0927776 | 0.056% | -0.0245432 | 0 |
| 1600 | 0.01125 | 0.279352 | 0.0928187 | 0.014% | -0.0245233 | 0 |

- **Time-evolved `final_adm_mass` Richardson order:** **2.044** (initial $t=0$ mass order: `1.997`).
- **Time-evolved `max_compactness` Richardson order:** **2.200**.
- **Time-evolved `readout_integral` Richardson order:** **1.879** (clean 2nd-order convergence after exact-radius interpolation and trapezoidal window integration).
- **Flat-space discrete energy conservation (`flat_space = 1, ko_eps = 0.0, cfl = 0.20, N = 600, t_end = 9.0`):** `initial_discrete_energy = 0.0944978062`, `final_discrete_energy = 0.0944978060`, max relative energy drift **$2.18 \times 10^{-9}$** (pure RK4 time-stepping floor, zero growing eigenmodes).

### 3.2 Collapsing-Run Mass-Drift Convergence (Ideal Cycle-10 `factor_21` Register)

On collapsing cycles ($C \to 0.90$), finite-radius mass drift reaches `3.3%` to `27.8%` at $N = 600$. To diagnose the exact cause, we evolved the uncorrupted ideal Cycle-10 `factor_21` register (`bits = [1,1,0,0,0,0]`, $U_{10} = 0.02715$; note that the actual Cycle-10 production run received the delayed Cycle-9 register `[1,1,0,0,1,0]` and collapsed at $t_{\text{AH}} = 7.177$ with `4.10%` drift) across both domain doubling ($r_{\max} = 12.75 \to 25.50$ at fixed $\Delta r$) and $4\times$ spatial refinement ($N = 600 \to 2400$ at fixed $r_{\max} = 12.75$):

| Configuration | $N$ | $r_{\max}$ | $\Delta r$ | $t_{\text{AH}}$ | Max Rel. Mass Drift | Clamps (`A>4.5`) |
|---|---:|---:|---:|---:|---:|---:|
| Baseline (`N=600`) | 600 | 12.75 | 0.021250 | 6.939 | **5.184221%** | 0 |
| Doubled domain (same $\Delta r$) | 1200 | 25.50 | 0.021250 | 6.939 | **5.184219%** | 0 |
| $2\times$ refined | 1200 | 12.75 | 0.010625 | 6.660 | **1.272308%** | 0 |
| $4\times$ refined | 2400 | 12.75 | 0.005313 | 6.495 | **0.350087%** | 0 |

Doubling $r_{\max}$ at fixed $\Delta r$ changes the drift by **`2.0e-8`** (`0.000002%`), proving zero outer-boundary radiation has reached $r_{\max}$ before collapse. Refining $\Delta r$ by $4\times$ reduces the drift **`14.81x`** (`5.18% -> 1.27% -> 0.35%`), confirming that the collapsing-cycle mass drift on this benchmark is **$O(\Delta r^2)$ spatial quadrature truncation error** in the outward Hamiltonian constraint integration across steep near-horizon gradients (where a single packet's horizon radius spans only $\sim 4$ radial cells at $N = 600$). The 27.8% worst case (`Game of Life`, `ECC 5x`) was not separately convergence-tested.

### 3.3 Compactness Collapse Cliff and Multi-Channel Consistency (`ko_eps = 0.01`)

Bisection (`20` steps, half-width $1.14 \times 10^{-7}$, ~5 to 6 significant digits) yields $U_*^{(1)} = 0.0682979$ at $N = 600$ and $U_*^{(1)} = 0.0680011$ at $N = 1200$ (`0.44%` grid shift). Threshold sensitivity across $C_{\text{stop}} \in \{0.80, 0.85, 0.90, 0.93\}$ gives `0.0682972`, `0.0682979`, `0.0682979`, `0.0682979` (identical within bisection tolerance for $C_{\text{stop}} \ge 0.85$).

Because $M$ identical channels contribute $S_M = M S_1$ identically in the constraint ODE, multi-channel bisection provides an algebraic consistency check of universal stress-energy summation:

| Channels $M$ | Collapse Threshold $U_*^{(M)}$ ($N=600$) | Observed $U_*^{(1)} / U_*^{(M)}$ | Exact Algebraic $\sqrt{M}$ |
|---:|---:|---:|---:|
| 1 | 0.0682979 | 1.000000 | 1.000000 |
| 3 | 0.0394318 | 1.732052 | 1.732051 |
| 5 | 0.0305439 | 2.236060 | 2.236068 |

### 3.4 Weak-Gravity Linear Superposition and Sign-Inversion Readout Check ($U = 0.005$)

Co-located weak-field packets ($r_0 = 5.0, \sigma = 0.5$) verify linear spherical wave superposition, origin sign-inversion at $r = 0$, and classical threshold readout across all four input pairs $(a, b) \in \{0, 1\}^2$, yielding normalized reflected integrals `+2.0026`, `0.0000`, `0.0000`, and `-2.0026` (zero vacuum compactness for opposite-sign pairs; thresholded externally in Python to NAND and XOR truth tables).

---

## 4. Concrete Computations and the Error-Correction Black-Hole Paradox

All production runs are reproduced by `python3 src/gw_supertask_computer.py` (`results/gw_supertask_results.json`) at benchmark amplitude $U_1 = 0.0012$, $\gamma = 0.5$, `r_det = 3.0`, and $N = 600$ radial cells (`0` upper-clamp `A > 4.5` activations across all logged program runs).

### 4.1 Program Outcomes and First-Corrupted Cycles Across ECC Levels ($U_1 = 0.0012$, $\gamma = 0.5$)

| Program | Ideal Cyc | ECC 1x (Survived / 1st Corrupt / Outcome) | ECC 3x (Survived / 1st Corrupt / Outcome) | ECC 5x (Survived / 1st Corrupt / Outcome) |
|---|---:|---|---|---|
| **Factor 15 ($3 \times 5$)** | 8 | **8 cyc / None / SOLVED `3 x 5`** (0 err, $C=0.059$, drift 0.16%) | 7 cyc / **cyc 7** / BH @ cyc 8 (failed) | 6 cyc / **cyc 6** / BH @ cyc 7 (failed) |
| **Factor 21 ($3 \times 7$)** | 10 | 9 cyc / **cyc 8** / BH @ cyc 10 (6 pre-collapse errs) | 7 cyc / **cyc 7** / BH @ cyc 8 | 6 cyc / **cyc 6** / BH @ cyc 7 |
| **Factor 35 ($5 \times 7$)** | 24 | 9 cyc / **cyc 8** / BH @ cyc 10 (6 pre-collapse errs) | 7 cyc / **cyc 7** / BH @ cyc 8 | 6 cyc / **cyc 6** / BH @ cyc 7 |
| **Nilakantha $\pi$** | inf | 9 cyc / **cyc 8** / BH @ cyc 10 (host `3.141840`, 6b reg `3.296875`) | 7 cyc / **cyc 7** / BH @ cyc 8 (host `3.142072`, reg `3.296875`) | 6 cyc / **cyc 6** / BH @ cyc 7 (host `3.140881`, reg `3.296875`) |
| **Game of Life (Blinker)** | inf | 9 cyc / **cyc 8** / BH @ cyc 10 (1 pre-collapse err) | 7 cyc / **cyc 7** / BH @ cyc 8 (4 errs) | 6 cyc / **cyc 6** / BH @ cyc 7 (2 errs) |

Two key observations stand out from this table:
- **Gravitational time delay precedes collapse, and ECC moves both earlier:** In noiseless runs, every ECC copy experiences the exact same curved spacetime metric. As compactness rises, gravitational propagation delay (`mean_peak_time_offset`) roughly doubles each cycle (`~0.064`, `0.12`, `0.24`, which extrapolates to `~0.48` at cycle 8 and `~0.96` at cycle 9, matching one full `0.95` bit-slot), shifting the outgoing pulses past their fixed flat-space read windows (in 13 of 17 pre-collapse corrupted cycles, decoded bits `1..5` are literally sent bits `0..4`). A receiver that actively tracks the gravitational delay could likely recover those pre-collapse bits, whereas the horizon collapse itself (`cycle 10` even on uncorrupted `[1,1,0,0,0,0]`) is unavoidable. Adding 3x or 5x ECC shifts both the first timing-slip cycle **earlier** (`cycle 8 -> 7 -> 6`) and the collapse cycle earlier (`10 -> 8 -> 7`).
- **Nilakantha $\pi$ host vs 6-bit wave register:** The 6-bit fractional register (`step = 1/64 = 0.015625`) holds the quantized value `3.140625` from cycle 2 onward (through cycle 7 at `ECC 1x`) before gravitational time-delay slips shift the decoded register to `3.296875` on the final surviving cycle(s), whereas the 64-bit host series reaches `3.141840` after 9 cycles (`3.142072` after 7, `3.140881` after 6).

### 4.2 Direct Energy-Gravity Tradeoff Under Detector Noise ($N = 600$, $12{,}000$ bit trials/level)

Under independent additive Gaussian detector noise ($\sigma_{\text{abs}} = 0.75 \times I_{\text{nom}}(U_1)$ held fixed across all configurations) at weak-gravity Cycle 3 (`r_det = 3.0`, zero crosstalk):

| Configuration | Cycle-3 $C_{\max}$ | Cycle-3 Logical BER (95% Wilson CI) | Zeno Cycles Survived ($N=600$) | $2\times$ Grid Check ($N=1200$) |
|---|---:|---:|---:|---:|
| **ECC 1x ($1\times$ energy)** | 0.0016 | **10.12%** `[9.59%, 10.67%]` | **9 cycles** | **9/9** (+ `factor_15`, `factor_21` exact) |
| **ECC 3x ($3\times$ energy)** | 0.0047 | **3.37%** `[3.06%, 3.70%]` | **7 cycles** (-2) | **7/7** (+ `factor_15`, `factor_21` exact) |
| **ECC 5x ($5\times$ energy)** | 0.0080 | **1.13%** `[0.96%, 1.34%]` | **6 cycles** (-3) | **6/6** (+ `factor_15`, `factor_21` exact) |
| **Equal-energy 1x control ($\sqrt{3}U_1$, $3\times$ energy)** | 0.0047 | **1.61%** `[1.40%, 1.85%]` | **7 cycles** (-2) | identical metric to ECC 3x |

Boosting a single channel to $\sqrt{3} U_1$ spends the exact same $3\times$ wave energy as 3-bit repetition ECC, produces the exact same spacetime metric and 7-cycle collapse limit, and achieves an even lower BER (`1.61%` vs `3.37%`) because coherent amplitude boosting avoids majority-vote quantization loss. Both reliability strategies pay the exact same gravitational collapse cost.

### 4.3 Full 72-Point Phase Diagram Across $\gamma \in \{0.50, 0.65, 0.80\}$ (72/72 Collapsed)

For $R_{\text{ecc}}$ identical channels at fixed per-copy energy, collapse occurs when $\sqrt{R_{\text{ecc}}} U_1 \gamma^{-(n-1)/2} \simeq U_*$, predicting the logarithmic cycle penalty $\Delta n = \ln(R_{\text{ecc}}) / \ln(1/\gamma)$. With `max_cycles = 55`, all **72/72** subcritical-start runs cleanly collapse (`0` null), with ECC penalties spanning `1` to `8` cycles. Note that because $U_n = U_1 \gamma^{-(n-1)/2}$ is scale-shifted by exact powers of $\gamma^{-1/2}$, the 72 grid points are not all independent: at $\gamma = 0.50$, `U_1 = 8.0e-3` is identical to `2.5e-4` shifted by 10 cycles ($8.0\times 10^{-3} / 2.5\times 10^{-4} = 2^5$), and at $\gamma = 0.80$, `(2.5e-3, 1x)` matches `(8.0e-4, 5x)` shifted by 3 cycles. Both full-grid and de-duplicated means are reported below.

#### $\gamma = 0.50$ (Theory: ECC 3x `-1.585`, ECC 5x `-2.322` | Full means: `-1.625`, `-2.375` | De-duplicated excl. `8.0e-3`: `-1.714`, `-2.429`)

| Initial Amplitude $U_1$ | ECC 1x | ECC 3x (Loss) | ECC 5x (Loss) |
|---:|---:|---:|---:|
| `2.5e-4` | 13 | 12 (-1) | 11 (-2) |
| `4.5e-4` | 12 | 10 (-2) | 9 (-3) |
| `8.0e-4` | 10 | 8 (-2) | 8 (-2) |
| `1.2e-3` (benchmark) | 9 | 7 (-2) | 6 (-3) |
| `1.4e-3` | 8 | 7 (-1) | 6 (-2) |
| `2.5e-3` | 7 | 5 (-2) | 4 (-3) |
| `4.5e-3` | 5 | 3 (-2) | 3 (-2) |
| `8.0e-3` | 3 | 2 (-1) | 1 (-2) |

#### $\gamma = 0.65$ (Theory: ECC 3x `-2.550`, ECC 5x `-3.736` | Observed means: `-2.500`, `-3.750`)

| Initial Amplitude $U_1$ | ECC 1x | ECC 3x (Loss) | ECC 5x (Loss) |
|---:|---:|---:|---:|
| `2.5e-4` | 21 | 19 (-2) | 17 (-4) |
| `4.5e-4` | 18 | 16 (-2) | 15 (-3) |
| `8.0e-4` | 16 | 13 (-3) | 12 (-4) |
| `1.2e-3` | 14 | 11 (-3) | 10 (-4) |
| `1.4e-3` | 13 | 11 (-2) | 9 (-4) |
| `2.5e-3` | 10 | 8 (-2) | 7 (-3) |
| `4.5e-3` | 8 | 5 (-3) | 4 (-4) |
| `8.0e-3` | 5 | 2 (-3) | 1 (-4) |

#### $\gamma = 0.80$ (Theory: ECC 3x `-4.923`, ECC 5x `-7.213` | Observed means: `-5.000`, `-7.125`)

| Initial Amplitude $U_1$ | ECC 1x | ECC 3x (Loss) | ECC 5x (Loss) |
|---:|---:|---:|---:|
| `2.5e-4` | 40 | 35 (-5) | 33 (-7) |
| `4.5e-4` | 35 | 30 (-5) | 28 (-7) |
| `8.0e-4` | 30 | 25 (-5) | 23 (-7) |
| `1.2e-3` | 26 | 21 (-5) | 19 (-7) |
| `1.4e-3` | 25 | 20 (-5) | 18 (-7) |
| `2.5e-3` | 20 | 15 (-5) | 12 (-8) |
| `4.5e-3` | 14 | 9 (-5) | 7 (-7) |
| `8.0e-3` | 9 | 4 (-5) | 2 (-7) |

---

## 5. Reproduction

```bash
cd gravitational_wave_computer_2027
clang -O3 -shared -fPIC src/einstein_scalar.c -o src/libeinstein_scalar.dylib -lm
python3 src/verify_gr_solver.py
python3 src/gw_supertask_computer.py
uv run --with matplotlib --with pillow --with numpy python3 src/make_figure.py
```
