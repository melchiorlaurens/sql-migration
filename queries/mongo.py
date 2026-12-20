"""Requêtes R1–R7 et W1–W2 pour MongoDB (pymongo)."""


def r1(db):
    return db.races.find_one(
        {"year": 2021, "name": "Monaco Grand Prix"},
        {
            "_id": 0,
            "year": 1,
            "round": 1,
            "name": 1,
            "date": 1,
            "circuit.name": 1,
            "circuit.location": 1,
            "circuit.country": 1,
            "results.positionOrder": 1,
            "results.grid": 1,
            "results.points": 1,
            "results.laps": 1,
            "results.time": 1,
            "results.status": 1,
            "results.driver.forename": 1,
            "results.driver.surname": 1,
            "results.driver.code": 1,
            "results.constructor.name": 1,
        },
    )


def r2(db):
    cursor = (
        db.drivers.find(
            {},
            {"forename": 1, "surname": 1, "nationality": 1, "careerStats": 1},
        )
        .sort([("careerStats.wins", -1), ("careerStats.totalPoints", -1)])
        .limit(20)
    )
    return list(cursor)


def r3(db):
    return db.driver_race_laps.find_one(
        {"race.year": 2021, "race.name": "Bahrain Grand Prix", "driver.surname": "Vettel"},
        {"_id": 0, "laps": 1},
    )


def r4(db):
    pipeline = [
        {"$match": {"race.year": {"$gte": 2014}}},
        {"$unwind": "$laps"},
        {"$match": {"laps.milliseconds": {"$ne": None}}},
        {
            "$group": {
                "_id": {
                    "circuitId": "$circuit.circuitId",
                    "nom_circuit": "$circuit.name",
                    "country": "$circuit.country",
                },
                "tours_totaux": {"$sum": 1},
                "meilleur_tour_ms": {"$min": "$laps.milliseconds"},
                "tour_moyen_ms": {"$avg": "$laps.milliseconds"},
            }
        },
        {
            "$project": {
                "_id": 0,
                "circuitId": "$_id.circuitId",
                "nom_circuit": "$_id.nom_circuit",
                "country": "$_id.country",
                "tours_totaux": 1,
                "meilleur_tour_ms": 1,
                "tour_moyen_ms": {"$round": ["$tour_moyen_ms", 0]},
            }
        },
        {"$sort": {"tour_moyen_ms": 1}},
    ]
    return list(db.driver_race_laps.aggregate(pipeline))


def r5(db):
    pipeline = [
        {"$match": {"results.constructor.constructorRef": "ferrari"}},
        {"$unwind": "$results"},
        {
            "$match": {
                "results.constructor.constructorRef": "ferrari",
                "results.status": {
                    "$nin": ["Finished", "Lapped"],
                    "$not": {"$regex": r"^\+.*Lap"},
                },
            }
        },
        {
            "$group": {
                "_id": {
                    "nom_circuit": "$circuit.name",
                    "cause_abandon": "$results.status",
                },
                "nb_abandons": {"$sum": 1},
            }
        },
        {
            "$project": {
                "_id": 0,
                "nom_circuit": "$_id.nom_circuit",
                "cause_abandon": "$_id.cause_abandon",
                "nb_abandons": 1,
            }
        },
        {"$sort": {"nb_abandons": -1, "nom_circuit": 1}},
        {"$limit": 20},
    ]
    return list(db.races.aggregate(pipeline))


def r6(db):
    alonso_races = db.races.find(
        {"results.driver.surname": "Alonso"},
        {"results.driver": 1, "results.constructor.constructorId": 1},
    )

    alonso_ids = set()
    direct_teammates = {}
    for race in alonso_races:
        alonso_constructors = set()
        for res in race["results"]:
            if res["driver"]["surname"] == "Alonso":
                alonso_ids.add(res["driver"]["driverId"])
                alonso_constructors.add(res["constructor"]["constructorId"])

        for res in race["results"]:
            driver = res["driver"]
            driver_id = driver["driverId"]
            constructor_id = res["constructor"]["constructorId"]
            if constructor_id in alonso_constructors and driver_id not in alonso_ids:
                direct_teammates[driver_id] = f"{driver['forename']} {driver['surname']}"

    rows = []
    for driver_id, driver_name in direct_teammates.items():
        rows.append({"driverId": driver_id, "nom_pilote": driver_name})
    rows.sort(key=lambda row: row["nom_pilote"])
    return rows


def r7(db):
    # Étape 1 : coéquipiers directs d'Alonso
    alonso_races = db.races.find(
        {"results.driver.surname": "Alonso"},
        {"results.driver": 1, "results.constructor.constructorId": 1},
    )

    alonso_ids = set()
    direct_teammate_ids = set()
    for race in alonso_races:
        alonso_constructors = set()
        for res in race["results"]:
            if res["driver"]["surname"] == "Alonso":
                alonso_ids.add(res["driver"]["driverId"])
                alonso_constructors.add(res["constructor"]["constructorId"])

        for res in race["results"]:
            driver_id = res["driver"]["driverId"]
            constructor_id = res["constructor"]["constructorId"]
            if constructor_id in alonso_constructors and driver_id not in alonso_ids:
                direct_teammate_ids.add(driver_id)

    # Étape 2 : coéquipiers de ces coéquipiers
    teammate_races = db.races.find(
        {"results.driver.driverId": {"$in": list(direct_teammate_ids)}},
        {"results.driver": 1, "results.constructor.constructorId": 1},
    )

    excluded_ids = alonso_ids | direct_teammate_ids
    second_hop_drivers = {}
    for race in teammate_races:
        teammate_constructors = set()
        for res in race["results"]:
            if res["driver"]["driverId"] in direct_teammate_ids:
                teammate_constructors.add(res["constructor"]["constructorId"])

        for res in race["results"]:
            driver = res["driver"]
            driver_id = driver["driverId"]
            constructor_id = res["constructor"]["constructorId"]
            if constructor_id in teammate_constructors and driver_id not in excluded_ids:
                second_hop_drivers[driver_id] = f"{driver['forename']} {driver['surname']}"

    rows = []
    for driver_id, driver_name in second_hop_drivers.items():
        rows.append({"driverId": driver_id, "nom_pilote": driver_name})
    rows.sort(key=lambda row: row["nom_pilote"])
    return rows


def w1_insert(db):
    db.races.update_one(
        {"_id": 1132},
        {
            "$push": {
                "results": {
                    "resultId": 99901,
                    "number": 5,
                    "grid": 1,
                    "position": 1,
                    "positionText": "1",
                    "positionOrder": 1,
                    "points": 25.0,
                    "laps": 52,
                    "status": "Finished",
                    "driver": {
                        "driverId": 20,
                        "driverRef": "vettel",
                        "forename": "Sebastian",
                        "surname": "Vettel",
                        "code": "VET",
                    },
                    "constructor": {
                        "constructorId": 6,
                        "constructorRef": "ferrari",
                        "name": "Ferrari",
                    },
                }
            }
        },
    )
    db.drivers.update_one(
        {"_id": 20},
        {
            "$inc": {
                "careerStats.racesCount": 1,
                "careerStats.wins": 1,
                "careerStats.totalPoints": 25.0,
            }
        },
    )


def w1_delete(db):
    db.races.update_one(
        {"_id": 1132},
        {"$pull": {"results": {"resultId": 99901}}},
    )
    db.drivers.update_one(
        {"_id": 20},
        {
            "$inc": {
                "careerStats.racesCount": -1,
                "careerStats.wins": -1,
                "careerStats.totalPoints": -25.0,
            }
        },
    )


def w2(db):
    db.constructors.update_one(
        {"constructorRef": "ferrari"},
        {"$set": {"name": "Scuderia Ferrari HP"}},
    )
    db.races.update_many(
        {"results.constructor.constructorRef": "ferrari"},
        {"$set": {"results.$[res].constructor.name": "Scuderia Ferrari HP"}},
        array_filters=[{"res.constructor.constructorRef": "ferrari"}],
    )


def w2_reset(db):
    db.constructors.update_one(
        {"constructorRef": "ferrari"},
        {"$set": {"name": "Ferrari"}},
    )
    db.races.update_many(
        {"results.constructor.constructorRef": "ferrari"},
        {"$set": {"results.$[res].constructor.name": "Ferrari"}},
        array_filters=[{"res.constructor.constructorRef": "ferrari"}],
    )
