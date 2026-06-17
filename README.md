# ⚡ EV Parts Data Catalogue — Mini-projet Alternance

## 🎯 Objectif

Reproduire, à petite échelle, un **Data Catalogue de gouvernance** type Databricks Unity Catalog : pipeline ETL Bronze → Silver → Gold, exposition des Data Products via une UI de découverte, et **génération automatique du lineage et des métadonnées** (owner, domain, tags, niveau d'accès) à chaque exécution du pipeline — sans intervention manuelle.

Ce projet vise à démontrer, sur un cas concret (chaîne de données d'un fabricant de moteurs électriques), les compétences attendues pour le poste d'**alternant Data Platform Engineer** : architecture Bronze/Silver/Gold, gouvernance des données, et industrialisation via une application Python.

## 🏗️ Architecture

```
CSV (données brutes)
    ↓  [ingestion]
Bronze tables  (données brutes en base)
    ↓  [nettoyage SQL]
Silver tables  (données propres, typées)
    ↓  [jointures + agrégations]
Gold tables    (Data Products finaux)
    ↓
Catalogue App  (UI de découverte et gouvernance)
```

À chaque exécution du pipeline, les métadonnées (owner, domaine, tags, niveau d'accès) et le lineage Bronze → Silver → Gold sont **régénérés automatiquement** et alimentent directement le catalogue — aucune saisie manuelle requise.

Dans un environnement **Databricks réel**, les tables Bronze/Silver/Gold seraient des **tables Delta Lake** dans **Unity Catalog**, et l'application tournerait via **Databricks Apps**.

## 🚀 Lancer le projet (5 minutes)

```bash
pip install dash plotly pandas
python data/generate_data.py   
python pipeline.py 
            
python app/catalogue_app.py    # démarre l'app
```

Ouvrir : **http://localhost:8050**

## 🔄 Correspondance avec Databricks

| Ce projet (local) | Production Databricks |
|---|---|
| `SQLite` | `Delta Lake` sur Unity Catalog |
| `pandas.read_csv()` | `spark.read.csv()` |
| `df.to_sql()` | `df.write.format("delta")` |
| `conn.execute(SQL)` | `spark.sql(...)` |
| `Dash app (local)` | `Databricks App` |
| Fichiers CSV locaux | Azure Blob Storage / ADLS Gen2 |

## 🔮 Extensions possibles

- Connecter à **Azure Blob Storage** pour stocker les CSV dans le cloud
- Migrer vers **PySpark** avec `findspark` pour avoir du vrai Spark local
- Déployer sur **Databricks Community Edition** (gratuit)
- Ajouter une **authentification** sur les Data Products restreints
- Implémenter un vrai **workflow d'approbation** des demandes d'accès