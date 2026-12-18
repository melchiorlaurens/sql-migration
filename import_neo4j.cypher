// =============================================================================
// Import Neo4j, 9 tables Ergast retenues
// Base vide requise avant exécution :
//   cypher-shell -d neo4j -u neo4j -f import_neo4j.cypher
// =============================================================================

// Contraintes

// 01 — Les saisons
CREATE CONSTRAINT seasons_pk IF NOT EXISTS
FOR (n:Season) REQUIRE n.year IS UNIQUE;

// 02 — Les circuits
CREATE CONSTRAINT circuits_pk IF NOT EXISTS
FOR (n:Circuit) REQUIRE n.circuitId IS UNIQUE;

// 03 — Les pilotes
CREATE CONSTRAINT drivers_pk IF NOT EXISTS
FOR (n:Driver) REQUIRE n.driverId IS UNIQUE;

// 04 — Les écuries
CREATE CONSTRAINT constructors_pk IF NOT EXISTS
FOR (n:Constructor) REQUIRE n.constructorId IS UNIQUE;

// 05 — Les statuts d'arrivée
CREATE CONSTRAINT status_pk IF NOT EXISTS
FOR (n:Status) REQUIRE n.statusId IS UNIQUE;

// 06 — Les Grands Prix
CREATE CONSTRAINT races_pk IF NOT EXISTS
FOR (n:Race) REQUIRE n.raceId IS UNIQUE;

// Entités de base

// 07 — Les saisons
LOAD CSV WITH HEADERS FROM "file:///f1/seasons.csv" AS row
CALL (row) {
  CREATE (n:Season {year: toInteger(row.year)})
  SET n.url = row.url
} IN TRANSACTIONS OF 5000 ROWS;

// 08 — Les circuits
LOAD CSV WITH HEADERS FROM "file:///f1/circuits.csv" AS row
CALL (row) {
  CREATE (n:Circuit {circuitId: toInteger(row.circuitid)})
  SET n.circuitRef = row.circuitref, n.name = row.name,
      n.location = row.location, n.country = row.country,
      n.lat = toFloat(row.lat), n.lng = toFloat(row.lng),
      n.alt = toInteger(row.alt), n.url = row.url
} IN TRANSACTIONS OF 5000 ROWS;

// 09 — Les pilotes
LOAD CSV WITH HEADERS FROM "file:///f1/drivers.csv" AS row
CALL (row) {
  CREATE (n:Driver {driverId: toInteger(row.driverid)})
  SET n.driverRef = row.driverref, n.number = toInteger(row.number),
      n.code = row.code, n.forename = row.forename,
      n.surname = row.surname,
      n.dob = CASE WHEN row.dob IS NULL OR row.dob = ''
              THEN null ELSE date(row.dob) END,
      n.nationality = row.nationality, n.url = row.url
} IN TRANSACTIONS OF 5000 ROWS;

// 10 — Les écuries
LOAD CSV WITH HEADERS FROM "file:///f1/constructors.csv" AS row
CALL (row) {
  CREATE (n:Constructor {constructorId: toInteger(row.constructorid)})
  SET n.constructorRef = row.constructorref, n.name = row.name,
      n.nationality = row.nationality, n.url = row.url
} IN TRANSACTIONS OF 5000 ROWS;

// 11 — Les statuts d'arrivée
LOAD CSV WITH HEADERS FROM "file:///f1/status.csv" AS row
CALL (row) {
  CREATE (n:Status {statusId: toInteger(row.statusid)})
  SET n.status = row.status
} IN TRANSACTIONS OF 5000 ROWS;

// Grands Prix et résultats

// 12 — Les Grands Prix
LOAD CSV WITH HEADERS FROM "file:///f1/races.csv" AS row
CALL (row) {
  MATCH (p0:Season {year: toInteger(row.year)})
  MATCH (p1:Circuit {circuitId: toInteger(row.circuitid)})
  CREATE (n:Race {raceId: toInteger(row.raceid)})
  SET n.year = toInteger(row.year), n.round = toInteger(row.round),
      n.circuitId = toInteger(row.circuitid), n.name = row.name,
      n.date = CASE WHEN row.date IS NULL
                  OR row.date = ''
              THEN null ELSE date(row.date) END,
      n.time = row.time, n.url = row.url,
      n.fp1_date = CASE WHEN row.fp1_date IS NULL
                  OR row.fp1_date = ''
              THEN null ELSE date(row.fp1_date) END,
      n.fp1_time = row.fp1_time,
      n.fp2_date = CASE WHEN row.fp2_date IS NULL
                  OR row.fp2_date = ''
              THEN null ELSE date(row.fp2_date) END,
      n.fp2_time = row.fp2_time,
      n.fp3_date = CASE WHEN row.fp3_date IS NULL
                  OR row.fp3_date = ''
              THEN null ELSE date(row.fp3_date) END,
      n.fp3_time = row.fp3_time,
      n.quali_date = CASE WHEN row.quali_date IS NULL
                  OR row.quali_date = ''
              THEN null ELSE date(row.quali_date) END,
      n.quali_time = row.quali_time,
      n.sprint_date = CASE WHEN row.sprint_date IS NULL
                  OR row.sprint_date = ''
              THEN null ELSE date(row.sprint_date) END,
      n.sprint_time = row.sprint_time
  CREATE (n)-[:IN_SEASON]->(p0)
  CREATE (n)-[:HELD_AT]->(p1)
} IN TRANSACTIONS OF 5000 ROWS;

// 13 — Les résultats des Grands Prix
LOAD CSV WITH HEADERS FROM "file:///f1/results.csv" AS row
CALL (row) {
  MATCH (pilote:Driver {driverId: toInteger(row.driverid)})
  MATCH (course:Race {raceId: toInteger(row.raceid)})
  MATCH (ecurie:Constructor {
    constructorId: toInteger(row.constructorid)})
  MATCH (statut:Status {statusId: toInteger(row.statusid)})
  CREATE (res:Result {resultId: toInteger(row.resultid)})
  SET res.raceId = toInteger(row.raceid),
      res.driverId = toInteger(row.driverid),
      res.constructorId = toInteger(row.constructorid),
      res.number = toInteger(row.number),
      res.grid = toInteger(row.grid),
      res.position = toInteger(row.position),
      res.positionText = row.positiontext,
      res.positionOrder = toInteger(row.positionorder),
      res.points = toFloat(row.points),
      res.laps = toInteger(row.laps), res.time = row.time,
      res.milliseconds = toInteger(row.milliseconds),
      res.fastestLap = toInteger(row.fastestlap),
      res.rank = toInteger(row.rank),
      res.fastestLapTime = row.fastestlaptime,
      res.fastestLapSpeed = row.fastestlapspeed,
      res.statusId = toInteger(row.statusid)
  CREATE (res)-[:FOR_DRIVER]->(pilote)
  CREATE (res)-[:IN_RACE]->(course)
  CREATE (res)-[:FOR_CONSTRUCTOR]->(ecurie)
  CREATE (res)-[:HAS_STATUS]->(statut)
} IN TRANSACTIONS OF 5000 ROWS;

// --- 4. Import des temps au tour et des arrêts aux stands --------------------
// (Tables hors périmètre retirées : qualifying, sprint_results,
//  driver_standings, constructor_standings, constructor_results)
// (Relations renommées pour isoler les arêtes de Result dans Neo4j)

// 14 (ex-19) — Les temps au tour
LOAD CSV WITH HEADERS FROM "file:///f1/laptimes.csv" AS row
CALL (row) { MATCH (p0:Driver {driverId: toInteger(row.driverid)})
             MATCH (p1:Race {raceId: toInteger(row.raceid)})
  CREATE (n:LapTime {raceId: toInteger(row.raceid),
    driverId: toInteger(row.driverid), lap: toInteger(row.lap)})
  SET n.position = toInteger(row.position), n.time = row.time,
      n.milliseconds = toInteger(row.milliseconds)
  CREATE (n)-[:LAP_FOR_DRIVER]->(p0) CREATE (n)-[:LAP_IN_RACE]->(p1)
} IN TRANSACTIONS OF 5000 ROWS;

// 15 (ex-20) — Les arrêts aux stands
LOAD CSV WITH HEADERS FROM "file:///f1/pitstops.csv" AS row
CALL (row) { MATCH (p0:Driver {driverId: toInteger(row.driverid)})
             MATCH (p1:Race {raceId: toInteger(row.raceid)})
  CREATE (n:PitStop {raceId: toInteger(row.raceid),
    driverId: toInteger(row.driverid), stop: toInteger(row.stop)})
  SET n.lap = toInteger(row.lap), n.time = row.time,
      n.duration = row.duration,
      n.milliseconds = toInteger(row.milliseconds)
  CREATE (n)-[:PIT_FOR_DRIVER]->(p0) CREATE (n)-[:PIT_IN_RACE]->(p1)
} IN TRANSACTIONS OF 5000 ROWS;

// Index complémentaires pour les requêtes R1–R7 et W2

CREATE INDEX races_year_name IF NOT EXISTS
FOR (n:Race) ON (n.year, n.name);

CREATE INDEX drivers_surname IF NOT EXISTS
FOR (n:Driver) ON (n.surname);

CREATE INDEX constructors_ref IF NOT EXISTS
FOR (n:Constructor) ON (n.constructorRef);

CREATE INDEX status_status IF NOT EXISTS
FOR (n:Status) ON (n.status);
