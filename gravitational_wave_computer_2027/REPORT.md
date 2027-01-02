# Simulating a Collapsing Wave-Packet Supertask Computer in 1+1D Spherical General Relativity

**Author:** Ricardo Pinho, PhD (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))  
**Date:** January 2, 2027  
**Repository:** [`rpinho/physics/gravitational_wave_computer_2027`](https://github.com/rpinho/physics/tree/main/gravitational_wave_computer_2027)  
**AI Disclosure:** Numerical PDE implementation, verification tests, figure rendering, and cross-lab adversarial refereeing were executed with AI research agents (Gemini and GPT-6.3 Astra via Codex CLI) under human direction.

---

## Executive Summary

Can a computer built from converging relativistic wave packets execute an infinite Zeno supertask ($t_n = 2 - 2^{1-n}$, halving each clock cycle) in finite time, or does nonlinear gravitational self-focusing censor the computation behind a black hole horizon?

We build an energy-conserving C numerical-relativity solver (`src/einstein_scalar.c`) for the **1+1D spherically symmetric multi-field Einstein-massless-scalar system** in polar-areal coordinates (Choptuik 1993) and couple it directly to wave-packet binary registers executing concrete computations: **binary restoring-division factoring ($15 = 3 \times 5$, $21 = 3 \times 7$, $35 = 5 \times 7$)**, **Nilakantha $\pi$ series accumulation**, and **Conway's Game of Life (3x3 Blinker)**.

Four quantitative findings emerge:

1. **Exact Cosmic Censorship Tax on Concrete Programs ($U_1 = 0.0012$, $\gamma = 0.5$):** With no error correction (`ECC = 1x`), the wave-packet computer survives **9 Zeno cycles** ($t = 1.99609$) before nonlinear compactness crosses the polar-areal collapse threshold $\max_r(2m/r) \ge 0.90$ on cycle 10. It **successfully factors $15 = 3 \times 5$ in 8 cycles with zero bit errors** ($C_{\text{final}} = 0.059$, max mass drift $0.16\%$), outputs `3.141840` in the Nilakantha $\pi$ program, and runs 9 generations of Game of Life, before collapsing into a black hole **one cycle before it can finish factoring $21 = 3 \times 7$** (which requires 10 cycles).
2. **The Error-Correction Black-Hole Paradox:** Adding $R_{\text{ecc}}$-fold repetition error correction (`ECC = 3x` or `5x`) at fixed per-copy wave energy genuinely **reduces early weak-gravity logical bit-error rates** under independent additive Gaussian detector noise (Cycle-3 BER drops from **20.92%** at `1x` to **18.08%** at `3x` and **14.25%** at `5x`, $N = 1{,}200$ bit trials per level). Yet because gravity couples universally to all channels ($T_{\mu\nu} = \sum_m T_{\mu\nu}^{(m)}$), that extra wave energy **collapses the computer into a black hole 1 to 3 Zeno cycles faster**: turning on 3-bit ECC drops survival from **9 cycles to 7 cycles**, causing the computer to collapse on cycle 8, **one cycle before it can even finish factoring 15**.
3. **Logarithmic Collapse Penalty Across the Phase Diagram:** Across all 8 subcritical-start initial amplitudes ($U_1 \in [2.5\times 10^{-4}, 1.4\times 10^{-2}]$) at $\gamma = 0.5$, `ECC = 3x` loses **1 to 2 Zeno cycles** (mean $1.625$ vs exact analytical $\log_2(3) = 1.585$) and `ECC = 5x` loses **2 to 3 Zeno cycles** (mean $2.250$ vs exact analytical $\log_2(5) = 2.322$). The same logarithmic penalty $\Delta n = \ln(R_{\text{ecc}}) / \ln(1/\gamma)$ persists across slower compression rates $\gamma \in \{0.65, 0.80\}$.
4. **Verified 2nd-Order Staggered Numerical-Relativity Engine:** After an adversarial cross-lab red-team audit (`GPT-6.3 Astra`) caught an origin-localized eigenmode instability in our initial collocated scheme, we replaced the spatial operator with an **energy-conserving staggered spherical discretization** ($\Pi$ at cell centers, $\Phi$ at cell faces). The stabilized solver achieves Richardson order **1.997** on finite-radius Misner-Sharp mass ($0.014\%$ drift at $N = 1600$), Richardson order **2.225** on peak compactness, **6-digit exact multi-channel scaling** ($U_*^{(1)}/U_*^{(3)} = 1.73205 = \sqrt{3}$ and $U_*^{(1)}/U_*^{(5)} = 2.23607 = \sqrt{5}$), **7-digit threshold invariance** across $C_{\text{stop}} \in \{0.85, 0.90, 0.93\}$, and **3/3 exact $2\times$ grid-convergence agreement** ($N = 600$ vs $N = 1200$: `9/9`, `7/7`, `6/6` cycles).

![The Error-Correction Black-Hole Paradox in a Zeno Wave Computer](figures/gw_supertask_paradox_v1_pal256.png)

---

## 1. Exact Scope, Model Identity, and Honest Physical Caveats

Following our cross-lab adversarial red-team review (`redteam/codex_astra_redteam.md`), we state the exact scope and boundaries of this model up front:

1. **Model identity:** We simulate **1+1D spherically symmetric Einstein-massless-scalar gravity** with $M = R_{\text{ecc}}$ matter fields, NOT 3+1D vacuum Weyl-tensor General Relativity. By Birkhoff's theorem, spherical vacuum gravity has no propagating spin-2 gravitational waves (radiative multipoles begin at $\ell = 2$). The scalar fields serve as an exact, self-gravitating relativistic wave proxy capturing Misner-Sharp mass, nonlinear self-focusing, polar-areal lapse collapse, and universal stress-energy coupling.
2. **Horizon criterion:** Collapse in this study denotes the first numerical crossing of the polar-areal compactness proxy $\max_r(2m(t,r)/r) \ge 0.90$. Because polar-areal coordinates are horizon-avoiding ($\alpha \to 0$ as $2m/r \to 1^-$), no exact marginal trapped surface ($2m/r = 1$) or event horizon is explicitly located.
3. **Coordinate limitations:** At strongly supercritical initial amplitudes ($U_1 \ge 2.5\times 10^{-2}$), polar-areal lapse collapse can freeze evolution in coordinate time before $C = 0.90$ is crossed within a finite runtime; we therefore restrict our phase diagram to the clean subcritical-start regime $U_1 \in [2.5\times 10^{-4}, 1.4\times 10^{-2}]$.
4. **Cycle independence and AMR rescaling:** Each Zeno cycle $n$ is evolved as a freshly initialized, uniformly discretized initial-value problem in scale-invariant coordinates $\tilde{r} = r / L_n$ ($L_n = \gamma^{n-1}$). Residual radiation tails, continuous multi-cycle metric history, and external controller stress-energy are omitted.
5. **Energy budget assumption:** Holding weak-field energy per physical copy approximately constant ($E_{\text{bit}} \propto U_n^2 / \sigma \implies U_n = U_1 \gamma^{-(n-1)/2}$) is an imposed physical resource assumption (motivated by quantum distinguishability / thermal-noise SNR floors), not forced by classical scale-invariant Einstein-scalar GR alone. At fixed *total* energy across all copies ($U_n \propto 1/\sqrt{R_{\text{ecc}}}$), the gravitational collapse penalty disappears while the per-channel detector SNR drops.
6. **Controller vs wave channel:** An external classical controller performs program arithmetic, state transitions, and majority-vote decoding; the simulated Einstein-scalar fields transport the encoded register states through a nonlinear self-gravitating wave channel, and weak-field NOT, NAND, and XOR truth tables are verified via wave-packet reflection and collision plus nonlinear thresholding.
7. **Critical-collapse verification scope:** Our bisection suite verifies a sharp, resolution-converged, 7-digit threshold-invariant compactness cliff ($U_*^{(1)} = 0.068282$), not Choptuik's discrete self-similar echoing period ($\Delta \approx 3.44$) or mass-scaling exponent ($\gamma_{\text{crit}} \approx 0.374$).
8. **Scope of conclusions:** These experiments provide a concrete, numerically verified illustration of an information-gravity tradeoff in a toy-GR scalar wave computer, not a proof that full 3+1D General Relativity universally prohibits supertasks or fault-tolerant gravitational-wave computing.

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

### Staggered Energy-Conserving Origin Fix (Post-Red-Team Repair)

Our initial collocated discretization exhibited an origin-localized unstable eigenmode ($\lambda \Delta r \simeq 0.0397 + 1.0067i$) detected during the `GPT-6.3 Astra` audit. Replacing it with a **staggered spherical grid** ($\Pi_i$ at cell centers $r_{c,i} = (i + \tfrac{1}{2})\Delta r$; $\Phi_i$ at cell faces $r_{f,i} = (i+1)\Delta r$ with $\Phi_{-1} = 0$ identically at $r=0$) makes the discrete Minkowski spatial operator **exactly skew-adjoint** with respect to the shell-volume inner product $W_i = (r_{f,i}^3 - r_{f,i-1}^3)/3$, conserving discrete energy to machine precision with zero growing eigenmodes.

---

## 3. Solver Verification and Convergence Results

All verification tests are reproduced by `python3 src/verify_gr_solver.py` (`results/gr_solver_verification.json`):

### 3.1 Spatial Grid Convergence and Finite-Radius Mass Conservation ($U = 0.060$, $r_0 = 5.0$, $\sigma = 0.6$)

| Grid $N$ | $\Delta r$ | Peak Compactness $C_{\max}$ | Min Lapse $\alpha_{\min}$ | Initial $m(R)$ | Final $m(R)$ | Max Rel. Mass Drift |
|---:|---:|---:|---:|---:|---:|---:|
| 400 | 0.04500 | 0.276123 | 0.468732 | 0.0926431 | 0.0925767 | 0.212% |
| 800 | 0.02250 | 0.278781 | 0.466065 | 0.0927849 | 0.0927737 | 0.055% |
| 1600 | 0.01125 | 0.279350 | 0.465723 | 0.0928205 | 0.0928183 | 0.014% |

- **Richardson convergence order (initial mass):** `1.9969` (exact 2nd-order).
- **Richardson convergence order (peak compactness):** `2.2248` (2nd-order).
- **Mass drift scaling:** drops by `4x` per `2x` grid refinement (`0.212% -> 0.055% -> 0.014%`).

### 3.2 Compactness Collapse Threshold and Multi-Channel Scaling ($N = 600$, $r_0 = 5.0$, $\sigma = 0.6$)

| Channels $M$ | Collapse Threshold $U_*^{(M)}$ | Observed Ratio $U_*^{(1)} / U_*^{(M)}$ | Exact Theory $\sqrt{M}$ | Relative Error |
|---:|---:|---:|---:|---:|
| 1 | 0.0682819 | 1.00000 | 1.00000 | 0.0000% |
| 3 | 0.0394226 | 1.73205 | 1.73205 | 0.0002% |
| 5 | 0.0305365 | 2.23607 | 2.23607 | 0.0002% |

Threshold sensitivity across $C_{\text{stop}} \in \{0.80, 0.85, 0.90, 0.93\}$: `0.0682812`, `0.0682819`, `0.0682819`, `0.0682819` (7-digit invariance across $C_{\text{stop}} \ge 0.85$).

### 3.3 Weak-Gravity Wave-Packet Logic Gates ($U_{\text{gate}} = 0.005$)

All four input pairs $(a, b) \in \{0, 1\}^2$ pass exact NOT (spherical sign inversion at $r = 0$), NAND (`reflected_norm > -1.0`), and XOR (`|reflected_norm| < 1.0`) truth tables with normalized reflected integrals `+2.0026`, `0.0000`, `0.0000`, and `-2.0026`.

---

## 4. Concrete Computations and the Error-Correction Black-Hole Paradox

All production runs are reproduced by `python3 src/gw_supertask_computer.py` (`results/gw_supertask_results.json`) at headline initial amplitude $U_1 = 0.0012$, Zeno halving factor $\gamma = 0.5$ ($t_n = 2 - 2^{1-n}$), and $N = 600$ radial cells.

### 4.1 Program Outcomes Across ECC Levels ($U_1 = 0.0012$, $\gamma = 0.5$)

| Program | Ideal Cycles | ECC 1x (No ECC) | ECC 3x (3-Bit Rep.) | ECC 5x (5-Bit Rep.) |
|---|---:|---|---|---|
| **Factor 15 ($3 \times 5$)** | 8 | **SOLVED `3 x 5`** (8 cyc, 0 errs, $C=0.059$, drift 0.16%) | **CENSORED @ cyc 8** (7 survived) | **CENSORED @ cyc 7** (6 survived) |
| **Factor 21 ($3 \times 7$)** | 10 | **CENSORED @ cyc 10** (9 survived, 1 short!) | **CENSORED @ cyc 8** (7 survived) | **CENSORED @ cyc 7** (6 survived) |
| **Factor 35 ($5 \times 7$)** | 24 | **CENSORED @ cyc 10** (9 survived) | **CENSORED @ cyc 8** (7 survived) | **CENSORED @ cyc 7** (6 survived) |
| **Nilakantha $\pi$** | inf | **CENSORED @ cyc 10** (host est. `3.141840`, 9 cyc) | **CENSORED @ cyc 8** (`3.142072`, 7 cyc) | **CENSORED @ cyc 7** (`3.140881`, 6 cyc) |
| **Game of Life (3x3 Blinker)** | inf | **CENSORED @ cyc 10** (9 gens, 1st corrupt gen 7) | **CENSORED @ cyc 8** (7 gens, 1st corrupt gen 6) | **CENSORED @ cyc 8** (7 gens, 1st corrupt gen 5) |

*Note on mass drift during collapsing cycles:* On clean subcritical runs (`Factor 15`, ECC 1x), maximum finite-radius mass drift is **0.16%**. On collapsing cycles (`C -> 0.90`), earlier packets in the 6-bit train radiate across the finite outer boundary $r_{\max}$ before the trailing packets cross $C = 0.90$, accounting for the larger $m(r_{\max})$ flux change.

### 4.2 Direct Tradeoff: Early Reliability vs Faster Collapse ($N = 600$, $1{,}200$ bit trials/level)

Under independent additive Gaussian detector noise ($\sigma_{\text{noise}} = 0.75$ of nominal weak-field packet integral) at weak-gravity Cycle 3:

| Redundancy | Cycle-3 Compactness | Cycle-3 Logical BER | Zeno Cycles Survived ($N=600$) | $2\times$ Grid Check ($N=1200$) |
|---|---:|---:|---:|---:|
| **ECC 1x** | 0.0016 | **20.92%** | **9 cycles** | **9 cycles** (exact match) |
| **ECC 3x** | 0.0047 | **18.08%** | **7 cycles** (-2) | **7 cycles** (exact match) |
| **ECC 5x** | 0.0080 | **14.25%** | **6 cycles** (-3) | **6 cycles** (exact match) |

### 4.3 Phase Diagram and Analytical Scaling ($\gamma = 0.50$)

For $R_{\text{ecc}}$ identical channels at fixed per-copy energy, collapse occurs when $\sqrt{R_{\text{ecc}}} U_1 \gamma^{-(n-1)/2} \simeq U_*$, predicting the continuous cycle penalty $\Delta n = \ln(R_{\text{ecc}}) / \ln(1/\gamma)$ (`1.585` cycles for 3x and `2.322` cycles for 5x at $\gamma = 0.50$):

| Initial Amplitude $U_1$ | ECC 1x Cycles | ECC 3x Cycles (Loss) | ECC 5x Cycles (Loss) |
|---:|---:|---:|---:|
| `2.5e-4` | 13 | 12 (-1) | 11 (-2) |
| `4.5e-4` | 12 | 10 (-2) | 9 (-3) |
| `8.0e-4` | 10 | 8 (-2) | 8 (-2) |
| `1.4e-3` | 8 | 7 (-1) | 6 (-2) |
| `2.5e-3` | 7 | 5 (-2) | 4 (-3) |
| `4.5e-3` | 5 | 3 (-2) | 3 (-2) |
| `8.0e-3` | 3 | 2 (-1) | 1 (-2) |
| `1.4e-2` | 2 | 0 (-2) | 0 (-2) |

---

## 5. Reproduction

```bash
cd gravitational_wave_computer_2027
clang -O3 -shared -fPIC src/einstein_scalar.c -o src/libeinstein_scalar.dylib -lm
python3 src/verify_gr_solver.py
python3 src/gw_supertask_computer.py
uv run --with matplotlib --with pillow --with numpy python3 src/make_figure.py
```
