"""Visualization helpers for GLDAS dekadal soil moisture products."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Sequence

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr


# ---------------------------------------------------------------------------
# Synthesis style configuration (Okabe-Ito derived, colorblind-safe)
# ---------------------------------------------------------------------------

SYNTHESIS_STYLE: dict[str, Any] = {
    "colors": {
        "drought": "#E69F00",       # Orange — drought period shading
        "flood": "#0072B2",         # Blue — flood period shading
        "whiplash": "#D55E00",      # Vermillion — whiplash events
        "normal": "#999999",        # Gray — non-event periods
        "control_year": "#56B4E9",  # Sky blue — normal comparison year
        "velocity_metric": "#009E73",  # Bluish green — whiplash index line
        "conventional": "#CC79A7",  # Reddish purple — SPI/conventional
        "timeseries": "#000000",    # Black — primary time series
        "climatology": "#999999",   # Gray — reference lines
    },
    "fonts": {
        "label_size": 9,
        "title_size": 12,
        "tick_size": 8,
        "panel_label_size": 14,
        "family": "sans-serif",
    },
    "lines": {
        "primary_width": 1.0,
        "reference_width": 0.8,
        "reference_style": "--",
    },
}


def plot_timeseries(
    series: xr.DataArray,
    is_interpolated: xr.DataArray | None = None,
    title: str | None = None,
    ylabel: str = "Soil moisture (kg m-2)",
) -> tuple[plt.Figure, plt.Axes]:
    """Plot a dekadal soil-moisture time series.

    Args:
        series: Time-indexed DataArray to plot.
        is_interpolated: Optional boolean flags aligned to `series.time`.
        title: Optional chart title.
        ylabel: Y-axis label text.

    Returns:
        Matplotlib figure and axis objects.
    """
    if "time" not in series.coords:
        raise ValueError("Input series must include a 'time' coordinate.")

    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(series["time"].values, series.values, color="#003f5c", linewidth=2.0, label="Regional mean")

    if is_interpolated is not None:
        flags = is_interpolated.broadcast_like(series).astype(bool)
        flagged = series.where(flags, drop=True)
        if flagged.size:
            ax.scatter(
                flagged["time"].values,
                flagged.values,
                color="#d1495b",
                s=28,
                marker="o",
                label="Interpolated",
                zorder=3,
            )

    ax.set_title(title or f"{series.name or 'Soil moisture'} dekadal time series")
    ax.set_xlabel("Date")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25, linestyle="--", linewidth=0.7)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def plot_region_map(
    region_config: dict,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Plot a configured region boundary on an Africa basemap.

    Args:
        region_config: Region dictionary with lat/lon bounds.
        title: Optional plot title.

    Returns:
        Matplotlib figure and axis objects.
    """
    lat_min = float(region_config["lat_min"])
    lat_max = float(region_config["lat_max"])
    lon_min = float(region_config["lon_min"])
    lon_max = float(region_config["lon_max"])

    try:
        import cartopy.crs as ccrs
        import cartopy.feature as cfeature
    except Exception:
        fig, ax = plt.subplots(figsize=(7.5, 6.0))
        ax.set_xlim(-20, 55)
        ax.set_ylim(-36, 38)
        try:
            import geopandas as gpd

            _ne_url = (
                "https://naciscdn.org/naturalearth/110m/cultural/"
                "ne_110m_admin_0_countries.zip"
            )
            world = gpd.read_file(_ne_url)
            africa = world[world["CONTINENT"] == "Africa"]
            africa.plot(ax=ax, color="#f6f6f6", edgecolor="gray", linewidth=0.5)
        except Exception:
            pass
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        ax.grid(alpha=0.25, linestyle="--", linewidth=0.7)
        rectangle_x = [lon_min, lon_max, lon_max, lon_min, lon_min]
        rectangle_y = [lat_min, lat_min, lat_max, lat_max, lat_min]
        ax.plot(rectangle_x, rectangle_y, color="#d1495b", linewidth=2.0)
        ax.fill(rectangle_x, rectangle_y, color="#edae49", alpha=0.2)
        ax.set_title(title or f"Region map: {region_config.get('name', 'region')}")
        fig.tight_layout()
        return fig, ax

    projection = ccrs.PlateCarree()
    fig = plt.figure(figsize=(7.5, 6.0))
    ax = plt.axes(projection=projection)
    ax.set_extent([-20, 55, -36, 38], crs=projection)
    ax.add_feature(cfeature.LAND, facecolor="#f6f6f6")
    ax.add_feature(cfeature.OCEAN, facecolor="#d9eef7")
    ax.add_feature(cfeature.COASTLINE, linewidth=0.8)
    ax.add_feature(cfeature.BORDERS, linewidth=0.4, linestyle=":")
    ax.gridlines(draw_labels=True, linewidth=0.3, color="gray", alpha=0.5, linestyle="--")

    rectangle_x = [lon_min, lon_max, lon_max, lon_min, lon_min]
    rectangle_y = [lat_min, lat_min, lat_max, lat_max, lat_min]
    ax.plot(rectangle_x, rectangle_y, transform=projection, color="#d1495b", linewidth=2.0)
    ax.fill(rectangle_x, rectangle_y, transform=projection, color="#edae49", alpha=0.25)
    ax.set_title(title or f"Region map: {region_config.get('name', 'region')}")
    fig.tight_layout()
    return fig, ax


def plot_event_region(
    event: dict,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Plot an event region bounding box on a basemap."""
    if "region" in event and isinstance(event["region"], dict):
        region = dict(event["region"])
        region["name"] = event.get("id", event.get("name", "event_region"))
    else:
        region = dict(event)
    plot_title = title or f"{event.get('name', region.get('name', 'Event'))} region"
    return plot_region_map(region, title=plot_title)


def plot_precipitation_anomaly(
    anomaly_series: xr.DataArray,
    drought_period: tuple[str, str] | None = None,
    flood_period: tuple[str, str] | None = None,
    title: str | None = None,
    ylabel: str = "Precipitation anomaly (mm/month)",
) -> tuple[plt.Figure, plt.Axes]:
    """Plot monthly precipitation anomalies with drought/flood windows shaded."""
    if "time" not in anomaly_series.coords:
        raise ValueError("Anomaly series must include a 'time' coordinate.")

    fig, ax = plt.subplots(figsize=(10.5, 4.8))
    ax.axhline(0.0, color="black", linewidth=1.0, alpha=0.7)
    ax.plot(
        anomaly_series["time"].values,
        anomaly_series.values,
        color="#1f4e79",
        linewidth=2.0,
        label="Regional anomaly",
    )

    if drought_period is not None:
        start, end = pd.Timestamp(drought_period[0]), pd.Timestamp(drought_period[1])
        ax.axvspan(start, end, color="#d1495b", alpha=0.2, label="Drought period")
    if flood_period is not None:
        start, end = pd.Timestamp(flood_period[0]), pd.Timestamp(flood_period[1])
        ax.axvspan(start, end, color="#2a9d8f", alpha=0.2, label="Flood period")

    ax.set_title(title or "CHIRPS precipitation anomaly")
    ax.set_xlabel("Date")
    ax.set_ylabel(ylabel)
    ax.grid(alpha=0.25, linestyle="--", linewidth=0.7)
    ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def _validate_time_index(time_index: pd.DatetimeIndex | Sequence[pd.Timestamp], n_points: int) -> pd.DatetimeIndex:
    out = pd.DatetimeIndex(time_index).tz_localize(None)
    if len(out) != n_points:
        raise ValueError("time_index length must match number of coordinate rows.")
    return out


def _color_values(time_index: pd.DatetimeIndex, color_by: str) -> np.ndarray:
    if color_by == "month":
        return time_index.month.to_numpy(dtype=float)
    if color_by == "time":
        return np.arange(len(time_index), dtype=float)
    raise ValueError("color_by must be either 'month' or 'time'.")


def _period_color(period_name: str) -> str:
    lookup = {
        "drought": "#d1495b",
        "flood": "#2a9d8f",
        "normal": "#457b9d",
    }
    return lookup.get(period_name.lower(), "#457b9d")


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
    """Plot a 3D delay-coordinate attractor."""
    coords = np.asarray(coordinates, dtype=float)
    if coords.ndim != 2 or coords.shape[1] < 3:
        raise ValueError("coordinates must be a 2D array with at least 3 columns for 3D plotting.")
    aligned_time = _validate_time_index(time_index, coords.shape[0])

    fig = plt.figure(figsize=(8.2, 6.2))
    ax = fig.add_subplot(111, projection="3d")

    if highlight_periods:
        ax.plot(coords[:, 0], coords[:, 1], coords[:, 2], color="#cccccc", alpha=0.3, linewidth=1.0)
        for period_name, (start, end) in highlight_periods.items():
            mask = (aligned_time >= pd.Timestamp(start)) & (aligned_time <= pd.Timestamp(end))
            if not np.any(mask):
                continue
            ax.plot(
                coords[mask, 0],
                coords[mask, 1],
                coords[mask, 2],
                color=_period_color(period_name),
                alpha=0.8,
                linewidth=2.0,
                label=period_name,
            )
    else:
        colors = _color_values(aligned_time, color_by=color_by)
        cmap = "twilight_shifted" if color_by == "month" else "viridis"
        ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], c=colors, cmap=cmap, s=14, alpha=0.85)

    ax.set_xlabel(labels[0])
    ax.set_ylabel(labels[1])
    ax.set_zlabel(labels[2])
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title or "3D Attractor")
    if highlight_periods:
        ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def plot_phase_portrait_2d(
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    color_by: str = "month",
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    title: str | None = None,
    labels: tuple[str, str] = ("SM(t)", "SM(t-τ)"),
) -> tuple[plt.Figure, plt.Axes]:
    """Plot a 2D phase portrait from the first two attractor dimensions."""
    coords = np.asarray(coordinates, dtype=float)
    if coords.ndim != 2 or coords.shape[1] < 2:
        raise ValueError("coordinates must be a 2D array with at least 2 columns for 2D plotting.")
    aligned_time = _validate_time_index(time_index, coords.shape[0])

    fig, ax = plt.subplots(figsize=(7.2, 5.6))

    if highlight_periods:
        ax.plot(coords[:, 0], coords[:, 1], color="#cccccc", alpha=0.3, linewidth=1.0)
        for period_name, (start, end) in highlight_periods.items():
            mask = (aligned_time >= pd.Timestamp(start)) & (aligned_time <= pd.Timestamp(end))
            if not np.any(mask):
                continue
            ax.scatter(
                coords[mask, 0],
                coords[mask, 1],
                s=16,
                alpha=0.8,
                color=_period_color(period_name),
                label=period_name,
            )
    else:
        colors = _color_values(aligned_time, color_by=color_by)
        cmap = "twilight_shifted" if color_by == "month" else "viridis"
        ax.scatter(coords[:, 0], coords[:, 1], c=colors, cmap=cmap, s=16, alpha=0.85)

    ax.set_xlabel(labels[0])
    ax.set_ylabel(labels[1])
    ax.set_title(title or "2D Phase Portrait")
    ax.grid(alpha=0.25, linestyle="--", linewidth=0.7)
    if highlight_periods:
        ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def plot_embedding_comparison(
    ts: xr.DataArray,
    tau: int = 1,
    E_values: Sequence[int] = (2, 3, 4),
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Compare attractor structure across embedding dimensions."""
    from src.edm_core import reconstruct_attractor

    dims = [int(value) for value in E_values]
    if not dims:
        raise ValueError("E_values must contain at least one embedding dimension.")

    fig = plt.figure(figsize=(5.0 * len(dims), 4.8))
    axes: list[plt.Axes] = []
    for idx, e_dim in enumerate(dims, start=1):
        coords, time_idx, month_idx = reconstruct_attractor(ts, E=e_dim, tau=tau)
        if e_dim >= 3:
            ax = fig.add_subplot(1, len(dims), idx, projection="3d")
            ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2], c=month_idx, cmap="twilight_shifted", s=10, alpha=0.85)
            ax.set_zlabel("SM(t-2τ)")
        else:
            ax = fig.add_subplot(1, len(dims), idx)
            ax.scatter(coords[:, 0], coords[:, 1], c=month_idx, cmap="twilight_shifted", s=12, alpha=0.85)
        ax.set_xlabel("SM(t)")
        ax.set_ylabel("SM(t-τ)")
        ax.set_title(f"E = {e_dim}")
        axes.append(ax)

    if title:
        fig.suptitle(title)
        fig.tight_layout(rect=[0, 0.02, 1, 0.96])
    else:
        fig.tight_layout()
    return fig, axes


def _map_dekad_to_series(
    dekads: np.ndarray,
    climatology: pd.DataFrame,
    value_col: str,
) -> np.ndarray:
    lookup = climatology.set_index("dekad")[value_col].reindex(np.arange(1, 37))
    values = lookup.to_numpy(dtype=float)
    return values[dekads - 1]


def plot_money_figure(
    sm_ts: xr.DataArray,
    velocity_ds: xr.Dataset,
    climatology: pd.DataFrame,
    event: dict,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Generate the three-panel Money Plot for event validation."""
    if "time" not in sm_ts.coords:
        raise ValueError("sm_ts must include a 'time' coordinate.")
    if "time" not in velocity_ds.coords:
        raise ValueError("velocity_ds must include a 'time' coordinate.")

    sm_time = pd.DatetimeIndex(sm_ts["time"].values).tz_localize(None)
    vel_time = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)
    dekad = ((sm_time.month - 1) * 3 + np.where(sm_time.day <= 10, 1, np.where(sm_time.day <= 20, 2, 3))).astype(int)

    speed_ratio = pd.Series(np.asarray(velocity_ds["speed_ratio"].values, dtype=float), index=vel_time).reindex(sm_time)
    whiplash = pd.Series(np.asarray(velocity_ds["whiplash_index"].values, dtype=float), index=vel_time).reindex(sm_time)

    speed_mean = _map_dekad_to_series(dekad, climatology, "speed_mean")
    speed_std = _map_dekad_to_series(dekad, climatology, "speed_std")
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_low = np.maximum((speed_mean - speed_std) / speed_mean, 0.0)
        ratio_high = (speed_mean + speed_std) / speed_mean

    drought_start = pd.Timestamp(event["drought_period"][0]).tz_localize(None)
    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    flood_end = pd.Timestamp(event["flood_period"][1]).tz_localize(None)
    center = drought_start + (flood_end - drought_start) / 2
    x_min = center - pd.Timedelta(days=540)
    x_max = center + pd.Timedelta(days=540)

    fig, axes_arr = plt.subplots(
        3,
        1,
        figsize=(11.0, 8.6),
        sharex=True,
        gridspec_kw={"hspace": 0.08},
        constrained_layout=True,
    )
    axes: list[plt.Axes] = list(axes_arr)

    axes[0].plot(sm_time, np.asarray(sm_ts.values, dtype=float), color="#003f5c", linewidth=1.9)
    axes[0].axvspan(drought_start, drought_end, color="#d1495b", alpha=0.2, label="Drought")
    axes[0].axvspan(flood_start, flood_end, color="#2a9d8f", alpha=0.2, label="Flood")
    normal = event.get("normal_comparison", {})
    if isinstance(normal, dict) and "year" in normal:
        normal_marker = pd.Timestamp(f"{int(normal['year'])}-07-01")
        axes[0].axvline(normal_marker, color="#457b9d", linestyle="--", linewidth=1.1, alpha=0.95)
    axes[0].set_ylabel("SM")
    axes[0].grid(alpha=0.2, linestyle="--", linewidth=0.6)
    axes[0].legend(loc="upper left")

    axes[1].fill_between(sm_time, ratio_low, ratio_high, color="#cccccc", alpha=0.3)
    axes[1].plot(sm_time, speed_ratio.values, color="#1f4e79", linewidth=1.7)
    axes[1].axhline(1.0, color="black", linewidth=1.0, alpha=0.5)
    axes[1].set_ylabel("Speed ratio")
    axes[1].grid(alpha=0.2, linestyle="--", linewidth=0.6)

    reversal_start = drought_end - pd.Timedelta(days=30)
    reversal_end = flood_start + pd.Timedelta(days=30)
    axes[2].plot(sm_time, whiplash.values, color="#e63946", linewidth=1.7)
    axes[2].axvspan(reversal_start, reversal_end, color="#f4a261", alpha=0.18, label="Reversal window")
    axes[2].set_ylabel("Whiplash")
    axes[2].set_xlabel("Date")
    axes[2].grid(alpha=0.2, linestyle="--", linewidth=0.6)
    axes[2].legend(loc="upper left")

    axes[0].set_xlim(x_min, x_max)
    fig.suptitle(title or f"{event.get('name', event.get('id', 'Event'))}: Money Plot")
    return fig, axes


def _pad_to_three_dimensions(values: np.ndarray) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    if arr.ndim != 2:
        raise ValueError("Input must be a 2D array.")
    if arr.shape[1] >= 3:
        return arr[:, :3]
    if arr.shape[1] == 2:
        third = np.roll(arr[:, 1], 1)
        third[0] = third[1] if len(third) > 1 else 0.0
        return np.column_stack([arr, third])
    lag1 = np.roll(arr[:, 0], 1)
    lag2 = np.roll(arr[:, 0], 2)
    if len(lag1) > 1:
        lag1[0] = lag1[1]
    if len(lag2) > 2:
        lag2[:2] = lag2[2]
    return np.column_stack([arr[:, 0], lag1, lag2])


def plot_attractor_vectors(
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    v_observed: np.ndarray,
    whiplash_index: np.ndarray,
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    title: str | None = None,
    elev: float = 25.0,
    azim: float = 135.0,
) -> tuple[plt.Figure, plt.Axes]:
    """Plot 3D attractor trajectory with velocity arrows colored by whiplash intensity."""
    coords = _pad_to_three_dimensions(np.asarray(coordinates, dtype=float))
    v_obs = _pad_to_three_dimensions(np.asarray(v_observed, dtype=float))
    aligned_time = _validate_time_index(time_index, coords.shape[0])
    whiplash = np.asarray(whiplash_index, dtype=float).reshape(-1)
    if whiplash.size != coords.shape[0]:
        raise ValueError("whiplash_index length must match number of rows.")

    fig = plt.figure(figsize=(8.6, 6.4))
    ax = fig.add_subplot(111, projection="3d")
    ax.plot(coords[:, 0], coords[:, 1], coords[:, 2], color="#bdbdbd", linewidth=1.0, alpha=0.8)

    finite_whiplash = whiplash[np.isfinite(whiplash)]
    vmin = float(np.nanmin(finite_whiplash)) if finite_whiplash.size else 0.0
    vmax = float(np.nanmax(finite_whiplash)) if finite_whiplash.size else 1.0
    norm = plt.Normalize(vmin=vmin, vmax=vmax if vmax > vmin else vmin + 1.0)
    cmap = plt.get_cmap("coolwarm")

    step = max(1, coords.shape[0] // 120)
    for idx in range(0, coords.shape[0], step):
        color = cmap(norm(whiplash[idx])) if np.isfinite(whiplash[idx]) else (0.6, 0.6, 0.6, 0.7)
        ax.quiver(
            coords[idx, 0],
            coords[idx, 1],
            coords[idx, 2],
            v_obs[idx, 0],
            v_obs[idx, 1],
            v_obs[idx, 2],
            length=0.35,
            normalize=False,
            color=color,
            linewidth=0.7,
            alpha=0.9,
        )

    if highlight_periods:
        for period_name, (start, end) in highlight_periods.items():
            mask = (aligned_time >= pd.Timestamp(start)) & (aligned_time <= pd.Timestamp(end))
            if not np.any(mask):
                continue
            ax.scatter(
                coords[mask, 0],
                coords[mask, 1],
                coords[mask, 2],
                color=_period_color(period_name),
                s=15,
                alpha=0.9,
                label=period_name,
            )

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    fig.colorbar(sm, ax=ax, shrink=0.7, pad=0.08, label="Whiplash index")

    ax.set_xlabel("SM(t)")
    ax.set_ylabel("SM(t-τ)")
    ax.set_zlabel("SM(t-2τ)")
    ax.view_init(elev=elev, azim=azim)
    ax.set_title(title or "Attractor Departure")
    if highlight_periods:
        ax.legend(loc="best")
    fig.tight_layout()
    return fig, ax


def plot_speed_profile_polar(
    climatology: pd.DataFrame,
    event_year_speed: pd.DataFrame,
    event_name: str | None = None,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Plot seasonal speed climatology versus event-year speed in polar coordinates."""
    required_clim = {"dekad", "speed_mean", "speed_std"}
    if not required_clim.issubset(climatology.columns):
        raise ValueError("climatology must contain dekad, speed_mean, and speed_std.")
    if "dekad" not in event_year_speed.columns:
        raise ValueError("event_year_speed must contain a dekad column.")

    speed_col = "speed" if "speed" in event_year_speed.columns else "speed_observed"
    if speed_col not in event_year_speed.columns:
        raise ValueError("event_year_speed must contain speed or speed_observed.")

    clim = climatology.set_index("dekad").reindex(np.arange(1, 37))
    event_series = event_year_speed.groupby("dekad", as_index=True)[speed_col].mean().reindex(np.arange(1, 37))

    angles = np.linspace(0.0, 2.0 * np.pi, 36, endpoint=False)
    theta = np.r_[angles, angles[0]]

    mean_vals = clim["speed_mean"].to_numpy(dtype=float)
    std_vals = clim["speed_std"].to_numpy(dtype=float)
    event_vals = event_series.to_numpy(dtype=float)

    mean_cycle = np.r_[mean_vals, mean_vals[0]]
    low_cycle = np.r_[mean_vals - std_vals, (mean_vals - std_vals)[0]]
    high_cycle = np.r_[mean_vals + std_vals, (mean_vals + std_vals)[0]]
    event_cycle = np.r_[event_vals, event_vals[0]]

    fig, ax = plt.subplots(figsize=(7.2, 7.2), subplot_kw={"projection": "polar"})
    ax.fill(theta, high_cycle, color="#d3d3d3", alpha=0.32)
    ax.fill(theta, np.maximum(low_cycle, 0.0), color="white", alpha=1.0)
    ax.plot(theta, mean_cycle, color="#7f7f7f", linewidth=1.8, label="Climatology mean")
    ax.plot(theta, event_cycle, color="#1f4e79", linewidth=2.2, label=event_name or "Event year")

    month_ticks = np.linspace(0.0, 2.0 * np.pi, 12, endpoint=False)
    month_labels = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ax.set_xticks(month_ticks)
    ax.set_xticklabels(month_labels)
    ax.set_theta_zero_location("N")
    ax.set_theta_direction(-1)
    ax.set_title(title or "Seasonal Speed Profile", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.2, 1.1))
    fig.tight_layout()
    return fig, ax


def _align_series_to_time(
    series: pd.Series,
    target_time: pd.DatetimeIndex,
    tolerance: str = "31D",
) -> pd.Series:
    src = pd.Series(series).copy()
    if not isinstance(src.index, pd.DatetimeIndex):
        raise ValueError("Input series must use a DatetimeIndex.")
    src.index = pd.DatetimeIndex(src.index).tz_localize(None)
    tgt = pd.DatetimeIndex(target_time).tz_localize(None)
    return src.reindex(tgt, method="nearest", tolerance=pd.Timedelta(tolerance))


def plot_method_comparison_dashboard(
    sm_ts: xr.DataArray,
    spi_series: pd.Series,
    percentile_values: pd.Series,
    whiplash_ts: xr.DataArray | xr.Dataset,
    classifications: dict[str, pd.Series],
    event: dict,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Generate the 5-panel benchmark comparison dashboard."""
    if "time" not in sm_ts.coords:
        raise ValueError("sm_ts must include a 'time' coordinate.")

    sm_time = pd.DatetimeIndex(sm_ts["time"].values).tz_localize(None)
    sm_vals = np.asarray(sm_ts.values, dtype=float)
    spi_aligned = _align_series_to_time(spi_series, sm_time, tolerance="40D")
    pct_aligned = _align_series_to_time(percentile_values, sm_time, tolerance="20D")

    if isinstance(whiplash_ts, xr.Dataset):
        if "whiplash_index" not in whiplash_ts:
            raise ValueError("whiplash_ts dataset must include 'whiplash_index'.")
        whiplash_series = pd.Series(
            np.asarray(whiplash_ts["whiplash_index"].values, dtype=float),
            index=pd.DatetimeIndex(whiplash_ts["time"].values).tz_localize(None),
        )
    else:
        whiplash_series = pd.Series(
            np.asarray(whiplash_ts.values, dtype=float),
            index=pd.DatetimeIndex(whiplash_ts["time"].values).tz_localize(None),
        )
    whiplash_aligned = _align_series_to_time(whiplash_series, sm_time, tolerance="20D")

    wh_mean = whiplash_aligned.rolling(window=9, min_periods=3).mean()
    wh_std = whiplash_aligned.rolling(window=9, min_periods=3).std()
    wh_2sigma = wh_mean + 2.0 * wh_std

    drought_start = pd.Timestamp(event["drought_period"][0]).tz_localize(None)
    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    flood_end = pd.Timestamp(event["flood_period"][1]).tz_localize(None)

    fig, axes_arr = plt.subplots(
        5,
        1,
        figsize=(12.0, 10.8),
        sharex=True,
        constrained_layout=True,
        gridspec_kw={"hspace": 0.08},
    )
    axes: list[plt.Axes] = list(axes_arr)

    for ax in axes[:4]:
        ax.axvspan(drought_start, drought_end, color="#d1495b", alpha=0.14)
        ax.axvspan(flood_start, flood_end, color="#2a9d8f", alpha=0.14)

    axes[0].plot(sm_time, sm_vals, color="#003f5c", linewidth=1.8)
    axes[0].set_ylabel("SM")
    axes[0].set_title("Soil Moisture")
    axes[0].grid(alpha=0.2, linestyle="--", linewidth=0.6)

    spi_vals = spi_aligned.values.astype(float)
    axes[1].plot(sm_time, spi_vals, color="#1f4e79", linewidth=1.6)
    axes[1].axhline(-1.0, color="#d1495b", alpha=0.8, linewidth=1.0, linestyle="--")
    axes[1].axhline(1.0, color="#2a9d8f", alpha=0.8, linewidth=1.0, linestyle="--")
    axes[1].fill_between(sm_time, spi_vals, -1.0, where=spi_vals < -1.0, color="#d1495b", alpha=0.25)
    axes[1].fill_between(sm_time, spi_vals, 1.0, where=spi_vals > 1.0, color="#2a9d8f", alpha=0.25)
    axes[1].set_ylabel("SPI-3")
    axes[1].set_title("SPI")
    axes[1].grid(alpha=0.2, linestyle="--", linewidth=0.6)

    pct_vals = pct_aligned.values.astype(float)
    axes[2].plot(sm_time, pct_vals, color="#457b9d", linewidth=1.5)
    axes[2].axhline(10.0, color="#d1495b", linewidth=1.0, linestyle="--", alpha=0.8)
    axes[2].axhline(90.0, color="#2a9d8f", linewidth=1.0, linestyle="--", alpha=0.8)
    axes[2].fill_between(sm_time, pct_vals, 10.0, where=pct_vals < 10.0, color="#d1495b", alpha=0.22)
    axes[2].fill_between(sm_time, pct_vals, 90.0, where=pct_vals > 90.0, color="#2a9d8f", alpha=0.22)
    axes[2].set_ylabel("Percentile")
    axes[2].set_title("SM Percentile")
    axes[2].grid(alpha=0.2, linestyle="--", linewidth=0.6)

    wh_vals = whiplash_aligned.values.astype(float)
    th_vals = wh_2sigma.values.astype(float)
    axes[3].plot(sm_time, wh_vals, color="#e63946", linewidth=1.6)
    axes[3].plot(sm_time, th_vals, color="#666666", linewidth=1.1, alpha=0.8)
    axes[3].fill_between(sm_time, th_vals, color="#cccccc", alpha=0.18)
    axes[3].fill_between(sm_time, wh_vals, th_vals, where=wh_vals > th_vals, color="#e07b39", alpha=0.28)
    axes[3].set_ylabel("Whiplash")
    axes[3].set_title("Velocity Anomaly")
    axes[3].grid(alpha=0.2, linestyle="--", linewidth=0.6)

    method_names = list(classifications.keys())
    colors = ["#1f4e79", "#d1495b", "#2a9d8f", "#e07b39", "#6c757d"]
    bar_width = pd.Timedelta(days=8)
    for row, method in enumerate(method_names):
        series = classifications[method]
        aligned = _align_series_to_time(series.astype(bool), sm_time, tolerance="20D").fillna(False).astype(bool)
        true_times = sm_time[aligned.values]
        if len(true_times):
            axes[4].barh(
                np.full(len(true_times), row, dtype=float),
                width=np.full(len(true_times), bar_width),
                left=true_times - (bar_width / 2),
                height=0.72,
                color=colors[row % len(colors)],
                alpha=0.9,
            )
    axes[4].set_yticks(np.arange(len(method_names), dtype=float))
    axes[4].set_yticklabels(method_names)
    axes[4].set_ylabel("Method")
    axes[4].set_xlabel("Date")
    axes[4].set_title("Binary Detections")
    axes[4].grid(axis="x", alpha=0.2, linestyle="--", linewidth=0.6)

    fig.suptitle(title or f"{event.get('name', event.get('id', 'Event'))}: Method Comparison Dashboard")
    return fig, axes


def plot_seasonal_false_positive(
    sm_ts: xr.DataArray,
    method_detections: dict[str, pd.Series],
    event: dict,
    n_years: int = 5,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Generate the seasonal false-positive discrimination figure."""
    if "time" not in sm_ts.coords:
        raise ValueError("sm_ts must include a 'time' coordinate.")
    if int(n_years) < 1:
        raise ValueError("n_years must be >= 1.")

    sm_time = pd.DatetimeIndex(sm_ts["time"].values).tz_localize(None)
    sm_vals = np.asarray(sm_ts.values, dtype=float)

    event_year = pd.Timestamp(event["flood_period"][0]).year
    half_span = int(n_years) // 2
    start_year = event_year - half_span
    end_year = start_year + int(n_years) - 1
    start = pd.Timestamp(f"{start_year}-01-01")
    end = pd.Timestamp(f"{end_year}-12-31")
    mask = (sm_time >= start) & (sm_time <= end)
    if not np.any(mask):
        raise ValueError("Requested display period has no overlap with sm_ts.")

    fig, ax = plt.subplots(figsize=(11.8, 4.8), constrained_layout=True)
    ax.plot(sm_time[mask], sm_vals[mask], color="#003f5c", linewidth=1.7, label="SM")

    event_start = pd.Timestamp(f"{event_year}-01-01")
    event_end = pd.Timestamp(f"{event_year}-12-31")
    ax.axvspan(event_start, event_end, color="#f4a261", alpha=0.18, label="Event year")

    markers = ["o", "s", "^", "D", "P", "X"]
    colors = ["#d1495b", "#2a9d8f", "#1f4e79", "#e07b39", "#6c757d", "#6a4c93"]
    for idx, (method, series) in enumerate(method_detections.items()):
        aligned = _align_series_to_time(series.astype(bool), sm_time, tolerance="20D").fillna(False).astype(bool)
        detections = mask & aligned.values
        if not np.any(detections):
            continue
        ax.scatter(
            sm_time[detections],
            sm_vals[detections],
            marker=markers[idx % len(markers)],
            s=48,
            color=colors[idx % len(colors)],
            alpha=0.9,
            label=method,
            zorder=4,
        )

    ax.set_xlim(start, end)
    ax.set_ylabel("Soil moisture")
    ax.set_xlabel("Date")
    ax.set_title(title or f"{event.get('name', event.get('id', 'Event'))}: Seasonal False Positive Check")
    ax.grid(alpha=0.22, linestyle="--", linewidth=0.6)
    ax.legend(loc="best", ncol=2)
    return fig, ax


def plot_detection_summary(
    comparison_df: pd.DataFrame,
    title: str | None = None,
) -> tuple[plt.Figure, plt.Axes]:
    """Generate events x methods heatmap for detection outcome and timing."""
    required_cols = {"event_id", "method", "hit", "lead_time_dekads"}
    if not required_cols.issubset(comparison_df.columns):
        raise ValueError("comparison_df is missing required columns.")

    events = list(pd.unique(comparison_df["event_id"]))
    methods = list(pd.unique(comparison_df["method"]))
    matrix = np.zeros((len(events), len(methods)), dtype=int)
    labels = np.full((len(events), len(methods)), "", dtype=object)

    event_to_idx = {event_id: idx for idx, event_id in enumerate(events)}
    method_to_idx = {method: idx for idx, method in enumerate(methods)}

    for row in comparison_df.itertuples(index=False):
        i = event_to_idx[getattr(row, "event_id")]
        j = method_to_idx[getattr(row, "method")]
        hit = bool(getattr(row, "hit"))
        lead = getattr(row, "lead_time_dekads")

        if not hit:
            code = 0  # miss
            label = "M"
        else:
            lead_val = float(lead) if pd.notna(lead) else 0.0
            if lead_val > 3.0:
                code = 3  # early
            elif lead_val < -3.0:
                code = 1  # late
            else:
                code = 2  # on-time
            label = f"{lead_val:.1f}"

        matrix[i, j] = code
        labels[i, j] = label

    from matplotlib.colors import ListedColormap

    cmap = ListedColormap(
        [
            "#d1495b",  # miss
            "#f4d35e",  # late
            "#66bb6a",  # on-time
            "#1b5e20",  # early
        ]
    )

    fig, ax = plt.subplots(figsize=(1.6 * max(3, len(methods)), 1.2 * max(3, len(events))), constrained_layout=True)
    im = ax.imshow(matrix, cmap=cmap, vmin=0, vmax=3, aspect="auto")
    _ = im

    ax.set_xticks(np.arange(len(methods)))
    ax.set_xticklabels(methods, rotation=30, ha="right")
    ax.set_yticks(np.arange(len(events)))
    ax.set_yticklabels(events)
    ax.set_title(title or "Detection Summary")

    for i in range(len(events)):
        for j in range(len(methods)):
            text_color = "white" if matrix[i, j] in (0, 3) else "black"
            ax.text(j, i, labels[i, j], ha="center", va="center", color=text_color, fontsize=9)

    ax.set_xlabel("Method")
    ax.set_ylabel("Event")
    return fig, ax


def plot_skill_curves(
    skill_data: dict,
    region_id: str,
    title: str | None = None,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Plot E, tau, and theta skill sweeps in a three-panel figure."""
    e_sweep = pd.DataFrame(skill_data["E_sweep"])
    tau_sweep = pd.DataFrame(skill_data["tau_sweep"])
    theta_sweep = pd.DataFrame(skill_data["theta_sweep"])
    if "Theta" not in theta_sweep.columns and "theta" in theta_sweep.columns:
        theta_sweep = theta_sweep.rename(columns={"theta": "Theta"})

    fig, axes_arr = plt.subplots(1, 3, figsize=(15.0, 4.4))
    axes: list[plt.Axes] = list(axes_arr)

    line_color = "#1f4e79"
    marker_color = "#e63946"

    axes[0].plot(e_sweep["E"], e_sweep["rho"], color=line_color, linewidth=2.0)
    e_opt = e_sweep.loc[e_sweep["rho"].idxmax()]
    axes[0].scatter([e_opt["E"]], [e_opt["rho"]], color=marker_color, s=30, zorder=3)
    axes[0].set_xlabel("E")
    axes[0].set_ylabel("rho")
    axes[0].set_title("Embedding Dimension Sweep")
    axes[0].grid(alpha=0.25, linestyle="--", linewidth=0.7)

    axes[1].plot(tau_sweep["tau"], tau_sweep["rho"], color=line_color, linewidth=2.0)
    tau_opt = tau_sweep.loc[tau_sweep["rho"].idxmax()]
    axes[1].scatter([tau_opt["tau"]], [tau_opt["rho"]], color=marker_color, s=30, zorder=3)
    axes[1].set_xlabel("tau")
    axes[1].set_ylabel("rho")
    axes[1].set_title("Tau Sweep")
    axes[1].grid(alpha=0.25, linestyle="--", linewidth=0.7)

    axes[2].plot(theta_sweep["Theta"], theta_sweep["rho"], color=line_color, linewidth=2.0)
    theta_opt = theta_sweep.loc[theta_sweep["rho"].idxmax()]
    axes[2].scatter([theta_opt["Theta"]], [theta_opt["rho"]], color=marker_color, s=30, zorder=3)
    axes[2].set_xlabel("Theta")
    axes[2].set_ylabel("rho")
    axes[2].set_title("S-map Theta Sweep")
    axes[2].grid(alpha=0.25, linestyle="--", linewidth=0.7)

    fig.suptitle(title or f"Embedding Skill Curves: {region_id}")
    fig.tight_layout(rect=[0, 0.02, 1, 0.95])
    return fig, axes


def save_figure(
    fig: plt.Figure,
    stem: str,
    png_dir: str | Path = "figures/png",
    pdf_dir: str | Path = "figures/pdf",
    dpi: int = 300,
) -> tuple[Path, Path]:
    """Save a figure in PNG and PDF formats.

    Args:
        fig: Matplotlib figure to save.
        stem: Basename used for output files.
        png_dir: Destination directory for PNG output.
        pdf_dir: Destination directory for PDF output.
        dpi: Raster resolution for PNG.

    Returns:
        Tuple containing `(png_path, pdf_path)`.
    """
    png_path = Path(png_dir) / f"{stem}.png"
    pdf_path = Path(pdf_dir) / f"{stem}.pdf"
    png_path.parent.mkdir(parents=True, exist_ok=True)
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    fig.savefig(png_path, dpi=dpi, bbox_inches="tight")
    fig.savefig(pdf_path, bbox_inches="tight")
    return png_path, pdf_path


# ---------------------------------------------------------------------------
# Synthesis style utilities (T004, T005)
# ---------------------------------------------------------------------------


def apply_synthesis_style(ax: plt.Axes) -> None:
    """Apply consistent synthesis styling to an axes."""
    s = SYNTHESIS_STYLE
    ax.tick_params(labelsize=s["fonts"]["tick_size"])
    ax.xaxis.label.set_size(s["fonts"]["label_size"])
    ax.yaxis.label.set_size(s["fonts"]["label_size"])
    ax.title.set_size(s["fonts"]["title_size"])
    ax.title.set_fontfamily(s["fonts"]["family"])
    ax.grid(False)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def add_panel_label(
    ax: plt.Axes,
    label: str,
    loc: str = "upper left",
) -> None:
    """Add a bold panel label (e.g. '(a)') to an axes corner."""
    s = SYNTHESIS_STYLE
    x, ha = (0.02, "left") if "left" in loc else (0.98, "right")
    y, va = (0.98, "top") if "upper" in loc else (0.02, "bottom")
    # Use fig.text for 3D axes which don't support transAxes in text()
    from mpl_toolkits.mplot3d import Axes3D as _Axes3D
    if isinstance(ax, _Axes3D):
        bbox = ax.get_position()
        fx = bbox.x0 + x * bbox.width
        fy = bbox.y0 + y * bbox.height
        ax.figure.text(
            fx, fy, label,
            fontsize=s["fonts"]["panel_label_size"],
            fontweight="bold",
            fontfamily=s["fonts"]["family"],
            va=va, ha=ha,
        )
    else:
        ax.text(
            x, y, label,
            transform=ax.transAxes,
            fontsize=s["fonts"]["panel_label_size"],
            fontweight="bold",
            fontfamily=s["fonts"]["family"],
            va=va, ha=ha,
        )


# ---------------------------------------------------------------------------
# Sub-panel renderers (T006, T007, T008)
# ---------------------------------------------------------------------------


def plot_attractor_3d_panel(
    ax: plt.Axes,
    coordinates: np.ndarray,
    time_index: pd.DatetimeIndex,
    highlight_periods: dict[str, tuple[str, str]] | None = None,
    elev: float = 25.0,
    azim: float = 135.0,
) -> plt.Axes:
    """Render a 3D attractor onto an existing Axes3D using synthesis colors."""
    coords = np.asarray(coordinates, dtype=float)
    if coords.ndim != 2 or coords.shape[1] < 3:
        raise ValueError("coordinates must have at least 3 columns.")
    aligned_time = _validate_time_index(time_index, coords.shape[0])
    c = SYNTHESIS_STYLE["colors"]

    # Ghost trajectory
    ax.plot(coords[:, 0], coords[:, 1], coords[:, 2],
            color=c["normal"], alpha=0.25, linewidth=0.6)

    if highlight_periods:
        color_map = {
            "drought": c["whiplash"],
            "flood": c["whiplash"],
            "event": c["whiplash"],
            "normal": c["control_year"],
            "control": c["control_year"],
        }
        for period_name, (start, end) in highlight_periods.items():
            mask = (aligned_time >= pd.Timestamp(start)) & (aligned_time <= pd.Timestamp(end))
            if not np.any(mask):
                continue
            pc = color_map.get(period_name.lower(), c["normal"])
            ax.plot(coords[mask, 0], coords[mask, 1], coords[mask, 2],
                    color=pc, alpha=0.85, linewidth=2.0, label=period_name)
    else:
        colors = aligned_time.month.to_numpy(dtype=float)
        ax.scatter(coords[:, 0], coords[:, 1], coords[:, 2],
                   c=colors, cmap="twilight_shifted", s=10, alpha=0.8)

    ax.set_xlabel("SM(t)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax.set_ylabel("SM(t-τ)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax.set_zlabel("SM(t-2τ)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax.view_init(elev=elev, azim=azim)
    return ax


def plot_timeseries_metrics_panel(
    axes: list[plt.Axes],
    sm_ts: xr.DataArray,
    velocity_ds: xr.Dataset,
    climatology: pd.DataFrame,
    event: dict,
) -> list[plt.Axes]:
    """Render SM + speed_ratio + whiplash_index onto 3 stacked axes."""
    c = SYNTHESIS_STYLE["colors"]
    lw = SYNTHESIS_STYLE["lines"]["primary_width"]

    sm_time = pd.DatetimeIndex(sm_ts["time"].values).tz_localize(None)
    vel_time = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)

    speed_ratio = pd.Series(
        np.asarray(velocity_ds["speed_ratio"].values, dtype=float), index=vel_time
    ).reindex(sm_time)
    whiplash = pd.Series(
        np.asarray(velocity_ds["whiplash_index"].values, dtype=float), index=vel_time
    ).reindex(sm_time)

    dekad = ((sm_time.month - 1) * 3 + np.where(
        sm_time.day <= 10, 1, np.where(sm_time.day <= 20, 2, 3)
    )).astype(int)
    speed_mean = _map_dekad_to_series(dekad, climatology, "speed_mean")
    speed_std = _map_dekad_to_series(dekad, climatology, "speed_std")
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio_low = np.maximum((speed_mean - speed_std) / speed_mean, 0.0)
        ratio_high = (speed_mean + speed_std) / speed_mean

    drought_start = pd.Timestamp(event["drought_period"][0]).tz_localize(None)
    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    flood_end = pd.Timestamp(event["flood_period"][1]).tz_localize(None)
    center = drought_start + (flood_end - drought_start) / 2
    x_min = center - pd.Timedelta(days=540)
    x_max = center + pd.Timedelta(days=540)

    for ax in axes:
        ax.axvspan(drought_start, drought_end, color=c["drought"], alpha=0.15)
        ax.axvspan(flood_start, flood_end, color=c["flood"], alpha=0.15)
        apply_synthesis_style(ax)

    # Panel 0: SM
    axes[0].plot(sm_time, np.asarray(sm_ts.values, dtype=float),
                 color=c["timeseries"], linewidth=lw)
    axes[0].set_ylabel("SM", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])

    # Panel 1: Speed ratio
    axes[1].fill_between(sm_time, ratio_low, ratio_high,
                         color=c["climatology"], alpha=0.25)
    axes[1].plot(sm_time, speed_ratio.values, color=c["flood"], linewidth=lw)
    axes[1].axhline(1.0, color="black", linewidth=0.6, alpha=0.4)
    axes[1].set_ylabel("Speed ratio", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])

    # Panel 2: Whiplash index
    reversal_start = drought_end - pd.Timedelta(days=30)
    reversal_end = flood_start + pd.Timedelta(days=30)
    axes[2].plot(sm_time, whiplash.values, color=c["velocity_metric"], linewidth=lw)
    axes[2].axvspan(reversal_start, reversal_end, color=c["drought"], alpha=0.12)
    axes[2].set_ylabel("Whiplash", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    axes[2].set_xlabel("Date", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])

    axes[0].set_xlim(x_min, x_max)
    return axes


def plot_detection_bar_panel(
    ax: plt.Axes,
    classifications: dict[str, pd.Series],
    event: dict,
) -> plt.Axes:
    """Render method detection timelines as horizontal bars onto a single axis."""
    c = SYNTHESIS_STYLE["colors"]
    method_colors = [c["velocity_metric"], c["conventional"], c["flood"], c["drought"]]

    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    reversal_start = drought_end - pd.Timedelta(days=30)
    reversal_end = flood_start + pd.Timedelta(days=30)
    ax.axvspan(reversal_start, reversal_end, color=c["drought"], alpha=0.10)

    method_names = list(classifications.keys())
    bar_width = pd.Timedelta(days=8)
    for row, method in enumerate(method_names):
        series = classifications[method]
        idx = pd.DatetimeIndex(series.index).tz_localize(None)
        true_times = idx[series.astype(bool).values]
        if len(true_times):
            ax.barh(
                np.full(len(true_times), row, dtype=float),
                width=np.full(len(true_times), bar_width),
                left=true_times - (bar_width / 2),
                height=0.65,
                color=method_colors[row % len(method_colors)],
                alpha=0.85,
            )

    ax.set_yticks(np.arange(len(method_names), dtype=float))
    ax.set_yticklabels(method_names, fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax.set_ylabel("Method", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    apply_synthesis_style(ax)
    return ax


# ---------------------------------------------------------------------------
# Narrative export utility (T009)
# ---------------------------------------------------------------------------


def export_narrative(
    notebook_path: str | Path,
    output_path: str | Path,
    tag: str = "NARRATIVE",
) -> Path:
    """Extract tagged markdown cells from a Jupyter notebook and write to a .md file."""
    nb_path = Path(notebook_path)
    out_path = Path(output_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with open(nb_path) as f:
        nb = json.load(f)

    sections: list[str] = []
    marker = f"<!-- {tag} -->"
    for cell in nb.get("cells", []):
        if cell.get("cell_type") != "markdown":
            continue
        source = "".join(cell.get("source", []))
        if marker in source:
            # Strip the tag marker itself from the output
            cleaned = source.replace(marker, "").strip()
            if cleaned:
                sections.append(cleaned)

    narrative = "\n\n".join(sections)
    out_path.write_text(narrative + "\n", encoding="utf-8")
    return out_path


# ---------------------------------------------------------------------------
# Composite figure: Proof of Concept — Figure 2 (T010)
# ---------------------------------------------------------------------------


def plot_proof_of_concept(
    event_bundles: dict[str, dict],
    comparison_df: pd.DataFrame,
) -> tuple[plt.Figure, np.ndarray]:
    """Generate Figure 2: multi-panel proof-of-concept (rows=events, cols=attractor/metrics/detection)."""
    from matplotlib.gridspec import GridSpec

    n_events = len(event_bundles)
    fig = plt.figure(figsize=(16.0, 5.0 * n_events))
    gs = GridSpec(n_events, 3, figure=fig, width_ratios=[1, 1.3, 0.8],
                  wspace=0.30, hspace=0.35)

    axes = np.empty((n_events, 3), dtype=object)
    panel_idx = 0

    for row, (event_id, bundle) in enumerate(event_bundles.items()):
        event = bundle["event"]
        sm_ts = bundle["sm_ts"]
        velocity_ds = bundle["velocity_ds"]
        climatology = bundle["climatology"]
        coordinates = bundle["coordinates"]
        attractor_time = bundle["attractor_time"]
        classifications = bundle.get("classifications", {})

        # Column 1: 3D attractor
        ax3d = fig.add_subplot(gs[row, 0], projection="3d")
        drought_period = tuple(event["drought_period"])
        flood_period = tuple(event["flood_period"])
        normal_year = event.get("normal_comparison", {}).get("year")
        highlight = {
            "event": (drought_period[0], flood_period[1]),
        }
        if normal_year:
            highlight["control"] = (f"{normal_year}-01-01", f"{normal_year}-12-31")
        plot_attractor_3d_panel(ax3d, coordinates, attractor_time,
                                highlight_periods=highlight)
        ax3d.set_title(event.get("name", event_id),
                       fontsize=SYNTHESIS_STYLE["fonts"]["title_size"],
                       fontfamily=SYNTHESIS_STYLE["fonts"]["family"])
        axes[row, 0] = ax3d

        # Column 2: Time series metrics (SM, speed ratio, whiplash)
        inner_gs = gs[row, 1].subgridspec(3, 1, hspace=0.08)
        ts_axes = [fig.add_subplot(inner_gs[i]) for i in range(3)]
        for i in range(2):
            ts_axes[i].tick_params(labelbottom=False)
        plot_timeseries_metrics_panel(ts_axes, sm_ts, velocity_ds, climatology, event)
        axes[row, 1] = ts_axes[0]  # store reference to top axes

        # Column 3: Detection bars
        ax_det = fig.add_subplot(gs[row, 2])
        if classifications:
            plot_detection_bar_panel(ax_det, classifications, event)
        else:
            ax_det.text(0.5, 0.5, "No detection data",
                        transform=ax_det.transAxes, ha="center", va="center",
                        fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
            apply_synthesis_style(ax_det)
        axes[row, 2] = ax_det

        # Panel labels
        label_base = row * 3
        add_panel_label(ax3d, f"({chr(97 + label_base)})")
        add_panel_label(ts_axes[0], f"({chr(97 + label_base + 1)})")
        add_panel_label(ax_det, f"({chr(97 + label_base + 2)})")

        panel_idx += 3

    return fig, axes


# ---------------------------------------------------------------------------
# Composite figure: Conceptual Framework — Figure 1 (T012)
# ---------------------------------------------------------------------------


def plot_conceptual_framework(
    event: dict,
    sm_ts: xr.DataArray,
    velocity_ds: xr.Dataset,
    embedding_params: dict,
    E_display: int = 3,
) -> tuple[plt.Figure, dict[str, plt.Axes]]:
    """Generate Figure 1: 3-panel conceptual framework schematic."""
    from matplotlib.gridspec import GridSpec
    from src.edm_core import reconstruct_attractor

    c = SYNTHESIS_STYLE["colors"]
    lw = SYNTHESIS_STYLE["lines"]["primary_width"]

    fig = plt.figure(figsize=(16.0, 5.0))
    gs = GridSpec(1, 3, figure=fig, width_ratios=[1, 1, 1], wspace=0.32)

    # --- Panel (a): Annotated SM time series ---
    ax_a = fig.add_subplot(gs[0, 0])
    sm_time = pd.DatetimeIndex(sm_ts["time"].values).tz_localize(None)
    sm_vals = np.asarray(sm_ts.values, dtype=float)

    drought_start = pd.Timestamp(event["drought_period"][0]).tz_localize(None)
    drought_end = pd.Timestamp(event["drought_period"][1]).tz_localize(None)
    flood_start = pd.Timestamp(event["flood_period"][0]).tz_localize(None)
    flood_end = pd.Timestamp(event["flood_period"][1]).tz_localize(None)

    # Show 2 years around the event
    center = drought_start + (flood_end - drought_start) / 2
    window_start = center - pd.Timedelta(days=365)
    window_end = center + pd.Timedelta(days=365)
    mask = (sm_time >= window_start) & (sm_time <= window_end)

    ax_a.plot(sm_time[mask], sm_vals[mask], color=c["timeseries"], linewidth=lw + 0.3)
    ax_a.axvspan(drought_start, drought_end, color=c["drought"], alpha=0.2)
    ax_a.axvspan(flood_start, flood_end, color=c["flood"], alpha=0.2)

    # Find a normal onset (peak before drought) and the whiplash event
    drought_mask = (sm_time >= drought_start) & (sm_time <= drought_end)
    if np.any(drought_mask):
        drought_min_idx = np.argmin(sm_vals[drought_mask])
        drought_min_time = sm_time[drought_mask][drought_min_idx]
        drought_min_val = sm_vals[drought_mask][drought_min_idx]
        ax_a.annotate(
            "drought\ntrough",
            xy=(drought_min_time, drought_min_val),
            xytext=(drought_min_time - pd.Timedelta(days=60), drought_min_val + 8),
            arrowprops=dict(arrowstyle="->", color=c["drought"], lw=1.5),
            fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"],
            color=c["drought"], fontweight="bold",
        )
    flood_mask = (sm_time >= flood_start) & (sm_time <= flood_end)
    if np.any(flood_mask):
        flood_max_idx = np.argmax(sm_vals[flood_mask])
        flood_max_time = sm_time[flood_mask][flood_max_idx]
        flood_max_val = sm_vals[flood_mask][flood_max_idx]
        ax_a.annotate(
            "whiplash\nevent",
            xy=(flood_max_time, flood_max_val),
            xytext=(flood_max_time + pd.Timedelta(days=40), flood_max_val - 8),
            arrowprops=dict(arrowstyle="->", color=c["whiplash"], lw=1.5),
            fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"],
            color=c["whiplash"], fontweight="bold",
        )

    ax_a.set_ylabel("Soil moisture (kg/m²)", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_a.set_xlabel("Date", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_a.set_title("Soil Moisture Time Series", fontsize=SYNTHESIS_STYLE["fonts"]["title_size"])
    apply_synthesis_style(ax_a)
    add_panel_label(ax_a, "(a)")

    # --- Panel (b): 3D attractor colored by season ---
    ax_b = fig.add_subplot(gs[0, 1], projection="3d")
    tau = embedding_params.get("optimal_tau", 1)
    coords, time_idx, month_idx = reconstruct_attractor(sm_ts, E=max(E_display, 3), tau=tau)
    aligned_time = pd.DatetimeIndex(time_idx).tz_localize(None)

    # Color by month
    scatter = ax_b.scatter(
        coords[:, 0], coords[:, 1], coords[:, 2],
        c=month_idx, cmap="twilight_shifted", s=10, alpha=0.75,
    )

    # Highlight event trajectory
    event_mask = (aligned_time >= drought_start) & (aligned_time <= flood_end)
    if np.any(event_mask):
        ax_b.plot(
            coords[event_mask, 0], coords[event_mask, 1], coords[event_mask, 2],
            color=c["whiplash"], linewidth=2.5, alpha=0.9, label="Event",
        )

    # Add velocity arrows at a few key points along the event trajectory
    vel_time = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)
    v_obs = velocity_ds["v_observed"].values
    idx_map = vel_time.get_indexer(aligned_time)
    event_indices = np.where(event_mask)[0]
    if len(event_indices) > 4:
        step = max(1, len(event_indices) // 5)
        arrow_indices = event_indices[::step]
        for ai in arrow_indices:
            vi = idx_map[ai]
            if vi < 0 or vi >= v_obs.shape[0]:
                continue
            v = v_obs[vi]
            if v.shape[0] < 3:
                v = np.pad(v, (0, 3 - v.shape[0]))
            ax_b.quiver(
                coords[ai, 0], coords[ai, 1], coords[ai, 2],
                v[0], v[1], v[2],
                length=0.4, normalize=False,
                color=c["whiplash"], linewidth=1.0, alpha=0.9,
            )

    ax_b.set_xlabel("SM(t)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax_b.set_ylabel("SM(t-τ)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax_b.set_zlabel("SM(t-2τ)", fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"])
    ax_b.set_title("Attractor Reconstruction", fontsize=SYNTHESIS_STYLE["fonts"]["title_size"])
    ax_b.view_init(elev=25.0, azim=135.0)
    add_panel_label(ax_b, "(b)")

    # --- Panel (c): Velocity anomaly decomposition ---
    ax_c = fig.add_subplot(gs[0, 2])
    whiplash_vals = np.asarray(velocity_ds["whiplash_index"].values, dtype=float)
    whiplash_series = pd.Series(whiplash_vals, index=vel_time)

    # Find the peak whiplash timestep in the event window
    event_wh = whiplash_series[(vel_time >= drought_start) & (vel_time <= flood_end)]
    if len(event_wh) > 0:
        peak_time = event_wh.idxmax()
        peak_idx = np.argmin(np.abs(vel_time - peak_time))

        # Show v_expected and v_observed as arrows from origin
        v_exp = velocity_ds["v_expected"].values[peak_idx]
        v_obs_pt = velocity_ds["v_observed"].values[peak_idx]
        # Use first 2 components for 2D visualization
        ve = v_exp[:2] if len(v_exp) >= 2 else np.pad(v_exp, (0, 2 - len(v_exp)))
        vo = v_obs_pt[:2] if len(v_obs_pt) >= 2 else np.pad(v_obs_pt, (0, 2 - len(v_obs_pt)))

        ax_c.annotate("", xy=ve, xytext=(0, 0),
                       arrowprops=dict(arrowstyle="-|>", color=c["climatology"], lw=2.0))
        ax_c.annotate("", xy=vo, xytext=(0, 0),
                       arrowprops=dict(arrowstyle="-|>", color=c["whiplash"], lw=2.0))
        # Delta-v arrow
        ax_c.annotate("", xy=vo, xytext=ve,
                       arrowprops=dict(arrowstyle="-|>", color=c["velocity_metric"],
                                       lw=1.5, linestyle="--"))
        ax_c.text(ve[0] * 1.08, ve[1] * 1.08, r"$\mathbf{v}_{exp}$",
                  fontsize=SYNTHESIS_STYLE["fonts"]["label_size"], color=c["climatology"])
        ax_c.text(vo[0] * 1.08, vo[1] * 1.08, r"$\mathbf{v}_{obs}$",
                  fontsize=SYNTHESIS_STYLE["fonts"]["label_size"], color=c["whiplash"])
        mid = (ve + vo) / 2
        ax_c.text(mid[0] + 0.1, mid[1] + 0.1, r"$\Delta\mathbf{v}$",
                  fontsize=SYNTHESIS_STYLE["fonts"]["label_size"], color=c["velocity_metric"])

        # Set symmetric limits
        all_pts = np.array([ve, vo, [0, 0]])
        margin = np.max(np.abs(all_pts)) * 1.4
        ax_c.set_xlim(-margin, margin)
        ax_c.set_ylim(-margin, margin)
    else:
        ax_c.text(0.5, 0.5, "No event data", transform=ax_c.transAxes,
                  ha="center", va="center")

    ax_c.set_xlabel("Component 1", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_c.set_ylabel("Component 2", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_c.set_title("Velocity Anomaly", fontsize=SYNTHESIS_STYLE["fonts"]["title_size"])
    ax_c.set_aspect("equal")
    apply_synthesis_style(ax_c)

    # Inset: whiplash metric time series
    inset = ax_c.inset_axes([0.55, 0.05, 0.42, 0.35])
    inset.plot(vel_time, whiplash_vals, color=c["velocity_metric"],
               linewidth=0.7, alpha=0.8)
    inset.axvspan(drought_start, flood_end, color=c["whiplash"], alpha=0.15)
    inset.set_ylabel("WI", fontsize=6)
    inset.tick_params(labelsize=5)
    for spine in ("top", "right"):
        inset.spines[spine].set_visible(False)
    inset.grid(False)

    add_panel_label(ax_c, "(c)")

    axes_dict = {"a": ax_a, "b": ax_b, "c": ax_c}
    return fig, axes_dict


# ---------------------------------------------------------------------------
# Composite figure: Seasonal Discrimination — Figure 3 (T014)
# ---------------------------------------------------------------------------


def plot_seasonal_discrimination(
    event_id: str,
    sm_ts: xr.DataArray,
    velocity_ds: xr.Dataset,
    spi_series: pd.Series,
    whiplash_flags: pd.Series,
    spi_flags: pd.Series,
    event: dict,
) -> tuple[plt.Figure, list[plt.Axes]]:
    """Generate Figure 3: seasonal discrimination showing velocity vs SPI over 10+ years."""
    from matplotlib.gridspec import GridSpec

    c = SYNTHESIS_STYLE["colors"]
    lw = SYNTHESIS_STYLE["lines"]["primary_width"]

    vel_time = pd.DatetimeIndex(velocity_ds["time"].values).tz_localize(None)
    whiplash_vals = np.asarray(velocity_ds["whiplash_index"].values, dtype=float)

    spi_time = pd.DatetimeIndex(spi_series.index).tz_localize(None)
    spi_vals = spi_series.values.astype(float)

    drought_start = pd.Timestamp(event["drought_period"][0]).tz_localize(None)
    flood_end = pd.Timestamp(event["flood_period"][1]).tz_localize(None)

    fig = plt.figure(figsize=(14.0, 6.0))
    gs = GridSpec(2, 1, figure=fig, hspace=0.25)
    ax_top = fig.add_subplot(gs[0])
    ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

    # --- Top panel: Whiplash index ---
    ax_top.plot(vel_time, whiplash_vals, color=c["velocity_metric"], linewidth=lw, alpha=0.9)

    # Rolling 2σ threshold
    wh_series = pd.Series(whiplash_vals, index=vel_time)
    wh_mean = wh_series.rolling(window=36, min_periods=12, center=True).mean()
    wh_std = wh_series.rolling(window=36, min_periods=12, center=True).std()
    threshold = wh_mean + 2.0 * wh_std
    ax_top.plot(vel_time, threshold.values, color=c["climatology"],
                linewidth=SYNTHESIS_STYLE["lines"]["reference_width"],
                linestyle=SYNTHESIS_STYLE["lines"]["reference_style"], alpha=0.7)
    ax_top.fill_between(vel_time, threshold.values, color=c["climatology"], alpha=0.08)

    # Highlight the compound event window
    ax_top.axvspan(drought_start, flood_end, color=c["whiplash"], alpha=0.12)

    # Annotate: velocity detections during event
    wh_flag_time = pd.DatetimeIndex(whiplash_flags.index).tz_localize(None)
    event_mask = (wh_flag_time >= drought_start) & (wh_flag_time <= flood_end)
    event_det = whiplash_flags[event_mask]
    if event_det.any():
        event_times = wh_flag_time[event_mask]
        det_values = event_det.values[:len(event_times)]
        first_det = event_times[det_values][:1]
        if len(first_det):
            det_idx = np.argmin(np.abs(vel_time - first_det[0]))
            ax_top.annotate(
                "compound event\ndetected",
                xy=(vel_time[det_idx], whiplash_vals[det_idx]),
                xytext=(vel_time[det_idx] + pd.Timedelta(days=120),
                        whiplash_vals[det_idx] * 0.85),
                arrowprops=dict(arrowstyle="->", color=c["whiplash"], lw=1.2),
                fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"],
                color=c["whiplash"], fontweight="bold",
            )

    ax_top.set_ylabel("Whiplash Index", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_top.set_title(f"Velocity Metric — {event.get('name', event_id)}",
                     fontsize=SYNTHESIS_STYLE["fonts"]["title_size"])
    apply_synthesis_style(ax_top)
    add_panel_label(ax_top, "(a)")

    # --- Bottom panel: SPI-3 ---
    ax_bot.plot(spi_time, spi_vals, color=c["conventional"], linewidth=lw, alpha=0.9)
    ax_bot.axhline(-1.0, color=c["drought"], linewidth=0.7, linestyle="--", alpha=0.7)
    ax_bot.axhline(1.0, color=c["flood"], linewidth=0.7, linestyle="--", alpha=0.7)
    ax_bot.fill_between(spi_time, spi_vals, -1.0,
                        where=spi_vals < -1.0, color=c["drought"], alpha=0.2)
    ax_bot.fill_between(spi_time, spi_vals, 1.0,
                        where=spi_vals > 1.0, color=c["flood"], alpha=0.2)
    ax_bot.axvspan(drought_start, flood_end, color=c["whiplash"], alpha=0.12)

    # Annotate normal onsets that trigger SPI but not velocity
    spi_flag_time = pd.DatetimeIndex(spi_flags.index).tz_localize(None)
    # Find SPI detections outside the event window
    outside_event = np.asarray((spi_flag_time < drought_start) | (spi_flag_time > flood_end))
    spi_outside = spi_flags[outside_event[:len(spi_flags)]]
    spi_outside_times = spi_flag_time[outside_event]

    annotated_count = 0
    for t, flag_val in zip(spi_outside_times, spi_outside.values):
        if not flag_val or annotated_count >= 2:
            continue
        # Check if velocity also fires here
        closest_wh = np.argmin(np.abs(wh_flag_time - t))
        if closest_wh < len(whiplash_flags) and not whiplash_flags.iloc[closest_wh]:
            spi_idx = np.argmin(np.abs(spi_time - t))
            if spi_idx < len(spi_vals):
                ax_bot.annotate(
                    "normal onset\n(SPI fires, velocity quiet)",
                    xy=(spi_time[spi_idx], spi_vals[spi_idx]),
                    xytext=(spi_time[spi_idx] + pd.Timedelta(days=90),
                            spi_vals[spi_idx] + 0.8),
                    arrowprops=dict(arrowstyle="->", color=c["conventional"], lw=1.0),
                    fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"] - 1,
                    color=c["conventional"],
                )
                annotated_count += 1

    ax_bot.set_ylabel("SPI-3", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_bot.set_xlabel("Date", fontsize=SYNTHESIS_STYLE["fonts"]["label_size"])
    ax_bot.set_title("Conventional Index (SPI-3)",
                     fontsize=SYNTHESIS_STYLE["fonts"]["title_size"])
    apply_synthesis_style(ax_bot)
    add_panel_label(ax_bot, "(b)")

    return fig, [ax_top, ax_bot]


# ---------------------------------------------------------------------------
# Composite figure: Geographic Context — Figure 4 (T016)
# ---------------------------------------------------------------------------


def plot_geographic_context(
    events: list[dict],
) -> tuple[plt.Figure, plt.Axes]:
    """Generate Figure 4: Sub-Saharan Africa basemap with event region boxes."""
    c = SYNTHESIS_STYLE["colors"]
    region_colors = [c["whiplash"], c["flood"], c["drought"]]

    try:
        import cartopy.crs as ccrs
        import cartopy.feature as cfeature

        projection = ccrs.PlateCarree()
        fig = plt.figure(figsize=(9.0, 8.0))
        ax = plt.axes(projection=projection)
        ax.set_extent([-20, 55, -36, 38], crs=projection)
        ax.add_feature(cfeature.LAND, facecolor="#f0f0f0")
        ax.add_feature(cfeature.OCEAN, facecolor="#d9eef7")
        ax.add_feature(cfeature.COASTLINE, linewidth=0.6)
        ax.add_feature(cfeature.BORDERS, linewidth=0.3, linestyle=":")
        ax.gridlines(draw_labels=True, linewidth=0.2, color="gray",
                     alpha=0.4, linestyle="--")
    except Exception:
        fig, ax = plt.subplots(figsize=(9.0, 8.0))
        ax.set_xlim(-20, 55)
        ax.set_ylim(-36, 38)
        ax.set_xlabel("Longitude")
        ax.set_ylabel("Latitude")
        projection = None

    for idx, event in enumerate(events):
        region = event.get("region", event)
        lat_min = float(region["lat_min"])
        lat_max = float(region["lat_max"])
        lon_min = float(region["lon_min"])
        lon_max = float(region["lon_max"])
        color = region_colors[idx % len(region_colors)]

        rect_x = [lon_min, lon_max, lon_max, lon_min, lon_min]
        rect_y = [lat_min, lat_min, lat_max, lat_max, lat_min]

        plot_kwargs = {}
        if projection is not None:
            plot_kwargs["transform"] = projection

        ax.plot(rect_x, rect_y, color=color, linewidth=2.0, **plot_kwargs)
        ax.fill(rect_x, rect_y, color=color, alpha=0.15, **plot_kwargs)

        # Label
        label_x = lon_max + 1.5
        label_y = (lat_min + lat_max) / 2
        name = event.get("name", event.get("id", f"Event {idx + 1}"))
        ax.text(label_x, label_y, name,
                fontsize=SYNTHESIS_STYLE["fonts"]["label_size"],
                fontweight="bold", color=color,
                va="center", ha="left",
                **plot_kwargs)

    # Scalability annotation
    ax.text(0.02, 0.02,
            "Boxes: MVP case studies\nFull analysis: all of Sub-Saharan Africa",
            transform=ax.transAxes,
            fontsize=SYNTHESIS_STYLE["fonts"]["tick_size"],
            fontstyle="italic", color="#666666",
            va="bottom", ha="left",
            bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))

    ax.set_title("Geographic Context: Whiplash Detection MVP",
                 fontsize=SYNTHESIS_STYLE["fonts"]["title_size"],
                 fontfamily=SYNTHESIS_STYLE["fonts"]["family"])
    add_panel_label(ax, "(a)")

    return fig, ax
