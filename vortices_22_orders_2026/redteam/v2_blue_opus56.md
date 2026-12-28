# Blue Team Review: Vortices v2 (31 Orders of Magnitude)

**Verdict: REVISE.** The revision is to text and tables only. The analysis in `vortices_summary.json` holds up, but the README has one wrong table row, one incorrect physical explanation, and a headline claim that rests on a single point.

**Scope:** I had only the README and JSON text. I recomputed values by hand from the JSON and checked citations from memory. I did not open the papers, raw files, SHA-256 manifest, scripts or figure.

## Required fixes

**R1. The "Terrestrial macro" row in §2.2 does not match the JSON.** Recomputing from the regime medians supports the JSON for the Γ slope and leverage.

| Quantity | README | JSON |
|---|---|---|
| Γ slope | 1.132 ± 0.233 | **1.112 ± 0.225** |
| R² (Γ) | 0.8872 | **0.8906** |
| T slope | 0.858 ± 0.242 | **0.838 ± 0.245** |
| R² (T) | 0.8075 | **0.7961** |
| Max leverage | 0.5567 | **0.7662** |

The V columns match, as do the other five rows. Check whether the figure carries the old values.

**R2. The "sharp break at the quantum scale" is one He-4 point, not a quantum-regime break.**
- Dropping He-4 gives a V slope of 0.2542 (p = 0.0002), almost identical to the classical and cosmic slope of 0.253.
- The classical line predicts 0.016 m/s at the BEC/He-3B median radius, and the table has 0.0138 m/s. That regime sits on the classical trend.
- He-4 lies about 4.7 dex above the line, with N = 1.
- The sub-bathtub slope has p = 0.374, n = 4 and a 95% CI of about [-1.47, +0.86], which includes +0.253. Two of its four regimes are classical.
- All four quantum speeds are calculated as κ/(2πR), so the V-R relation there is imposed, not observed.

*Defensible wording:* "Circulation quantization implies V = κ/(2πR). Evaluated at the He-4 core, this gives 124 m/s, far above the classical trend. The sub-bathtub slope is not statistically distinguishable from zero."

**R3. The gravitational-well explanation is wrong for planetary storms.** §2.2 item 3 attributes ~136 m/s on giant planets to V ~ √(GM/R). That formula gives roughly 42 km/s for Jupiter and 25 km/s for Saturn. Storm winds there reflect rotation, stratification and jet shear. Restrict the argument to disks and galaxies, and call the wider trend a comparison across different mechanisms.

**R4. The global V trend depends on galaxies, and the README does not say so.** Dropping SPARC gives a slope of 0.134 with **p = 0.118**. Report this beside p = 0.0131.

**R5. The leverage reduction is misattributed.** I reproduce both 0.9006 (v1) and 0.4826 (v2). Adding only ALMA and the planets to v1 gives about **0.675**. The rest comes from the three quantum and micro regimes.

**R6. "6 raw public catalogs" is wrong for the Tier 1 fit.** It uses six *regimes* from **five** archives. IBTrACS supplies two regimes from overlapping storms, which are not independent, and Galaxy Zoo has no radius in the fit. Correct the Executive Summary and §3 item 1.

**R7. Two quantum rows have stale or misrounded values.**
- **He-3B:** Γ should be 6.62 × 10⁻⁸ (not 6.64), and T should be 3.54 × 10⁻⁶ (not 3.52).
- **Rb-87:** V should be 2.44 × 10⁻³ (not 2.43), and T should be 7.74 × 10⁻⁴ (not 7.75).

## Regime verification

The citations match my recollection of the literature, except where noted.

| Regime | Arithmetic and units | Caveat to add |
|---|---|---|
| **He-4** | Pass: h/m = 9.969 × 10⁻⁸, V = 123.96 m/s | The core radius is model-dependent (about ±10%). 124 m/s extrapolates the 1/r law and exceeds the ~58 m/s Landau velocity. It is not a measured flow speed. |
| **He-3B** | JSON passes with h/(2m₃) | 77 nm is the low-pressure, low-temperature coherence length. The core size varies with pressure and temperature. |
| **Na and Rb BECs** | JSON passes | R is a healing-length scale, and V is derived. |
| **Kolmogorov eddy** | Pass: 18 µm and 0.06 m/s give Re ≈ 1 | This is a dimensional scale, not a measured vortex radius. |
| **Bacteria** | Pass | None |
| **Hawkmoth LEV** | Pass | V is back-calculated from Γ = 0.011 and R. Label it as derived. |
| **Bathtub** | Pass | The 5 cm, 0.3 m/s "everyday" case looks illustrative. Give its exact source or label it an estimate. |
| **Planetary storms** | Pass, including host-planet Ro | 175 m/s looks like a peak GRS speed, not a ring mean, which would bias T low. State how R is defined for an ellipse. |
| **ALMA DSHARP** | Pass: medians and spot-checked Keplerian speeds | V is calculated, not observed. Replace "Exact Keplerian", since gas pressure and disk mass are neglected. |

The ALMA dust-to-gas sensitivity claim also holds: I get slope shifts of about 0.003, below the stated 0.005.

## Tier separation

The tiers are cleanly separated by **source**, but not by **measurement type**. Tier 1 includes calculated Keplerian speeds, Rankine-extrapolated ROCI speeds and tornado damage-class midpoints. Add a V-provenance column: *measured, proxy, model-derived or imposed by theory*. "Verified benchmarks" should likewise not imply that every V was measured.

## Fits and decomposition

**Sound:**
- The spans (31.03, 22.96 and 21.48 decades) are correct.
- The README rightly says that high R² for Γ and T is largely geometric.
- The core-to-eddy Ro ratio (634.5) and the 106.7 km crossover reproduce, and the wide leave-one-out range is disclosed.
- The Galaxy Zoo bias subtraction and dipole amplitude reproduce. "No significant dipole detected" is safer than implying proof of isotropy, since about 93% of the sample is northern.

**Needs caveats:**
- **Cosmic fit:** n = 3 leaves one degree of freedom across three different force balances. R² ≈ 1 and ±0.003 are not evidence of a law. I would drop its p-value.
- **ALMA bridge:** it is a useful anchor, but gaps of about 6.6 and 7.3 decades remain between medians. The JSON phrase "fills the 14-order gap" is an overclaim. The within-disk trend is also V ∝ R^-1/2, opposite in sign to the global slope.
- **Micro-vortex median:** it combines the bacterial R with the Kolmogorov V, so it represents no real system. 2πRV differs from the median Γ by a factor of 2.2, not "slightly".
- **P-values:** the regimes are hand-selected with differing R definitions, so treat the p-values as descriptive.

## Minor wording

- 124 m/s is 29% below the GRS value of 175 m/s, so "nearly matching" is too strong. Oval BA (130 m/s) is the better comparison.
- Ro = 0.42 at Saturn is gradient-wind balance, not "cleanly" geostrophic.
- The commit log ties the displayed DOI to the original study. Confirm it is right for v2.
- §4 says the full v2 court transcripts are archived. The session's git snapshot shows only untracked v2 Red and Blue files, so confirm the Arbiter transcript exists before publishing.

## Blue Team assessment

The defensible core is a well-documented 31-decade compilation with correct SI conversions, a useful source-tier split and a reproducible descriptive scaling. The README also correctly rejects a single universal law. The quantum "reversal" should be presented as a consequence of quantized circulation, and the ALMA point as a calculated Keplerian anchor.

**VERDICT: REVISE.** Fixing R1-R7 and adding the caveats above would move me to **ACCEPT_WITH_CAVEATS**, with no new data or refitting needed.
