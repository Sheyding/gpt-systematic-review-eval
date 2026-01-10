import pandas as pd
import json
import re
import matplotlib.pyplot as plt



# Read the CSV file
df = pd.read_csv('export.csv')

# Define problem categories
all_categories = ['social', 'economic', 'infrastructural', 'institutional', 'environmental']

# Initialize a dictionary to count occurrences
continent_counts = {}

# Loop through each row
for i, row in df.iterrows():
    try:
        problems = json.loads(row['Urban Problems'])  # Parse JSON string
    except (json.JSONDecodeError, TypeError):
        print("skipping row", i)
        continue  # Skip if invalid JSON

    # Collect all types and deduplicate using a set
    all_types = set()
    for item in problems:
        all_types.update(item["type"])

    # Split continents by comma and clean
    continents_str = row['Continents']
    continents = [cont.strip() for cont in str(continents_str).split(',')]

    # Count this hazard for each continent
    for continent in continents:
        # Initialize continent dictionary if not present
        if continent not in continent_counts:
            continent_counts[continent] = {cat: 0 for cat in all_categories}
        #use this to only count each problem type once
        # Count occurrences of each category
        #for cat in all_categories:
            #if cat in all_types:
            #    continent_counts[continent][cat] += 1
        #use this to count every urban problem
        for item in problems:
            for t in item["type"]:
                continent_counts[continent][t] += 1  

def plot_urban_problems_by_continent_stacked(df: pd.DataFrame):
    """
    Create a horizontal stacked bar plot showing natural hazards distribution by continent.
    Each bar represents one continent with hazard categories as stacked segments.
    """

    # Dictionary to store hazard counts per continent
    continent_counts = defaultdict(lambda: defaultdict(int))

    # Process each row
    for idx, row in df.iterrows():
        continents_str = row['Continents']
        categories_str = row['Urban Problem Category']

        # Skip rows with missing data
        if pd.isna(continents_str) or pd.isna(categories_str):
            continue

        # Split continents by comma and clean
        continents = [c.strip() for c in str(continents_str).split(',')]
        categories = [c.strip() for c in str(categories_str).split(',')]

        # Count this hazard for each continent
        for continent in continents:
            for category in categories:
                if continent and category:  # Skip empty strings
                    continent_counts[continent][category] += 1

    # Create subplots - calculate grid dimensions
    num_continents = len(continent_counts)
    if num_continents == 0:
        print("No data found with valid continents")
        return

    # Get all unique categories and sort by total counts
    all_categories = set()
    for counts_dict in continent_counts.values():
        all_categories.update(counts_dict.keys())
    all_counts = sorted(list(all_categories))

    # Sort continents by total count (descending)
    continent_totals = [(cont, sum(counts_dict.values()))
                        for cont, counts_dict in continent_counts.items()]
    continents = [cont for cont, total in sorted(continent_totals, key=lambda x: x[1], reverse=False)]

    # Create matrix for stacked bar chart
    category_matrix = np.zeros((len(continents), len(all_categories)))

    for i, continent in enumerate(continents):
        for j, count in enumerate(all_categories):
            category_matrix[i, j] = continent_counts[continent][count]


# Convert to DataFrame for plotting
count_df = pd.DataFrame(continent_counts).T.fillna(0)
# Define custom colors
color_map = {
        'Environmental': '#1993d3',
        'Social': '#d9570f',
        'Economic': '#7b6fbf',
        'Infrastructural': '#8e9c41',
        'Institutional': '#cf4f9d'
}

colors = [color_map.get(category, '#808080') for category in all_categories]  # gray for unknown categories
 # Create the plot
#fig, ax = plt.subplots(figsize=(12, 8))

print(count_df)

# Plot the stacked bar chart
ax = count_df.T.plot(
    kind='pie',
    subplots=True,
    figsize=(10, 6),
    colormap='tab20',
    layout=(2, 3),
    labels=None,        # no labels on wedges
    autopct=None,        # also disables percentage labels
    legend=False
)
axes = ax.ravel()

# Remove y/x axis ticks and labels for all subplots
for a in axes:
    a.set_ylabel("")         # remove y label (the “Problem” text)
    a.set_xlabel("")         # remove x label if any
    a.set_xticks([])
    a.set_yticks([])
# Build a single legend from the first axes' patches
handles, labels = axes[0].get_legend_handles_labels()
fig = axes[1].get_figure()
fig.legend(
    handles,
    labels,
    loc="lower center",      # bottom of the figure (x‑axis side)
    ncol=len(labels)         # spread horizontally
)
#plt.title('Distribution of Urban Problem Types by Continent')
#plt.xlabel('Continent')
#plt.ylabel('Number of Publications')
#plt.legend(title='Problem Type', bbox_to_anchor=(1.05, 1), loc='upper left')
#plt.tight_layout()

plt.savefig("urban problem stacked bar.svg", bbox_inches='tight')

plt.show()
