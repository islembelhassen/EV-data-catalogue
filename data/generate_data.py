"""
Script de génération de données fictives - EV Parts Data Catalogue
Simule la chaîne de données d'un fabricant de moteurs électriques (type Emotors)

"""

import csv
import random
from datetime import datetime, timedelta

random.seed(42)

# --- DONNÉES DE RÉFÉRENCE ---
PARTS = [
    ("P001", "Rotor principal",       "Rotor",    "Stellantis Parts", "critical"),
    ("P002", "Stator cuivré 400V",    "Stator",   "Nidec Composants", "critical"),
    ("P003", "Roulement SKF 6205",    "Roulement","SKF France",       "standard"),
    ("P004", "Capteur température",   "Capteur",  "Bosch eMobility",  "standard"),
    ("P005", "Bobinage cuivre 2mm",   "Bobinage", "Nexans EV",        "high"),
    ("P006", "Carter aluminium",      "Carter",   "Fonderie Alsace",  "standard"),
    ("P007", "Arbre de transmission", "Arbre",    "GKN Automotive",   "high"),
    ("P008", "Joint torique EPDM",    "Joint",    "Parker Hannifin",  "low"),
    ("P009", "Aimant NdFeB N52",      "Aimant",   "Arnold Magnetic",  "critical"),
    ("P010", "Capteur Hall 3D",       "Capteur",  "Allegro Micro",    "high"),
]

SUPPLIERS = [
    ("Stellantis Parts", "FR", "ISO9001,IATF16949", 5),
    ("Nidec Composants", "JP", "ISO9001,ISO14001",  8),
    ("SKF France",       "FR", "ISO9001",           3),
    ("Bosch eMobility",  "DE", "ISO9001,IATF16949", 4),
    ("Nexans EV",        "FR", "ISO9001,ISO14001",  7),
    ("Fonderie Alsace",  "FR", "ISO9001",           6),
    ("GKN Automotive",   "UK", "IATF16949",         5),
    ("Parker Hannifin",  "US", "ISO9001",           10),
    ("Arnold Magnetic",  "US", "ISO9001",           14),
    ("Allegro Micro",    "US", "ISO9001,AEC-Q100",  9),
]

# --- GENERATION parts.csv ---
with open("/home/claude/ev_data_catalogue/data/parts.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["part_id","name","type","supplier","criticality","unit_cost_eur","stock_qty"])
    for pid, name, ptype, supplier, crit in PARTS:
        cost = round(random.uniform(5, 850), 2)
        stock = random.randint(10, 500)
        w.writerow([pid, name, ptype, supplier, crit, cost, stock])

# --- GENERATION suppliers.csv ---
with open("/home/claude/ev_data_catalogue/data/suppliers.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["name","country","certifications","lead_time_days"])
    for row in SUPPLIERS:
        w.writerow(row)

# --- GENERATION batches.csv (lots de production) ---
with open("/home/claude/ev_data_catalogue/data/batches.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["batch_id","part_id","production_date","quantity","quality_status","defect_rate"])
    for i in range(50):
        pid = random.choice(PARTS)[0]
        date = datetime(2024, 1, 1) + timedelta(days=random.randint(0, 365))
        qty = random.randint(20, 200)
        status = random.choices(["OK", "NOK", "PENDING"], weights=[75, 10, 15])[0]
        defect = round(random.uniform(0, 0.08), 3) if status != "OK" else round(random.uniform(0, 0.01), 3)
        w.writerow([f"B{i+1:03d}", pid, date.strftime("%Y-%m-%d"), qty, status, defect])

# --- GENERATION consumption_logs.csv (qui accède à quoi) ---
users = ["data_analyst_1", "bi_engineer", "ml_engineer", "data_steward", "prod_manager"]
tables = ["gold.parts_product", "gold.batches_product", "gold.supplier_quality", "silver.parts", "silver.batches"]
with open("/home/claude/ev_data_catalogue/data/consumption_logs.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["log_id","user","table_name","access_date","query_type","duration_ms"])
    for i in range(200):
        date = datetime(2024, 6, 1) + timedelta(days=random.randint(0, 180))
        w.writerow([
            f"L{i+1:04d}",
            random.choice(users),
            random.choice(tables),
            date.strftime("%Y-%m-%d %H:%M"),
            random.choice(["SELECT", "SELECT", "SELECT", "INSERT", "UPDATE"]),
            random.randint(50, 3000)
        ])

print("✅ Données générées dans data/")
print("   - parts.csv       (10 composants)")
print("   - suppliers.csv   (10 fournisseurs)")
print("   - batches.csv     (50 lots de production)")
print("   - consumption_logs.csv (200 logs d'accès)")

