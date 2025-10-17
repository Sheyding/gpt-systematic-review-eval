#!/usr/bin/env python3
import pandas as pd
import urllib.request
from pathlib import Path

URL = "https://download.geonames.org/export/dump/countryInfo.txt"
OUT = "countries_iso3.csv"

print("[*] Downloading GeoNames countryInfo.txt …")
data = urllib.request.urlopen(URL).read().decode("utf-8").splitlines()

rows = []
for line in data:
    if not line.strip() or line.startswith("#"):
        continue
    parts = line.split("\t")
    rows.append(parts)

df = pd.DataFrame(rows)
df = df.rename(columns={
    0: "ISO2",
    1: "ISO3",
    4: "country_name",
    6: "area_km2",
    7: "population",
    8: "continent"
})

df = df[["country_name", "ISO2", "ISO3", "continent", "population"]]
df = df.sort_values("country_name").reset_index(drop=True)

df.to_csv(OUT, index=False, encoding="utf-8")
print(f"[✓] Wrote {OUT} with {len(df):,} countries")
