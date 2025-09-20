import pandas as pd
import country_converter as coco
import matplotlib.pyplot as plt
import re
from collections import defaultdict

cc = coco.CountryConverter()
pd.set_option('display.min_rows', 100)
pd.set_option('display.max_rows', 100)

CONTINENTS = {
    "Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica",
    "Central America", "Middle East"
}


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


def determine_continents(value):
    country_names = clean_and_split_line(value)
    continent_names = []

    for country in country_names:
        continent = cc.convert(names=country, to='continent_7')
        if continent != 'not found':
            continent_names.append(continent)

    # remove duplicates
    continent_names = list(set(continent_names))
    if len(continent_names) == 0:
        return None

    return ','.join(continent_names)


def determine_category(text):
    """
    Categorize a text string based on keyword matching (case-insensitive).
    Returns a comma-separated list of matching categories, or None if no matches found.
    """
    if pd.isna(text) or not isinstance(text, str):
        return None

    # define categories
    categories = {
        "flood": ["flood"],
        "drought": ["drought"],
    }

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
    if len(matched_categories) == 2: return "both"
    raise Exception("wtf?")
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


if __name__ == "__main__":
    print("## reading data")
    df = pd.read_csv('export.csv')
    print("## doing the math")
    df['Continents'] = df['Geographic Locations'].apply(determine_continents)
    # print(df[['Geographic Locations', 'Continents']])
    # print("rows with missing continent(s):")
    # print(df[df['Continents'].isnull()])

    df['Natural Hazard Category'] = df['Natural Hazards'].apply(determine_category)
    # print(df[df['Natural Hazard Category'].isnull()][['Natural Hazards', 'Natural Hazard Category']])
    print(df[['Natural Hazards', 'Natural Hazard Category']])

    plot_natural_hazards_by_continent(df)

    print("## done")
