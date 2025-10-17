#!/usr/bin/env python3
import csv
import io
import os
import sys
import time
import zipfile
from pathlib import Path
from typing import Dict, List, Tuple

try:
    import pandas as pd
except Exception as e:
    print("This script requires pandas. Install it with: pip install pandas")
    sys.exit(1)

import urllib.request

GEONAMES_BASE = "https://download.geonames.org/export/dump/"
CITIES_FILE = "cities1000.zip"          # all places with population >= 1000
COUNTRYINFO_FILE = "countryInfo.txt"    # country codes and names
POP_THRESHOLD = 100_000

OUT_MASTER = "cities_over_100k_by_country.csv"
OUT_DIR = Path("by_country")

# Columns per https://download.geonames.org/export/dump/readme.txt
CITIES_COLS = [
    "geonameid","name","asciiname","alternatenames","latitude","longitude",
    "feature class","feature code","country code","cc2","admin1 code","admin2 code",
    "admin3 code","admin4 code","population","elevation","dem","timezone","modification date"
]

def download(url: str, dest: Path, desc: str) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        print(f"[skip] {desc} already present: {dest}")
        return dest
    print(f"[dl] {desc} from {url}")
    with urllib.request.urlopen(url) as r:
        data = r.read()
    dest.write_bytes(data)
    print(f"[ok] Saved {desc} to {dest} ({dest.stat().st_size:,} bytes)")
    return dest

def load_countryinfo(path: Path) -> pd.DataFrame:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip() or line.startswith("#"):
                continue
            parts = line.rstrip("\n").split("\t")
            rows.append(parts)
    df = pd.DataFrame(rows)
    if df.empty:
        raise RuntimeError("countryInfo.txt parsed to empty DataFrame")
    # Map known positions to named columns (see GeoNames readme)
    df = df.rename(columns={
        0:"ISO2", 1:"ISO3", 4:"country_name", 5:"capital",
        6:"area_km2", 7:"country_population", 8:"continent"
    })
    keep = ["ISO2","ISO3","country_name","capital","area_km2","country_population","continent"]
    df = df[keep]
    return df

def load_cities_from_zip(path: Path) -> pd.DataFrame:
    with zipfile.ZipFile(path, "r") as zf:
        inner = path.stem  # "cities1000"
        if inner not in zf.namelist():
            inner = zf.namelist()[0]
        with zf.open(inner) as f:
            df = pd.read_csv(
                f, sep="\t", header=None, names=CITIES_COLS,
                dtype=str, quoting=csv.QUOTE_NONE, na_filter=False
            )
    # Convert numerics
    for col in ["latitude","longitude","population"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df

def clean_and_filter(df_cities: pd.DataFrame, df_countries: pd.DataFrame) -> pd.DataFrame:
    df = df_cities.copy()

    # --- Rename columns up front so downstream code uses consistent keys ---
    df = df.rename(columns={
        "asciiname":"city_ascii",
        "admin1 code":"admin1_code",
        "country code":"country_code",
        "geonameid":"geoname_id"
    })

    # Filter to populated places (feature class 'P') and population threshold
    df = df[df["feature class"] == "P"].copy()
    df = df[df["population"] >= POP_THRESHOLD].copy()

    df_c = df_countries.rename(columns={"ISO2":"country_code","country_name":"country"})
    df = df.merge(df_c[["country_code","ISO3","country"]], on="country_code", how="left")

    # Select and order columns (add ISO3)
    keep = ["country","country_code","ISO3","name","city_ascii","admin1_code","latitude","longitude","population","geoname_id"]
    df = df[keep]

    # Deduplicate near-duplicates: prefer highest population per (country_code, city_ascii)
    df = df.sort_values(["country_code","city_ascii","population"], ascending=[True,True,False])
    df = df.drop_duplicates(subset=["country_code","city_ascii"], keep="first")

    # Sort nicely
    df = df.sort_values(["country","population"], ascending=[True,False]).reset_index(drop=True)
    return df

def write_outputs(df: pd.DataFrame):
    # Master
    df.to_csv(OUT_MASTER, index=False, encoding="utf-8")
    print(f"[ok] Wrote {OUT_MASTER} with {len(df):,} rows")

    # Per-country
    # OUT_DIR.mkdir(parents=True, exist_ok=True)
    # for cc, dfg in df.groupby("country_code", sort=True):
    #     safe_cc = cc if isinstance(cc, str) and cc else "XX"
    #     out_path = OUT_DIR / f"{safe_cc}.csv"
    #     dfg.to_csv(out_path, index=False, encoding="utf-8")
    # print(f"[ok] Wrote {len(df['country_code'].unique()):,} per-country files to {OUT_DIR}/")

def main():
    print("[*] Building worldwide list of cities with population >= 100,000 using GeoNames…")
    data_dir = Path("data")
    cities_zip = download(GEONAMES_BASE + CITIES_FILE, data_dir / CITIES_FILE, "GeoNames cities1000")
    countryinfo = download(GEONAMES_BASE + COUNTRYINFO_FILE, data_dir / COUNTRYINFO_FILE, "GeoNames countryInfo")

    df_countries = load_countryinfo(countryinfo)
    df_cities = load_cities_from_zip(cities_zip)
    print(f"[i] Loaded {len(df_cities):,} city/place rows from GeoNames")

    # sanity check for expected columns
    expected_cols = {"feature class","population","country code","asciiname","admin1 code","geonameid","name","latitude","longitude"}
    missing = expected_cols - set(df_cities.columns)
    if missing:
        raise RuntimeError(f"Unexpected schema from GeoNames. Missing columns: {missing}")

    df = clean_and_filter(df_cities, df_countries)
    print(f"[i] Filtered to {len(df):,} cities at or above {POP_THRESHOLD:,} population in {df['country_code'].nunique()} countries/territories")

    write_outputs(df)
    print("[✓] Done. Files are ready:")
    print(f"    - {OUT_MASTER}")
    print(f"    - {OUT_DIR}/<ISO2>.csv (e.g., {OUT_DIR}/US.csv)")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"[error] {e}")
        sys.exit(2)
