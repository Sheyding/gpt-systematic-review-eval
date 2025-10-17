import pandas as pd
import matplotlib.pyplot as plt

# ----------------------------
# File names (as given)
# ----------------------------
COUNTRIES_FILE = "countries_iso3.csv"
CITIES_FILE = "cities_over_100k_by_country.csv"
EXPORT_FILE = "export.csv"

# ----------------------------
# Load data
# ----------------------------
countries = pd.read_csv(COUNTRIES_FILE)

# Expect both files to have an ISO3 column
cities = pd.read_csv(CITIES_FILE)

# export.csv has a column "ISO3 country" with comma-separated ISO3 codes
export = pd.read_csv(EXPORT_FILE)

# ----------------------------
# Normalize ISO3 codes (upper & strip)
# ----------------------------
def norm_iso3(s):
    if pd.isna(s):
        return s
    return str(s).upper().strip()

countries['ISO3'] = countries['ISO3'].map(norm_iso3)
cities['ISO3'] = cities['ISO3'].map(norm_iso3)

# ----------------------------
# X: number of cities ≥100k per country
# (cities_over_100k_by_country contains only such cities, so just count rows by ISO3)
# ----------------------------
cities_counts = (
    cities
    .groupby('ISO3', dropna=False)
    .size()
    .rename('num_cities_over_100k')
    .reset_index()
)

# ----------------------------
# Y: number of rows in export.csv mentioning the country (ISO3 in "ISO3 country")
# We'll split the comma-separated list into tokens, normalize, explode, and count rows per ISO3.
# We count unique rows per ISO3 to avoid accidental double counting.
# ----------------------------
if 'ISO3 country' not in export.columns:
    raise ValueError('Column "ISO3 country" not found in export.csv')

# Split -> list[str], normalize, explode
iso_lists = (
    export['ISO3 country']
    .fillna('')
    .astype(str)
    .str.split(',')
)

# Build a normalized, exploded series mapping each row to its ISO3 tokens
exploded = (
    iso_lists
    .apply(lambda lst: [norm_iso3(x) for x in lst if str(x).strip() != ''])
    .explode()
    .dropna()
)

# Create a DataFrame with row index and ISO3 code, drop duplicates (row, ISO3)
mentions_long = (
    exploded
    .to_frame(name='ISO3')         # <- force the values column to be named ISO3
    .reset_index()                 # <- brings the original row index out as a column named 'index'
    .rename(columns={'index': 'row_id'})
    .dropna(subset=['ISO3'])
    .drop_duplicates(subset=['row_id', 'ISO3'])
)

mentions_counts = (
    mentions_long
    .groupby('ISO3', dropna=False)['row_id']
    .nunique()
    .rename('num_publications')
    .reset_index()
)

# ----------------------------
# Merge: ensure one row per country from the master list
# ----------------------------
df = countries[['ISO3']].drop_duplicates()

# Attach X and Y
df = (
    df
    .merge(cities_counts, on='ISO3', how='left')
    .merge(mentions_counts, on='ISO3', how='left')
)

# Fill missing with zeros (countries with no cities or no mentions)
df['num_cities_over_100k'] = df['num_cities_over_100k'].fillna(0).astype(int)
df['num_publications']   = df['num_publications'].fillna(0).astype(int)

# If you have a human-readable country name column in countries, bring it in (optional)
name_cols = [c for c in countries.columns if c.lower() in ('country', 'name', 'country_name')]
if name_cols:
    df = df.merge(countries[['ISO3', name_cols[0]]], on='ISO3', how='left')
    label_col = name_cols[0]
else:
    label_col = 'ISO3'

# ----------------------------
# Remove countries with zero mentions
# ----------------------------
df = df[df['num_publications'] > 0]


# ----------------------------
# Plot
# ----------------------------
plt.figure(figsize=(10, 7))
plt.scatter(df['num_cities_over_100k'], df['num_publications'], alpha=0.75)

plt.title('Countries: Cities ≥100k vs. Publications Mentioning Country')
plt.xlabel('Number of Cities ≥100k (per country)')
plt.ylabel('Number of Publications Mentioning Country')

plt.grid(True, linestyle='--', alpha=0.4)

# ✅ Label countries with more than 20 mentions
for _, row in df[df['num_publications'] > 20].iterrows():
    plt.text(
        row['num_cities_over_100k'] + 0.1,   # small horizontal offset
        row['num_publications'] + 0.1,       # small vertical offset
        str(row[label_col]),
        fontsize=8
    )

plt.tight_layout()
plt.xscale('log')
plt.show()

# ----------------------------
# (Optional) Inspect the underlying table
# ----------------------------
# print(df.sort_values('num_publications', ascending=False).head(10))
