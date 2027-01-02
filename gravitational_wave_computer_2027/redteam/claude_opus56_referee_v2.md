<!-- Blind Second-Lab Adversarial Referee Round 2 Transcript -->
<!-- Model: ['claude-opus-5-6'] (verified canonicalModel via modelUsage) -->
<!-- Effort: high | Tools: disabled -->

VERDICT: REVISE

All six P0s are closed. Of the 14 P1s, 12 are closed and two remain open (16 and 20). I also found two new P1s in the v2 material. Three of the four need only text edits. The fourth (N1) needs at least a wording change, and ideally a short rerun.

I checked the numbers by hand against the supplied JSON and code. I ran nothing. I did not see the figure, the rendered videos, `make_figure.py` or the other two referee files. This round is also not blind, because I had my Round 1 report.

## P0 findings (1–6)

| # | Status | Check |
|---|---|---|
| 1. "Every setting collapsed" | **Closed** | 72/72 have a non-null `collapse_cycle`, and the longest survival is 40 against a cap of 55. All 48 ECC penalties are at least 1, so "always pulled closer" holds for the tested grid. |
| 2. "One cycle short" on 21 | **Closed** | `factor_21` at 1x has 2 errors at cycle 8 and 4 at cycle 9, 6 in total. The decoded remainder of 2 gives 5 − 3 = 2 at cycle 10, so it fails even without collapse. The stated mechanism is wrong (see N1). |
| 3. Mass-drift explanation | **Closed** | Drift is 5.184% → 1.272% → 0.350%, a ratio of 14.81. Doubling `r_max` changes it by 2.0e-8. The run is mislabelled (see P2). |
| 4. Readout crosstalk | **Closed** | The last ingoing crossing is at 4.25 and the first window opens at 5.082. The flat-space margin of 0.939 matches my estimate of 0.951 − 2(0.006). My estimated BERs (about 10.5%, 3.1%, 1.1%, and 1.5% for the control) agree with the reported values. |
| 5. NAND/XOR "collision" | **Closed** | Relabelled as linear superposition with classical thresholding, and explicitly not a collision. |
| 6. Script caveats | **Closed** | The script says the model is simplified and that ordinary code runs the math. I could not check the on-screen text. |

## P1 findings (7–20)

| # | Status | Check |
|---|---|---|
| 7. Readout convergence | **Closed** | Differences of 7.32e-5 and 1.99e-5 give order 1.879. |
| 8. √3 and √5 scaling | **Closed** | Now labelled an algebraic consistency check. |
| 9. Order from t = 0 mass | **Closed** | Final mass order is 2.044 and compactness order is 2.200. Both recompute correctly. |
| 10. Missing receipts | **Closed** | Flat-space drift is 2.18e-9, `U_*` shifts 0.44% between grids, and `ko_eps` is 0.01 for both verification and production. |
| 11. "7-digit" invariance | **Closed** | The half-width of 1.14e-7 supports the stated 5–6 digits. |
| 12. Tuned amplitude | **Closed, with residue** | Disclosed in `REPORT.md`, `README.md` and Post 1. `script.md` says only "one benchmark run", so add "tuned". |
| 13. Equal-energy control | **Closed** | 1.61% against 3.37%, with the same cycle-3 compactness and the same collapse cycle. |
| 14. ECC never helps programs | **Closed** | Reported, with first corruption at cycles 8 → 7 → 6. The mechanism is covered in N1. |
| 15. BER statistics | **Closed** | 12,000 bit trials per level, and the Wilson intervals do not overlap. |
| 16. Phase-diagram averages | **OPEN** | See below. |
| 17. Time units | **Closed** | 14.25 `L_n`, 10.67 `L_n` and 28.5 are all correct. |
| 18. π and Game of Life | **Closed** | Host and register values are separated, and 19/64 gives 3.296875. One cycle range is wrong (see P2). |
| 19. "Cosmic Censorship Tax" | **Closed** | Replaced with "Gravitational Collapse Limit". |
| 20. Thread framing and sourcing | **OPEN** | See below. |

## Remaining P1s

**16. Duplicate simulations are still counted and not disclosed.**
- At γ = 0.5, the `U_1 = 2.5e-4` and `8e-3` rows are the same simulations shifted by 10 cycles, because 8e-3 / 2.5e-4 = 2⁵.
- The JSON shows identical values, such as `compactness_before_collapse = 0.09754099981953568` in both 1x rows.
- The γ = 0.80 points (`2.5e-3`, 1x) and (`8e-4`, 5x) are also the same simulations, shifted by 3 cycles.
- Without the duplicate row, the γ = 0.5 mean losses are 1.714 and 2.429, not 1.625 and 2.375. The conclusion survives.
- **Fix:** Disclose that the 72 points are not independent, and give the de-duplicated means.

The other two parts of this finding are fixed. The `1.4e-2` points are gone, and the γ = 0.65 and 0.80 tables match the JSON.

**20. The OpenAI paper is still not cited.**
- Every file links only to Jim Miller's post. The quotation in `REPORT.md` is from that post, not the paper.
- The script and Post 1 still attribute specific content to the paper: a gravitational-wave computer, step-halving and a two-second total. Nothing supplied supports those details.
- **Fix:** Link the paper and quote the passage, or attribute the claim to Miller's summary and present the halving schedule as your own setup.

The framing and √3/√5 parts of this finding are fixed.

**N1 (new). The "scrambled" bits are a timing slip, not scrambling.** I missed this in Round 1.
- There are 17 corrupted pre-collapse cycles across the programs. In 13 of them, decoded bits 1–5 are exactly sent bits 0–4, a clean one-slot delay. For example, `[1,1,0,1,0,1]` becomes `[1,1,1,0,1,0]`.
- The other four are the 1x cycle-8 runs, where only the last three bits have slipped.
- At 1x, the peak-time offset roughly doubles each cycle: about 0.064, 0.12, 0.24. That extrapolates to about 0.48 at cycle 8 (half a slot) and 0.96 at cycle 9 (one full 0.95 slot).
- The first corrupted cycle is therefore set by fixed flat-space read windows meeting a gravitational time delay. A receiver that tracks the delay would probably recover the data.
- This contradicts "waveform distortion" in `REPORT.md` and "scrambled the bits" in the script and Post 1.
- The collapse result is separate. The uncorrupted register `[1,1,0,0,0,0]` also collapses at cycle 10 at all three resolutions.
- **Fix:** Say that gravity delayed the pulses past their fixed read windows. Ideally, rerun with retimed windows and report both outcomes.

**N2 (new). Two X-thread numbers are wrong as written.**
- **"Weaker starting waves bought more steps, up to 40":** The thread describes only a halving clock, where the maximum is **13**. The 40 needs γ = 0.80 as well, and its register is already corrupted from cycle 36.
- **Reply 1, "2 to 3 cycles sooner (… holding across all 72/72…)":** Penalties across the grid range from **1 to 8** cycles.
- **Fix:** Use "up to 13 with halving, or 40 with a gentler 20% shrink per step", and "1 to 8 cycles sooner across the grid".

## P2: numerical and wording errors

- **Mislabelled drift test (§3.2):** "Factor 21, Cycle 10" and "Production" describe a register that was never sent. The actual run sent `[1,1,0,0,1,0]`, with 4.104% drift and collapse at t = 7.177. The worst case, 27.8%, has no convergence test.
- **"> 4σ" separation:** The gap from the last ingoing crossing to the window edge is 0.832, or 2.8σ. Only the centre-to-centre gap is 4.2σ. The leakage is still negligible.
- **"All time-evolved observables" at 2nd order:** `min_lapse` gives about 2.96, and collapse time gives about 0.75 (6.939, 6.660, 6.495). Name the three that qualify.
- **"0 clamp activations across all runs":** The phase-diagram, noise-test, bisection and N = 1200 survival outputs do not record clamps. The code also does not count the `A < 0` clamp.
- **π register:** It holds 3.140625 from cycle 2, not cycle 3. The range through cycle 7 applies only to 1x.
- **"Nearly 10×" BER cut:** This is 8.9× for 5x and only 3.0× for 3x.
- **Referee disclosure:** State that the Round 1 Claude verdict was REVISE.

**To reach ACCEPT:** fix 16, 20, N1 and N2. The solver, the collapse counts and the energy–gravity tradeoff all hold up.
