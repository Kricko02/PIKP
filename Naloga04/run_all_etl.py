

import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))

ETL_SCRIPTS = [
    ("Prodaja (tabela dejstev)", "etl_prodaja.py"),
]

print("=" * 60)
print("  ETL - Tabela dejstev (Ekipa 3, Naloga 4)")
print("  Dimenzije so ze pripravljene v Naloga03/output/")
print("=" * 60)

errors = []
for name, script in ETL_SCRIPTS:
    print(f"\n{'-'*60}")
    print(f"  Tabela: {name}")
    print(f"{'-'*60}")
    result = subprocess.run(
        [sys.executable, os.path.join(BASE, script)],
        capture_output=False
    )
    if result.returncode != 0:
        errors.append(script)
        print(f"  [NAPAKA] {script} se je koncal z napako.")

print(f"\n{'='*60}")
if errors:
    print(f"  Koncano z napakami: {errors}")
else:
    print("  Vse transformacije uspesno zakljucene!")
    print(f"  Izhodne datoteke: {os.path.join(BASE, 'output')}/")
print("=" * 60)
