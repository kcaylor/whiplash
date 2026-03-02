# Research: Conventional Index Benchmarking

**Branch**: `005-conventional-benchmark` | **Date**: 2026-02-27

## R1: SPI Computation via scipy.stats Gamma Distribution

**Decision**: Implement SPI using `scipy.stats.gamma` with zero-inflation handling per McKee et al. (1993).

**Algorithm**:
1. Compute rolling N-month accumulated precipitation (N = 1, 3, 6)
2. For each calendar month (1–12), extract all accumulated values for that month across years
3. Compute empirical zero probability: `q = count(zeros) / len(sample)`
4. Fit gamma distribution to **non-zero** values only: `scipy.stats.gamma.fit(positives, floc=0)` — `floc=0` is critical to fix the location parameter
5. Build mixed CDF: `H(x) = q` for x=0, `H(x) = q + (1-q) * gamma.cdf(x, a, loc=0, scale=scale)` for x>0
6. Transform to standard normal: `SPI = scipy.stats.norm.ppf(clip(H, 1e-6, 1-1e-6))`

**Key Functions**: `scipy.stats.gamma.fit(data, floc=0)`, `scipy.stats.gamma.cdf()`, `scipy.stats.norm.ppf()`

**Edge Cases**:
- All values zero for a calendar month → return NaN (no distribution to fit)
- Gamma fit failure (shape ≤ 0 or scale ≤ 0) → return NaN for that month
- Fewer than 10 non-zero values per calendar month → flag as unreliable, return NaN
- CDF at boundaries → clamp to (1e-6, 1-1e-6) before `norm.ppf()` to avoid ±inf

**Accumulation**: For SPI-N at time t: `P_acc(t) = sum(P[t-N+1:t+1])`. First N-1 timesteps are NaN.

**Rationale**: Direct implementation with scipy.stats gives ~30 lines of core code, full control over zero-inflation, and no new dependency.

**Alternatives Considered**:
- `climate-indices` package: Full-featured but adds a dependency and is more complex than needed for 3 regions
- Method of moments (Thom's approximation): More numerically stable for small samples but MLE via scipy is sufficient for ~44 years of monthly data

## R2: SPEI Computation via scipy.stats Log-Logistic (Fisk) Distribution

**Decision**: Implement SPEI using `scipy.stats.fisk` (log-logistic distribution) with a free `loc` parameter, following the approach used by xclim and climate_indices packages.

**Important Clarification**: The original SPEI (Vicente-Serrano et al., 2010) uses the "three-parameter log-logistic distribution," which Hosking reparameterized as the Generalized Logistic (GLO). In scipy, two distributions could implement this:
- `scipy.stats.fisk` (log-logistic): With `loc` free (not fixed at 0), the optimizer finds a negative `loc` that encompasses all data, giving support on `[loc, +inf)`. This is what xclim and climate_indices use in practice.
- `scipy.stats.genlogistic`: CDF = `1/(1 + exp(-(x-loc)/scale))^c`, full real-line support. More faithful to the GLO parameterization but not the community standard in Python.

**Decision rationale**: Use `scipy.stats.fisk` because (a) it matches the major Python climate packages, (b) scipy's MLE optimizer handles the negative `loc` automatically, and (c) results are equivalent to the GLO for practical data ranges.

**Algorithm**:
1. Compute water balance: `D = P - PET` for each month
2. Compute rolling N-month accumulated D (N = 1, 3, 6)
3. For each calendar month (1–12), extract all accumulated D values
4. Fit log-logistic distribution: `scipy.stats.fisk.fit(data)` → returns (c, loc, scale) where loc may be negative
5. Compute CDF: `F = fisk.cdf(x, c, loc, scale)`
6. Transform to standard normal: `SPEI = scipy.stats.norm.ppf(clip(F, 1e-6, 1-1e-6))`

**Key Functions**: `scipy.stats.fisk.fit(data)`, `scipy.stats.fisk.cdf()`, `scipy.stats.norm.ppf()`

**Edge Cases**:
- Fit failure or convergence issues → return NaN for that calendar month
- All D values identical (zero variance) → return NaN
- Fewer than 4 values for a calendar month → skip (insufficient for 3-parameter fit)
- CDF at boundaries → clamp to (1e-6, 1-1e-6) same as SPI
- No zero-inflation needed since D = P - PET is continuous, rarely exactly zero

**Note on L-moments**: The canonical R implementation uses L-moments (PWM) for parameter estimation via `pelglo`/`parglo`. scipy.stats uses MLE by default. For ~44 years of monthly data (~44 samples per calendar month), MLE is adequate. L-moments would require ~40 lines of additional code for marginal robustness gain.

**Rationale**: `fisk.fit()` provides a clean 3-parameter MLE fit matching community practice. ~20 lines of core code.

**Alternatives Considered**:
- `scipy.stats.genlogistic`: Real-line support, arguably more faithful to GLO, but not what major Python packages use
- L-moment estimation: More robust for small samples, but MLE is sufficient for our data length
- `lmoments3` package: Python L-moments library, adds dependency

## R3: GLDAS PET Data Acquisition

**Decision**: Download GLDAS 2.1 monthly product (`GLDAS_NOAH025_M`, v2.1) directly via earthaccess to obtain pre-averaged PotEvap_tavg.

**Findings**:
- PotEvap_tavg is available in both the 3-hourly (`GLDAS_NOAH025_3H`) and monthly (`GLDAS_NOAH025_M`) products
- The monthly product contains 36 land surface fields, generated by temporal averaging of the 3-hourly data
- Monthly product short_name: `GLDAS_NOAH025_M`, version: `2.1`
- PotEvap_tavg units: W/m² (energy flux, average over the time period)
- Conversion to mm/month: `PET_mm = PotEvap_W_m2 × seconds_in_month / (λ × ρ_water)`
  - λ (latent heat of vaporization) ≈ 2.45 × 10⁶ J/kg
  - ρ_water = 1000 kg/m³
  - Simplified: `PET_mm_day ≈ PotEvap_W_m2 × 0.0353`, then `× days_in_month`

**Acquisition Approach**:
1. Add a `download_gldas_monthly_pet()` function to `src/data_utils.py`
2. Use `earthaccess.search_data(short_name="GLDAS_NOAH025_M", version="2.1", ...)`
3. Download monthly granules, extract PotEvap_tavg variable only
4. Spatially subset and average over region bounding boxes (reuse `compute_regional_mean()`)
5. Convert W/m² to mm/month and align time axis with CHIRPS monthly data

**Rationale**: The monthly product avoids downloading ~8× more 3-hourly data just for PET. One monthly granule per month vs. 8 × 3-hourly granules. Physically consistent with the soil moisture data since it's from the same Noah model run.

**Alternatives Considered**:
- Extract from existing 3-hourly downloads: Would require re-downloading all granules with PotEvap_tavg included (current pipeline may not extract this variable), complex aggregation
- ERA5 PET: Different model, potential spatial inconsistency with GLDAS soil moisture, requires separate download infrastructure
- Thornthwaite PET from temperature: Simplest but least physically realistic, not consistent with GLDAS model

## R4: Detection Comparison Framework Design

**Decision**: Implement a method-agnostic comparison framework that operates on standardized "detection event" objects.

**Design**:
Each detection method produces a list of `CompoundTransition` records with: method_name, start_time, end_time, severity. The comparison framework then evaluates each method against each documented event.

**Metrics (per event, per method)**:
1. **Hit/Miss**: Does the method flag any transition within the documented reversal window? Binary.
2. **False Alarm Count**: Count of method-flagged transitions outside ALL documented event windows across the full record.
3. **Lead Time**: Dekads between method's first detection within the event window and the documented agricultural impact date. Positive = early warning.
4. **Seasonal False Positive Rate**: Count of method-flagged transitions that coincide with normal wet season onset periods (from normal comparison years).

**Method-Specific Detection Criteria**:
- SPI: Flag when SPI crosses from < -1 to > 1 within N dekads (compound transition)
- SPEI: Same logic as SPI but with SPEI values
- Percentile: Flag when SM crosses from < 10th percentile to > 90th percentile within N dekads
- Velocity: Use 2σ exceedance of whiplash_index from seasonal climatology (already computed in feature 004)

**Rationale**: Method-agnostic framework means adding new detection methods in the future requires only implementing a new detection function, not modifying the comparison logic.

## R5: scipy Dependency Management

**Decision**: Add scipy explicitly to `pyproject.toml` dependencies.

**Rationale**: scipy 1.15.3 is already installed as a transitive dependency of pyEDM, but it's not listed in `pyproject.toml`. Since this feature uses scipy.stats directly and prominently, it should be an explicit dependency. The constitution's Technical Stack already lists scipy.

**Action**: Add `"scipy>=1.12.0"` to the dependencies list in `pyproject.toml`.
