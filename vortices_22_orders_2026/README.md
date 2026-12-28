# Vortices Across 22.96 Orders of Magnitude: Empirical Scaling, Rossby Transition, and Cosmic Spin Symmetry

[![License: CC BY 4.0](https://img.shields.io/badge/License-CC_BY_4.0-lightgrey.svg)](https://creativecommons.org/licenses/by/4.0/)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25717880.svg)](https://doi.org/10.5281/zenodo.25717880)

**Author:** Ricardo Pinho, PhD (ORCID: [0009-0006-2744-2599](https://orcid.org/0009-0006-2744-2599))  
**Date:** December 28, 2026  
**Repository:** [`rpinho/physics/vortices_22_orders_2026`](https://github.com/rpinho/physics/tree/main/vortices_22_orders_2026)  
**AI Disclosure:** Data ingestion, statistical analysis, figure rendering, and cross-lab adversarial refereeing were executed with AI research agents (Gemini, Claude Opus 5.6, GPT-6.3 Astra, and Claude Fable 5.2) under human direction. All observational catalog values come directly from unmodified public scientific archives verified by SHA-256 checksums, supplemented by two explicitly labeled illustrative laboratory benchmarks from published literature.

---

## Executive Summary

From a 1.5 cm illustrative laboratory drain core to a 145,492-light-year (44.6 kpc) spiral galaxy optical disk, rotating fluid and stellar vortices span **22.96 orders of magnitude in radius** (**21.48 orders of magnitude** strictly within four large-scale observational catalogs, anchored at the lower end by a 1-yard SPC tornado record). Analyzing **71,439 rated US tornadoes** (NOAA SPC, 1950-2025), **4,746 main+provisional tropical cyclones** (NOAA NCEI IBTrACS v04r01, since 1980, `NATURE=TS`; kinematic peak samples: 2,157 core RMW and 2,125 same-row paired outer ROCI), **6,497 global ocean mesoscale eddies** (AVISO+ satellite altimetry snapshot, 2019-02-23; 6,272 kinematic sample at $|\text{lat}| \ge 5^\circ$), **135 SPARC disk galaxies** with flat rotation curves, and **667,944 SDSS Galaxy Zoo 1 galaxies** (30,725 clean `P >= 0.8` spirals; 161,172 plurality spirals) yields three quantitative findings:

1. **Empirical Scaling with Explicit Geometric and Leverage Decomposition:** Across all 6 regime medians (22.96 decades), circulation follows $\Gamma = 2\pi R V \propto R^{1.246 \pm 0.072}$ ($R^2 = 0.9869$) and rotation period follows $T = 2\pi R / V \propto R^{0.747 \pm 0.075}$ ($R^2 = 0.9610$). Crucially, these high $R^2$ values are anchored by the trivial $R^1$ geometric factor across 23 decades of $R$, and the velocity trend ($V \propto R^{0.245 \pm 0.074}$, 95% CI $\pm 0.20$ on 4 dof, $R^2 = 0.7354$) is driven almost entirely by the extragalactic SPARC cluster (regression leverage $h = 0.9006$). Within terrestrial vortices alone, velocity has no statistically significant trend with radius (slope $0.127 \pm 0.235$, $p = 0.626$). Thus, the 23-decade power laws summarize distinct physical force regimes (inertia/buoyancy, baroclinic geostrophy, and dark-matter self-gravity), not a single universal turbulent cascade.
2. **Velocity-Dependent Terrestrial Rossby Transition (order-of-magnitude band $\sim 10\text{ to }1,000\text{ km}$):** On Earth, the Rossby number $Ro = V / (f R)$ crosses unity along the **velocity-dependent locus $R = V / f$**, not at a single universal radius. At nearly identical spatial scales (~40 km), tropical cyclone cores (median $R_{\text{RMW}} = 37.0\text{ km}$, $V = 33.4\text{ m/s}$, median $Ro = 20.34$) and ocean mesoscale eddies (median $R = 46.7\text{ km}$, $V = 0.121\text{ m/s}$, median $Ro = 0.0321$) differ by a factor of **634.5** in Rossby number. A terrestrial log-log summary fit gives $R_{\text{cross}} \sim O(100\text{ km})$ (106.7 km; leave-one-out range 38.4 to 1,409.4 km). Tornadoes remain firmly inertia-dominated at funnel scale (median $Ro = 20,716$; $100\%$ have $Ro > 100$), ocean eddies sit deep in geostrophic balance (**98.69% have $Ro < 0.2$**; 99.98% have $Ro < 1$), and outer tropical cyclone circulations span the $Ro \sim O(1)$ transition (median $Ro = 0.42\text{ to }1.00$ across modified-Rankine decay exponents $\alpha = 0.4\text{ to }0.8$). Only **2.09%** (99/4,746) of tropical cyclones first reach `NATURE=TS` within $5^\circ$ of the equator where $f \to 0$.
3. **Cosmic Spin Isotropy in SDSS Galaxy Zoo 1:** Raw clean spirals (`P >= 0.8`, $N = 30,725$) show 15,948 anticlockwise (51.91%) vs 14,777 clockwise (48.09%) classifications (asymmetry 3.81%, raw $z = +6.68$). A full **3D sky monopole + dipole fit** across all 30,725 galaxies finds **no significant directional dipole within the SDSS footprint** (amplitude $0.0075$, $\chi^2 = 0.82$, 3 dof, $p = 0.845$), and Northern ($\text{DEC} \ge 0^\circ$: 51.85%, $N = 28,487$) and Southern ($\text{DEC} < 0^\circ$: 52.59%, $N = 2,238$) skies are statistically indistinguishable ($z = -0.68, p = 0.50$). Combined with the horizontally mirrored image control of Land et al. (2008, *MNRAS* 388, 1686; arXiv:0803.3247), which measured 864 CW vs 905 ACW (**51.16% ACW**) on mirrored clean images and **739 vs 739** under joint original+mirrored agreement, heuristic bias subtraction gives **50.75% $\pm$ 1.2 pp ACW**, consistent with 50/50 cosmic spin isotropy (and within Land et al.'s 95% upper limit of 2.1% on intrinsic excess).

![Vortices Across 22.96 Orders of Magnitude](figures/vortices_22_orders_scaling_v1_pal256.png)

---

## 1. Public Datasets and Provenance

| Regime | Source Archive | Total Records | Analyzed Sample ($N$) | Characteristic $R$ Definition | Characteristic $V$ Definition |
|---|---|---:|---:|---|---|
| **Bathtub Drain (Lab)** | Illustrative literature benchmarks: Shapiro (1962) *Nature* 196, 1080; Andersen et al. (2003) *PRL* 91, 104502 | 2 illustrative benchmarks | 2 | Core / funnel radius ($0.015\text{ to }0.05\text{ m}$) | Funnel speed ($0.30\text{ m/s}$) & settled float (~1 rev/3.5 s, $0.027\text{ m/s}$) |
| **Tornadoes** | NOAA SPC `1950-2025_actual_tornadoes.csv` | 73,458 | 71,439 | Damage-path half-width proxy $R = 0.5 \times \text{wid} \times 0.9144\text{ m}$ | NWS damage-based EF/F midpoint ($33.5\text{ to }96.1\text{ m/s}$) |
| **Tropical Cyclone Core (RMW)** | NOAA NCEI IBTrACS v04r01 (`since1980`, main tracks, `NATURE=TS`) | 4,746 main TS storms (312,689 obs) | 2,157 peak storms (1,147 $\ge 64\text{ kt}$) | `USA_RMW` ($\text{nm} \times 1852\text{ m}$), $|\text{LAT}| \ge 5^\circ$ | Peak `USA_WIND` ($\ge 34\text{ kt} \times 0.51444\text{ m/s}$) |
| **Tropical Cyclone Outer (ROCI)** | NOAA NCEI IBTrACS v04r01 (same-row `RMW>0` & `ROCI>=RMW`) | 4,746 main TS storms | 2,125 same-row paired storms | `USA_ROCI` ($\text{nm} \times 1852\text{ m}$), $|\text{LAT}| \ge 5^\circ$ | Modeled Rankine outer speed $V_{\max}(R_{\text{RMW}}/R_{\text{ROCI}})^{\alpha}$ ($\alpha \in [0.4, 0.8]$) |
| **Ocean Mesoscale Eddies** | AVISO+ `py-eddy-tracker` Global Snapshot (`2019-02-23`) | 6,497 (3,137 AC; 3,360 C) | 6,272 ($|\text{lat}| \ge 5^\circ$) | `speed_radius` ($\text{raw} \times 50\text{ m}$) | `speed_average` ($\text{raw} \times 10^{-4}\text{ m/s}$) |
| **Spiral Galaxies (Kinematics)** | SPARC `SPARC_Lelli2016c.mrt` (Lelli et al. 2016) | 175 | 135 (`Vflat > 0`) | Optical radius $R_{\text{opt}} = 3.2\,R_{\text{disk}}$ (kpc to m) | Asymptotically flat HI/H$\alpha$ speed `Vflat` (km/s to m/s) |
| **Spiral Galaxies (Spin)** | SDSS Galaxy Zoo 1 Table 2 (Lintott et al. 2011) | 667,944 | 30,725 (`P >= 0.8`) / 161,172 (`SPIRAL=1`) | Visual spiral chirality (`P_CW`, `P_ACW`) | Binomial test + 3D sky dipole + Land et al. (2008) mirrored control |

Full SHA-256 checksums and byte sizes of all downloaded raw files are archived in [`results/vortices_summary.json`](results/vortices_summary.json).

---

## 2. Quantitative Results Across 22.96 Orders of Magnitude

### 2.1 Regime Medians

| Regime | $N$ | Median Radius $R$ | Median Speed $V$ | Median Period $T = 2\pi R / V$ | Median Circulation $\Gamma = 2\pi R V$ | Median Rossby $Ro = V/(fR)$ |
|---|---:|---:|---:|---:|---:|---:|
| Bathtub Drain (Lab, illustrative) | 2 | $0.0325\text{ m}$ | $0.163\text{ m/s}$ | $2.27\text{ s}$ | $0.048\text{ m}^2/\text{s}$ | $3.97 \times 10^4$ |
| Tornadoes (SPC 1950-2025) | 71,439 | $22.9\text{ m}$ | $43.8\text{ m/s}$ | $3.28\text{ s}$ | $4.82 \times 10^3\text{ m}^2/\text{s}$ | $2.07 \times 10^4$ |
| Tropical Cyclone Core (IBTrACS RMW) | 2,157 | $37.0\text{ km}$ | $33.4\text{ m/s}$ | $1.80\text{ hr}$ | $8.38 \times 10^6\text{ m}^2/\text{s}$ | $20.34$ |
| Ocean Eddies (AVISO+, $|\text{lat}| \ge 5^\circ$) | 6,272 | $46.7\text{ km}$ | $0.121\text{ m/s}$ | $29.1\text{ days}$ | $3.56 \times 10^4\text{ m}^2/\text{s}$ | $0.0321$ |
| Tropical Cyclone Outer (IBTrACS ROCI, $\alpha=0.6$) | 2,125 | $333.4\text{ km}$ | $9.79\text{ m/s}$ | $2.45\text{ days}$ | $2.00 \times 10^7\text{ m}^2/\text{s}$ | $0.658$ |
| Spiral Galaxies (SPARC) | 135 | $2.44 \times 10^{20}\text{ m}$ ($7.9\text{ kpc}$) | $113.0\text{ km/s}$ | $404.6\text{ Myr}$ | $1.99 \times 10^{26}\text{ m}^2/\text{s}$ | N/A (extragalactic) |

*Note on Rossby number:* $Ro = V / (f R)$ with $f = 2\Omega_\oplus |\sin\phi|$ ($\Omega_\oplus = 7.2921159 \times 10^{-5}\text{ rad s}^{-1}$) applies exclusively to terrestrial planetary fluid regimes. Galaxies are self-gravitating extragalactic disks embedded in dark-matter halos, not in Earth's rotating frame.

### 2.2 Power-Law Summaries, Geometric Decomposition, and Leverage Audit

| Fit Basis | $\Gamma \propto R^{\beta_\Gamma}$ | $R^2_\Gamma$ | $T \propto R^{\beta_T}$ | $R^2_T$ | $V \propto R^{\beta_V}$ | $R^2_V$ | $p_V$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| All 6 regime medians (with lab) | $1.246 \pm 0.072$ | $0.9869$ | $0.747 \pm 0.075$ | $0.9610$ | $0.245 \pm 0.074$ | $0.7354$ | $0.029$ |
| 5 empirical medians (no lab) | $1.242 \pm 0.094$ | $0.9832$ | $0.763 \pm 0.096$ | $0.9542$ | $0.236 \pm 0.096$ | $0.6694$ | $0.090$ |
| Balanced individual ($135$/regime; ordinary SEs on clustered data) | $1.237 \pm 0.007$ | $0.9815$ | $0.763 \pm 0.007$ | $0.9526$ | $0.237 \pm 0.007$ | $0.6607$ | $<10^{-100}$ |
| Terrestrial only (5 medians, no galaxies) | N/A | N/A | N/A | N/A | $0.127 \pm 0.235$ | $0.0890$ | $0.626$ |
| Terrestrial empirical only (4 medians, no lab/gal) | N/A | N/A | N/A | N/A | $-0.265 \pm 0.418$ | $0.1680$ | $0.590$ |

**Why this is NOT a universal turbulent cascade:** Because $\Gamma = 2\pi R V$ and $T = 2\pi R / V$, any weak velocity scaling $V \propto R^\alpha$ algebraically forces $\Gamma \propto R^{1+\alpha}$ and $T \propto R^{1-\alpha}$ (satisfied identically in the balanced individual fit; separate medians introduce $\le 0.008$ differences). Moreover, the SPARC galaxy median carries **0.9006 regression leverage** in $\log_{10} R$; removing galaxies eliminates any statistically significant velocity trend ($p = 0.626$). The balanced individual-vortex ordinary SE ($\pm 0.007$) treats clustered within-regime observations as independent and understates between-regime uncertainty.

### 2.3 Terrestrial Rossby Transition and Sensitivity Analysis

Because $Ro = V / (f R)$ depends inversely on $R$ and linearly on $V$, unity occurs along the velocity-dependent locus $R = V / f$. Across our five terrestrial regimes:
- **Median log-log summary crossover:** $R_{\text{cross}} = 106.7\text{ km}$, with leave-one-out (LOO) values spanning **38.4 km** (dropping cyclone cores) to **1,409 km** (dropping ocean eddies).
- **Direct proof of velocity dependence:** Tropical cyclone cores (median $R = 37.0\text{ km}, Ro = 20.34$; hurricane-strength $\ge 64\text{ kt}$ subset $N = 1,147$ has median $Ro = 40.98$) and ocean eddies (median $R = 46.7\text{ km}, Ro = 0.0321$) differ **634.5-fold** in $Ro$ at virtually the same spatial radius.
- **Outer tropical cyclone Rankine sensitivity ($N = 2,125$ same-row paired storms):** Varying the radial wind decay exponent $\alpha$ from $0.4$ to $0.8$ shifts median outer $Ro$ from **$1.00$** ($49.8\% < 1$) to **$0.42$** ($90.9\% < 1$); at $\alpha = 0.6$, median $Ro = 0.658$ ($79.0\% < 1$). Even using unattenuated $V_{\max}$ at `USA_ROCI` as a strict upper bound yields median $Ro = 2.33$.
- **Hemisphere distribution & equatorial genesis gap:** IBTrACS records storm hemisphere (`3,446` NH, `1,300` SH) and genesis latitude (only **2.09%** [99/4,746] form within $5^\circ$ of the equator). Note that IBTrACS does not include an observed rotation-sense column; cyclonic handedness (CCW in NH, CW in SH) follows established geostrophic/gradient-wind dynamics.

### 2.4 Cosmic Spin Symmetry in SDSS Galaxy Zoo 1

| Selection Threshold | $N_{\text{CW}}$ | $N_{\text{ACW}}$ | Total $N$ | Raw ACW Share | Raw Binomial $z$ |
|---|---:|---:|---:|---:|---:|
| Clean spirals (`P >= 0.8`) | 14,777 | 15,948 | 30,725 | 51.91% | $+6.68$ |
| Superclean spirals (`P >= 0.95`) | 5,226 | 6,070 | 11,296 | 53.74% | $+7.94$ |
| Majority spirals (`P > 0.5`) | 30,356 | 32,189 | 62,545 | 51.47% | $+7.33$ |
| Plurality spirals (`SPIRAL=1`, `P_CW != P_ACW`) | 75,873 | 85,299 | 161,172 | 52.92% | $+23.48$ |

- **Full 3D Sky Monopole + Dipole Fit (`P >= 0.8`, $N = 30,725$):** Monopole $= 0.5219 \pm 0.0058$; 3D dipole amplitude $= 0.0075$, **$\chi^2 = 0.819$ (3 dof), $p = 0.845$** (no significant directional dipole detected within the SDSS footprint).
- **Equatorial Hemisphere Split:** North ($\text{DEC} \ge 0^\circ$): $14,771 / 28,487 = \mathbf{51.85\%}$ ACW; South ($\text{DEC} < 0^\circ$, SDSS footprint down to $-11.2^\circ$): $1,177 / 2,238 = \mathbf{52.59\%}$ ACW ($z = -0.68, p = 0.50$).
- **Mirrored Bias Calibration (Land et al. 2008, *MNRAS* 388, 1686; arXiv:0803.3247):** On horizontally mirrored clean images, volunteers still clicked **864 CW vs 905 ACW (51.16% ACW)**, and requiring agreement before and after mirroring yielded **739 CW vs 739 ACW (exact 50.00%)**. Heuristic bias subtraction from our GZ1 clean share gives **50.75% $\pm$ 1.2 pp ACW**, consistent with 50/50 cosmic spin isotropy (and within Land et al.'s 95% upper limit of 2.1% on intrinsic excess).

---

## 3. Limitations and Caveats

1. **Tornado Damage Proxies and Era Shift:** SPC tornado winds are damage-based NWS EF/F-scale midpoints (with EF5 proxied at 215 mph), and path width is a damage-swath proxy for funnel diameter (average width pre-1995, maximum width 1995+; minimum empirical radius $0.457\text{ m}$ reflects a 1-yard record). Restricting strictly to the standardized EF-era (`yr >= 2007`, $N = 22,616$) yields median $R = 34.3\text{ m}$ and median $Ro = 11,962$, still firmly in the $Ro \gg 1$ inertia-dominated regime.
2. **Illustrative Laboratory Benchmarks:** The two laboratory drain entries are illustrative literature benchmarks (Andersen et al. 2003; Shapiro 1962), not raw experimental time series. Excluding them narrows the dynamic range from 22.96 to 21.48 decades and leaves the circulation and period slopes unchanged to $< 0.02$.
3. **Single-Day Global Ocean Eddy Snapshot:** AVISO+ `py-eddy-tracker` provides a complete global 1-day snapshot (`2019-02-23`, $N = 6,497$ eddies); seasonal variation is not tested here.
4. **SPARC Radius Convention:** Substituting effective radius $R_{\text{eff}}$ for optical radius $R_{\text{opt}} = 3.2\,R_{\text{disk}}$ gives a span of 22.41 decades (with lab) and shifts the 6-regime power-law slopes by $< 0.01$.

---

## 4. Reproducibility and Adversarial Audit

```bash
python3 scripts/analyze_vortices.py
python3 scripts/make_figure.py
```

All outputs are stored in [`results/vortices_summary.json`](results/vortices_summary.json) and [`figures/vortices_22_orders_scaling_v1_pal256.png`](figures/vortices_22_orders_scaling_v1_pal256.png). Full 3-model adversarial court transcripts (`Claude Opus 5.6` Blue, `GPT-6.3 Astra` Red, and `Claude Fable 5.2` Blind Arbiter) are archived in [`redteam/`](redteam/).
