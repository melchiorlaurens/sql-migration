"""Extrait un GP de référence (raceid=1132) depuis PostgreSQL (ergastf1) pour créer
un payload d'écriture W1 (raceid=9999) réutilisable dans Postgres, MongoDB et Neo4j.

Dépendance : pip install "psycopg[binary]"  (ou : uv run --with "psycopg[binary]" benchmark/generate_w1.py)
"""

import json
import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
OUT_DIR = Path("benchmark")
SOURCE_RACE_ID = 1132  # British Grand Prix 2024 (20 résultats réels)
TEST_RACE_ID = 9999

SQL_RACE = """
SELECT r.raceid, r.year, r.round, r.circuitid, r.name, r.date, r."time",
       c.circuitref, c.name AS circuit_name, c.location, c.country
FROM ergastf1.races r
JOIN ergastf1.circuits c ON c.circuitid = r.circuitid
WHERE r.raceid = %s;
"""

SQL_RESULTS = """
SELECT res.driverid, d.driverref,
       d.forename || ' ' || d.surname AS driver_name, d.code AS driver_code,
       res.constructorid, con.constructorref, con.name AS constructor_name,
       res.number, res.grid, res."position", res.positiontext, res.positionorder,
       res.points, res.laps, res."time", res.milliseconds,
       res.fastestlap, res.rank, res.fastestlaptime, res.fastestlapspeed,
       res.statusid, s.status
FROM ergastf1.results res
JOIN ergastf1.drivers d ON d.driverid = res.driverid
JOIN ergastf1.constructors con ON con.constructorid = res.constructorid
JOIN ergastf1.status s ON s.statusid = res.statusid
WHERE res.raceid = %s
ORDER BY res.positionorder;
"""


def sql_literal(val) -> str:
    if val is None:
        return "NULL"
    if isinstance(val, str):
        return "'" + val.replace("'", "''") + "'"
    return str(val)


def main():
    OUT_DIR.mkdir(exist_ok=True)

    with psycopg.connect(PG_DSN, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(SQL_RACE, (SOURCE_RACE_ID,))
            src_race = cur.fetchone()
            if not src_race:
                raise RuntimeError(f"Course {SOURCE_RACE_ID} introuvable dans ergastf1.races")

            cur.execute(SQL_RESULTS, (SOURCE_RACE_ID,))
            src_results = cur.fetchall()

    results_payload = [
        {
            "resultId": 99900 + idx,
            "raceId": TEST_RACE_ID,
            "driverId": row["driverid"],
            "driverRef": row["driverref"],
            "driverName": row["driver_name"],
            "driverCode": row["driver_code"],
            "constructorId": row["constructorid"],
            "constructorRef": row["constructorref"],
            "constructorName": row["constructor_name"],
            "number": row["number"],
            "grid": row["grid"],
            "position": row["position"],
            "positionText": row["positiontext"],
            "positionOrder": row["positionorder"],
            "points": row["points"],
            "laps": row["laps"],
            "time": row["time"],
            "milliseconds": row["milliseconds"],
            "fastestLap": row["fastestlap"],
            "rank": row["rank"],
            "fastestLapTime": row["fastestlaptime"],
            "fastestLapSpeed": row["fastestlapspeed"],
            "statusId": row["statusid"],
            "status": row["status"],
        }
        for idx, row in enumerate(src_results, start=1)
    ]

    payload = {
        "race": {
            "raceId": TEST_RACE_ID,
            "year": 2026,
            "round": 25,
            "circuitId": src_race["circuitid"],
            "name": "Test Benchmark Grand Prix",
            "date": "2026-12-13",
            "time": "14:00:00",
            "url": f"https://benchmark.local/races/{TEST_RACE_ID}",
            "circuit": {
                "circuitId": src_race["circuitid"],
                "circuitRef": src_race["circuitref"],
                "name": src_race["circuit_name"],
                "location": src_race["location"],
                "country": src_race["country"],
            },
        },
        "results": results_payload,
    }

    # 1. Fichier JSON commun aux 3 bases
    (OUT_DIR / "w1_payload.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    # 2. Fichier SQL d'insertion (tests manuels dans psql)
    r = payload["race"]
    rows_sql = ",\n".join(
        "    (" + ", ".join(sql_literal(item[k]) for k in [
            "resultId", "raceId", "driverId", "constructorId", "number", "grid",
            "position", "positionText", "positionOrder", "points", "laps",
            "time", "milliseconds", "fastestLap", "rank",
            "fastestLapTime", "fastestLapSpeed", "statusId",
        ]) + ")"
        for item in results_payload
    )
    insert_sql = f"""-- W1 : Insertion d'un nouveau Grand Prix (raceid = {TEST_RACE_ID}) et de ses 20 résultats
BEGIN;

INSERT INTO ergastf1.races (raceid, year, round, circuitid, name, date, "time", url)
VALUES ({r['raceId']}, {r['year']}, {r['round']}, {r['circuitId']}, {sql_literal(r['name'])}, {sql_literal(r['date'])}, {sql_literal(r['time'])}, {sql_literal(r['url'])});

INSERT INTO ergastf1.results (
    resultid, raceid, driverid, constructorid, number, grid,
    "position", positiontext, positionorder, points, laps,
    "time", milliseconds, fastestlap, rank, fastestlaptime, fastestlapspeed, statusid
) VALUES
{rows_sql};

COMMIT;
"""
    (OUT_DIR / "w1_insert.sql").write_text(insert_sql, encoding="utf-8")

    # 3. Fichier SQL de nettoyage (hors chronomètre)
    delete_sql = f"""-- W1 (nettoyage hors chronomètre) : Suppression du Grand Prix de test (raceid = {TEST_RACE_ID})
BEGIN;

DELETE FROM ergastf1.results WHERE raceid = {TEST_RACE_ID};
DELETE FROM ergastf1.races WHERE raceid = {TEST_RACE_ID};

COMMIT;
"""
    (OUT_DIR / "w1_delete.sql").write_text(delete_sql, encoding="utf-8")
    print(f"OK : {len(results_payload)} résultats extraits depuis PostgreSQL vers {OUT_DIR}/")


if __name__ == "__main__":
    main()
