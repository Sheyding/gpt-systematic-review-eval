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
    # 50m resolution so small countries (Singapore, Malta, Bahrain, ...) are included.
    world = gpd.read_file(
        shpreader.natural_earth(
            resolution="50m", category="cultural", name="admin_0_countries"
        )
    )

    # Load counts. "utf-8-sig" drops a hidden BOM that Excel can add; codes are
    # cleaned so stray spaces or lower-case letters (e.g. "IRN ") still match.
    counts = pd.read_csv("country_counts2.csv", encoding="utf-8-sig", dtype={"ISO3": str})
    counts["ISO3"] = counts["ISO3"].str.strip().str.upper()
    counts = counts.groupby("ISO3", as_index=False)["count"].sum()

    # Natural Earth sets ISO_A3 to "-99" for some countries (e.g. France, Norway),
    # so fall back to ADM0_A3, which always holds a 3-letter code.
    world["ISO3_CODE"] = world["ISO_A3"].where(world["ISO_A3"] != "-99", world["ADM0_A3"])

    # Report any country in the CSV that has no shape on the map.
    unmatched = sorted(set(counts["ISO3"]) - set(world["ISO3_CODE"]))
    if unmatched:
        print("WARNING: codes in country_counts2.csv not found on the map:", unmatched)

    # Merge datasets. Countries with no mentions stay NaN and are drawn white.
    merged = world.merge(counts, left_on="ISO3_CODE", right_on="ISO3", how="left")

    # ax = plt.axes(projection=ccrs.Robinson())
    ax.set_global()
    ax.coastlines(resolution="50m")
    ax.add_feature(cfeature.BORDERS.with_scale("50m"), linestyle=":")

    # Log-transform (avoid zero/negative)
    # merged['log_count'] = np.log10(merged['count'].replace(0, np.nan))

    # set vmin/vmax to your data range (must be > 0 for LogNorm)
    # vmin=1 so countries mentioned once get the lightest colour of the scale.
    norm = LogNorm(vmin=1, vmax=merged["count"].max())

    # Colormap from a light tint of the target colour (25% of #8594b3 blended
    # with white, same hue) to #8594b3, so 1 mention is visibly different from 0.
    cmap = LinearSegmentedColormap.from_list(
        "the_awesome_shefali",
        [(0, "#e1e4ec"), (1, "#8594b3")],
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
        missing_kwds={"color": "white", "edgecolor": "0.8", "linewidth": 0.5},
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
