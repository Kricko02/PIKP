

import pandas as pd
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT  = os.path.join(BASE, "output")
os.makedirs(OUT, exist_ok=True)

GA_FILE = os.path.join(BASE, "ga_sessions.csv") 

if os.path.exists(GA_FILE):
    print(f"[INFO] Nalagam {GA_FILE} ...")
    ga = pd.read_csv(GA_FILE, usecols=["device.deviceCategory", "device.browser"],
                     dtype=str)
    ga = ga.dropna()
    ga.columns = ["tip_naprave", "brskalnik"]
    ga["tip_naprave"] = ga["tip_naprave"].str.strip().str.title()
    ga["brskalnik"]   = ga["brskalnik"].str.strip().str.title()
    df = ga.drop_duplicates().reset_index(drop=True)
    df["dataset"] = "Google Analytics"
    source_note = "Google Analytics"
else:
    print("[INFO] GA datoteka ni najdena – ustvarjam dimenzijo iz znanih kombinacij.")
    print("       Ko imate ga_sessions.csv, jo postavite v mapo z nalogo in ponovite ETL.")

    DEVICES   = ["Desktop", "Mobile", "Tablet"]
    BROWSERS  = [
        "Chrome", "Safari", "Firefox", "Edge",
        "Internet Explorer", "Opera", "Samsung Internet",
        "Android Webview", "Other"
    ]

    rows = []
    for device in DEVICES:
        for browser in BROWSERS:
            if browser == "Android Webview" and device != "Mobile":
                continue
            if browser == "Samsung Internet" and device == "Desktop":
                continue
            rows.append({"tip_naprave": device, "brskalnik": browser})

    df = pd.DataFrame(rows)
    df["dataset"] = "Google Analytics (seed)"
    source_note = "Google Analytics (seed)"

df.insert(0, "ID_Naprava", range(1, len(df) + 1))
col_order = ["ID_Naprava", "tip_naprave", "brskalnik", "dataset"]
df = df[col_order]

out_path = os.path.join(OUT, "dim_naprava.csv")
df.to_csv(out_path, index=False, encoding="utf-8-sig")
print(f"Shranjeno: {out_path}  ({len(df)} vrstic, vir: {source_note})")
print(df.to_string())
