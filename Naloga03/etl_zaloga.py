
import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

records = []


def raven(stock):
    if pd.isna(stock):    return "Neznano"
    if stock <= 50:       return "Kritično"
    if stock <= 150:      return "Nizko"
    if stock <= 300:      return "Srednje"
    return "Visoko"


STATUS_MAP = {
    "shipped - delivered to buyer": "Dostavljeno",
    "delivered to buyer":           "Dostavljeno",
    "shipped":                      "Odpremljeno",
    "shipped - out for delivery":   "Odpremljeno",
    "shipped - returned to seller": "Vrnjeno",
    "shipped - returning to seller":"Vrnjeno",
    "shipped - lost in transit":    "Izgubljeno",
    "cancelled":                    "Preklicano",
    "pending":                      "V obdelavi",
    "pending - waiting for pick up":"V obdelavi",
}

def norm_status(raw):
    if pd.isna(raw):
        return "Neznano"
    key = str(raw).strip().lower()
    return STATUS_MAP.get(key, "Dostavljeno")


print("[1/3] Nalagam Amazon Sale Report.csv ...")
amazon = pd.read_csv(
    os.path.join(BASE, "Amazon Sale Report.csv"),
    usecols=["Status", "Qty", "Amount"],
    dtype={"Status": str, "Qty": str, "Amount": str}
)
amazon["Qty"]    = pd.to_numeric(amazon["Qty"],    errors="coerce").fillna(0).astype(int)
amazon["Amount"] = pd.to_numeric(amazon["Amount"], errors="coerce").fillna(0.0)
amazon["status_narocila"]  = amazon["Status"].apply(norm_status)
amazon["kolicina_prodano"] = amazon["Qty"]
amazon["prihodek"]         = amazon["Amount"]
amazon["raven_zalog"]      = "Neznano"   
amazon["dataset"]          = "Amazon Sale Report"

records.append(amazon[["raven_zalog", "status_narocila",
                        "kolicina_prodano", "prihodek", "dataset"]])


print("[2/3] Nalagam diversified_ecommerce_dataset.csv (max 500k vrstic) ...")
div = pd.read_csv(
    os.path.join(BASE, "diversified_ecommerce_dataset.csv"),
    usecols=["Stock Level", "Price", "Discount"],
    dtype=str,
    nrows=500_000
)
div["Stock Level"] = pd.to_numeric(div["Stock Level"], errors="coerce")
div["Price"]       = pd.to_numeric(div["Price"],       errors="coerce").fillna(0.0)
div["Discount"]    = pd.to_numeric(div["Discount"],    errors="coerce").fillna(0.0)
div["prihodek"]    = (div["Price"] * (1 - div["Discount"] / 100)).round(2)
div["raven_zalog"]      = div["Stock Level"].apply(raven)
div["status_narocila"]  = "Dostavljeno"
div["kolicina_prodano"] = 1
div["dataset"]          = "Diversified Ecommerce"

records.append(div[["raven_zalog", "status_narocila",
                     "kolicina_prodano", "prihodek", "dataset"]])


print("[3/3] Nalagam online_retail.csv ...")
retail = pd.read_csv(
    os.path.join(BASE, "online_retail.csv"),
    usecols=["Quantity", "UnitPrice"],
    dtype=str
)
retail["Quantity"]  = pd.to_numeric(retail["Quantity"],  errors="coerce").fillna(0).astype(int)
retail["UnitPrice"] = pd.to_numeric(retail["UnitPrice"], errors="coerce").fillna(0.0)
retail["prihodek"]  = (retail["Quantity"] * retail["UnitPrice"]).round(2)


retail["status_narocila"] = retail["Quantity"].apply(
    lambda q: "Vrnjeno" if q < 0 else "Dostavljeno"
)
retail["kolicina_prodano"] = retail["Quantity"].abs()
retail["raven_zalog"]      = "Neznano"
retail["dataset"]          = "Online Retail"

records.append(retail[["raven_zalog", "status_narocila",
                        "kolicina_prodano", "prihodek", "dataset"]])

# ── ZDRUŽI ───────────────────────────────────────────────────────────────────
df = pd.concat(records, ignore_index=True)
df = df.dropna(subset=["kolicina_prodano"])
df["kolicina_prodano"] = df["kolicina_prodano"].astype(int)
df["prihodek"]         = df["prihodek"].round(2)

df = df.reset_index(drop=True)
df.insert(0, "id_zaloga", range(1, len(df) + 1))
col_order = ["id_zaloga", "raven_zalog", "status_narocila",
             "kolicina_prodano", "prihodek", "dataset"]
df = df[col_order]

out_path = os.path.join(OUT, "dim_zaloga.csv")
df.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(df)} vrstic)")
print("\nPorazdelitev ravni zalog:")
print(df["raven_zalog"].value_counts().to_string())
print("\nPorazdelitev statusa:")
print(df["status_narocila"].value_counts().to_string())
