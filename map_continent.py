import pandas as pd
import country_converter as coco
import matplotlib.pyplot as plt
import re
import numpy as np
from collections import defaultdict

cc = coco.CountryConverter()
pd.set_option('display.min_rows', 100)
pd.set_option('display.max_rows', 100)

CONTINENTS = {
    "Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica",
    "Central America", "Middle East"
}

# define categories
CATEGORIES_NATURAL_HAZARDS = {
    "flood": ["flood"],
    "drought": ["drought"],
}

CATEGORIES_URBAN_PROBLEMS = {
    "Environmental": [
        "urban heat island", "air pollution", "particulate", "smog",
        "loss of green space", "vegetation loss", "deforestation",
        "wetland loss", "riparian removal", "blue-green space shrinkage",
        "biodiversity loss", "urban runoff pollution", "stormwater pollution",
        "non-point source", "eutrophication", "industrial effluent",
        "sewage discharge", "nutrient loads", "heavy metals", "oil/chemicals",
        "microplastics", "salinization", "salt accumulation",
        "land subsidence", "sea level rise", "coastal erosion",
        "tidal backwater", "low-lying topography", "floodplain",
        "water scarcity", "drought", "groundwater depletion",
        "aquifer over-extraction", "reduced recharge",
        "channelization", "river artificialization",
        "hydromorphological degradation", "culverting", "stream burial",
        "erosion", "sedimentation", "impervious surfaces",
        "sealed surfaces", "surface sealing", "reduced infiltration",
        "runoff increase", "low-permeability", "compacted soil"
    ],

    "Social": [
        "informal settlements", "slums", "squatting", "illegal housing",
        "semi-underground housing", "overcrowding", "hazard-prone areas",
        "basement apartments", "inequality", "poverty", "marginalization",
        "socioeconomic vulnerability", "housing shortage", "gentrification",
        "tourism pressure", "lack of public awareness", "low risk awareness",
        "public complacency", "over-irrigation", "inequitable distribution",
        "limited service access", "unreliable supply", "intermittent supply",
        "tenure insecurity", "unclear land tenure", "public health",
        "high population density"
    ],

    "Institutional": [
        "fragmented governance", "institutional fragmentation", "siloed",
        "lack of coordination", "cross-sectoral", "inter-agency",
        "jurisdictional conflicts", "centralized governance", "top-down",
        "weak institutions", "poor urban planning", "weak enforcement",
        "regulatory gaps", "outdated building codes", "restrictive regulatory framework",
        "planning lock-in", "path dependence", "limited capacity", "skills gap",
        "lack of data", "limited monitoring", "information gaps",
        "risk communication", "low public engagement", "corruption",
        "clientelism", "mismanagement", "bureaucratic inertia",
        "institutional inertia", "over-allocated water rights",
        "fragmented water rights", "allocation conflicts",
        "tariff structure", "low tariffs", "cost-recovery policy", "pricing reform"
    ],

    "Economic": [
        "funding constraints", "budget constraints", "limited resources",
        "underinvestment", "high costs", "rising infrastructure costs",
        "affordability", "rate design", "revenue instability",
        "non-revenue water", "nrw", "leakage losses", "physical losses",
        "inefficient distribution", "evaporation losses", "high water demand",
        "industrial demand", "tourism demand", "commercial runoff",
        "high land values", "land scarcity", "development pressure", "nimby",
        "high energy consumption", "operating costs", "maintenance backlogs"
    ],

    "Infrastructural": [
        "inadequate drainage", "insufficient drainage capacity",
        "undersized pipes", "obsolete drainage", "grey infrastructure rigidity",
        "ms4", "gullies", "catch basins", "blocked inlets", "clogged drains",
        "siltation", "drainage bottlenecks", "lack of outlets",
        "combined sewer system", "cso", "combined sewer overflow",
        "sewer surcharge", "insufficient sewer capacity", "illegal connections",
        "infiltration/inflow", "sanitation deficits", "untreated wastewater",
        "aging infrastructure", "aging pipes", "leakage", "pipe bursts",
        "meter inaccuracies", "intermittent supply", "low storage",
        "pump failures", "pressure deficiency", "degraded infrastructure",
        "legacy infrastructure", "poor maintenance", "low design standards",
        "structural failure", "malfunctioning pumps", "malfunctioning gates",
        "culverts", "buried streams", "hard-engineered channels", "quay walls",
        "bulkheads", "limited space for infrastructure", "narrow streets",
        "congested underground utilities", "limited right-of-way",
        "retrofit constraints", "low adoption of suds",
        "lack of green infrastructure", "limited detention/retention",
        "limited infiltration facilities", "poor o&m", "lack of maintenance",
        "defective valves", "faulty pumps", "overflow pollution",
        "warning system gaps", "power outages affecting water"
    ],
}

# optional tie-breaker if multiple categories match
CATEGORY_PRIORITY = [
    "Infrastructural", "Institutional", "Environmental", "Social", "Economic"
]




def clean_and_split_line(line):
    """
    Remove all parentheses and their content first,
    then split by commas and clean.
    """
    # Remove all parentheses and their content
    line_no_parens = re.sub(r"\(.*?\)", "", line)

    # Now split by commas and clean each name
    items = [item.strip() for item in re.split('[,;]', line_no_parens)]

    # drop continents that the LLM put in there
    return [name for name in items if name and name not in CONTINENTS]


def determine_geo_stuff(value, to):
    country_names = clean_and_split_line(value)
    results = []

    for country in country_names:
        continent = cc.convert(names=country, to=to)
        if continent != 'not found':
            results.append(continent)

    # remove duplicates
    results = list(set(results))
    if len(results) == 0:
        return None

    return ','.join(results)


def determine_category(text, categories):
    """
    Categorize a text string based on keyword matching (case-insensitive).
    Returns a comma-separated list of matching categories, or None if no matches found.
    """
    if pd.isna(text) or not isinstance(text, str):
        return None

    # case-insensitive search
    search_text = text.lower()
    matched_categories = []

    # Check each category
    for category, keywords in categories.items():
        # Check if any keyword in the category matches
        for keyword in keywords:
            if keyword.lower() in search_text:
                matched_categories.append(category)
                break  # Found a match for this category, move to the next category

    if len(matched_categories) == 0: return None
    if len(matched_categories) == 1: return matched_categories[0]
    # if len(matched_categories) == 2: return "both"
    # raise Exception("wtf?")
    # Return a comma-separated list or None if no matches
    return ','.join(matched_categories) if matched_categories else None


def plot_natural_hazards_by_continent(df: pd.DataFrame):
    """
    Create separate horizontal bar plots for natural hazards distribution by continent.
    Handles comma-separated continent values by counting each continent separately.
    """

    # Dictionary to store hazard counts per continent
    continent_hazards = defaultdict(lambda: defaultdict(int))

    # Process each row
    for idx, row in df.iterrows():
        continents_str = row['Continents']
        hazards = row['Natural Hazard Category']

        # Skip rows with missing data
        if pd.isna(continents_str) or pd.isna(hazards):
            continue

        # Split continents by comma and clean
        continents = [cont.strip() for cont in str(continents_str).split(',')]

        # Count this hazard for each continent
        for continent in continents:
            if continent:  # Skip empty strings
                continent_hazards[continent][hazards] += 1

    # Create subplots - calculate grid dimensions
    num_continents = len(continent_hazards)
    if num_continents == 0:
        print("No data found with valid continents and hazards")
        return

    cols = 2
    rows = (num_continents + cols - 1) // cols

    fig, axes = plt.subplots(rows, cols, figsize=(15, 4 * rows))
    if rows == 1:
        axes = [axes] if cols == 1 else axes
    else:
        axes = axes.flatten()

    # Plot each continent
    for i, (continent, hazards_dict) in enumerate(sorted(continent_hazards.items())):
        if i >= len(axes):
            break

        ax = axes[i]

        # Get hazard counts for this continent, sorted by count
        hazard_counts = dict(sorted(hazards_dict.items(), key=lambda x: x[1], reverse=True))

        # Create horizontal bar plot
        y_pos = range(len(hazard_counts))
        bars = ax.barh(y_pos, list(hazard_counts.values()),
                       color='skyblue', edgecolor='navy', alpha=0.7)

        # Customize subplot
        ax.set_title(f'{continent}', fontsize=14, fontweight='bold')
        ax.set_xlabel('Number of Rows', fontsize=10)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(list(hazard_counts.keys()))
        ax.grid(axis='x', alpha=0.3, linestyle='--')

        # Add value labels
        for bar, value in zip(bars, hazard_counts.values()):
            ax.text(bar.get_width() + 0.1, bar.get_y() + bar.get_height() / 2,
                    str(value), ha='left', va='center', fontweight='bold', fontsize=9)

    # Hide unused subplots
    for i in range(num_continents, len(axes)):
        axes[i].set_visible(False)

    plt.suptitle('Natural Hazards Distribution by Continent', fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.show()

    # Print summary
    print(f"\nSummary by Continent:")
    for continent, hazards_dict in sorted(continent_hazards.items()):
        total_rows = sum(hazards_dict.values())
        most_common = max(hazards_dict.items(), key=lambda x: x[1])
        print(f"{continent}: {total_rows} total rows, most common hazard: '{most_common[0]}' ({most_common[1]} rows)")


def plot_natural_hazards_by_continent_stacked(df: pd.DataFrame):
    """
    Create a horizontal stacked bar plot showing natural hazards distribution by continent.
    Each bar represents one continent with hazard categories as stacked segments.
    """

    # Dictionary to store hazard counts per continent
    continent_hazards = defaultdict(lambda: defaultdict(int))

    # Process each row
    for idx, row in df.iterrows():
        continents_str = row['Continents']
        hazards = row['Natural Hazard Category']

        # Skip rows with missing data
        if pd.isna(continents_str) or pd.isna(hazards):
            continue

        # Split continents by comma and clean
        continents = [cont.strip() for cont in str(continents_str).split(',')]

        # Count this hazard for each continent
        for continent in continents:
            if continent:  # Skip empty strings
                continent_hazards[continent][hazards] += 1

    if len(continent_hazards) == 0:
        print("No data found with valid continents and hazards")
        return

    # Get all unique hazard categories and sort by total counts
    all_hazards = set()
    for hazards_dict in continent_hazards.values():
        all_hazards.update(hazards_dict.keys())
    all_hazards = sorted(list(all_hazards))

    # Sort continents by total count (descending)
    continent_totals = [(cont, sum(hazards_dict.values()))
                        for cont, hazards_dict in continent_hazards.items()]
    continents = [cont for cont, total in sorted(continent_totals, key=lambda x: x[1], reverse=False)]

    # Create matrix for stacked bar chart
    hazard_matrix = np.zeros((len(continents), len(all_hazards)))

    for i, continent in enumerate(continents):
        for j, hazard in enumerate(all_hazards):
            hazard_matrix[i, j] = continent_hazards[continent][hazard]

    # Define custom colors
    color_map = {
        'flood': '#0000FF',
        'drought': '#FF0000',
        'both': '#00FF00'
    }
    colors = [color_map.get(hazard, '#808080') for hazard in all_hazards]  # gray for unknown categories

    # Create the plot
    fig, ax = plt.subplots(figsize=(12, 8))

    # Create stacked horizontal bars
    left = np.zeros(len(continents))
    bars = []

    for j, hazard in enumerate(all_hazards):
        bars.append(ax.barh(continents, hazard_matrix[:, j], left=left,
                            color=colors[j], label=hazard, alpha=0.8))
        left += hazard_matrix[:, j]

    # Customize the plot
    ax.set_title('Natural Hazards Distribution by Continent (Stacked)',
                 fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel('Number of Rows', fontsize=12, fontweight='bold')
    ax.set_ylabel('Continent', fontsize=12, fontweight='bold')
    ax.grid(axis='x', alpha=0.3, linestyle='--')

    # Add legend
    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

    # Add total counts on the end of bars
    for i, continent in enumerate(continents):
        total = hazard_matrix[i, :].sum()
        ax.text(total + 0.5, i, f'{int(total)}',
                va='center', ha='left', fontweight='bold')

    plt.tight_layout()
    plt.show()

    # Print summary
    print(f"\nSummary by Continent (sorted by total count):")
    for continent in continents:
        total_rows = sum(continent_hazards[continent].values())
        most_common = max(continent_hazards[continent].items(), key=lambda x: x[1])
        print(f"{continent}: {total_rows} total rows, most common hazard: '{most_common[0]}' ({most_common[1]} rows)")


if __name__ == "__main__":
    print("## reading data")
    df = pd.read_csv('export.csv')
    print("## doing the math")
    df['ISO3 country'] = df['Geographic Locations'].apply(lambda value: determine_geo_stuff(value, 'ISO3'))
    df['Continents'] = df['Geographic Locations'].apply(lambda value: determine_geo_stuff(value, 'continent_7'))
    df['Natural Hazard Category'] = df['Natural Hazards'].apply(lambda value: determine_category(value, CATEGORIES_NATURAL_HAZARDS))
    df['Urban Problem Categories'] = df['Urban Problems'].apply(lambda value: determine_category(value, CATEGORIES_URBAN_PROBLEMS))

    # print some columns
    # print(df[['Geographic Locations', 'Continents', 'ISO3 country']])
    print(df[['Urban Problems', 'Urban Problem Categories']])

    # print("rows with missing continent(s):")
    # print(df[df['Continents'].isnull()])

    # print(df[df['Natural Hazard Category'].isnull()][['Natural Hazards', 'Natural Hazard Category']])
    # print(df[['Natural Hazards', 'Natural Hazard Category']])

    # plot_natural_hazards_by_continent(df)
    # plot_natural_hazards_by_continent_stacked(df)

    print("## done")
