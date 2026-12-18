"""Export des 9 tables Ergast depuis PostgreSQL en CSV pour Neo4j LOAD CSV.

Exporte les mêmes 9 tables que migrate_mongo.py

Usage :
    uv run python export_neo4j_csv.py
    OUT_DIR=/chemin/vers/neo4j/import/f1 uv run python export_neo4j_csv.py
"""

import os
from pathlib import Path
import time

import psycopg

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
OUT_DIR = Path(os.getenv("OUT_DIR", "neo4j_import/f1"))

TABLES = [
    "seasons",
    "circuits",
    "drivers",
    "constructors",
    "status",
    "races",
    "results",
    "laptimes",
    "pitstops",
]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()
    sizes = []

    print(f"=== Export CSV PostgreSQL -> {OUT_DIR.resolve()} ===")
    with psycopg.connect(PG_DSN) as conn, conn.cursor() as cur:
        for table in TABLES:
            target = OUT_DIR / f"{table}.csv"
            sql = f"COPY ergastf1.{table} TO STDOUT WITH (FORMAT CSV, HEADER)"
            with cur.copy(sql) as copy, target.open("wb") as f:
                f.writelines(copy)
                size_mb = f.tell() / 1024**2
            sizes.append(size_mb)
            print(f"  {target.name:<18} {size_mb:6.2f} Mo")

    print(f"  Total : {len(sizes)} fichiers, {sum(sizes):.2f} Mo en {time.perf_counter() - t0:.2f} s")


if __name__ == "__main__":
    main()
