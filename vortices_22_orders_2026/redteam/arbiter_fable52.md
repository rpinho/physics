# Arbiter Ruling (Claude Fable 5.2, blind)

**Reproducibility.** I re-ran `analyze_vortices.py` in a scratch copy: `vortices_summary.json` and the plot sample reproduce byte-identically. The R_eff claim (slopes shift < 0.01) also checks out: 1.249 / 0.742 / 0.250 against 1.246 / 0.747 / 0.245.

**FATAL objections: both resolved.**
- **Crossover (Red F1, Blue 5):** now framed as the velocity-dependent locus R = V/f, O(100 km), with leave-one-out values and the 634.5× core/eddy gap.
- **Handedness (Red F2, Blue 6):** now stated as established dynamics, not a measurement; the figure labels it "theory".

**MAJOR objections: resolved in substance.**
- **Leverage and tautology:** h = 0.9006, p = 0.090 and the terrestrial null (p = 0.626) are all disclosed, and "universal cascade" is explicitly disclaimed.
- **IBTrACS:** `NATURE=TS`, main tracks, same-row selection, ≥64 kt subset and the α = 0.4 to 0.8 range are implemented.
- **Galaxy Zoo:** the 3D dipole fit and the corrected Land control (864/905, 739/739) are in.
- **Proxies:** lab points are labelled illustrative, the docstring matches the code, and the light-year and R_eff figures are corrected.

**Numeric discrepancies against the JSON: not zero.** All are rounding-level, and none changes a conclusion.
1. T slope SE is given as ±0.077 (twice); JSON gives 0.0752, so ±0.075.
2. Five-median R²_T is 0.9543; JSON gives 0.9542.
3. Balanced R²_Γ 0.9814 and R²_T 0.9527 should be 0.9815 and 0.9526.
4. "Asymmetry 3.82%" should be 3.81% (JSON 0.038112).
5. "Separate medians introduce ≤ 0.007 differences" is wrong: the six-median T slope deviates by 0.0078.
6. The JSON and script note still says "LOO range 38-1,120 km", contradicting the same file's 1,409.4.
7. Figure panel B says "Cyclone Core ~1.9 hr"; the data give 1.80 hr.

**Claims needing tightening.**
- **"~10 to 1,000 km" band:** still asserted, not derived; the leave-one-out range is 38 to 1,409 km. The overlap of the core and outer storm samples is undisclosed.
- **"Zero directional dipole anywhere on the sky":** overclaims. The defensible statement is no significant dipole within the SDSS footprint (p = 0.845).
- **Bias-subtracted 50.75%:** carries no uncertainty (about ±1.2 pp, dominated by Land's N = 1,769), and the subtraction assumes the 50/50 it tests. The symmetric estimator gives 50.4%. Both are consistent with isotropy, which is the only supportable wording.
- **22.96-decade headline:** rests on an illustrative 1.5 cm radius whose provenance neither referee could verify, and on a 1-yard tornado record for 21.48. This is disclosed but belongs beside the headline.
- **Executive Summary sample sizes:** "6,497 eddies" and "4,746 cyclones" are quoted as analysed; the kinematic samples are 6,272 and 2,157 / 2,125.
- **Six-median velocity exponent:** the 95% interval is ±0.20 on four degrees of freedom, and should be quoted.

**Finding.** The descriptive results, the Rossby treatment and the Galaxy Zoo null are sound and reproducible, and no FATAL or MAJOR objection survives. The zero-discrepancy criterion is not met, so the seven items above must be corrected and the dipole and band wording tightened before release.

VERDICT: ACCEPT_WITH_CAVEATS
