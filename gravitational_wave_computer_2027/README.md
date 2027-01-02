# Collapsing Wave-Packet Supertask Computer (1+1D Spherical GR)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25900554.svg)](https://doi.org/10.5281/zenodo.25900554)
[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)

**Author:** Ricardo Pinho, PhD (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))  
**Date:** January 2, 2027  
**Zenodo Version DOI:** [10.5281/zenodo.25900554](https://doi.org/10.5281/zenodo.25900554) (Concept DOI: [10.5281/zenodo.25900553](https://doi.org/10.5281/zenodo.25900553))  
**Full Technical Report:** [`REPORT.md`](REPORT.md)

---

## Summary

Prompted by [Jim Miller's viral summary](https://x.com/JimDMiller/status/2138809968165883925) of an OpenAI mathematical relativity paper on naked-singularity gravitational collapse and gravitational-wave computation, what happens in a concrete toy-GR simulator if you try to run our step-halving Zeno supertask schedule ($t_n = 2 - 2^{1-n}$) using converging spherical wave packets, and then add error correction to make it more reliable?

Using an energy-conserving C numerical-relativity solver (`src/einstein_scalar.c`) for **1+1D spherically symmetric multi-field Einstein-massless-scalar gravity** (polar-areal coordinates, exact Misner-Sharp compactness $C = 2m/r = 1 - 1/a^2$), we transport 6-bit binary registers for concrete programs (trial-division factoring of 15, 21, and 35; Nilakantha $\pi$; and Conway's Game of Life) through the collapsing wave channel while a classical host controller runs the arithmetic:

- **Gravitational Collapse Limit (tuned benchmark $U_1 = 0.0012$, $\gamma = 0.5$):** With no error correction (`ECC = 1x`), the wave channel survives **9 Zeno cycles** ($t = 1.99609$ in Zeno-clock units), **cleanly factors $15 = 3 \times 5$ in 8 cycles** (zero bit errors, $0.16\%$ max mass drift), and on `factor_21` suffers gravitational time-delay readout slips starting on cycle 8 before crossing the collapse threshold $\max_r(2m/r) \ge 0.90$ on cycle 10.
- **The Energy-Gravity Tradeoff (Error-Correction Black-Hole Paradox):** At crosstalk-free detector radius `r_det = 3.0` (`0.939` flat-space margin on all 6 bits), turning on 3-bit or 5-bit repetition ECC at fixed per-copy wave energy cuts early weak-gravity bit-error rates by `3.0x` and `8.9x` under additive Gaussian detector noise (**10.12% -> 3.37% -> 1.13%** at Cycle 3, $N = 12{,}000$ bit trials/level; equal-energy single-channel control at $\sqrt{3}U_1$ achieves **1.61%**). Yet the extra stress-energy collapses the computer **2 to 3 Zeno cycles sooner** at halving (`9 -> 7 -> 6`, and `1` to `8` cycles sooner across all **72/72** collapsed phase-diagram runs, matching $\Delta n = \ln R_{\text{ecc}} / \ln(1/\gamma)$). With `ECC = 3x` turned on, the computer slips its read windows on cycle 7 and collapses on cycle 8, **before it can even finish factoring 15**.
- **Numerical Verification:** 2nd-order staggered spherical discretization at production dissipation `ko_eps = 0.01` (time-evolved `final_adm_mass` order `2.04`, `max_compactness` order `2.20`, `readout_integral` order `1.88`, `0.014%` mass drift at $N=1600$), flat-space discrete energy drift `2.18e-9`, `14.8x` collapsing-run drift reduction from $N=600$ to $N=2400$ (`0` boundary-radiation effect), `0` upper-clamp (`A > 4.5`) activations in logged runs, and 9/9 exact $2\times$ grid-convergence agreement ($N=600$ vs $N=1200$). Round 1 blind audits from `Claude Opus 5.6` and `Gemini Carbon` returned `REVISE` and drove all v2 fixes.

![The Error-Correction Black-Hole Paradox in a Zeno Wave Computer](figures/gw_supertask_paradox_v2_pal256.png)

## Scope & Physical Caveats

- **Toy-GR model:** This simulates **1+1D spherically symmetric Einstein-massless-scalar gravity**, not 3+1D vacuum spin-2 Weyl-tensor gravitational waves (which have no spherical radiative mode by Birkhoff's theorem).
- **Collapse proxy:** Collapse is defined by the first crossing of the polar-areal compactness proxy $\max_r(2m/r) \ge 0.90$, not an explicit apparent or event horizon finder.
- **Imposed resource scaling & classical controller:** Each Zeno cycle is evolved as a freshly initialized rescaled initial-value problem under an imposed constant per-copy energy budget ($\tilde{U}_n = U_1 \gamma^{-(n-1)/2}$); an external classical controller handles arithmetic and decoding while the PDE transports the wave-encoded register.
- See [`REPORT.md`](REPORT.md) and `redteam/` for the complete 3-lab blind adversarial referee audits.

## Files

- `src/einstein_scalar.c`: Energy-conserving staggered 1+1D multi-field Einstein-scalar C solver with exact-radius readout interpolation
- `src/verify_gr_solver.py`: Time-evolved grid convergence, flat-space energy conservation, collapsing-run drift convergence, critical-collapse consistency, and linear superposition readout check
- `src/gw_supertask_computer.py`: Zeno wave-packet computer programs, noisy-ECC paradox (`12,000` trials + equal-energy control), and 72-point 3D phase diagram sweep
- `src/make_figure.py`: `2400x1800` Warm Editorial `pal256` chart renderer
- `results/gr_solver_verification.json`: Solver verification and convergence receipts
- `results/gw_supertask_results.json`: Full program histories, noisy-ECC tradeoff, and 72/72 collapsed phase diagram
- `figures/gw_supertask_paradox_v2_pal256.png`: `2400x1800` lossless 256-color chart
- `redteam/`: Independent blind adversarial referee audits (`GPT-6.3 Astra`, `Claude Opus 5.6`, `Gemini Carbon`)

## Citation

```bibtex
@dataset{pinho_2027_25900554,
  author    = {Pinho, Ricardo},
  title     = {Collapsing Wave-Packet Supertask Computer (1+1D Spherical GR): The Error-Correction Black-Hole Paradox},
  month     = jan,
  year      = 2027,
  publisher = {Zenodo},
  version   = {v2},
  doi       = {10.5281/zenodo.25900554},
  url       = {https://doi.org/10.5281/zenodo.25900554}
}
```
