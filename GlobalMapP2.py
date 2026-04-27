# Generated from: GlobalMapP2.ipynb
# Converted at: 2026-04-06T15:30:57.028Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

import os

import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import cartopy.io.shapereader as shpreader
from mpl_toolkits.axes_grid1 import make_axes_locatable
from matplotlib.colors import LogNorm
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter


def plot_publications_per_country_map(ax):
    font_size = plt.rcParams["font.size"] + 2
    # Use Natural Earth data via Cartopy so the map works without a checked-in shapefile.
    world = gpd.read_file(
        shpreader.natural_earth(
            resolution="110m", category="cultural", name="admin_0_countries"
        )
    )

    # Load counts
    counts = pd.read_csv("country_counts2.csv")  # columns: ISO3,count

    # Merge datasets
    merged = world.merge(counts, left_on="ISO_A3", right_on="ISO3", how="left")
    merged["count"] = merged["count"].fillna(0)

    # ax = plt.axes(projection=ccrs.Robinson())
    ax.set_global()
    ax.coastlines()
    ax.add_feature(cfeature.BORDERS, linestyle=":")

    # Log-transform (avoid zero/negative)
    # merged['log_count'] = np.log10(merged['count'].replace(0, np.nan))

    # set vmin/vmax to your data range (must be > 0 for LogNorm)
    positive_counts = merged.loc[merged["count"] > 0, "count"]
    norm = LogNorm(vmin=min(0.5, positive_counts.min()), vmax=merged["count"].max())

    # linear colormap from white to target color
    cmap = LinearSegmentedColormap.from_list(
        "the_awesome_shefali",
        [(0, "white"), (1, "#8594b3")],
        N=256,
    )

    mesh = merged.plot(
        column="count",
        linewidth=0.5,
        ax=ax,
        transform=ccrs.PlateCarree(),
        edgecolor="0.8",
        legend=True,
        cmap=cmap,
        norm=norm,
        missing_kwds={"color": "#eeeeee", "edgecolor": "none", "label": "No data"},
    )

    cbar_ax = ax.get_figure().axes[-1]
    tick_positions = [1, 2, 5, 10, 20, 40, 80, 125]
    tick_labels = ["1", "2", "5", "10", "20", "40", "80", "125"]
    cbar_ax.set_yticks(tick_positions)
    cbar_ax.set_yticklabels(tick_labels)
    cbar_ax.set_ylabel("Number of Mentions", fontsize=font_size)

    # failed attempt to remove the scientific notation on the color bar
    # cbar = fig.colorbar(mesh, ax=ax)

    # ticks at 1, 10, 100
    # ticks = [1, 10, 100]
    # cbar.set_ticks(ticks)

    # ax.set_title('Global Publication on Climate Change Adaptation Challenge in Urban Water')
    ax.set_axis_off()


if __name__ == "__main__":
    fig = plt.figure(figsize=(15, 6))
    ax = plt.axes(projection=ccrs.PlateCarree())
    plot_publications_per_country_map(ax)
    plt.show()
