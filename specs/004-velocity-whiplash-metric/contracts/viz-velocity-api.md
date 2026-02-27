# API Contract: src/viz.py — Velocity Visualization Functions

**Feature Branch**: `004-velocity-whiplash-metric`
**Date**: 2026-02-27

## Module Context

These functions are added to the existing `src/viz.py` module, which already contains `plot_attractor_3d`, `plot_phase_portrait_2d`, `plot_skill_curves`, `save_figure`, and other visualization helpers.

---

## Function: plot_money_figure

Generate the three-panel "Money Plot" validation figure for a single event.

### Signature

```python
def plot_money_figure(
    sm_ts: xr.DataArray,
    velocity_ds: xr.Dataset,
    climatology: pd.DataFrame,
    event: dict,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]
```

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| sm_ts | xr.DataArray | Dekadal soil moisture time series with `time` coordinate |
| velocity_ds | xr.Dataset | Output from `compute_smap_jacobian` |
| climatology | pd.DataFrame | Output from `seasonal_velocity_climatology` |
| event | dict | Event catalog entry with drought_period, flood_period, normal_comparison |
| title | str or None | Optional figure title |

### Returns

Tuple of (Figure, list of 3 Axes).

### Panel Layout

- **Row 1**: Dekadal soil moisture. Drought period shaded red (#d1495b, alpha=0.2), flood period shaded blue (#2a9d8f, alpha=0.2). Normal comparison year marked.
- **Row 2**: Speed ratio with horizontal reference line at 1.0. Seasonal climatology shown as gray envelope (mean ± 1σ).
- **Row 3**: Whiplash index time series. Reversal window shaded.
- Shared x-axis spanning ~3 years centered on the event.

### Color Conventions

| Element | Color | Alpha |
|---------|-------|-------|
| Drought shading | #d1495b | 0.2 |
| Flood shading | #2a9d8f | 0.2 |
| Normal marker | #457b9d | 1.0 |
| Speed ratio line | #1f4e79 | 1.0 |
| Whiplash index line | #e63946 | 1.0 |
| Climatology envelope | #cccccc | 0.3 |
| Reference line (1.0) | black | 0.5 |

---

## Function: plot_attractor_vectors

Generate the "Attractor Departure" 3D figure with velocity arrows.

### Signature

```python
def plot_attractor_vectors(
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    v_observed: np.ndarray,
    whiplash_index: np.ndarray,
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    title: str | None = None,
    elev: float = 25.0,
    azim: float = 135.0,
) -> tuple[plt.Figure, plt.Axes]
```

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| coordinates | np.ndarray (N, E) | Attractor coordinates (E ≥ 3 for 3D) |
| time_index | pd.DatetimeIndex | Aligned timestamps |
| v_observed | np.ndarray (N, E) | Observed velocity vectors |
| whiplash_index | np.ndarray (N,) | Whiplash index per timestep |
| highlight_periods | dict or None | Named periods to highlight |
| title | str or None | Optional title |
| elev, azim | float | Camera angles |

### Behavior

- Draws the attractor trajectory as a thin gray line
- Overlays velocity arrows (quiver) at each timestep
- Arrow colors: whiplash_index mapped to `coolwarm` colormap (low=blue, high=red)
- Arrow length scaled to velocity magnitude
- During compound event periods, arrows visibly diverge from the loop

---

## Function: plot_speed_profile_polar

Generate the "Speed Profile" polar/radar chart.

### Signature

```python
def plot_speed_profile_polar(
    climatology: pd.DataFrame,
    event_year_speed: pd.DataFrame,
    event_name: str | None = None,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]
```

### Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| climatology | pd.DataFrame | Seasonal climatology with dekad, speed_mean, speed_std |
| event_year_speed | pd.DataFrame | Event year's speed per dekad (columns: dekad, speed) |
| event_name | str or None | Label for the event year profile |
| title | str or None | Optional title |

### Behavior

- Polar plot: angle = calendar dekad (36 positions), radius = speed
- Climatological mean as a filled gray polygon with ±1σ envelope
- Event year profile as a colored line overlaid
- Departures from climatology immediately visible
- Dekad labels mapped to approximate month boundaries

### Returns

Tuple of (Figure, polar Axes).
