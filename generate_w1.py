"""Génération des scripts SQL pour le test d'écriture W1 depuis PostgreSQL

Usage :
    python generate_w1.py
"""

import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
OUT_DIR = Path("benchmark")

SOURCE_RACE_ID = 1132  # British Grand Prix 2024 (20 résultats réels)
TEST_RACE_ID = 9999


# Utilitaires

def sql_literal(val):
    """Formate une valeur Python en littéral SQL."""
    if val is None:
        return "NULL"
    if isinstance(val, str):
        return "'" + val.replace("'", "''") + "'"
    return str(val)


# Extract

def extract_from_postgres(dsn):
    sql = (
        f"SELECT * FROM ergastf1.results "
        f"WHERE raceid = {SOURCE_RACE_ID} "
        f"ORDER BY positionorder"
    )
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        results = conn.execute(sql).fetchall()

    if not results:
        raise RuntimeError(f"Aucun résultat trouvé pour la course {SOURCE_RACE_ID}")
    return results


# Transform

def build_insert_sql(results):
    rows_sql = []
    for idx, res in enumerate(results, start=1):
        values = [
            99900 + idx,
            TEST_RACE_ID,
            res["driverid"],
            res["constructorid"],
            res["number"],
            res["grid"],
            res["position"],
            res["positiontext"],
            res["positionorder"],
            res["points"],
            res["laps"],
            res["time"],
            res["milliseconds"],
            res["fastestlap"],
            res["rank"],
            res["fastestlaptime"],
            res["fastestlapspeed"],
            res["statusid"],
        ]
        row = ", ".join(sql_literal(v) for v in values)
        rows_sql.append(f"    ({row})")

    values_block = ",\n".join(rows_sql)

    return f"""-- W1 : Insertion d'un nouveau Grand Prix (raceid = {TEST_RACE_ID}) et de ses {len(results)} résultats
BEGIN;

INSERT INTO ergastf1.races (raceid, year, round, circuitid, name, date, "time", url)
VALUES ({TEST_RACE_ID}, 2026, 25, 9, 'Test Benchmark Grand Prix', '2026-12-13', '14:00:00', 'https://benchmark.local/races/{TEST_RACE_ID}');

INSERT INTO ergastf1.results (
    resultid, raceid, driverid, constructorid, number, grid,
    "position", positiontext, positionorder, points, laps,
    "time", milliseconds, fastestlap, rank, fastestlaptime, fastestlapspeed, statusid
) VALUES
{values_block};

COMMIT;
"""


def build_delete_sql():
    return f"""-- W1 (nettoyage hors chronomètre) : Suppression du Grand Prix de test (raceid = {TEST_RACE_ID})
BEGIN;

DELETE FROM ergastf1.results WHERE raceid = {TEST_RACE_ID};
DELETE FROM ergastf1.races WHERE raceid = {TEST_RACE_ID};

COMMIT;
"""


# Load

def write_sql_files(out_dir, insert_sql, delete_sql):
    out_dir.mkdir(exist_ok=True)
    (out_dir / "w1_insert.sql").write_text(insert_sql, encoding="utf-8")
    (out_dir / "w1_delete.sql").write_text(delete_sql, encoding="utf-8")


def main():
    results = extract_from_postgres(PG_DSN)
    insert_sql = build_insert_sql(results)
    delete_sql = build_delete_sql()
    write_sql_files(OUT_DIR, insert_sql, delete_sql)

    print(f"OK : {len(results)} résultats extraits depuis PostgreSQL vers {OUT_DIR}/")


if __name__ == "__main__":
    main()
