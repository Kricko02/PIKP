

import pandas as pd
import numpy as np
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
SRC  = os.path.join(BASE, "..", "Naloga03")
DIM  = os.path.join(SRC, "output")
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

print("=" * 60)
print("  ETL - Tabela dejstev: Prodaja (Ekipa 3, Naloga 4)")
print("=" * 60)


print("\n[DIM] Nalagam dim_datum.csv ...")
dim_datum = pd.read_csv(os.path.join(DIM, "dim_datum.csv"), dtype=str)
dim_datum["ID_Datum"] = dim_datum["ID_Datum"].astype(int)
datum_lookup = dict(zip(dim_datum["datum"], dim_datum["ID_Datum"]))
print(f"  {len(datum_lookup)} unikatnih datumov.")


print("[DIM] Nalagam dim_lokacija.csv ...")
dim_lokacija = pd.read_csv(os.path.join(DIM, "dim_lokacija.csv"), dtype=str)
dim_lokacija["ID_Lokacija"] = dim_lokacija["ID_Lokacija"].astype(int)
dim_lokacija["gdp_vrednost"] = pd.to_numeric(
    dim_lokacija["gdp_vrednost"], errors="coerce"
)

lokacija_id  = {}
lokacija_gdp = {}
for _, r in dim_lokacija.iterrows():
    reg = (str(r["regija"]).strip()
           if pd.notna(r["regija"]) and str(r["regija"]).strip() else "")
    key = f"{str(r['drzava']).strip()}|||{reg}"
    lokacija_id[key]  = r["ID_Lokacija"]
    lokacija_gdp[key] = r["gdp_vrednost"]
print(f"  {len(lokacija_id)} unikatnih lokacij.")


print("[DIM] Gradim preslikavo izdelek (src_key, dataset) -> ID_Izdelek ...")

rec_iz = []

_amz_p = pd.read_csv(
    os.path.join(SRC, "Amazon Sale Report.csv"),
    usecols=["SKU"], dtype=str
)
_amz_p = _amz_p.dropna(subset=["SKU"])
_amz_p["SKU"] = _amz_p["SKU"].str.strip()
for sku in _amz_p["SKU"].drop_duplicates():
    rec_iz.append(("Amazon Sale Report", sku))

_ret_p = pd.read_csv(
    os.path.join(SRC, "online_retail.csv"),
    usecols=["StockCode", "Description"], dtype=str
)
_ret_p = _ret_p.dropna(subset=["StockCode", "Description"])
_ret_p["StockCode"] = _ret_p["StockCode"].str.strip()
_ret_p = _ret_p[_ret_p["StockCode"].str.match(r"^[A-Za-z0-9]+$")]
for sc in _ret_p["StockCode"].drop_duplicates():
    rec_iz.append(("Online Retail", sc))

_div_p = pd.read_csv(
    os.path.join(SRC, "diversified_ecommerce_dataset.csv"),
    usecols=["Product ID", "Product Name"], dtype=str
)
_div_p = _div_p.dropna(subset=["Product ID", "Product Name"])
_div_p["Product ID"] = _div_p["Product ID"].str.strip()
for pid in _div_p["Product ID"].drop_duplicates():
    rec_iz.append(("Diversified Ecommerce", pid))

seen = set()
izdelek_lookup = {}
idx = 1
for ds, src_key in rec_iz:
    k = (ds, src_key)
    if k not in seen:
        seen.add(k)
        izdelek_lookup[f"{ds}|||{src_key}"] = idx
        idx += 1
del _amz_p, _ret_p, _div_p, rec_iz, seen
print(f"  {len(izdelek_lookup)} unikatnih izdelkov.")

# -- 1d. Praznik -----------------------------------------------
print("[DIM] Nalagam dim_praznik.csv + US Holiday Dates ...")
dim_praznik = pd.read_csv(os.path.join(DIM, "dim_praznik.csv"), dtype=str)
dim_praznik["ID_Praznik"] = dim_praznik["ID_Praznik"].astype(int)
praznik_name_to_id = dict(zip(
    dim_praznik["ime_praznika"], dim_praznik["ID_Praznik"]
))

hol = pd.read_csv(
    os.path.join(SRC, "US Holiday Dates (2004-2021).csv"), dtype=str
)
hol = hol.dropna(subset=["Holiday", "Date"])
hol["dt"] = pd.to_datetime(hol["Date"], errors="coerce")
hol = hol.dropna(subset=["dt"])
hol["datum_str"] = hol["dt"].dt.strftime("%Y-%m-%d")
hol["Holiday"]   = hol["Holiday"].str.strip()

holiday_date_lookup = {}
for _, r in hol.iterrows():
    pid = praznik_name_to_id.get(r["Holiday"])
    if pid is not None:
        holiday_date_lookup[r["datum_str"]] = pid
del hol
print(f"  {len(holiday_date_lookup)} praznicnih datumov.")


print("[DIM] Nalagam dim_trzna_analiza.csv ...")
dim_trzna = pd.read_csv(os.path.join(DIM, "dim_trzna_analiza.csv"), dtype=str)
dim_trzna["ID_TrznaAnaliza"] = dim_trzna["ID_TrznaAnaliza"].astype(int)
trzna_lookup = dict(zip(dim_trzna["kategorija"], dim_trzna["ID_TrznaAnaliza"]))
print(f"  {len(trzna_lookup)} kategorij trzne analize: {list(trzna_lookup.keys())}")



FACT_COLS = [
    "id_datum", "id_trzna_analiza", "id_izdelek", "id_lokacija",
    "id_naprava", "id_stranka", "id_praznik", "id_zaloga",
    "kolicina", "prodajna_cena", "popust", "neto_prihod",
    "dohodek_regije", "cena", "stevilo_vracil", "st_obiskov",
    "st_transakcij", "prihodek",
]

DIM_FK_COLS = [
    "id_datum", "id_lokacija", "id_izdelek",
    "id_trzna_analiza", "id_naprava", "id_stranka", "id_praznik",
]

CATEGORY_MAP_AMAZON = {
    "set": "Apparel", "kurta": "Apparel", "western dress": "Apparel",
    "top": "Apparel", "ethnic dress": "Apparel", "blouse": "Apparel",
    "saree": "Apparel", "dupatta": "Apparel", "bottom": "Apparel",
    "leggings": "Apparel", "palazzo": "Apparel", "trousers": "Apparel",
    "blazzer": "Apparel", "jacket": "Apparel",
}

fact_parts = []
zaloga_offset = 0


print("\n" + "-" * 60)
print("  [FACT 1/3] Amazon Sale Report")
print("-" * 60)
amz = pd.read_csv(
    os.path.join(SRC, "Amazon Sale Report.csv"),
    usecols=["Date", "SKU", "Category", "Status", "Qty", "Amount",
             "ship-state"],
    dtype=str,
)
print(f"  Nalozenih vrstic: {len(amz)}")
amz["Qty"]    = pd.to_numeric(amz["Qty"],    errors="coerce").fillna(0).astype(int)
amz["Amount"] = pd.to_numeric(amz["Amount"], errors="coerce").fillna(0.0)


amz["datum_str"] = (pd.to_datetime(amz["Date"], format="%m-%d-%y", errors="coerce")
                      .dt.strftime("%Y-%m-%d"))
amz["id_datum"]  = amz["datum_str"].map(datum_lookup)


amz["regija_clean"] = amz["ship-state"].str.strip().str.title().fillna("")
amz["lok_key"]      = "India|||" + amz["regija_clean"]
amz["id_lokacija"]    = amz["lok_key"].map(lokacija_id)
amz["dohodek_regije"] = amz["lok_key"].map(lokacija_gdp)


amz["sku_clean"]  = amz["SKU"].str.strip().fillna("")
amz["izd_key"]    = "Amazon Sale Report|||" + amz["sku_clean"]
amz["id_izdelek"] = amz["izd_key"].map(izdelek_lookup)


amz["id_praznik"] = amz["datum_str"].map(holiday_date_lookup)


amz["kat_lower"]        = amz["Category"].str.strip().str.lower().fillna("")
amz["kat_mapped"]       = amz["kat_lower"].map(CATEGORY_MAP_AMAZON).fillna("Other")
amz["id_trzna_analiza"] = amz["kat_mapped"].map(trzna_lookup)


amz["id_zaloga"] = range(zaloga_offset + 1, zaloga_offset + 1 + len(amz))
zaloga_offset += len(amz)


amz["id_naprava"] = np.nan
amz["id_stranka"] = np.nan

amz["kolicina"]       = amz["Qty"]
amz["prodajna_cena"]  = amz["Amount"].round(2)
amz["popust"]         = 0.0
amz["neto_prihod"]    = amz["Amount"].round(2)
amz["cena"]           = np.where(
    amz["Qty"] > 0, amz["Amount"] / amz["Qty"], amz["Amount"]
).round(2)
amz["stevilo_vracil"] = (amz["Status"].str.lower()
                              .str.contains("return", na=False)
                              .astype(int))
amz["st_obiskov"]     = np.nan
amz["st_transakcij"]  = 1
amz["prihodek"]       = amz["Amount"].round(2)

fact_parts.append(amz[FACT_COLS].copy())
n_matched = amz["id_datum"].notna().sum()
print(f"  Povezanih datumov:  {n_matched}/{len(amz)}")
n_matched = amz["id_lokacija"].notna().sum()
print(f"  Povezanih lokacij:  {n_matched}/{len(amz)}")
n_matched = amz["id_izdelek"].notna().sum()
print(f"  Povezanih izdelkov: {n_matched}/{len(amz)}")
del amz


print("\n" + "-" * 60)
print("  [FACT 2/3] Diversified Ecommerce")
print("-" * 60)
div = pd.read_csv(
    os.path.join(SRC, "diversified_ecommerce_dataset.csv"),
    usecols=["Product ID", "Category", "Price", "Discount",
             "Tax Rate", "Stock Level", "Shipping Cost",
             "Customer Location", "Popularity Index"],
    dtype=str,
    nrows=500_000,
)
print(f"  Nalozenih vrstic: {len(div)}")
for c in ["Price", "Discount", "Tax Rate", "Stock Level",
          "Shipping Cost", "Popularity Index"]:
    div[c] = pd.to_numeric(div[c], errors="coerce")


div["id_datum"] = np.nan


div["drzava_raw"] = div["Customer Location"].str.strip().fillna("").apply(
    lambda x: x.split(",", 1)[1].strip() if "," in x else x.strip()
)
div["lok_key"]        = div["drzava_raw"] + "|||"
div["id_lokacija"]    = div["lok_key"].map(lokacija_id)
div["dohodek_regije"] = div["lok_key"].map(lokacija_gdp)


div["pid_clean"]  = div["Product ID"].str.strip().fillna("")
div["izd_key"]    = "Diversified Ecommerce|||" + div["pid_clean"]
div["id_izdelek"] = div["izd_key"].map(izdelek_lookup)


div["id_praznik"] = np.nan


div["kat_clean"]        = div["Category"].str.strip().fillna("Other")
div["id_trzna_analiza"] = div["kat_clean"].map(trzna_lookup)


div["id_zaloga"] = range(zaloga_offset + 1, zaloga_offset + 1 + len(div))
zaloga_offset += len(div)


div["id_naprava"] = np.nan
div["id_stranka"] = np.nan


div["kolicina"]       = 1
div["prodajna_cena"]  = (div["Price"] * (1 - div["Discount"].fillna(0) / 100)).round(2)
div["popust"]         = div["Discount"].fillna(0.0).round(2)
div["neto_prihod"]    = (
    div["Price"] * (1 - div["Discount"].fillna(0) / 100)
    - div["Shipping Cost"].fillna(0)
    - div["Price"] * (div["Tax Rate"].fillna(0) / 100)
).round(2)
div["cena"]           = div["Price"].fillna(0.0).round(2)
div["stevilo_vracil"] = 0
div["st_obiskov"]     = div["Popularity Index"]
div["st_transakcij"]  = 1
div["prihodek"]       = div["prodajna_cena"]

fact_parts.append(div[FACT_COLS].copy())
n_matched = div["id_lokacija"].notna().sum()
print(f"  Povezanih lokacij:  {n_matched}/{len(div)}")
n_matched = div["id_izdelek"].notna().sum()
print(f"  Povezanih izdelkov: {n_matched}/{len(div)}")
n_matched = div["id_trzna_analiza"].notna().sum()
print(f"  Povezanih trznih:   {n_matched}/{len(div)}")
del div


print("\n" + "-" * 60)
print("  [FACT 3/3] Online Retail")
print("-" * 60)
ret = pd.read_csv(
    os.path.join(SRC, "online_retail.csv"),
    usecols=["InvoiceDate", "StockCode", "Quantity",
             "UnitPrice", "Country"],
    dtype=str,
)
print(f"  Nalozenih vrstic: {len(ret)}")
ret["Quantity"]  = pd.to_numeric(ret["Quantity"],  errors="coerce").fillna(0).astype(int)
ret["UnitPrice"] = pd.to_numeric(ret["UnitPrice"], errors="coerce").fillna(0.0)


ret["datum_dt"]  = pd.to_datetime(ret["InvoiceDate"], errors="coerce")
ret["datum_str"] = ret["datum_dt"].dt.normalize().dt.strftime("%Y-%m-%d")
ret["id_datum"]  = ret["datum_str"].map(datum_lookup)


ret["country_clean"]  = ret["Country"].str.strip().fillna("")
ret["lok_key"]        = ret["country_clean"] + "|||"
ret["id_lokacija"]    = ret["lok_key"].map(lokacija_id)
ret["dohodek_regije"] = ret["lok_key"].map(lokacija_gdp)


ret["sc_clean"]   = ret["StockCode"].str.strip().fillna("")
ret["izd_key"]    = "Online Retail|||" + ret["sc_clean"]
ret["id_izdelek"] = ret["izd_key"].map(izdelek_lookup)


ret["id_praznik"] = ret["datum_str"].map(holiday_date_lookup)


ret["id_trzna_analiza"] = trzna_lookup.get("General Retail", np.nan)


ret["id_zaloga"] = range(zaloga_offset + 1, zaloga_offset + 1 + len(ret))
zaloga_offset += len(ret)


ret["id_naprava"] = np.nan
ret["id_stranka"] = np.nan

# Meritve
ret["kolicina"]       = ret["Quantity"].abs()
ret["prodajna_cena"]  = ret["UnitPrice"].round(2)
ret["popust"]         = 0.0
ret["prihodek_raw"]   = (ret["Quantity"] * ret["UnitPrice"]).round(2)
ret["neto_prihod"]    = ret["prihodek_raw"]
ret["cena"]           = ret["UnitPrice"].round(2)
ret["stevilo_vracil"] = (ret["Quantity"] < 0).astype(int)
ret["st_obiskov"]     = np.nan
ret["st_transakcij"]  = 1
ret["prihodek"]       = ret["prihodek_raw"]

fact_parts.append(ret[FACT_COLS].copy())
n_matched = ret["id_datum"].notna().sum()
print(f"  Povezanih datumov:  {n_matched}/{len(ret)}")
n_matched = ret["id_lokacija"].notna().sum()
print(f"  Povezanih lokacij:  {n_matched}/{len(ret)}")
n_matched = ret["id_izdelek"].notna().sum()
print(f"  Povezanih izdelkov: {n_matched}/{len(ret)}")
del ret


print("\n" + "=" * 60)
print("  ZDRUZEVANJE IN DEDUPLIKACIJA")
print("=" * 60)

fact = pd.concat(fact_parts, ignore_index=True)
del fact_parts
n_before = len(fact)
print(f"  Skupno vrstic pred deduplikacijo: {n_before}")


for col in DIM_FK_COLS:
    fact[col + "_gk"] = fact[col].fillna(-1)

gk_cols = [c + "_gk" for c in DIM_FK_COLS]


n_dupes = fact.duplicated(subset=gk_cols, keep=False).sum()
print(f"  Podvojenih kombinacij FK: {n_dupes}")

if n_dupes > 0:
    agg_dict = {
        "id_zaloga":       "first",
        "kolicina":        "sum",
        "prodajna_cena":   "first",
        "popust":          "first",
        "neto_prihod":     "sum",
        "dohodek_regije":  "first",
        "cena":            "first",
        "stevilo_vracil":  "sum",
        "st_obiskov":      "first",
        "st_transakcij":   "sum",
        "prihodek":        "sum",
    }


    for col in DIM_FK_COLS:
        agg_dict[col] = "first"

    fact = fact.groupby(gk_cols, as_index=False).agg(agg_dict)
    print(f"  Vrstic po deduplikaciji: {len(fact)}"
          f" (zdruzenih: {n_before - len(fact)})")
else:
    print("  Ni podvojenih kombinacij - vse vrstice so unikatne.")


fact = fact.drop(columns=gk_cols, errors="ignore")



for col in DIM_FK_COLS + ["id_zaloga"]:
    fact[col] = fact[col].where(fact[col].notna() & (fact[col] != -1), np.nan)

fact = fact.sort_values("id_zaloga", na_position="last").reset_index(drop=True)
fact.insert(0, "ID_Prodaja", range(1, len(fact) + 1))


for col in ["prodajna_cena", "popust", "neto_prihod",
            "dohodek_regije", "cena", "prihodek"]:
    fact[col] = pd.to_numeric(fact[col], errors="coerce").round(2)

for col in ["kolicina", "stevilo_vracil", "st_transakcij"]:
    fact[col] = pd.to_numeric(fact[col], errors="coerce")


final_cols = ["ID_Prodaja"] + FACT_COLS
fact = fact[final_cols]

out_path = os.path.join(OUT, "fact_prodaja.csv")
fact.to_csv(out_path, index=False, encoding="utf-8-sig")

print(f"\n{'=' * 60}")
print(f"  Shranjeno: {out_path}")
print(f"  Skupno vrstic: {len(fact)}")
print(f"{'=' * 60}")


print("\nPovzetek povezav s tujimi kljuci:")
for col in DIM_FK_COLS + ["id_zaloga"]:
    n_set = fact[col].notna().sum()
    pct   = n_set / len(fact) * 100
    print(f"  {col:25s}: {n_set:>8d} / {len(fact)} ({pct:.1f}%)")

print("\nPrvih 5 vrstic:")
print(fact.head(5).to_string())
