// Suppression du Grand Prix de test
MATCH (r:Race {raceId: 9999})
OPTIONAL MATCH (res:Result)-[:IN_RACE]->(r)
DETACH DELETE res, r;
