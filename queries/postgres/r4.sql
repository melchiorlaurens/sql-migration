-- R4 : Statistiques de rythme par circuit depuis 2014
SELECT c.circuitid, c.name AS nom_circuit, c.country,
       COUNT(*) AS tours_totaux,
       MIN(lt.milliseconds) AS meilleur_tour_ms,
       AVG(lt.milliseconds)::int AS tour_moyen_ms
FROM ergastf1.laptimes lt
JOIN ergastf1.races r ON r.raceid = lt.raceid
JOIN ergastf1.circuits c ON c.circuitid = r.circuitid
WHERE r.year >= 2014
GROUP BY c.circuitid, c.name, c.country
ORDER BY tour_moyen_ms ASC;
