import geopandas as gpd
import pandas as pd
import matplotlib.pyplot as plt
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# Load world shapefile from GeoPandas
# world = gpd.read_file(gpd.datasets.get_path('naturalearth_lowres'))
# With your local path to downloaded shapefile
world = gpd.read_file('./ne_110m_admin_0_countries/ne_110m_admin_0_countries.shp')

# Load your counts CSV
counts = pd.read_csv('country_counts.csv')  # columns: ISO3,count

# Merge on ISO3 code (world uses 'iso_a3')
merged = world.merge(counts, left_on='ISO_A3', right_on='ISO3', how='left')

# Fill NaN counts with 0 for countries not in your data
merged['count'] = merged['count'].fillna(0)

# Plotting
fig = plt.figure(figsize=(15, 10))
ax = plt.axes(projection=ccrs.Robinson())

ax.set_global()
ax.coastlines()
ax.add_feature(cfeature.BORDERS, linestyle=':')

# Plot countries colored by count
# Use a colormap and plot only countries with count > 0 for emphasis
merged.plot(column='count',
            ax=ax,
            transform=ccrs.PlateCarree(),
            legend=True,
            cmap='OrRd',
            linewidth=0.5,
            edgecolor='black',
            missing_kwds={
                "color": "lightgrey",
                "label": "No data"
            })

plt.title('Country Counts Choropleth Map', fontsize=16)

# Save the plot as a high-res PNG file
plt.savefig('country_counts_map.png', dpi=300, bbox_inches='tight')

# Uncomment below if you want to also display the plot
# plt.show()
