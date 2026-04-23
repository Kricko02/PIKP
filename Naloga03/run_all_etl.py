

import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))

ETL_SCRIPTS = [
    ("Datum",         "etl_datum.py"),
    ("Lokacija",      "etl_lokacija.py"),
    ("Izdelek",       "etl_izdelek.py"),
    ("Naprava",       "etl_naprava.py"),
    ("Praznik",       "etl_praznik.py"),
    ("Zaloga",        "etl_zaloga.py"),
    ("Trzna Analiza", "etl_trzna_analiza.py"),
]

print("=" * 50)
print("  ETL - Dimenzijski model (Ekipa 3, Naloga 3)")
print("=" * 50)

errors = []
for name, script in ETL_SCRIPTS:
    print(f"\n{'-'*60}")
    print(f"  Dimenzija: {name}")
    print(f"{'-'*60}")
    result = subprocess.run(
        [sys.executable, os.path.join(BASE, script)],
        capture_output=False
    )
    if result.returncode != 0:
        errors.append(script)
        print(f"  [NAPAKA] {script} se je končal z napako.")

print(f"\n{'='*50}")
if errors:
    print(f"  Koncano z napakami: {errors}")
else:
    print("  Vse transformacije uspesno zakljucene!")
    print(f"  Izhodne datoteke: {os.path.join(BASE, 'output')}/")
print("=" * 50)
