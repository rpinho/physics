# Blind Arbiter Report: Vortices v2 (31 Orders of Magnitude)

**VERDICT: ACCEPT_WITH_CAVEATS**, with two small README corrections required before release (N1 and N2); neither needs a refit.

**Scope.** I had only the stdin text: the README, the JSON without `raw_sources_manifest`, and the two Round-1 reports. I recomputed values by hand from the JSON and checked citations from memory only. I did not open the scripts, figure, raw files or primary papers, so the figure run (exit 0, 312,565 bytes) is taken as reported. The Red report was supplied only in part, so the individual M1-M12 texts were not visible. I audited them through Red's eight mandatory revisions and the visible M16.

## Round-1 defects

| ID | Status | Basis |
|---|---|---|
| **C1** quantum reversal | Resolved | "Sharp break" is gone. Finding 2 gives p = 0.374, and I reproduce the CI [-1.47, +0.86] and the +4.7 dex offset. |
| **C2** core-edge peak velocity | Resolved | The Rankine analogy is removed; V is called a constructed characteristic velocity, with the Landau caveat. |
| **C3** "exact benchmarks" claim | Resolved in README and JSON; script not seen | Rb-87 uses ξ = 0.2 µm, the bathtub case is labelled illustrative, and Saturn, Jupiter and bacteria are re-sourced. The docstring in `analyze_vortices.py` is unchecked. |
| **C4** reproduction | Resolved as reported | The supplied JSON has `null` and no `NaN`. The figure and transcripts are unverified by me. |
| **R1** terrestrial row | Resolved | All nine values match the JSON (1.112 ± 0.225, h = 0.7662). |
| **R2** one-point break | Resolved | Reworded as a He-4 departure. |
| **R3** √(GM/R) for storms | Resolved | Explicitly disclaimed in §2.2 item 3. |
| **R4** SPARC dependence | Resolved | 0.132 ± 0.076, p = 0.121 is in the summary and table. |
| **R5** leverage attribution | Resolved | 0.6711, 0.6753 and 0.4826 match the JSON. I reproduce 0.4826 by hand. |
| **R6** "6 catalogs" | Resolved | Now "6 regimes from 5 archives" throughout. |
| **R7** He-3B and Rb-87 rows | Resolved | I recomputed all four quantum rows from h/m; they match. |
| **M: provenance taxonomy** | Resolved | A V-provenance column is in all three tables. |
| **M: individual literature points** | Mostly resolved | Table 1.2 lists all 12, but only He-4 carries an uncertainty. |
| **M: sensitivity tests** | Partial | Grouping (18-point fit), endpoint deletion and leave-one-out are present. Robust or bootstrap errors are not. |
| **M16** Galaxy Zoo calibration | Resolved | Now "heuristic bias subtraction" and "no significant dipole detected". |

## Number check against the JSON

Every numeric value in the Executive Summary and Tables 1.1, 1.2, 2.1 and 2.2 matches the JSON to the stated rounding. This includes the spans, all nine fit rows, the Rossby figures (106.7 km, 634.5, 98.69%), the planetary Ro values and the Galaxy Zoo counts. The paired-median check (α = 1.174, β = 0.826) and the gaps (6.6 and 7.3 decades) also reproduce. The only table defect is the leverage label in N1.

## New errors

- **N1 (fix). Wrong leverage label in §2.2, "drop SPARC" row.** The README says 0.4178 (He-4). In the JSON, 0.4178 belongs to Protoplanetary Disks (ALMA); He-4 is 0.3887.
- **N2 (fix). "All 11 regime medians (31.03 decades)" is wrong.** The fitted medians span 30.28 decades, and the Tier 1 medians 19.03. The 31.03 and 21.48 figures are extrema of individual records. This is Red's m1, still uncorrected in Finding 1 and the first table row.
- **N3 (caveat). The cosmic row's R² = 1.0000 and "0.221 ± 0.000" are an artifact.** The planetary median pairs Oval BA's radius with the Great Red Spot's speed. Using Oval BA's own 80 m/s gives a first-segment slope of about 0.235, against 0.221 for the second. Add a sentence saying the collinearity is coincidental.

## Remaining caveats

- **Unarchived numbers.** The null R² ≈ 0.945, the pooled slope of -0.22, the CO-radius shift below 0.004 and the ±1.2 pp are not in the JSON. I reproduce the null R² (0.944) and the ±1.2 pp by hand. The other two I could not check.
- **"82,158 catalog rows"** includes the 12 literature benchmarks; the catalog rows alone total 82,146.
- **"Sit near the classical extrapolation"** is loose. Na is close, but He-3B is about 1.0 dex above the line and Rb about 0.6 dex below.
- **κ = h/m** should note the pair mass 2m₃ for He-3B.
- **Median mixing** is disclosed only for Micro-Vortices, but it also affects the Bathtub and Planetary medians.
- **Table 1.2 header** promises "Exact Page/Table/Eq.", yet several rows give none (Thuneberg 1996 has no journal).
- **Provenance labels.** The bacterial midpoint (12.5 µm/s) is a constructed value tagged `measured`. The AI Disclosure omits `illustrative_estimate` and `mixed`. The adopted Rankine α = 0.6 is not stated in Table 1.1.
- **Great Red Spot radius** uses the semi-major axis, which overstates the mean radius.
- **Round-1 minors still open:** m4 ("SHA-256 Verified" for locally generated hashes), m5 (Fujita and EF midpoints merged), m6 ("135 spiral galaxies" includes irregulars, compact dwarfs and S0s), and the range labels on the terrestrial and cosmic rows.
- **DOI.** The badge still shows 10.5281/zenodo.25717880, which the commit log ties to v1. Confirm it is a concept DOI or mint a v2 one.
- **Transcripts.** §4 says the v2 court transcripts are archived. I have no file tools in this session, so this report is not yet saved to `redteam/v2_arbiter_fable52.md`.

## Final assessment

The revision fixes every Round-1 critical and major defect I could check, and the README now agrees with the JSON apart from one label. The claims are appropriately descriptive: no universal law, no quantum break, and endpoint sensitivity is disclosed. Correct N1 and N2 and add the N3 sentence.

**VERDICT: ACCEPT_WITH_CAVEATS**
