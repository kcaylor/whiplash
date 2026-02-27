"""Visualization helpers for GLDAS dekadal soil moisture products."""

from __future__ import annotations

from pathlib import Path
from typing import Sequence

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import xarray as xr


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
