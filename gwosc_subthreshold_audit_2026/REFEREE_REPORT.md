# Independent Cross-Lab Adversarial Referee Report

This study underwent independent clean-room adversarial red-teaming from two separate frontier model families: **OpenAI `GPT-6.3 Astra`** (Round 1 and Round 2, with full in-memory re-execution of both pipelines against all 48 downloaded GWOSC HDF5 strain files) and **Anthropic `Claude Opus 5.6`** (static code + README + JSON audit).

## Summary of Verdicts

| Referee | Model / Lab | Scope | Round 1 | Round 2 (Final) |
|---|---|---|---|---|
| Referee 1 | `GPT-6.3 Astra` (OpenAI, `codex exec`) | Full code + data SHA-256 + in-memory re-execution | `REJECT` (masking/table/2-band defects caught) | **`ACCEPT WITH CAVEATS`** |
| Referee 2 | `Claude Opus 5.6` (Anthropic, `claude -p`) | Static code + README + IMBH JSON audit | - | **`ACCEPT WITH CAVEATS`** |

## Referee 1: `GPT-6.3 Astra` (Round 2 Final)

- **Independent Verification:** Verified all 48 strain-file SHA-256 hashes, finite-strain and DQ checks, and re-ran both `run_audit.py` and `run_imbh_band_check.py` in memory. Both regenerated JSON outputs matched the supplied results identically.
- **Confirmed:**
  - All 22 marginal triggers and 2 positive controls are represented in both analyses.
  - Whitening, bandpasses, correlation statistics, `dt = t_H - t_L` lag convention (`GW150914`: `+7.3242 ms`, consistent with published `+6.9 (+0.5/-0.4) ms`), null diagnostics, 200 slides, and empirical probabilities agree with the implementation.
  - Background window counts (`5,800-5,965` broadband; `5,998-6,018` IMBH), highlighted event metrics, broadband BH-FDR, and remaining-18 extrema match to displayed precision.
  - `200114_020818-v1` alone crosses the two-band Bonferroni threshold (`p_44 = 0.022004`) and fails the 6 dB amplitude-consistency rule (`7.78 dB`). Zero of 22 marginal triggers survive both requirements.
  - Cited literature (Was et al. 2010 `arXiv:0906.2120`, LVK O3 IMBH `arXiv:2105.15120`, GWTC-3 `arXiv:2111.03606`, GW150914 `arXiv:1602.03837`) supports the reported caveats.
- **Caveats Noted (addressed in final `README.md`):**
  - Discrete index rounding allows `<= 0.391 ms` overlap on 160 windows/band; independent removal of all 358 boundary-touching windows preserves the headline conclusion.
  - Full-record filter-tail MAD coupling reaches up to `0.26%` broadband and `0.58%` IMBH under tapered gating.
  - Local time-slide significance remains conditional on preselected triggers and dependent 32 s backgrounds.
- **Final Verdict:** `VERDICT: ACCEPT WITH CAVEATS`

## Referee 2: `Claude Opus 5.6` (Final)

- **Verified:**
  - Minimum shift `ceil(102.4) = 103` samples (`100.59 ms`), `half_w + max_lag` erosion, and wrap-around masking for both shift signs pass.
  - GPS indexing and `dt = t_H - t_L` sign convention pass; all quoted IMBH-band values match `results/imbh_band_check.json`.
  - Non-independence (Was et al. 2010), 44-trial Bonferroni correction, and filter-tail MAD coupling are properly disclosed.
- **Caveats Noted (addressed in final `README.md` and `run_audit.py`):**
  - Clarified `±9.77 ms` lag range at 1024 Hz vs. `±10.01 ms` at 4096 Hz (matched on-source vs. background).
  - Replaced "pre-registered" with "pre-specified" and noted that amplitude asymmetry alone does not prove a glitch without injection calibration.
  - Updated stale docstring in `run_audit.py`.
- **Final Verdict:** `VERDICT: ACCEPT WITH CAVEATS`
