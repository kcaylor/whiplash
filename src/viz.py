"""Visualization helpers for GLDAS dekadal soil moisture products."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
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
