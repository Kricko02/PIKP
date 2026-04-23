
import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

records = []

# ── 1. DIVERSIFIED ────────────────────────────────────────────────────────────
print("[1/2] Nalagam diversified_ecommerce_dataset.csv ...")
div = pd.read_csv(
    os.path.join(BASE, "diversified_ecommerce_dataset.csv"),
    usecols=["Category", "Popularity Index", "Price",
             "Discount", "Tax Rate", "Return Rate", "Shipping Cost"],
    dtype=str
)

for col in ["Popularity Index", "Price", "Discount", "Tax Rate", "Return Rate", "Shipping Cost"]:
    div[col] = pd.to_numeric(div[col], errors="coerce")

div = div.dropna(subset=["Category", "Price"])


div["neto_prihodek"] = (
    div["Price"] * (1 - div["Discount"] / 100)
    - div["Shipping Cost"]
    - div["Price"] * (div["Tax Rate"] / 100)
)
div["donostnost"] = (div["neto_prihodek"] / div["Price"] * 100).clip(lower=0)

agg_div = div.groupby("Category").agg(
    indeks_priljubljenosti  = ("Popularity Index", "mean"),
    povprecna_cena          = ("Price", "mean"),
    popust                  = ("Discount", "mean"),
    donostnost_na_izdelek   = ("donostnost", "mean"),
    stopnja_vracil          = ("Return Rate", "mean"),
).reset_index()

agg_div["stopnja_konverzije"] = (
    (agg_div["indeks_priljubljenosti"] / 100) * 0.6
    + (agg_div["donostnost_na_izdelek"] / 100).clip(0, 1) * 0.4
).round(4)

agg_div["dataset"] = "Diversified Ecommerce"
records.append(agg_div)


print("[2/2] Nalagam online_retail.csv ...")
retail = pd.read_csv(
    os.path.join(BASE, "online_retail.csv"),
    usecols=["Description", "Quantity", "UnitPrice"],
    dtype=str
)
retail["Quantity"]  = pd.to_numeric(retail["Quantity"],  errors="coerce")
retail["UnitPrice"] = pd.to_numeric(retail["UnitPrice"], errors="coerce")
retail = retail.dropna(subset=["UnitPrice"])
retail = retail[retail["Quantity"] > 0]  


retail_agg = pd.DataFrame([{
    "Category":               "General Retail",
    "indeks_priljubljenosti": None,       # ni podatka
    "povprecna_cena":         retail["UnitPrice"].mean(),
    "popust":                 0.0,        
    "donostnost_na_izdelek":  None,      
    "stopnja_vracil":         (retail["Quantity"] < 0).sum() / len(retail) * 100,
    "stopnja_konverzije":     None,      
    "dataset":                "Online Retail"
}])
records.append(retail_agg)


all_cols = list(dict.fromkeys(col for rec in records for col in rec.columns))
records = [rec.reindex(columns=all_cols) for rec in records]
df = pd.concat(records, ignore_index=True)


for col in ["indeks_priljubljenosti", "povprecna_cena", "popust",
            "donostnost_na_izdelek", "stopnja_vracil"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").round(2)

df = df.reset_index(drop=True)
df.insert(0, "ID_TrznaAnaliza", range(1, len(df) + 1))

col_order = ["ID_TrznaAnaliza", "indeks_priljubljenosti", "povprecna_cena", "popust",
             "stopnja_konverzije", "donostnost_na_izdelek", "stopnja_vracil", "dataset"]
df = df[col_order]
df = df.rename(columns={"Category": "kategorija"})

if "kategorija" not in df.columns:
    cats = pd.concat([agg_div[["Category"]], retail_agg[["Category"]]], ignore_index=True)
    df.insert(1, "kategorija", cats["Category"].values)

out_path = os.path.join(OUT, "dim_trzna_analiza.csv")
df.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(df)} vrstic)")
print(df.to_string())
