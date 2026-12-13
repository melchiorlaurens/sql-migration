"""Migration PostgreSQL vers MongoDB.

Usage :
    python migrate_mongo.py

Variables d'environnement :
    PG_DSN    (défaut : postgresql://postgres:ergast@localhost:5432/ergast)
    MONGO_URI (défaut : mongodb://localhost:27017)
    MONGO_DB  (défaut : ergast)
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


# ---------------------------------------------------------------------------
# Utilitaires
# ---------------------------------------------------------------------------

def iso(val):
    """Convertit un date/time Postgres en chaîne ISO, ou retourne None."""
    if val is None:
        return None
    return val.isoformat()


def index_by(rows, key):
    """Construit un dictionnaire {row[key]: row} pour un lookup 1-vers-1."""
    indexed = {}
    for row in rows:
        indexed[row[key]] = row
    return indexed


def group_by(rows, *keys):
    """Regroupe les lignes par une ou plusieurs clés pour un lien 1-vers-N."""
    groups = defaultdict(list)
    for row in rows:
        if len(keys) == 1:
            k = row[keys[0]]
        else:
            k = tuple(row[c] for c in keys)
        groups[k].append(row)
    return groups


# ---------------------------------------------------------------------------
# Étape 1 : Extract (lecture des 9 tables retenues depuis PostgreSQL)
# ---------------------------------------------------------------------------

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

    raw = {}
    with psycopg.connect(dsn, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            for name, sql in queries.items():
                cur.execute(sql)
                raw[name] = cur.fetchall()
    return raw


# ---------------------------------------------------------------------------
# Étape 2 : Transform (construction pure des 5 collections MongoDB)
# ---------------------------------------------------------------------------

def build_circuits(raw_circuits):
    docs = []
    for c in raw_circuits:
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


def build_constructors(raw_constructors):
    docs = []
    for con in raw_constructors:
        docs.append({
            "_id": con["constructorid"],
            "constructorRef": con["constructorref"],
            "name": con["name"],
            "nationality": con["nationality"],
            "url": con["url"],
        })
    return docs


def build_drivers(raw_drivers, results_by_driver):
    docs = []
    for d in raw_drivers:
        driver_results = results_by_driver[d["driverid"]]
        wins = 0
        total_points = 0.0
        for res in driver_results:
            if res["position"] == 1:
                wins += 1
            total_points += float(res["points"])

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


def build_races(raw_races, seasons, circuits, drivers, constructors, statuses, results_by_race):
    docs = []
    for r in raw_races:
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


def build_driver_race_laps(races, circuits, drivers, laps_by_rd, pitstops_by_rd):
    # Union des couples (raceid, driverid) présents dans laptimes ou pitstops
    # pour ne perdre aucun arrêt aux stands même s'il n'y a pas de temps au tour.
    all_pairs = sorted(set(laps_by_rd.keys()) | set(pitstops_by_rd.keys()))

    docs = []
    for race_id, driver_id in all_pairs:
        race = races[race_id]
        circuit = circuits[race["circuitid"]]
        driver = drivers[driver_id]

        lap_by_num = index_by(laps_by_rd[(race_id, driver_id)], "lap")
        stops_by_lap = group_by(pitstops_by_rd[(race_id, driver_id)], "lap")
        all_lap_nums = sorted(set(lap_by_num.keys()) | set(stops_by_lap.keys()))

        lap_docs = []
        for lap_num in all_lap_nums:
            lt = lap_by_num.get(lap_num)
            pitstop_docs = []
            for ps in stops_by_lap[lap_num]:
                pitstop_docs.append({
                    "stop": ps["stop"],
                    "time": iso(ps["time"]),
                    "duration": ps["duration"],
                    "milliseconds": ps["milliseconds"],
                })

            lap_docs.append({
                "lap": lap_num,
                "position": lt["position"] if lt else None,
                "time": lt["time"] if lt else None,
                "milliseconds": lt["milliseconds"] if lt else None,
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


def transform_all(raw):
    # Lookups 1-vers-1 par clé primaire
    seasons = index_by(raw["seasons"], "year")
    circuits = index_by(raw["circuits"], "circuitid")
    constructors = index_by(raw["constructors"], "constructorid")
    drivers = index_by(raw["drivers"], "driverid")
    statuses = index_by(raw["statuses"], "statusid")
    races = index_by(raw["races"], "raceid")

    # Regroupements 1-vers-N
    results_by_race = group_by(raw["results"], "raceid")
    results_by_driver = group_by(raw["results"], "driverid")
    laps_by_rd = group_by(raw["laptimes"], "raceid", "driverid")
    pitstops_by_rd = group_by(raw["pitstops"], "raceid", "driverid")

    return {
        "circuits": build_circuits(raw["circuits"]),
        "constructors": build_constructors(raw["constructors"]),
        "drivers": build_drivers(raw["drivers"], results_by_driver),
        "races": build_races(
            raw["races"], seasons, circuits, drivers, constructors, statuses, results_by_race
        ),
        "driver_race_laps": build_driver_race_laps(
            races, circuits, drivers, laps_by_rd, pitstops_by_rd
        ),
    }


# ---------------------------------------------------------------------------
# Étape 3 : Load (reset + insertion par lots + index)
# ---------------------------------------------------------------------------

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


# ---------------------------------------------------------------------------
# Étape 4 : Validation & métriques
# ---------------------------------------------------------------------------

def validate_migration(db, raw):
    checks = [
        ("circuits", len(raw["circuits"]), db["circuits"].count_documents({})),
        ("constructors", len(raw["constructors"]), db["constructors"].count_documents({})),
        ("drivers", len(raw["drivers"]), db["drivers"].count_documents({})),
        ("races", len(raw["races"]), db["races"].count_documents({})),
    ]

    # Nombre total de results imbriqués dans races
    agg_results = list(db["races"].aggregate([
        {"$project": {"n": {"$size": "$results"}}},
        {"$group": {"_id": None, "total": {"$sum": "$n"}}},
    ]))
    mongo_results = agg_results[0]["total"] if agg_results else 0
    checks.append(("races.results", len(raw["results"]), mongo_results))

    # Nombre total de laptimes (tours avec milliseconds != null) et de pitstops
    agg_laps = list(db["driver_race_laps"].aggregate([
        {"$unwind": "$laps"},
        {"$group": {
            "_id": None,
            "laptimes": {"$sum": {"$cond": [{"$ne": ["$laps.milliseconds", None]}, 1, 0]}},
            "pitstops": {"$sum": {"$size": "$laps.pitstops"}},
        }},
    ]))
    mongo_laptimes = agg_laps[0]["laptimes"] if agg_laps else 0
    mongo_pitstops = agg_laps[0]["pitstops"] if agg_laps else 0
    checks.append(("driver_race_laps (laptimes)", len(raw["laptimes"]), mongo_laptimes))
    checks.append(("driver_race_laps (pitstops)", len(raw["pitstops"]), mongo_pitstops))

    # Cohérence des careerStats précalculés dans drivers
    pg_wins = sum(1 for r in raw["results"] if r["position"] == 1)
    pg_points = round(sum(float(r["points"]) for r in raw["results"]), 2)
    agg_stats = list(db["drivers"].aggregate([
        {"$group": {
            "_id": None,
            "racesCount": {"$sum": "$careerStats.racesCount"},
            "wins": {"$sum": "$careerStats.wins"},
            "totalPoints": {"$sum": "$careerStats.totalPoints"},
        }},
    ]))
    mongo_stats = agg_stats[0] if agg_stats else {"racesCount": 0, "wins": 0, "totalPoints": 0.0}
    checks.append(("drivers.careerStats.racesCount", len(raw["results"]), mongo_stats["racesCount"]))
    checks.append(("drivers.careerStats.wins", pg_wins, mongo_stats["wins"]))
    checks.append(("drivers.careerStats.totalPoints", pg_points, round(mongo_stats["totalPoints"], 2)))

    print("\n=== Validation PostgreSQL vs MongoDB ===")
    all_ok = True
    for label, expected, actual in checks:
        ok = expected == actual
        status = "OK" if ok else "ERREUR"
        print(f"  [{status}] {label:<32} Postgres={expected} | Mongo={actual}")
        if not ok:
            all_ok = False

    if not all_ok:
        raise RuntimeError("La validation a détecté au moins un écart entre PostgreSQL et MongoDB.")


def print_storage_stats(db):
    stats = db.command("dbStats")
    mb = 1024 * 1024
    print("\n=== Taille sur disque MongoDB ===")
    print(f"  Données (non compressées) : {stats['dataSize'] / mb:.2f} Mo")
    print(f"  Stockage disque (WiredTiger) : {stats['storageSize'] / mb:.2f} Mo")
    print(f"  Index : {stats['indexSize'] / mb:.2f} Mo")
    print(f"  Total disque (données + index) : {(stats['storageSize'] + stats['indexSize']) / mb:.2f} Mo")


def main():
    t0 = time.perf_counter()

    print("1/4 Extraction depuis PostgreSQL...")
    t_ext = time.perf_counter()
    raw = extract_from_postgres(PG_DSN)
    d_extract = time.perf_counter() - t_ext

    print("2/4 Transformation vers le schéma MongoDB...")
    t_tr = time.perf_counter()
    collections = transform_all(raw)
    d_transform = time.perf_counter() - t_tr

    with MongoClient(MONGO_URI) as client:
        db = client[MONGO_DB]

        print("3/4 Chargement dans MongoDB...")
        t_load = time.perf_counter()
        load_into_mongodb(db, collections)
        d_load = time.perf_counter() - t_load

        print("4/4 Création des index...")
        t_idx = time.perf_counter()
        create_indexes(db)
        d_idx = time.perf_counter() - t_idx

        d_total = time.perf_counter() - t0

        print("\n=== Temps de migration (ETL) ===")
        print(f"  Extract   : {d_extract:.2f} s")
        print(f"  Transform : {d_transform:.2f} s")
        print(f"  Load      : {d_load:.2f} s")
        print(f"  Indexes   : {d_idx:.2f} s")
        print(f"  Total     : {d_total:.2f} s")

        print(f"\n  Documents créés : {', '.join(f'{k}={len(v)}' for k, v in collections.items())}")
        print_storage_stats(db)
        validate_migration(db, raw)


if __name__ == "__main__":
    main()
