// R5 : Analyse de fiabilité de Ferrari par circuit (Top 20)
MATCH (con:Constructor {constructorRef: 'ferrari'})<-[:FOR_CONSTRUCTOR]-(res:Result)
MATCH (res)-[:HAS_STATUS]->(s:Status)
WHERE NOT s.status IN ['Finished', 'Lapped']
  AND NOT s.status =~ '\\+.*Lap.*'
MATCH (res)-[:IN_RACE]->(r:Race)-[:HELD_AT]->(c:Circuit)
RETURN c.name AS nom_circuit,
       s.status AS cause_abandon,
       count(res) AS nb_abandons
ORDER BY nb_abandons DESC, nom_circuit ASC
LIMIT 20;
