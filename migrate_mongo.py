"""Migration PostgreSQL vers MongoDB

Usage :
    python migrate_mongo.py
"""

from collections import defaultdict
import os
import time

import psycopg
from psycopg.rows import dict_row
from pymongo import ASCENDING, DESCENDING, MongoClient

PG_DSN = os.getenv("PG_DSN", "postgresql://postgres:ergast@localhost:5432/ergast")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGO_DB", "ergast")

BATCH_SIZE = 2000

INDEXES = {
    "races": [
        [("year", ASCENDING), ("name", ASCENDING)],
        [("results.constructor.constructorRef", ASCENDING)],
        [("results.driver.surname", ASCENDING)],
        [("results.driver.driverId", ASCENDING)],
    ],
    "driver_race_laps": [
        [("race.year", ASCENDING), ("race.name", ASCENDING), ("driver.surname", ASCENDING)],
    ],
    "drivers": [
        [("careerStats.wins", DESCENDING), ("careerStats.totalPoints", DESCENDING)],
    ],
    "constructors": [
        [("constructorRef", ASCENDING)],
    ],
}


# Utilitaires

def iso(val):
    """Convertit un date/time Postgres en chaîne ISO, ou retourne None."""
    if val is None:
        return None
    return val.isoformat()


def row_by_key(rows, key):
    """Construit un dictionnaire {row[key]: row} pour retrouver une ligne par sa clé."""
    indexed = {}
    for row in rows:
        indexed[row[key]] = row
    return indexed


def rows_by_keys(rows, *keys):
    """Regroupe dans une liste toutes les lignes qui partagent la même clé."""
    groups = defaultdict(list)
    for row in rows:
        if len(keys) == 1:
            k = row[keys[0]]
        else:
            k = tuple(row[c] for c in keys)
        groups[k].append(row)
    return groups


# Extract

def extract_from_postgres(dsn):
    queries = {
        "seasons": "SELECT * FROM ergastf1.seasons",
        "circuits": "SELECT * FROM ergastf1.circuits",
        "constructors": "SELECT * FROM ergastf1.constructors",
        "drivers": "SELECT * FROM ergastf1.drivers",
        "statuses": "SELECT * FROM ergastf1.status",
        "races": "SELECT * FROM ergastf1.races",
        "results": "SELECT * FROM ergastf1.results ORDER BY raceid, positionorder",
        "pitstops": "SELECT * FROM ergastf1.pitstops ORDER BY raceid, driverid, lap, stop",
        "laptimes": "SELECT * FROM ergastf1.laptimes ORDER BY raceid, driverid, lap",
    }

    postgres_tables_rows = {}
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        for name, sql in queries.items():
            postgres_tables_rows[name] = conn.execute(sql).fetchall()
    return postgres_tables_rows


# Transform

def build_circuits(circuits):
    docs = []
    for c in circuits:
        docs.append({
            "_id": c["circuitid"],
            "circuitRef": c["circuitref"],
            "name": c["name"],
            "location": c["location"],
            "country": c["country"],
            "lat": c["lat"],
            "lng": c["lng"],
            "alt": c["alt"],
            "url": c["url"],
        })
    return docs


def build_constructors(constructors):
    docs = []
    for con in constructors:
        docs.append({
            "_id": con["constructorid"],
            "constructorRef": con["constructorref"],
            "name": con["name"],
            "nationality": con["nationality"],
            "url": con["url"],
        })
    return docs


def build_drivers(drivers, results_by_driver):
    docs = []
    for d in drivers:
        driver_results = results_by_driver[d["driverid"]]
        wins = sum(1 for res in driver_results if res["position"] == 1)
        total_points = sum(float(res["points"]) for res in driver_results)

        docs.append({
            "_id": d["driverid"],
            "driverRef": d["driverref"],
            "number": d["number"],
            "code": d["code"],
            "forename": d["forename"],
            "surname": d["surname"],
            "dob": iso(d["dob"]),
            "nationality": d["nationality"],
            "url": d["url"],
            "careerStats": {
                "racesCount": len(driver_results),
                "wins": wins,
                "totalPoints": total_points,
            },
        })
    return docs


def build_races(races, seasons, circuits, drivers, constructors, statuses, results_by_race):
    docs = []
    for r in races:
        circuit = circuits[r["circuitid"]]
        season = seasons.get(r["year"])

        race_results = []
        for res in results_by_race[r["raceid"]]:
            driver = drivers[res["driverid"]]
            constructor = constructors[res["constructorid"]]
            status = statuses[res["statusid"]]

            race_results.append({
                "resultId": res["resultid"],
                "number": res["number"],
                "grid": res["grid"],
                "position": res["position"],
                "positionText": res["positiontext"],
                "positionOrder": res["positionorder"],
                "points": res["points"],
                "laps": res["laps"],
                "time": res["time"],
                "milliseconds": res["milliseconds"],
                "fastestLap": res["fastestlap"],
                "rank": res["rank"],
                "fastestLapTime": res["fastestlaptime"],
                "fastestLapSpeed": res["fastestlapspeed"],
                "status": status["status"],
                "driver": {
                    "driverId": driver["driverid"],
                    "driverRef": driver["driverref"],
                    "forename": driver["forename"],
                    "surname": driver["surname"],
                    "code": driver["code"],
                },
                "constructor": {
                    "constructorId": constructor["constructorid"],
                    "constructorRef": constructor["constructorref"],
                    "name": constructor["name"],
                },
            })

        docs.append({
            "_id": r["raceid"],
            "year": r["year"],
            "seasonUrl": season["url"] if season else None,
            "round": r["round"],
            "name": r["name"],
            "date": iso(r["date"]),
            "time": iso(r["time"]),
            "url": r["url"],
            "fp1_date": iso(r["fp1_date"]),
            "fp1_time": iso(r["fp1_time"]),
            "fp2_date": iso(r["fp2_date"]),
            "fp2_time": iso(r["fp2_time"]),
            "fp3_date": iso(r["fp3_date"]),
            "fp3_time": iso(r["fp3_time"]),
            "quali_date": iso(r["quali_date"]),
            "quali_time": iso(r["quali_time"]),
            "sprint_date": iso(r["sprint_date"]),
            "sprint_time": iso(r["sprint_time"]),
            "circuit": {
                "circuitId": circuit["circuitid"],
                "name": circuit["name"],
                "location": circuit["location"],
                "country": circuit["country"],
            },
            "results": race_results,
        })
    return docs


def build_driver_race_laps(races, circuits, drivers, laps_by_race_driver, pitstops_by_race_driver):
    # Certains couples (raceid, driverid) ont un arrêt aux stands sans temps de tour et vice-versa
    all_driver_race_pairs = sorted(
        set(laps_by_race_driver.keys()) | set(pitstops_by_race_driver.keys())
    )

    docs = []
    for race_id, driver_id in all_driver_race_pairs:
        race = races[race_id]
        circuit = circuits[race["circuitid"]]
        driver = drivers[driver_id]

        race_driver_lap_by_number = row_by_key(laps_by_race_driver[(race_id, driver_id)], "lap")
        race_driver_pitstops_by_lap = rows_by_keys(pitstops_by_race_driver[(race_id, driver_id)], "lap")
        all_lap_numbers = sorted(
            set(race_driver_lap_by_number.keys()) | set(race_driver_pitstops_by_lap.keys())
        )

        lap_docs = []
        for lap_num in all_lap_numbers:
            lap_row = race_driver_lap_by_number.get(lap_num)
            pitstop_docs = []
            for ps in race_driver_pitstops_by_lap[lap_num]:
                pitstop_docs.append({
                    "stop": ps["stop"],
                    "time": iso(ps["time"]),
                    "duration": ps["duration"],
                    "milliseconds": ps["milliseconds"],
                })

            lap_docs.append({
                "lap": lap_num,
                "position": lap_row["position"] if lap_row else None,
                "time": lap_row["time"] if lap_row else None,
                "milliseconds": lap_row["milliseconds"] if lap_row else None,
                "pitstops": pitstop_docs,
            })

        docs.append({
            "_id": f"{race_id}_{driver_id}",
            "race": {
                "raceId": race["raceid"],
                "year": race["year"],
                "name": race["name"],
            },
            "circuit": {
                "circuitId": circuit["circuitid"],
                "name": circuit["name"],
                "country": circuit["country"],
            },
            "driver": {
                "driverId": driver["driverid"],
                "forename": driver["forename"],
                "surname": driver["surname"],
            },
            "laps": lap_docs,
        })
    return docs


def transform_all(postgres_tables_rows):
    seasons = row_by_key(postgres_tables_rows["seasons"], "year")
    circuits = row_by_key(postgres_tables_rows["circuits"], "circuitid")
    constructors = row_by_key(postgres_tables_rows["constructors"], "constructorid")
    drivers = row_by_key(postgres_tables_rows["drivers"], "driverid")
    statuses = row_by_key(postgres_tables_rows["statuses"], "statusid")
    races = row_by_key(postgres_tables_rows["races"], "raceid")

    results_by_race = rows_by_keys(postgres_tables_rows["results"], "raceid")
    results_by_driver = rows_by_keys(postgres_tables_rows["results"], "driverid")
    laps_by_race_driver = rows_by_keys(postgres_tables_rows["laptimes"], "raceid", "driverid")
    pitstops_by_race_driver = rows_by_keys(postgres_tables_rows["pitstops"], "raceid", "driverid")

    return {
        "circuits": build_circuits(postgres_tables_rows["circuits"]),
        "constructors": build_constructors(postgres_tables_rows["constructors"]),
        "drivers": build_drivers(postgres_tables_rows["drivers"], results_by_driver),
        "races": build_races(
            postgres_tables_rows["races"],
            seasons,
            circuits,
            drivers,
            constructors,
            statuses,
            results_by_race,
        ),
        "driver_race_laps": build_driver_race_laps(
            races, circuits, drivers, laps_by_race_driver, pitstops_by_race_driver
        ),
    }


# Load

def insert_in_batches(collection, docs, batch_size=BATCH_SIZE):
    for i in range(0, len(docs), batch_size):
        collection.insert_many(docs[i : i + batch_size], ordered=False)


def load_into_mongodb(db, collections):
    for name, docs in collections.items():
        db[name].drop()
        if docs:
            insert_in_batches(db[name], docs)


def create_indexes(db):
    for col_name, index_list in INDEXES.items():
        for keys in index_list:
            db[col_name].create_index(keys)


# Validation

def validate_migration(db, postgres_tables_rows):
    for col in ("circuits", "constructors", "drivers", "races"):
        assert db[col].count_documents({}) == len(postgres_tables_rows[col]), f"Écart sur {col}"

    mongo_results = 0
    for doc in db["races"].find({}, {"results": 1}):
        mongo_results += len(doc["results"])
    assert mongo_results == len(postgres_tables_rows["results"]), "Écart sur races.results"

    mongo_laptimes = 0
    mongo_pitstops = 0
    for doc in db["driver_race_laps"].find({}, {"laps.milliseconds": 1, "laps.pitstops": 1}):
        for lap in doc["laps"]:
            if lap["milliseconds"] is not None:
                mongo_laptimes += 1
            mongo_pitstops += len(lap["pitstops"])

    assert mongo_laptimes == len(postgres_tables_rows["laptimes"]), "Écart sur laptimes"
    assert mongo_pitstops == len(postgres_tables_rows["pitstops"]), "Écart sur pitstops"

    print("\nTests élémentaires de migration validés")


def main():
    t0 = time.perf_counter()
    postgres_tables_rows = extract_from_postgres(PG_DSN)
    t1 = time.perf_counter()
    collections = transform_all(postgres_tables_rows)
    t2 = time.perf_counter()

    with MongoClient(MONGO_URI) as client:
        db = client[MONGO_DB]

        load_into_mongodb(db, collections)
        t3 = time.perf_counter()
        create_indexes(db)
        t4 = time.perf_counter()

        print("\n=== Temps de migration (ETL) ===")
        print(f"  Extraction depuis PostgreSQL : {t1 - t0:.2f} s")
        print(f"  Transformation en documents  : {t2 - t1:.2f} s")
        print(f"  Chargement dans MongoDB      : {t3 - t2:.2f} s")
        print(f"  Création des index           : {t4 - t3:.2f} s")
        print(f"  Total                        : {t4 - t0:.2f} s")

        print(f"\n  Documents créés : {', '.join(f'{k}={len(v)}' for k, v in collections.items())}")

        stats = db.command("dbStats", scale=1024 * 1024)
        total_mb = stats["storageSize"] + stats["indexSize"]
        print(f"  Taille disque MongoDB : données={stats['storageSize']:.2f} Mo, index={stats['indexSize']:.2f} Mo, total={total_mb:.2f} Mo")

        validate_migration(db, postgres_tables_rows)


if __name__ == "__main__":
    main()
