import country_converter as coco
import re

# Initialize converter
cc = coco.CountryConverter()

# List of continent names to ignore
continents = {
    "Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica",
    "Central America", "Middle East"
}

def clean_country_name(name):
    """
    Remove content in parentheses and strip whitespace.
    Example: 'France (Europe)' -> 'France'
    """
    name = re.sub(r"\s*\(.*?\)", "", name).strip()
    return name

def process_line(line):
    """
    Convert one line of comma-separated country names to ISO3 codes.
    """
    raw_names = line.strip().split(',')
    cleaned_names = []

    for name in raw_names:
        cleaned = clean_country_name(name)
        if cleaned in continents or not cleaned:
            print(f"ignoring: {cleaned}")
            continue
        iso = cc.convert(names=cleaned, to='ISO3')
        if iso != 'not found':
            cleaned_names.append(iso)

    return ','.join(cleaned_names)

def convert_file(input_path, output_path):
    """
    Process the entire file.
    """
    with open(input_path, 'r', encoding='utf-8') as infile, \
         open(output_path, 'w', encoding='utf-8') as outfile:
        for line in infile:
            iso_line = process_line(line)
            print(f"iso_line: {iso_line}")
            outfile.write(iso_line + '\n')

# Example usage:
if __name__ == "__main__":
    input_file = 'input_countries.txt'
    output_file = 'output_iso3.txt'
    convert_file(input_file, output_file)
    print(f"Conversion complete. Output saved to: {output_file}")

