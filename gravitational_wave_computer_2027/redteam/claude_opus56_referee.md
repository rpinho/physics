<!-- Blind Second-Lab Adversarial Referee Transcript -->
<!-- Model: claude-opus-5-6 (verified canonicalModel via modelUsage) -->
<!-- Effort: high | Tools: disabled (blind bundle of 9 files) -->

VERDICT: REVISE

This is a major revision, and nothing should be published as it stands. The PDE system and core solver are correct. However, several headline statements are contradicted by the project's own JSON or code, and the bit-readout channel has a design flaw that contaminates the error-rate results.

I worked from the supplied text and checked numbers by hand. I did not run the code. I did not see `make_figure.py`, the figure, the videos or `redteam/codex_astra_redteam.md`.

## P0: must be fixed before release

**1. "Every setting I tried collapsed into a black hole" is false.**
- **Where:** `X_THREAD_DRAFT.md`, Post 1. The same claim returns as "every setting I tested still collapsed", "backup copies always pulled the black hole closer" and "every time".
- **Evidence:** 7 of the 72 phase-diagram points have `collapse_cycle: null`, all at γ = 0.80:

| ECC | `U_1` values with no collapse |
|---|---|
| 1x | 2.5e-4, 4.5e-4, 8e-4 |
| 3x | 2.5e-4, 4.5e-4 |
| 5x | 2.5e-4, 4.5e-4 |

- They hit `max_cycles=28`. At the two lowest amplitudes, no ECC level collapsed, so no ECC penalty was observed there.
- `REPORT.md` never discloses this censoring.
- **Fix:** Say 65 of 72 collapsed within the 28-cycle cap, or raise the cap and rerun. Scaling from the `U_1=1.4e-3` point puts the slowest collapse near cycle 41–42, so use a cap of about 50.

**2. "One cycle short of finishing 21" is false in the simulation's own logic.**
- **Where:** `REPORT.md` finding 1 and §4.1 ("1 short!"), `README.md`, the X thread and `script.md`.
- **Evidence:** In `factor_21`, ECC 1x, the register was already corrupted, with 3 logical errors at cycle 8 and 4 at cycle 9.
  - The cycle-9 decode gives remainder bits `[0,1,0]`, so `rem = 2`.
  - Cycle 10 then computes `(2<<1)|1 = 5`, and `5 − 3 = 2`, which is not 0. The program would not have returned 3 × 7 even without a collapse.
  - The JSON confirms this. Cycle 10 logs 3 errors, which matches a sent register of `[1,1,0,0,1,0]`. The correct register would have logged 2.
- **The ECC 3x run on 15 has the same problem.** Three errors at cycle 7 set `rem = 2`, so cycle 8 could not have finished either.
- **Fix:** Report that the computation failed from bit errors first and the channel collapsed afterwards. Add a "first corrupted cycle" column for the factoring and π programs.

**3. The explanation for mass drift in collapsing cycles is physically wrong.**
- **Where:** `REPORT.md` §4.1 note: "earlier packets… radiate across the finite outer boundary… accounting for the larger m(r_max) flux change."
- **Evidence:** The first packet starts at r = 2.5, and coordinate light speed α/a is at most 1.
  - At the latest headline collapse time (t ≈ 8.84) it can have reached at most r ≈ 6.3. The boundary is at `r_max = 12.75`.
  - Even at `t_end = 13.25` it reaches only about 10.75.
  - Non-collapsing cycles that run to `t_end` drift by only about 0.1–0.3%, so stray outgoing radiation cannot explain the excess.
- The 3.3%–25.2% drift on collapsing cycles is therefore numerical error near collapse. The worst case is π at ECC 5x, at 0.2518.
- **Fix:** Retract the note and report the drift as numerical error. Show convergence of a collapsing run at N = 600, 1200 and 2400.

**4. The readout has severe inter-symbol interference, which contaminates the BER results.**
- **Where:** `evolve_register_cycle`, with `r_det_base=2.0` and `slot_spacing=0.95`.
- **Mechanism:** Outgoing bit k arrives at `r_k + 2`. Ingoing bit k+4 crosses the same detector at `r_k + 3.8 − 2 = r_k + 1.8`. That is 0.2 away, inside the ±0.418 window. Bits 0 and 1 are therefore read on top of ingoing bits 4 and 5.
- **Evidence:** In `factor_15` cycle 1, bit 0 reads 8.8e-6 against an expected 3.19e-4 (2.8%), while bit 1 reads 1.8 times the expected value. Equal pairs cancel and opposite pairs double, in every weak-field history.
- **Effect on the noise test:** The pattern `[1,0,1,0,1,0]` cancels both affected bits, so they are near coin flips at any ECC level. My estimates:

| ECC | Estimate with crosstalk | Reported | Estimate for a clean readout |
|---|---:|---:|---:|
| 1x | ~22% | 20.92% | ~10% |
| 3x | ~17% | 18.08% | ~3% |
| 5x | ~15% | 14.25% | ~1% |

- The published BERs mostly measure crosstalk. The flaw also understates the benefit of ECC.
- "Zero bit errors" on 15 rests on a 2.8% margin in a noiseless run.
- Several first errors fall on a cancelled slot, including π 1x at cycle 7, Game of Life 1x at cycle 7 and `factor_35` 3x at cycle 6.
- **Fix:** Set `r_det` to about 3 or more and recheck all windows, or read out the outgoing characteristic only. Then rerun everything downstream.

**5. The NAND/XOR "collision" test contains no collision.**
- **Where:** `verify_gr_solver.py` uses `r0s=(5.0, 5.0)`. `REPORT.md` caveat 6 and §3.3 claim verification by "collision plus nonlinear thresholding".
- **Evidence:** Both packets share the same position and width, so their amplitudes are summed in the initial data. For a ≠ b the run is vacuum, and the JSON shows `max_compactness: 0.0`.
- NOT is also only a labelling convention. The same reflection is decoded as identity in `gw_supertask_computer.py`.
- **Fix:** Collide packets that start at different radii, or drop the gate claims.

**6. The video script has no caveats and misattributes the computation.**
- **Where:** `script.md`: "I built a relativity simulator to factor 15 and 21."
- **Evidence:** Python does all the arithmetic, and success is gated by a classical `target_N % d == 0`. The script never says the model is a spherical scalar-field proxy, yet it opens on gravitational waves.
- **Fix:** State on screen and in the audio that this is a simplified spherical scalar model, that ordinary code does the arithmetic, and that the waves only carry the register.

## P1: major

**7. The bit-carrying observable does not converge.** `readout_integral` is −0.024684, −0.024713, −0.024540 at N = 400, 800, 1600. The successive difference grows about sixfold, and `REPORT.md` omits this.
- **Likely cause:** `det_idx` truncates to a cell, so the detector sits at r = 2.9925, 2.9813, 2.9981.
- **Fix:** Interpolate to a fixed radius, integrate window edges accurately, and report the order.

**8. The √3 and √5 "6-digit exact scaling" is an identity, not a physics test.** M identical channels at amplitude U give the same source S as one channel at √M·U. The test checks only the summation code and bisection tolerance. Label it a consistency check.

**9. The 1.997 order does not test the evolution.** It uses `initial_adm_mass`, a t = 0 constraint integral. §3.1 labels it correctly, but the executive summary and `README.md` present it as solver verification. Lead with time-evolved quantities such as final mass (about 2.14 from your data) and peak compactness (2.22).

**10. Several verification claims have no receipt.**
- "Machine precision" energy conservation and "zero growing eigenmodes" are untested, because `flat_space=1` is never called.
- The skew-adjoint property holds only for the semi-discrete interior operator, without Kreiss-Oliger dissipation or the Sommerfeld boundary.
- "Resolution-converged" `U_*` (caveat 7) is unsupported, since bisection runs only at N = 600.
- Verification uses `ko_eps=0.04`, while production uses 0.01.

**11. "7-digit threshold invariance" exceeds the bisection resolution.** The final bracket is 0.24/2²⁰ ≈ 2.3e-7, or about 3e-6 relative. Say "identical within bisection tolerance, about 5–6 significant digits".

**12. The headline amplitude was tuned, and this is not disclosed.** A comment in `main()` says `U_1 = 0.0012` was chosen so that 1x factors 15 and dies on 21, while 3x dies before finishing 15. Disclose this wherever the story is told.

**13. The "paradox" follows from the imposed budget and lacks a fair control.**
- Fixed energy per copy gives compactness ∝ R·γ^−(n−1), so earlier collapse is built in.
- One packet with 3x the energy has the same gravitational cost. By my estimate it has a lower error rate than 3x majority voting (about 1.4% against 3% with a clean readout).
- Add that equal-energy control and describe the result as an energy–gravity tradeoff.

**14. ECC never helps any program run.** Noise is never injected into the programs, and every channel sees the same metric, so gravity-induced errors are common to all copies. The first corrupted Game of Life generation moves earlier with ECC: 7, 6, 5. Report this, because it is more interesting than the current framing.

**15. The 1x to 3x BER drop is not statistically secure.** 20.92% against 18.08% at 1,200 trials each is about 1.75σ. The 1x to 5x drop is about 4.3σ. Add confidence intervals and far more trials, which are cheap because only the noise is resampled.

**16. The phase-diagram averages are weaker than presented.**
- At γ = 0.5, the `U_1 = 2.5e-4` and `8e-3` rows are the same simulations shifted by 10 cycles.
- At `U_1 = 1.4e-2`, ECC 3x and 5x collapse on cycle 1. They are not "subcritical-start", and their losses are floored at zero survival.
- The claim for γ = 0.65 and 0.80 has no table. The uncensored γ = 0.80 data do support it (losses of 5 and 7–8 against predictions of 4.92 and 7.21), so show them.

**17. The Zeno clock and simulated time use different units.** Cycle n is allotted `L_n`, but its last readout ends near 9.7 `L_n` and the run lasts 13.25 `L_n`. The total stays finite, but "t = 1.99609" needs a stated time unit.

**18. The π and Game of Life claims are overstated.**
- `3.141840` is a host double. The 6-bit register resolves only 1/64 and carries the same bits from cycle 2 onward.
- Only one table cell says "host est.", while finding 1 says the computer "outputs" it.
- "Runs 9 generations" omits the corruption from generation 7.

**19. "Cosmic Censorship Tax" misuses the term.** Cosmic censorship concerns naked singularities, not limits on computation. This same scalar system has a naked singularity at exact criticality. Use "gravitational collapse limit".

**20. The X thread's framing and sourcing need work.**
- "Ripples in space" describes gravitational waves, which this model does not contain. The explicit disclaimer appears only in Reply 1 and belongs in Post 1.
- The OpenAI paper is uncited in every file, so I could not check the attribution. Link it and quote the relevant passage.
- "Matching exact sqrt(3) and sqrt(5) scaling" applies to threshold amplitudes, not to the 9 → 7 → 6 cycle counts.

## P2: minor

21. **Stale docstrings.** `gw_supertask_computer.py` says the threshold is 0.95 (code: 0.90), dr = 0.02 (actual: 0.02125, or 0.0232 in the sweep) and 15 cells per σ (actual: 14.1 or 12.9). `verify_gr_solver.py` lists thresholds {0.90, 0.95, 0.98}, but the code uses {0.80, 0.85, 0.90, 0.93}.
22. **Energy scaling prose.** `E ∝ U_n²/σ` does not by itself imply the stated `U_n`. Write `E_phys = L_n·Ũ_n²/σ̃`, with Ũ in rescaled coordinates.
23. **"Equal-energy" packets.** Neighbour overlap makes register mass vary by roughly ±10% with the bit pattern.
24. **`mean_shapiro_delay`.** It goes negative (down to −0.27) and is affected by crosstalk and window clipping. Rename it "peak-time offset".
25. **Error totals.** `total_logical_errors` includes the collapse cycle, where unread bits default to 0.
26. **Outer boundary.** The Sommerfeld condition on Φ is only approximate, with an O(1/r²) residual, and uses first-order differencing. This is harmless here because little reaches the boundary.
27. **Silent clamps.** Limiting `A_log` to [0, 4.5] can hide constraint failures. Count and report activations.
28. **Grid check scope.** The 3/3 match compares integers at two resolutions for one bit pattern. Add the actual factoring registers.

## What is solid

- **Equations:** The Hamiltonian constraint, slicing condition, evolution equations, Misner-Sharp mass and all 2π and 4π factors are correct. So are the origin expansion `A ≈ (2π/3) S r²` and the lapse normalisation.
- **Discretization:** The staggered interior operator is skew-adjoint in flat space, as claimed. The Kreiss-Oliger sign is right, and CFL 0.35 is safe because α/a ≤ 1.
- **Energy scaling in code:** `U_n = U_1 γ^{-(n-1)/2}` matches the prose and does hold physical mass roughly constant.
- **Transcription:** The numerical table entries I checked in `REPORT.md` and `README.md` match the JSON. The failures are in interpretation, not fabricated numbers.
- **Main qualitative result:** At fixed per-copy energy, more copies collapse earlier by about ln R / ln(1/γ) cycles. This survives the 2x grid check.
- **Written scope:** `REPORT.md` §1 and the `README.md` caveats are prominent. They clearly disclaim 3+1D vacuum gravity, a true horizon finder and any general no-go theorem. Neither file claims to refute an external paper.

**Order of work:** Fix the detector (4, 7) first, because it changes the BERs, the error histories and possibly the program outcomes. Then rerun with a higher cycle cap (1) and the equal-energy control (13), and rewrite the public text from the new JSON.
