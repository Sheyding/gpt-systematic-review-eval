# Cell 1: Imports and configuration
import pandas as pd
import json
from wordcloud import WordCloud
import matplotlib.pyplot as plt
from collections import Counter

# Show plots inline (Jupyter)
%matplotlib inline

# File and column configuration
csv_path = "export.csv"
json_column = "Urban Problems"

# Define the five categories you care about
categories = ["social", "economic", "infrastructural", "institutional", "environmental"]

# Define colors for each category (you can change these)
# You can use any valid matplotlib color name or hex code
category_colors = {
    "social": "#1f77b4",           # blue
    "economic": "#ff7f0e",         # orange
    "infrastructural": "#2ca02c",  # green
    "institutional": "#d62728",    # red
    "environmental": "#9467bd"     # purple
}

# Cell 2: Helper functions

def load_data(csv_path, json_column):
    df = pd.read_csv(csv_path)
    if json_column not in df.columns:
        raise ValueError(f"Column '{json_column}' not found in CSV.")
    return df

def parse_json_cell(cell):
    """
    Safely parse a JSON cell. Returns a dict or {} on failure.
    Accepts dict (already parsed) or string with JSON.
    """
    if isinstance(cell, dict):
        return cell
    if isinstance(cell, str):
        cell = cell.strip()
        if not cell:
            return {}
        try:
            return json.loads(cell)
        except json.JSONDecodeError:
            # Optionally: print or log problematic cell
            return {}
    return {}

def collect_texts_by_category(df, json_column, categories):
    """
    For each category, concatenate all text entries into a large string.
    Assumes each JSON cell has keys corresponding to categories.
    Values can be strings, lists of strings, or nested.
    """
    category_texts = {cat: [] for cat in categories}

    for _, row in df.iterrows():
        cell = row[json_column]
        parsed = parse_json_cell(cell)
        if not isinstance(parsed, dict):
            continue

        for cat in categories:
            if cat not in parsed:
                continue
            value = parsed[cat]
            # Normalize to a list of strings
            if isinstance(value, str):
                category_texts[cat].append(value)
            elif isinstance(value, (list, tuple)):
                for v in value:
                    if isinstance(v, str):
                        category_texts[cat].append(v)
            # ignore other types silently

    # Join list of strings into one big text per category
    category_texts_joined = {cat: " ".join(texts) for cat, texts in category_texts.items()}
    return category_texts_joined

def make_single_color_func(color):
    """
    Return a color function that always returns the given color.
    Useful for giving a word cloud a uniform color tone.
    """
    def color_func(*args, **kwargs):
        return color
    return color_func

def generate_wordcloud(text, color, width=800, height=400, max_words=200):
    """
    Generate a WordCloud object from text with a single dominant color.
    """
    if not text.strip():
        return None

    wc = WordCloud(
        width=width,
        height=height,
        background_color="white",
        max_words=max_words,
        colormap=None  # we will use a custom color function
    ).generate(text)

    wc.recolor(color_func=make_single_color_func(color))
    return wc

def plot_wordclouds(category_texts, category_colors):
    """
    Plot one word cloud per category in a grid.
    """
    # Filter out categories with empty text
    non_empty = {cat: txt for cat, txt in category_texts.items() if txt.strip()}
    if not non_empty:
        print("No text found for any category.")
        return

    n = len(non_empty)
    cols = 2
    rows = (n + cols - 1) // cols

    plt.figure(figsize=(12, 5 * rows))

    for i, (cat, text) in enumerate(sorted(non_empty.items()), start=1):
        color = category_colors.get(cat, "black")
        wc = generate_wordcloud(text, color=color)
        if wc is None:
            continue

        ax = plt.subplot(rows, cols, i)
        ax.imshow(wc, interpolation="bilinear")
        ax.set_title(cat.capitalize())
        ax.axis("off")

    plt.tight_layout()
    plt.show()

# Cell 3: Run the pipeline

# 1. Load data
df = load_data(csv_path, json_column)

# 2. Collect texts for each category
category_texts = collect_texts_by_category(df, json_column, categories)

# Optional: quick check of how many words per category
for cat, txt in category_texts.items():
    word_count = len(txt.split())
    print(f"{cat}: {word_count} words")

# 3. Plot the word clouds
plot_wordclouds(category_texts, category_colors)
