// R3 : Tours et arrêts aux stands de Vettel (Bahrain Grand Prix 2021)
MATCH (r:Race {year: 2021, name: 'Bahrain Grand Prix'})
MATCH (d:Driver {surname: 'Vettel'})
MATCH (d)<-[:LAP_FOR_DRIVER]-(lt:LapTime)-[:LAP_IN_RACE]->(r)
OPTIONAL MATCH (d)<-[:PIT_FOR_DRIVER]-(ps:PitStop {lap: lt.lap})-[:PIT_IN_RACE]->(r)
RETURN lt.lap AS tour,
       lt.position AS position,
       lt.time AS temps_tour,
       lt.milliseconds AS temps_tour_ms,
       CASE WHEN ps IS NULL THEN 'Aucun arrêt' ELSE 'Arrêt #' + toString(ps.stop) END AS arret_stand,
       CASE WHEN ps IS NULL THEN 'Aucun arrêt' ELSE ps.duration END AS duree_arret
ORDER BY lt.lap;
