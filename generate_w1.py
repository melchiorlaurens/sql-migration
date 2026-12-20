"""Génération des données et scripts pour W1 depuis PostgreSQL.

Usage :
    uv run python generate_w1.py
"""

import json
import os
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
QUERIES_DIR = Path(__file__).parent / "queries"
PG_DIR = QUERIES_DIR / "postgres"

SOURCE_RACE_ID = 1132  # British Grand Prix 2024 (20 résultats réels)

TEST_RACE_ID = 9999
TEST_RESULT_ID_BASE = 99900  # IDs fictifs 99901..99920 hors plage des resultid existants
TEST_YEAR = 2026
TEST_ROUND = 25
TEST_NAME = "Test Benchmark Grand Prix"
TEST_DATE = "2026-12-13"
TEST_TIME = "14:00:00"
TEST_URL = f"https://benchmark.local/races/{TEST_RACE_ID}"


def sql_literal(val):
    if val is None:
        return "NULL"
    if isinstance(val, str):
        return "'" + val.replace("'", "''") + "'"
    return str(val)


def extract_from_postgres(dsn):
    sql_circuit = """
        SELECT c.circuitid, c.name, c.location, c.country
        FROM ergastf1.races r
        JOIN ergastf1.circuits c ON c.circuitid = r.circuitid
        WHERE r.raceid = %s
    """
    sql_season = "SELECT url FROM ergastf1.seasons WHERE year = %s"
    sql_results = """
        SELECT res.*,
               d.driverref, d.forename, d.surname, d.code,
               con.constructorref, con.name AS constructor_name,
               s.status
        FROM ergastf1.results res
        JOIN ergastf1.drivers d ON d.driverid = res.driverid
        JOIN ergastf1.constructors con ON con.constructorid = res.constructorid
        JOIN ergastf1.status s ON s.statusid = res.statusid
        WHERE res.raceid = %s
        ORDER BY res.positionorder
    """

    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        circuit = conn.execute(sql_circuit, (SOURCE_RACE_ID,)).fetchone()
        season = conn.execute(sql_season, (TEST_YEAR,)).fetchone()
        results = conn.execute(sql_results, (SOURCE_RACE_ID,)).fetchall()

    if not circuit:
        raise RuntimeError(f"Course source {SOURCE_RACE_ID} introuvable")
    if not season:
        raise RuntimeError(f"Saison {TEST_YEAR} introuvable dans ergastf1.seasons")
    if not results:
        raise RuntimeError(f"Aucun résultat trouvé pour la course {SOURCE_RACE_ID}")

    return circuit, season["url"], results


def build_mongo_race(circuit, season_url, results):
    race_results = []
    for idx, res in enumerate(results, start=1):
        race_results.append({
            "resultId": TEST_RESULT_ID_BASE + idx,
            "number": res["number"],
            "grid": res["grid"],
            "position": res["position"],
            "positionText": res["positiontext"],
            "positionOrder": res["positionorder"],
            "points": float(res["points"]),
            "laps": res["laps"],
            "time": res["time"],
            "milliseconds": res["milliseconds"],
            "fastestLap": res["fastestlap"],
            "rank": res["rank"],
            "fastestLapTime": res["fastestlaptime"],
            "fastestLapSpeed": res["fastestlapspeed"],
            "status": res["status"],
            "driver": {
                "driverId": res["driverid"],
                "driverRef": res["driverref"],
                "forename": res["forename"],
                "surname": res["surname"],
                "code": res["code"],
            },
            "constructor": {
                "constructorId": res["constructorid"],
                "constructorRef": res["constructorref"],
                "name": res["constructor_name"],
            },
        })

    return {
        "_id": TEST_RACE_ID,
        "year": TEST_YEAR,
        "seasonUrl": season_url,
        "round": TEST_ROUND,
        "name": TEST_NAME,
        "date": TEST_DATE,
        "time": TEST_TIME,
        "url": TEST_URL,
        "fp1_date": None,
        "fp1_time": None,
        "fp2_date": None,
        "fp2_time": None,
        "fp3_date": None,
        "fp3_time": None,
        "quali_date": None,
        "quali_time": None,
        "sprint_date": None,
        "sprint_time": None,
        "circuit": {
            "circuitId": circuit["circuitid"],
            "name": circuit["name"],
            "location": circuit["location"],
            "country": circuit["country"],
        },
        "results": race_results,
    }


def build_neo4j_race(circuit):
    return {
        "raceId": TEST_RACE_ID,
        "year": TEST_YEAR,
        "round": TEST_ROUND,
        "circuitId": circuit["circuitid"],
        "name": TEST_NAME,
        "date": TEST_DATE,
        "time": TEST_TIME,
        "url": TEST_URL,
    }


def build_neo4j_results(results):
    neo4j_results = []
    for idx, res in enumerate(results, start=1):
        neo4j_results.append({
            "resultId": TEST_RESULT_ID_BASE + idx,
            "raceId": TEST_RACE_ID,
            "driverId": res["driverid"],
            "constructorId": res["constructorid"],
            "number": res["number"],
            "grid": res["grid"],
            "position": res["position"],
            "positionText": res["positiontext"],
            "positionOrder": res["positionorder"],
            "points": float(res["points"]),
            "laps": res["laps"],
            "time": res["time"],
            "milliseconds": res["milliseconds"],
            "fastestLap": res["fastestlap"],
            "rank": res["rank"],
            "fastestLapTime": res["fastestlaptime"],
            "fastestLapSpeed": res["fastestlapspeed"],
            "statusId": res["statusid"],
        })
    return neo4j_results


def build_insert_sql(circuit, results):
    rows_sql = []
    for idx, res in enumerate(results, start=1):
        values = [
            TEST_RESULT_ID_BASE + idx,
            TEST_RACE_ID,
            res["driverid"],
            res["constructorid"],
            res["number"],
            res["grid"],
            res["position"],
            res["positiontext"],
            res["positionorder"],
            float(res["points"]),
            res["laps"],
            res["time"],
            res["milliseconds"],
            res["fastestlap"],
            res["rank"],
            res["fastestlaptime"],
            res["fastestlapspeed"],
            res["statusid"],
        ]
        rows_sql.append("    (" + ", ".join(sql_literal(v) for v in values) + ")")

    return f"""-- Insertion d'un nouveau Grand Prix
BEGIN;

INSERT INTO ergastf1.races (raceid, year, round, circuitid, name, date, "time", url)
VALUES ({TEST_RACE_ID}, {TEST_YEAR}, {TEST_ROUND}, {circuit['circuitid']}, {sql_literal(TEST_NAME)}, {sql_literal(TEST_DATE)}, {sql_literal(TEST_TIME)}, {sql_literal(TEST_URL)});

INSERT INTO ergastf1.results (
    resultid, raceid, driverid, constructorid, number, grid,
    "position", positiontext, positionorder, points, laps,
    "time", milliseconds, fastestlap, rank, fastestlaptime, fastestlapspeed, statusid
) VALUES
{",\n".join(rows_sql)};

COMMIT;
"""


def build_delete_sql():
    return f"""-- Suppression du Grand Prix de test
BEGIN;

DELETE FROM ergastf1.results WHERE raceid = {TEST_RACE_ID};
DELETE FROM ergastf1.races WHERE raceid = {TEST_RACE_ID};

COMMIT;
"""


def main():
    circuit, season_url, results = extract_from_postgres(PG_DSN)

    payload = {
        "mongo_race": build_mongo_race(circuit, season_url, results),
        "neo4j_race": build_neo4j_race(circuit),
        "neo4j_results": build_neo4j_results(results),
    }

    QUERIES_DIR.mkdir(exist_ok=True)
    PG_DIR.mkdir(exist_ok=True)
    (QUERIES_DIR / "w1_payload.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    (PG_DIR / "w1_insert.sql").write_text(build_insert_sql(circuit, results), encoding="utf-8")
    (PG_DIR / "w1_delete.sql").write_text(build_delete_sql(), encoding="utf-8")
    print(f"OK : {len(results)} résultats extraits depuis PostgreSQL vers {QUERIES_DIR}/")


if __name__ == "__main__":
    main()
