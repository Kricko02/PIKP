

import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)


HOLIDAY_TYPE = {
    "4th of July":              "Federal",
    "Christmas Day":            "Religious",
    "Christmas Eve":            "Religious",
    "Columbus Day":             "Federal",
    "Eastern Easter":           "Religious",
    "Western Easter":           "Religious",
    "Juneteenth":               "Commemorative",
    "Labor Day":                "Federal",
    "Labor Day Weekend":        "Federal",
    "Martin Luther King, Jr. Day": "Federal",
    "Memorial Day":             "Federal",
    "New Year's Day":           "Federal",
    "New Year's Eve":           "Cultural",
    "Thanksgiving Day":         "Cultural",
    "Thanksgiving Eve":         "Cultural",
    "Valentine's Day":          "Cultural",
    "Veterans Day":             "Federal",
    "Washington's Birthday":    "Federal",
}

# ── NALAGANJE ─────────────────────────────────────────────────────────────────
print("[1/1] Nalagam US Holiday Dates (2004-2021).csv ...")
df = pd.read_csv(
    os.path.join(BASE, "US Holiday Dates (2004-2021).csv"),
    dtype=str
)
df = df.dropna(subset=["Holiday", "Date"])
df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
df = df.dropna(subset=["Date"])


df["indeks_dneva"] = df["Date"].dt.dayofyear


df["Holiday"] = df["Holiday"].str.strip()
df["tip_praznika"] = df["Holiday"].map(HOLIDAY_TYPE).fillna("Cultural")


dim = (df.groupby("Holiday")
         .agg(
             indeks_dneva = ("indeks_dneva", "median"),
             tip_praznika = ("tip_praznika", "first")
         )
         .reset_index()
         .rename(columns={"Holiday": "ime_praznika"}))

dim["indeks_dneva"] = dim["indeks_dneva"].round(0).astype(int)
dim["dataset"] = "US Holidays"
dim = dim.sort_values("indeks_dneva").reset_index(drop=True)
dim.insert(0, "ID_Praznik", range(1, len(dim) + 1))

col_order = ["ID_Praznik", "ime_praznika", "tip_praznika", "indeks_dneva", "dataset"]
dim = dim[col_order]

out_path = os.path.join(OUT, "dim_praznik.csv")
dim.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(dim)} vrstic)")
print(dim.to_string())
