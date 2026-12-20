// R4 : Statistiques de rythme par circuit depuis 2014
MATCH (lt:LapTime)-[:LAP_IN_RACE]->(r:Race)-[:HELD_AT]->(c:Circuit)
WHERE r.year >= 2014
RETURN c.circuitId AS circuitId,
       c.name AS nom_circuit,
       c.country AS country,
       count(lt) AS tours_totaux,
       min(lt.milliseconds) AS meilleur_tour_ms,
       toInteger(round(avg(lt.milliseconds))) AS tour_moyen_ms
ORDER BY tour_moyen_ms ASC;
