# Generated from: PopulationP2.ipynb
# Converted at: 2026-04-06T15:30:05.862Z
# Next step (optional): refactor into modules & generate tests with RunCell
# Quick start: pip install runcell

!pip install pandas matplotlib



import pandas as pd
import matplotlib.pyplot as plt

# Load CSV file
df = pd.read_csv('Population.csv')  # Replace with your actual filename

# Define the exact category order
categories = ['<1 million', '1-5 million', '5-10 million', '>10 million']

# Count the occurrences of each category
counts = df['Population'].value_counts().reindex(categories, fill_value=0)

# Plot horizontal bar chart
plt.figure(figsize=(8, 6))
plt.barh(categories, counts[categories], color=["#a8dadc","#f6eac2","#b8e0d2","#f4c2c2"])
#plt.xlabel('Number of Publication')
#plt.title('Population Category Counts')
plt.tight_layout()
plt.savefig("population_publication.svg", bbox_inches='tight')
plt.show()


import pandas as pd
import matplotlib.pyplot as plt
import re

# Load CSV
df = pd.read_csv("Population.csv")
categories = ['<1 million', '1–5 million', '5–10 million', '>10 million']

# Flatten all rows into one big string list
all_text = " ".join(df['Population'].astype(str).tolist())

# Create regex patterns for each category
# Note: we handle both "1–5" (en dash) and "1-5" (hyphen) variations
patterns = {
    '<1 million': r"<1 million|\(<1 million\)",
    '1–5 million': r"1[–-]5 million",
    '5–10 million': r"5[–-]10 million",
    '>10 million': r">10 million"
}

# Count occurrences
counts = {}
for cat, pat in patterns.items():
    counts[cat] = len(re.findall(pat, all_text))
 # Plot horizontal bar chart
plt.figure(figsize=(8, 6))
plt.barh(categories, counts[categories], color=["#a8dadc","#f6eac2","#b8e0d2","#f4c2c2"])
#plt.xlabel('Number of Publication')
#plt.title('Population Category Counts')
plt.tight_layout()
plt.savefig("population_publication.svg", bbox_inches='tight')
plt.show()

# Plot
plt.bar(counts.keys(), counts.values())
plt.xlabel("Category")
plt.ylabel("Number of occurrences")
plt.title("City Population Category Counts")
plt.show()

import pandas as pd
import matplotlib.pyplot as plt
import re

def plot_case_study_city_populations(ax):
    # Load CSV
    df = pd.read_csv("Population.csv")
    categories = ['<1 million', '1–5 million', '5–10 million', '>10 million']
    
    # Flatten all rows into one big string list
    all_text = " ".join(df['Population'].astype(str).tolist())
    
    # Create regex patterns for each category
    # Note: we handle both "1–5" (en dash) and "1-5" (hyphen) variations
    patterns = {
        '<1 million': r"<1 million|\(<1 million\)",
        '1–5 million': r"1[–-]5 million",
        '5–10 million': r"5[–-]10 million",
        '>10 million': r">10 million"
    }
    
    # Count occurrences
    counts = {}
    for cat, pat in patterns.items():
        counts[cat] = len(re.findall(pat, all_text))
        
    # Plot horizontal bar chart
    ax.barh(counts.keys(), counts.values(), color=["#9fadcd"])

    #ax.set_ylabel("Category")
    ax.set_xlabel("Number of occurrences")
    #ax.set_title("City Population Category Counts")


# Plot
fig = plt.figure(figsize=(10, 6))
ax = fig.subplots()

plot_case_study_city_populations(ax)

plt.tight_layout()
plt.savefig("population_publication.svg", bbox_inches='tight')
plt.show()