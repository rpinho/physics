# RED TEAM — Adversarial referee report

**Recommendation: Reject in present form.** The numerical pipeline is largely reproducible. The central physical interpretations substantially exceed what the data establish.

I independently checked all six raw-file SHA-256 hashes, reconstructed the catalog selections, recomputed the principal statistics and performed sensitivity tests. No files were modified.

## FATAL

**1. The 100.3 km planetary crossover is statistically manufactured.**

The regression reproduces exactly, but \(Ro=V/(fR)\) already contains inverse radius. Unity occurs wherever \(R=V/f\), which depends on velocity and latitude. Hurricane cores and ocean eddies have comparable median radii (37.0 versus 46.7 km) yet Rossby numbers differing by a factor of **628**.

Independent sensitivity calculations give:

| Terrestrial fit | Crossover |
|---|---:|
| Published five medians | 100.3 km |
| Exclude hurricane core | 37.9 km |
| Exclude hurricane outer | 67.0 km |
| Exclude ocean eddies | 1,120.3 km |
| Give both hurricane regimes half-weight each | 49.2 km |

All 2,217 outer storms also appear in the core sample. The claimed precise planetary crossover is untenable. The 10–1,000 km band is hardcoded, without statistical derivation.

**2. The 100% hurricane handedness result is unmeasured.**

Lines 124–130 count positive and negative latitudes. No observed rotation direction enters the calculation. The Coriolis parameter subsequently uses absolute latitude. Consequently, the reported perfect spin symmetry is an assumption presented as an empirical discovery.

## MAJOR

**3. Geometric tautology and extreme leverage.**

The report correctly acknowledges \(\beta_\Gamma=1+\beta_V\) and \(\beta_T=1-\beta_V\), exactly satisfied by the balanced individual fit. Separate medians explain the small deviations elsewhere.

However, the galaxy point has regression leverage **0.901**. Removing it reduces the velocity exponent from 0.242 to 0.109 (\(R^2=0.070\)). Excluding both galaxies and laboratory benchmarks reverses the exponent to −0.265. Even the published five-median empirical velocity fit has \(p=0.0905\). The balanced sample's tiny standard errors obscure between-regime uncertainty. Universal scaling remains unsupported.

**4. IBTrACS selection and modeled winds.**

Knot and nautical-mile conversions are correct. Blank numeric fields are handled reasonably. However:

- 1,064 core selections fall below hurricane strength.
- 95 core peaks lack `NATURE=TS`.
- 580 paired storms use different core and outer timestamps.
- `groupby().first()` combines different observations for storm `2008272N15113`.
- First recorded position is an unreliable genesis definition, especially with 53 spur tracks.

Changing the Rankine exponent from 0.6 to 0.4 reduces the fraction with outer \(Ro<1\) from 78.9% to **50.0%**. Moreover, \(Ro=0.658\) hardly demonstrates geostrophic balance.

**5. Galaxy Zoo bias correction is missing.**

All threshold counts and signed sexagesimal DEC parsing reproduce. The hemisphere test (\(p=0.50\)) establishes no significant difference. Its approximate 95% difference interval spans −2.89 to +1.41 percentage points. Southern coverage reaches only −11.2°.

[Land et al. (2008)](https://arxiv.org/pdf/0803.3247) genuinely supports classification bias, but reports mirrored clean counts of 864 versus 905 (51.16% S-wise), and 739 versus 739 under joint selection. The present script implements neither correction nor a directional dipole fit. Isotropy remains plausible but independently unestablished.

**6. Tornado and laboratory proxies.**

Yard and mph conversions and missing-rating filters pass. Applying EF midpoints retrospectively, assigning EF5 an arbitrary 215 mph, and equating damage width with vortex diameter introduce systematic uncertainty. [NWS documentation](https://www.weather.gov/oun/efscale) confirms damage-based wind estimation. Laboratory constants are hardcoded and contradict their own docstring.

## MINOR

AVISO+ scaling and offsets pass, including differing amplitude scales. No relevant fill values occur, although explicit masking is missing. SPARC parsing and SI conversions reproduce all 135 selections.

REPORT discrepancies include:

- Maximum galaxy radius **145,492 light-years**, versus 138,000.
- Effective-radius span **22.405 decades**, versus 22.5.
- Balanced velocity \(R^2\) rounds to **0.6634**, versus 0.6635.

The descriptive catalog comparison is salvageable. The headline physical discoveries require substantial revision.

**RED_VERDICT: REJECT**