# Collapsing Wave-Packet Supertask Computer (1+1D Spherical GR)

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

**Author:** Ricardo Pinho, PhD (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))  
**Date:** January 2, 2027  
**Full Technical Report:** [`REPORT.md`](REPORT.md)

---

## Summary

What happens if you try to run a Zeno supertask computer ($t_n = 2 - 2^{1-n}$, halving each clock cycle) using converging relativistic wave packets, and then add error correction to make it more reliable?

Using an energy-conserving C numerical-relativity solver (`src/einstein_scalar.c`) for **1+1D spherically symmetric multi-field Einstein-massless-scalar gravity** (polar-areal coordinates, exact Misner-Sharp compactness $C = 2m/r = 1 - 1/a^2$), we execute concrete binary programs (trial-division factoring of 15, 21, and 35; Nilakantha $\pi$; and Conway's Game of Life) inside the collapsing wave channel:

- **Cosmic Censorship Tax ($U_1 = 0.0012$, $\gamma = 0.5$):** With no error correction (`ECC = 1x`), the computer survives **9 Zeno cycles** ($t = 1.99609$), **cleanly factors $15 = 3 \times 5$ in 8 cycles** (zero bit errors, $0.16\%$ max mass drift), and then crosses the collapse threshold $\max_r(2m/r) \ge 0.90$ on cycle 10, **one cycle before it can finish factoring $21 = 3 \times 7$**.
- **The Error-Correction Black-Hole Paradox:** Turning on 3-bit or 5-bit repetition error correction (`ECC = 3x`, `5x`) at fixed per-copy wave energy cuts early weak-gravity bit-error rates under additive Gaussian detector noise (**20.92% -> 18.08% -> 14.25%** at Cycle 3), but the $3\times$ to $5\times$ extra stress-energy collapses the computer into a black hole **1 to 3 Zeno cycles faster** (`9 -> 7 -> 6` cycles, matching $\Delta n = \ln R_{\text{ecc}} / \ln(1/\gamma)$). With `ECC = 3x` turned on, the computer collapses on cycle 8, **before it can even finish factoring 15**.
- **Numerical Verification:** 2nd-order staggered spherical discretization (`ADM Richardson order = 1.997`, `0.014%` mass drift at $N=1600$), exact 6-digit multi-channel collapse scaling ($U_*^{(1)}/U_*^{(3)} = 1.73205 = \sqrt{3}$, $U_*^{(1)}/U_*^{(5)} = 2.23607 = \sqrt{5}$), 7-digit threshold invariance across $C_{\text{stop}} \in \{0.85, 0.90, 0.93\}$, and 3/3 exact $2\times$ grid-convergence agreement ($N=600$ vs $N=1200$: `9/9`, `7/7`, `6/6` cycles).

![The Error-Correction Black-Hole Paradox in a Zeno Wave Computer](figures/gw_supertask_paradox_v1_pal256.png)

## Scope & Physical Caveats

- **Toy-GR model:** This simulates **1+1D spherically symmetric Einstein-massless-scalar gravity**, not 3+1D vacuum spin-2 Weyl-tensor gravitational waves (which have no spherical radiative mode by Birkhoff's theorem).
- **Collapse proxy:** Collapse is defined by the first crossing of the polar-areal compactness proxy $\max_r(2m/r) \ge 0.90$, not an explicit apparent or event horizon finder.
- **Imposed resource scaling:** Each Zeno cycle is evolved as a freshly initialized rescaled initial-value problem under an imposed constant per-copy energy budget ($U_n = U_1 \gamma^{-(n-1)/2}$); an external classical controller handles arithmetic and decoding while the PDE transports the wave-encoded register.
- See [`REPORT.md`](REPORT.md) and [`redteam/codex_astra_redteam.md`](redteam/codex_astra_redteam.md) for the complete adversarial audit and caveats.

## Files

- `src/einstein_scalar.c`: Energy-conserving staggered 1+1D multi-field Einstein-scalar C solver
- `src/verify_gr_solver.py`: Grid convergence, mass conservation, collapse threshold, and NOT/NAND/XOR gate verification
- `src/gw_supertask_computer.py`: Zeno wave-packet computer programs, noisy-ECC paradox, and 3D phase diagram sweep
- `src/make_figure.py`: `2400x1800` Warm Editorial `pal256` chart renderer
- `results/gr_solver_verification.json`: Solver verification and convergence receipts
- `results/gw_supertask_results.json`: Full program histories, noisy-ECC tradeoff, and 72-point phase diagram
- `figures/gw_supertask_paradox_v1_pal256.png`: `2400x1800` lossless 256-color chart
- `redteam/codex_astra_redteam.md`: Independent adversarial referee audit (`GPT-6.3 Astra`)
