"""
Pipeline ETL Bronze ( archive brute )
                → Silver ( données nettoyées et typées )
                        → Gold ( Data Products prêts à la consommation )

en laissant le trace dans le (qui est owner, quel domaine, quels tags, quel niveau d'accès) 
    et le graphe de lineage (qui vient de quoi).                      
"""

import sqlite3
import pandas as pd
from datetime import datetime

DB_PATH = "data/catalogue.db"

# ============================================================
# SYSTÈME AUTOMATIQUE — registres globaux
# ============================================================

_lineage_registry = []

def track(sources, target, transform, product_id=None):
    for src in sources:
        _lineage_registry.append({
            "source":     src,
            "target":     target,
            "transform":  transform,
            "product_id": product_id,
            "tracked_at": datetime.now().isoformat()
        })

def extract_metadata(conn, table_name):
    row_count    = conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
    columns_info = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    columns      = [{"name": c[1], "type": c[2]} for c in columns_info]
    return {"row_count": row_count, "columns": columns, "column_count": len(columns)}

def log(msg):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}")

# ============================================================
# BRONZE — ingestion avec track() automatique
# ============================================================

def ingest_csv(conn, file, table_name):
    df = pd.read_csv(file)
    df["_ingested_at"] = datetime.now().isoformat()
    df.to_sql(table_name, conn, if_exists="replace", index=False)
    track(
        sources=[f"CSV:{file.split('/')[-1]}"],
        target=table_name,
        transform="Ingestion brute sans transformation"
    )
    log(f"   ✓ {table_name} ({len(df)} lignes) — lineage enregistré")

# ============================================================
# SILVER / GOLD — transformation avec track() + metadata auto
# ============================================================

def transform(conn, sql, target, sources, description, product_id=None):
    conn.execute(f"DROP TABLE IF EXISTS {target}")
    conn.execute(sql)
    track(sources=sources, target=target, transform=description, product_id=product_id)
    meta = extract_metadata(conn, target)
    log(f"   ✓ {target} ({meta['row_count']} lignes, {meta['column_count']} colonnes) — lineage + metadata OK")
    return meta

# ============================================================
# PIPELINE PRINCIPAL
# ============================================================

def run_pipeline():
    conn = sqlite3.connect(DB_PATH)

    # --- BRONZE ---
    log("🥉 BRONZE : ingestion brute...")
    ingest_csv(conn, "data/parts.csv",            "bronze_parts")
    ingest_csv(conn, "data/batches.csv",           "bronze_batches")
    ingest_csv(conn, "data/suppliers.csv",         "bronze_suppliers")
    ingest_csv(conn, "data/consumption_logs.csv",  "bronze_logs")

    # --- SILVER ---
    log("🥈 SILVER : nettoyage SQL...")

    transform(conn,
        sql="""
            CREATE TABLE silver_parts AS
            SELECT
                part_id,
                UPPER(TRIM(name))           AS name,
                type,
                TRIM(supplier)              AS supplier,
                criticality,
                CAST(unit_cost_eur AS REAL) AS unit_cost_eur,
                CAST(stock_qty AS INTEGER)  AS stock_qty,
                _ingested_at
            FROM bronze_parts
            WHERE part_id IS NOT NULL AND name IS NOT NULL
        """,
        target="silver_parts",
        sources=["bronze_parts"],
        description="Trim, majuscules, typage numérique, filtre nulls"
    )

    transform(conn,
        sql="""
            CREATE TABLE silver_batches AS
            SELECT
                batch_id, part_id,
                DATE(production_date)        AS production_date,
                CAST(quantity AS INTEGER)    AS quantity,
                quality_status,
                CAST(defect_rate AS REAL)    AS defect_rate,
                _ingested_at
            FROM bronze_batches
            WHERE batch_id IS NOT NULL
              AND quality_status IN ('OK','NOK','PENDING')
        """,
        target="silver_batches",
        sources=["bronze_batches"],
        description="Filtre qualité valide, conversion date et types numériques"
    )

    transform(conn,
        sql="""
            CREATE TABLE silver_suppliers AS
            SELECT
                TRIM(name)                      AS name,
                UPPER(country)                  AS country,
                certifications,
                CAST(lead_time_days AS INTEGER) AS lead_time_days,
                _ingested_at
            FROM bronze_suppliers
            WHERE name IS NOT NULL
        """,
        target="silver_suppliers",
        sources=["bronze_suppliers"],
        description="Normalisation pays majuscules, typage lead_time"
    )

    # --- GOLD ---
    log("🥇 GOLD : Data Products finaux...")

    transform(conn,
        sql="""
            CREATE TABLE gold_parts_product AS
            SELECT
                p.part_id, p.name, p.type, p.criticality,
                p.unit_cost_eur, p.stock_qty,
                s.country        AS supplier_country,
                s.certifications AS supplier_certs,
                s.lead_time_days
            FROM silver_parts p
            LEFT JOIN silver_suppliers s ON p.supplier = s.name
        """,
        target="gold_parts_product",
        sources=["silver_parts", "silver_suppliers"],
        description="JOIN composants + fournisseurs — vue inventaire complète",
        product_id="DP001"
    )

    transform(conn,
        sql="""
            CREATE TABLE gold_batches_product AS
            SELECT
                b.batch_id, b.part_id, p.name AS part_name,
                p.criticality, b.production_date, b.quantity,
                b.quality_status,
                ROUND(b.defect_rate * 100, 2) AS defect_pct
            FROM silver_batches b
            LEFT JOIN silver_parts p ON b.part_id = p.part_id
        """,
        target="gold_batches_product",
        sources=["silver_batches", "silver_parts"],
        description="JOIN lots + composants, calcul taux défauts en %",
        product_id="DP002"
    )

    transform(conn,
        sql="""
            CREATE TABLE gold_supplier_quality AS
            SELECT
                p.supplier, s.country, s.certifications, s.lead_time_days,
                COUNT(DISTINCT p.part_id)        AS nb_parts,
                ROUND(AVG(b.defect_rate)*100, 2) AS avg_defect_pct,
                SUM(b.quantity)                  AS total_produced
            FROM silver_parts p
            LEFT JOIN silver_batches  b ON p.part_id  = b.part_id
            LEFT JOIN silver_suppliers s ON p.supplier = s.name
            GROUP BY p.supplier, s.country, s.certifications, s.lead_time_days
        """,
        target="gold_supplier_quality",
        sources=["silver_parts", "silver_batches", "silver_suppliers"],
        description="Agrégation KPI fournisseurs : défauts, pièces, production totale",
        product_id="DP003"
    )

    # --- LINEAGE automatique sauvegardé en base ---
    log("💾 Sauvegarde du lineage automatique...")
    conn.execute("DROP TABLE IF EXISTS catalogue_lineage")
    conn.execute("""
        CREATE TABLE catalogue_lineage (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            source      TEXT,
            target      TEXT,
            transform   TEXT,
            product_id  TEXT,
            tracked_at  TEXT
        )
    """)
    conn.executemany(
        "INSERT INTO catalogue_lineage(source,target,transform,product_id,tracked_at) VALUES(?,?,?,?,?)",
        [(e["source"], e["target"], e["transform"], e.get("product_id"), e["tracked_at"])
         for e in _lineage_registry]
    )
    log(f"   ✓ {len(_lineage_registry)} liens enregistrés automatiquement")

    # --- CATALOGUE METADATA automatique ---
    log("📚 Génération automatique des métadonnées...")
    conn.execute("DROP TABLE IF EXISTS catalogue_data_products")
    conn.execute("""
        CREATE TABLE catalogue_data_products (
            product_id    TEXT PRIMARY KEY,
            name          TEXT NOT NULL,
            owner         TEXT,
            domain        TEXT,
            description   TEXT,
            source_table  TEXT,
            access_level  TEXT,
            tags          TEXT,
            row_count     INTEGER,
            column_count  INTEGER,
            columns_json  TEXT,
            created_at    TEXT,
            last_updated  TEXT
        )
    """)

    # Seules infos métier à écrire à la main — tout le reste est extrait automatiquement
    products = [
        {
            "product_id":   "DP001",
            "table":        "gold_parts_product",
            "name":         "Parts & Inventory",
            "owner":        "data_engineer",
            "domain":       "supply_chain",
            "description":  "Vue complète des composants EV avec informations fournisseur.",
            "access_level": "restricted",
            "tags":         "inventory,supply_chain,certified,v1",
            "created_at":   datetime(2024, 1, 15).isoformat(),
        },
        {
            "product_id":   "DP002",
            "table":        "gold_batches_product",
            "name":         "Production Quality",
            "owner":        "quality_manager",
            "domain":       "quality",
            "description":  "Suivi qualité par lot de production avec taux de défauts.",
            "access_level": "public",
            "tags":         "quality,production,critical,v1",
            "created_at":   datetime(2024, 2, 1).isoformat(),
        },
        {
            "product_id":   "DP003",
            "table":        "gold_supplier_quality",
            "name":         "Supplier Scorecard",
            "owner":        "data_steward",
            "domain":       "procurement",
            "description":  "Scorecard fournisseurs : qualité, délais, certifications ISO.",
            "access_level": "restricted",
            "tags":         "procurement,kpi,certified,sensitive",
            "created_at":   datetime(2024, 3, 10).isoformat(),
        },
    ]

    import json
    for p in products:
        # row_count, column_count, columns_json — extraits AUTOMATIQUEMENT
        meta = extract_metadata(conn, p["table"])
        conn.execute("""
            INSERT INTO catalogue_data_products VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """, (
            p["product_id"], p["name"], p["owner"], p["domain"],
            p["description"], p["table"], p["access_level"], p["tags"],
            meta["row_count"],
            meta["column_count"],
            json.dumps(meta["columns"]),
            p["created_at"],
            datetime.now().isoformat()
        ))
        log(f"   ✓ {p['name']} — {meta['row_count']} lignes | {meta['column_count']} colonnes : {[c['name'] for c in meta['columns']]}")

    conn.commit()
    conn.close()
    log("✅ Pipeline terminé — catalogue.db prêt")

if __name__ == "__main__":
    run_pipeline()