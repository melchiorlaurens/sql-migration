// Insertion d'un nouveau Grand Prix et de ses résultats (paramètres $race, $results)
MATCH (s:Season {year: $race.year})
MATCH (c:Circuit {circuitId: $race.circuitId})
CREATE (r:Race {
  raceId: $race.raceId,
  year: $race.year,
  round: $race.round,
  circuitId: $race.circuitId,
  name: $race.name,
  date: date($race.date),
  time: $race.time,
  url: $race.url
})
CREATE (r)-[:IN_SEASON]->(s)
CREATE (r)-[:HELD_AT]->(c)
WITH r
UNWIND $results AS item
MATCH (d:Driver {driverId: item.driverId})
MATCH (con:Constructor {constructorId: item.constructorId})
MATCH (st:Status {statusId: item.statusId})
CREATE (res:Result {
  resultId: item.resultId,
  raceId: item.raceId,
  driverId: item.driverId,
  constructorId: item.constructorId,
  number: item.number,
  grid: item.grid,
  position: item.position,
  positionText: item.positionText,
  positionOrder: item.positionOrder,
  points: item.points,
  laps: item.laps,
  time: item.time,
  milliseconds: item.milliseconds,
  fastestLap: item.fastestLap,
  rank: item.rank,
  fastestLapTime: item.fastestLapTime,
  fastestLapSpeed: item.fastestLapSpeed,
  statusId: item.statusId
})
CREATE (res)-[:IN_RACE]->(r)
CREATE (res)-[:FOR_DRIVER]->(d)
CREATE (res)-[:FOR_CONSTRUCTOR]->(con)
CREATE (res)-[:HAS_STATUS]->(st);
