from collections import Counter

def count_iso3_from_file(input_path, output_path):
    iso3_counter = Counter()

    with open(input_path, 'r', encoding='utf-8') as infile:
        for line in infile:
            codes = [code.strip() for code in line.strip().split(',') if code.strip()]
            iso3_counter.update(codes)

    # Write results
    with open(output_path, 'w', encoding='utf-8') as outfile:
        outfile.write("ISO3,count\n")
        for iso3, count in iso3_counter.most_common():
            outfile.write(f"{iso3},{count}\n")

    print(f"Country counts written to: {output_path}")

# Example usage
if __name__ == "__main__":
    count_iso3_from_file('output_iso3.txt', 'country_counts.csv')

