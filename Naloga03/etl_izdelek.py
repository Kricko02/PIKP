
import pandas as pd
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

records = []

CATEGORY_MAP_AMAZON = {
    "set":           "Apparel",
    "kurta":         "Apparel",
    "western dress": "Apparel",
    "top":           "Apparel",
    "ethnic dress":  "Apparel",
    "blouse":        "Apparel",
    "saree":         "Apparel",
    "dupatta":       "Apparel",
    "bottom":        "Apparel",
    "leggings":      "Apparel",
    "palazzo":       "Apparel",
    "trousers":      "Apparel",
    "blazzer":       "Apparel",
    "jacket":        "Apparel",
}

def map_amazon_category(raw: str) -> str:
    if pd.isna(raw):
        return "Other"
    key = str(raw).strip().lower()
    return CATEGORY_MAP_AMAZON.get(key, "Other")

KEYWORD_MAP = [
    (["holder", "candle", "light", "lamp", "lantern"],          "Home & Living"),
    (["bag", "tote", "purse", "basket"],                        "Bags & Accessories"),
    (["heart", "love", "flower", "rose", "wreath"],             "Gifts & Decor"),
    (["mug", "cup", "glass", "bottle"],                         "Kitchen & Dining"),
    (["bunting", "banner", "sign", "card"],                     "Stationery & Paper"),
    (["clock", "frame", "mirror"],                              "Home & Living"),
    (["toy", "game", "fun", "kids"],                            "Toys & Games"),
    (["hook", "hanger", "rack", "stand"],                       "Home & Living"),
    (["box", "tin", "jar", "container"],                        "Kitchen & Dining"),
    (["set", "kit", "collection"],                              "Collections"),
    (["book", "notebook", "diary"],                             "Books & Stationery"),
]

def classify_retail(desc: str) -> str:
    if pd.isna(desc):
        return "Other"
    desc_lower = str(desc).lower()
    for keywords, cat in KEYWORD_MAP:
        if any(kw in desc_lower for kw in keywords):
            return cat
    return "Other"

print("[1/3] Nalagam Amazon Sale Report.csv ...")
amazon = pd.read_csv(os.path.join(BASE, "Amazon Sale Report.csv"),
                     usecols=["SKU", "Style", "Category"], dtype=str)
amazon = amazon.dropna(subset=["SKU"])
amazon["SKU"]      = amazon["SKU"].str.strip()
amazon["Style"]    = amazon["Style"].str.strip()
amazon["Category"] = amazon["Category"].str.strip()

amazon_uniq = amazon.drop_duplicates(subset=["SKU"])

for _, row in amazon_uniq.iterrows():
    records.append({
        "id_src":      row["SKU"],
        "ime_izdelka": row["Style"] if pd.notna(row["Style"]) else row["SKU"],
        "kategorija":  map_amazon_category(row["Category"]),
        "dataset":     "Amazon Sale Report"
    })

print("[2/3] Nalagam online_retail.csv ...")
retail = pd.read_csv(os.path.join(BASE, "online_retail.csv"),
                     usecols=["StockCode", "Description"], dtype=str)
retail = retail.dropna(subset=["StockCode", "Description"])
retail["StockCode"]   = retail["StockCode"].str.strip()
retail["Description"] = retail["Description"].str.strip().str.title()

# Filtriraj neunikatne kode – nekateri StockCode so opisi storitev, ne izdelkov
retail = retail[retail["StockCode"].str.match(r"^[A-Za-z0-9]+$")]
retail_uniq = retail.drop_duplicates(subset=["StockCode"])

for _, row in retail_uniq.iterrows():
    records.append({
        "id_src":      row["StockCode"],
        "ime_izdelka": row["Description"],
        "kategorija":  classify_retail(row["Description"]),
        "dataset":     "Online Retail"
    })

print("[3/3] Nalagam diversified_ecommerce_dataset.csv ...")
div = pd.read_csv(os.path.join(BASE, "diversified_ecommerce_dataset.csv"),
                  usecols=["Product ID", "Product Name", "Category"], dtype=str)
div = div.dropna(subset=["Product ID", "Product Name"])
div["Product ID"]   = div["Product ID"].str.strip()
div["Product Name"] = div["Product Name"].str.strip().str.title()
div["Category"]     = div["Category"].str.strip()

div_uniq = div.drop_duplicates(subset=["Product ID"])

for _, row in div_uniq.iterrows():
    records.append({
        "id_src":      row["Product ID"],
        "ime_izdelka": row["Product Name"],
        "kategorija":  row["Category"] if pd.notna(row["Category"]) else "Other",
        "dataset":     "Diversified Ecommerce"
    })

df = pd.DataFrame(records)
df = df.dropna(subset=["ime_izdelka"])
df["ime_izdelka"] = df["ime_izdelka"].str.strip()

df = df.drop_duplicates(subset=["id_src", "dataset"]).reset_index(drop=True)

df = df.drop(columns=["id_src"])
df.insert(0, "ID_Izdelek", range(1, len(df) + 1))
col_order = ["ID_Izdelek", "ime_izdelka", "kategorija", "dataset"]
df = df[col_order]

out_path = os.path.join(OUT, "dim_izdelek.csv")
df.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(df)} vrstic)")
print(df["kategorija"].value_counts().to_string())
print(df.head(5).to_string())
