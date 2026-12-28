# Blue Team Defense Brief

I re-ran the pipeline in a scratch copy: `vortices_summary.json` and the plot sample reproduce **byte-identically**. The core computation is sound, but several claims in the text are not.

## Verified
1. **Units:** All constants are correct (yd, nm, kt, mph, kpc). AVISO scale factors are read per file (radius 50 m, speed 1e-4 m/s, offsets 0). SPARC columns match the file's own header.
2. **Rossby:** Ro = V/(2Ω|sin φ|R) is correct. Galaxies are set to NaN and excluded from the Rossby fit.
3. **Decomposition:** The balanced fit satisfies β_Γ = 1+α and β_T = 1−α exactly. Median fits differ by up to 0.003 because medians of products are not products of medians. The report rightly calls the high Γ and T R² values largely range-driven.
4. **Galaxy Zoo:** Counts, z = 6.68 and the hemisphere test (z = −0.675, p = 0.50) reproduce. My added monopole+dipole fit finds no dipole (χ² = 0.82, 3 dof, p = 0.84), which strengthens the isotropy claim.
5. **Tables:** The regime, power-law and spin tables match the JSON to rounding.

## Must fix
1. **Lab benchmarks lack provenance.** The code hardcodes R = 0.015 m, V = 0.15 m/s, while its docstring says 0.01 m, 0.05 m/s. The implied period is 0.63 s, but [MIT Technology Review](https://www.technologyreview.com/2012/10/24/183079/verifying-a-vortex/) reports Shapiro's float peaked at one turn per 3-4 s. I could not access the Nature papers. Source these values or label them "illustrative", and drop "measured" and "zero synthetic values". The 22.96 headline depends on them; 21.48 does not.
2. **The Land et al. mirrored figure is wrong.** [The paper](https://arxiv.org/pdf/0803.3247) gives 864 Z / 905 S for mirrored clean images, or **51.2%** S-wise (≈ACW), and mean weights of 5.6%/5.9% (≈51.3%), not ~52.0%. Correct the report, JSON note and figure panel D. The conclusion survives: requiring agreement before and after mirroring gives 739/739. "Restores 50/50" should read "consistent with", since Land's 95% limit on intrinsic excess is 2.1%.
3. **"138,000 light-years" is wrong.** The maximum R is 44.6 kpc, a **145,500 ly radius**.
4. **The velocity trend depends on galaxies.** Without them, α = 0.11 ± 0.23 (p = 0.67). The five-regime fit has p = 0.09, which is unreported. The six-regime 95% interval is 0.24 ± 0.20. The balanced fit's ±0.007 treats clustered points as independent. Retitle away from "Scale Invariance" and "Unified Scaling", and remove "systematically faster".
5. **"Exact" R_cross = 100.3 km is unsupported.** Leave-one-out values run from 38 to 1,120 km, and the 95% interval has no useful upper bound. At similar radii, hurricane cores and ocean eddies differ about 600-fold in Ro, so no single crossover radius exists. Say "order 100 km, regime-dependent".
6. **"100% CCW/CW" was not measured.** The code only counts storms by hemisphere. Present the spin direction as established dynamics, in the text and panel D.

## Should fix
- **Reff caveat:** The span is 22.41 decades, not 22.5. The slope change of <0.01 is confirmed.
- **EF-era tornadoes:** A median Ro of 11,962 does not confirm "Ro ≫ 10⁴"; write "≫ 1".
- **Figure panel B:** It shows eddies at ~28 days; the data give 29.1.
- **Hemisphere test:** A DEC split cannot see a dipole lying in the equatorial plane, and the south has only 2,238 galaxies. Add the full dipole fit.
- **Outer hurricanes:** V_outer is modeled. Median Ro runs from 1.00 to 0.42 for decay exponents 0.4-0.8, so report that range.
- **pandas `groupby.first()`:** It takes the first non-null value per column, so one outer storm mixes observations. Same-row selection gives N = 2,216 and leaves the median Ro at 0.66.
- **Wording:** |lat| ≥ 5° is not "extratropical". The bias note's "~3% excess" should be 3.8% asymmetry. Seasonal stationarity of eddies is asserted, not tested.
- **Tornado minimum:** The 0.457 m radius is a 1-yard path-width record, so 21.48 decades rests on an extreme value.

## Defense position
The data handling, arithmetic, Rossby treatment and Galaxy Zoo null result are defensible. The fixes concern provenance, one misquoted control, one conversion and overclaiming. None requires new data unless the lab values are to be kept as measurements.

**BLUE_VERDICT: NEEDS_FIX**
