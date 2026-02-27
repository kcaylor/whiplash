# Contract: src/viz.py Additions (Attractor Visualization)

**Feature Branch**: `003-embedding-calibration`
**Date**: 2026-02-26

## New Functions Added to src/viz.py

### plot_attractor_3d

```python
def plot_attractor_3d(
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    color_by: str = "month",
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    title: str | None = None,
    elev: float = 25.0,
    azim: float = 135.0,
    labels: tuple[str, str, str] = ("SM(t)", "SM(t-τ)", "SM(t-2τ)"),
) -> tuple[plt.Figure, plt.Axes]:
    """Plot 3D delay-coordinate attractor trajectory.

    Args:
        coordinates: (N', E) array with E >= 3. First 3 columns used.
        time_index: Aligned datetime index for coloring.
        color_by: "month" (calendar month colormap) or "time" (sequential).
        highlight_periods: Named periods to overlay, e.g.
            {"drought": ("2010-10-01", "2011-06-30"),
             "normal": ("2013-01-01", "2013-12-31")}.
            Highlighted in red/blue; background trajectory in gray.
        title: Plot title.
        elev: Camera elevation angle.
        azim: Camera azimuth angle.
        labels: Axis labels for the 3 embedding dimensions.

    Returns:
        (Figure, Axes3D) tuple.
    """
```

### plot_phase_portrait_2d

```python
def plot_phase_portrait_2d(
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    color_by: str = "month",
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    title: str | None = None,
    labels: tuple[str, str] = ("SM(t)", "SM(t-τ)"),
) -> tuple[plt.Figure, plt.Axes]:
    """Plot 2D phase portrait (first two embedding dimensions).

    Args:
        coordinates: (N', E) array with E >= 2. First 2 columns used.
        time_index: Aligned datetime index for coloring.
        color_by: "month" or "time".
        highlight_periods: Named periods to overlay (same as plot_attractor_3d).
        title: Plot title.
        labels: Axis labels.

    Returns:
        (Figure, Axes) tuple.
    """
```

### plot_embedding_comparison

```python
def plot_embedding_comparison(
    ts: xr.DataArray,
    tau: int = 1,
    E_values: Sequence[int] = (2, 3, 4),
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Panel plot comparing attractor at different embedding dimensions.

    Args:
        ts: 1D time series with 'time' coordinate.
        tau: Time delay in dekads.
        E_values: Embedding dimensions to compare (default 2, 3, 4).
        title: Overall figure title.

    Returns:
        (Figure, list of Axes) — one subplot per E value.
        E=2 → 2D scatter, E≥3 → 3D scatter.
    """
```

### plot_skill_curves

```python
def plot_skill_curves(
    skill_data: dict,
    region_id: str,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Plot E-sweep, τ-sweep, and θ-sweep skill curves as a 3-panel figure.

    Args:
        skill_data: Dict with keys 'E_sweep', 'tau_sweep', 'theta_sweep',
            each a DataFrame with parameter and rho columns.
        region_id: Region label for annotation.
        title: Overall figure title.

    Returns:
        (Figure, list of 3 Axes) — one panel per sweep type.
    """
```

## Color Conventions

| Element | Color | Usage |
|---------|-------|-------|
| Seasonal months | matplotlib `twilight_shifted` colormap (cyclic) | 3D and 2D attractor plots |
| Drought period highlight | `#d1495b` (red), alpha=0.8 | Event-highlighted plots |
| Flood period highlight | `#2a9d8f` (teal), alpha=0.8 | Event-highlighted plots |
| Normal comparison | `#457b9d` (blue), alpha=0.8 | Event-highlighted plots |
| Background trajectory | `#cccccc` (gray), alpha=0.3 | When highlights are active |
| Skill curve line | `#1f4e79` (dark blue) | All skill curve plots |
| Optimal parameter marker | `#e63946` (red dot) | Skill curve optimal point |
