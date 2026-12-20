// W1 : Ajout d'un résultat de course (test)
MATCH (r:Race {raceId: 1132})
MATCH (d:Driver {driverId: 20})
MATCH (c:Constructor {constructorId: 6})
MATCH (s:Status {statusId: 1})
CREATE (res:Result {
  resultId: 99901, raceId: 1132, driverId: 20, constructorId: 6,
  number: 5, grid: 1, position: 1, positionText: '1',
  positionOrder: 1, points: 25.0, laps: 52, statusId: 1
})
CREATE (res)-[:IN_RACE]->(r)
CREATE (res)-[:FOR_DRIVER]->(d)
CREATE (res)-[:FOR_CONSTRUCTOR]->(c)
CREATE (res)-[:HAS_STATUS]->(s);
