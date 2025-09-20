import country_converter as coco
import re

cc = coco.CountryConverter()

continents = {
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
    items = [item.strip() for item in line_no_parens.split(',')]

    return [name for name in items if name and name not in continents]


def process_line(line):
    country_names = clean_and_split_line(line)
    iso_names = []

    for name in country_names:
        iso = cc.convert(names=name, to='ISO3')
        if iso != 'not found':
            iso_names.append(iso)

    return ','.join(iso_names)


def convert_file(input_path, output_path):
    with open(input_path, 'r', encoding='utf-8') as infile, \
            open(output_path, 'w', encoding='utf-8') as outfile:
        for line in infile:
            iso_line = process_line(line)
            outfile.write(iso_line + '\n')


if __name__ == "__main__":
    input_file = 'input_countries.txt'
    output_file = 'output_iso3.txt'
    convert_file(input_file, output_file)
    print(f"Conversion complete. Output saved to: {output_file}")
