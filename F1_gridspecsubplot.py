# Generated from: Fig1_gridspec_and_subplots-Copy1.ipynb
# Converted at: 2026-04-06T14:14:40.325Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

#
# # Combine two subplots using subplots and GridSpec
#
# Sometimes we want to combine two subplots in an Axes layout created with
# `~.Figure.subplots`.  We can get the `~.gridspec.GridSpec` from the Axes
# and then remove the covered Axes and fill the gap with a new bigger Axes.
# Here we create a layout with the bottom two Axes in the last column combined.
#
# To start with this layout (rather than removing the overlapping Axes) use
# `~.pyplot.subplot_mosaic`.
#
# See also `arranging_axes`.
#


from TimeseriesP2 import plot_publications_over_time
from PopulationP2 import plot_case_study_city_populations
from HazContiStBar import plot_natural_hazards_by_continent_stacked
from GlobalMapP2 import plot_publications_per_country_map
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.transforms as mtransforms
import cartopy.crs as ccrs

# plt.rcParams['axes.titlesize'] = 8
plt.rcParams.update({"axes.titlesize": 12, "font.size": 10})

fig = plt.figure(figsize=(16, 10))

# Create a GridSpec with 2 rows and 3 equal-width columns
gs = gridspec.GridSpec(2, 3, height_ratios=[1, 2], width_ratios=[1, 1, 1])

# First row
ax1 = fig.add_subplot(gs[0, 0])
ax2 = fig.add_subplot(gs[0, 1])
ax3 = fig.add_subplot(gs[0, 2])

# Second row (span all columns)
ax4 = fig.add_subplot(gs[1, :], projection=ccrs.PlateCarree())  # Full width

plot_publications_over_time(ax1)
plot_case_study_city_populations(ax2)
plot_natural_hazards_by_continent_stacked(ax3)
plot_publications_per_country_map(ax4)

# Nudge the population subplot 1 pt left in the combined figure.
ax2_pos = ax2.get_position()
ax2.set_position(
    [
        ax2_pos.x0 - (1 / 72) / fig.get_figwidth(),
        ax2_pos.y0,
        ax2_pos.width,
        ax2_pos.height,
    ]
)

label_style = {"fontsize": 14, "fontweight": "bold", "ha": "left", "va": "top"}
label_offset = mtransforms.ScaledTranslation(-1 / 72, 0, fig.dpi_scale_trans)
ax1.text(-0.18, 1.02, "(a)", transform=ax1.transAxes + label_offset, **label_style)
ax2.text(-0.18, 1.02, "(b)", transform=ax2.transAxes + label_offset, **label_style)
ax3.text(-0.18, 1.02, "(c)", transform=ax3.transAxes + label_offset, **label_style)
ax4.text(-0.02, 1.02, "(d)", transform=ax4.transAxes, **label_style)

plt.tight_layout()
plt.savefig("Introduction Fig.svg", bbox_inches="tight")
plt.savefig("Introduction Fig.png", bbox_inches="tight", dpi=300)
plt.show()
