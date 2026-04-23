
import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

dates = []

print("[1/3] Nalagam Amazon Sale Report.csv ...")
amazon = pd.read_csv(os.path.join(BASE, "Amazon Sale Report.csv"),
                     usecols=["Date"], dtype=str)
amazon = amazon.dropna(subset=["Date"])
amazon["datum"]   = pd.to_datetime(amazon["Date"], format="%m-%d-%y", errors="coerce")
amazon["dataset"] = "Amazon Sale Report"
dates.append(amazon[["datum", "dataset"]].dropna())

print("[2/3] Nalagam online_retail.csv ...")
retail = pd.read_csv(os.path.join(BASE, "online_retail.csv"),
                     usecols=["InvoiceDate"], dtype=str)
retail = retail.dropna(subset=["InvoiceDate"])
retail["datum"]   = pd.to_datetime(retail["InvoiceDate"], errors="coerce")
retail["datum"]   = retail["datum"].dt.normalize()        
retail["dataset"] = "Online Retail"
dates.append(retail[["datum", "dataset"]].dropna())


print("[3/3] Nalagam US Holiday Dates.csv ...")
holidays = pd.read_csv(os.path.join(BASE, "US Holiday Dates (2004-2021).csv"),
                       usecols=["Date"], dtype=str)
holidays = holidays.dropna(subset=["Date"])
holidays["datum"]   = pd.to_datetime(holidays["Date"], errors="coerce")
holidays["dataset"] = "US Holidays"
dates.append(holidays[["datum", "dataset"]].dropna())


print("Združujem datume ...")
all_dates = pd.concat(dates, ignore_index=True)
all_dates = all_dates.dropna(subset=["datum"])

source_priority = {"Amazon Sale Report": 1, "Online Retail": 2, "US Holidays": 3}
all_dates["priority"] = all_dates["dataset"].map(source_priority)
all_dates = (all_dates
             .sort_values("priority")
             .drop_duplicates(subset=["datum"])
             .drop(columns=["priority"]))


all_dates["mesec"] = all_dates["datum"].dt.month
all_dates["leto"]  = all_dates["datum"].dt.year
all_dates = all_dates.sort_values("datum").reset_index(drop=True)
all_dates.insert(0, "ID_Datum", range(1, len(all_dates) + 1))
all_dates["datum"] = all_dates["datum"].dt.strftime("%Y-%m-%d")


out_path = os.path.join(OUT, "dim_datum.csv")
all_dates.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(all_dates)} vrstic)")
print(all_dates.head(5).to_string())
