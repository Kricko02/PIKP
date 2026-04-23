
import pandas as pd
import os
import re
import json
import urllib.request

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

def fetch_worldbank_gdp() -> dict:
    url = ("https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.CD"
           "?format=json&per_page=300&mrv=1")
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            data = json.loads(r.read())[1]
        return {
            row["country"]["id"]: row["value"]
            for row in data
            if row.get("value") is not None
        }
    except Exception as e:
        print(f"  [OPOZORILO] World Bank API nedosegljiv ({e}). GDP vrednosti bodo None.")
        return {}

print("[1/4] Prenašam GDP podatke iz World Bank API ...")
gdp_map = fetch_worldbank_gdp()
print(f"  Pridobljeno {len(gdp_map)} držav.")

print("[2/4] Nalagam worldcities.csv ...")
cities_df = pd.read_csv(os.path.join(BASE, "worldcities.csv"),
                        usecols=["city_ascii", "country", "iso2", "admin_name", "population"],
                        dtype=str)
cities_df["population"] = pd.to_numeric(cities_df["population"], errors="coerce")

def classify_settlement(pop):
    if pd.isna(pop):    return "Unknown"
    if pop >= 300_000:  return "Urban"
    if pop >= 100_000:  return "Suburban"
    return "Rural"

cities_df["tip_naselja"] = cities_df["population"].apply(classify_settlement)

cities_lookup = {}
for _, row in cities_df.iterrows():
    key = (str(row["city_ascii"]).upper().strip(), str(row["iso2"]).upper().strip())
    cities_lookup[key] = (row["tip_naselja"], row["admin_name"])

cities_by_name = {}
for _, row in cities_df.iterrows():
    name = str(row["city_ascii"]).upper().strip()
    if name not in cities_by_name:
        cities_by_name[name] = (row["tip_naselja"], row["admin_name"], row["iso2"])


country_to_iso2 = dict(zip(
    cities_df["country"].str.strip().str.upper(),
    cities_df["iso2"].str.strip().str.upper()
))

records = []

def add_record(drzava, regija, mesto, iso2, dataset):
    """Doda zapis z gdp in tip_naselja."""
    tip  = "Unknown"
    gdp  = None
    reg  = regija if regija else None

    if mesto:
        key1 = (str(mesto).upper().strip(), str(iso2).upper().strip() if iso2 else "")
        if key1 in cities_lookup:
            tip, wc_reg = cities_lookup[key1]
            if not reg:
                reg = wc_reg
        elif str(mesto).upper().strip() in cities_by_name:
            tip, wc_reg, _ = cities_by_name[str(mesto).upper().strip()]
            if not reg:
                reg = wc_reg

    if iso2 and str(iso2).upper() in gdp_map:
        gdp = round(gdp_map[str(iso2).upper()], 2)
    else:
        iso2_guess = country_to_iso2.get(str(drzava).upper().strip())
        if iso2_guess and iso2_guess in gdp_map:
            gdp = round(gdp_map[iso2_guess], 2)

    records.append({
        "drzava":      drzava,
        "regija":      reg,
        "tip_naselja": tip,
        "gdp_vrednost": gdp,
        "dataset":     dataset
    })

print("[3/4] Nalagam Amazon Sale Report.csv ...")
amazon = pd.read_csv(os.path.join(BASE, "Amazon Sale Report.csv"),
                     usecols=["ship-city", "ship-state", "ship-country"],
                     dtype=str)
amazon = amazon.dropna(subset=["ship-city"])
amazon["ship-city"]  = amazon["ship-city"].str.strip().str.title()
amazon["ship-state"] = amazon["ship-state"].str.strip().str.title()
amazon_uniq = amazon.drop_duplicates(subset=["ship-city", "ship-state"])

for _, row in amazon_uniq.iterrows():
    add_record(
        drzava  = "India",
        regija  = row["ship-state"],
        mesto   = row["ship-city"],
        iso2    = "IN",
        dataset = "Amazon Sale Report"
    )

print("[4/4] Nalagam online_retail.csv ...")
retail = pd.read_csv(os.path.join(BASE, "online_retail.csv"),
                     usecols=["Country"], dtype=str)
retail = retail.dropna(subset=["Country"])
retail_uniq = retail["Country"].str.strip().unique()

for country in retail_uniq:
    iso2 = country_to_iso2.get(country.upper())
    add_record(
        drzava  = country,
        regija  = None,
        mesto   = None,
        iso2    = iso2,
        dataset = "Online Retail"
    )

print("  Nalagam diversified_ecommerce_dataset.csv ...")
div = pd.read_csv(os.path.join(BASE, "diversified_ecommerce_dataset.csv"),
                  usecols=["Customer Location"], dtype=str)
div = div.dropna(subset=["Customer Location"])
div_uniq = div["Customer Location"].str.strip().unique()

div_country_iso2 = {
    "USA": "US", "UK": "GB", "Japan": "JP", "France": "FR",
    "Singapore": "SG", "Australia": "AU", "South Africa": "ZA",
    "Canada": "CA", "Germany": "DE", "UAE": "AE", "India": "IN",
    "Brazil": "BR", "Mexico": "MX", "Italy": "IT", "Spain": "ES",
    "China": "CN", "South Korea": "KR", "Netherlands": "NL",
    "Sweden": "SE", "Switzerland": "CH",
}

for loc in div_uniq:
    parts = [p.strip() for p in loc.split(",", 1)]
    if len(parts) == 2:
        mesto, drzava = parts[0], parts[1]
    else:
        mesto, drzava = None, parts[0]
    iso2 = div_country_iso2.get(drzava)
    add_record(
        drzava  = drzava,
        regija  = None,
        mesto   = mesto,
        iso2    = iso2,
        dataset = "Diversified Ecommerce"
    )

df = pd.DataFrame(records)
df = df.dropna(subset=["drzava"])
df["drzava"] = df["drzava"].str.strip()

df = (df.sort_values("gdp_vrednost", ascending=False, na_position="last")
       .drop_duplicates(subset=["drzava", "regija"])
       .reset_index(drop=True))

df.insert(0, "ID_Lokacija", range(1, len(df) + 1))
col_order = ["ID_Lokacija", "drzava", "regija", "tip_naselja", "gdp_vrednost", "dataset"]
df = df[col_order]

out_path = os.path.join(OUT, "dim_lokacija.csv")
df.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(df)} vrstic)")
print(df.head(10).to_string())
