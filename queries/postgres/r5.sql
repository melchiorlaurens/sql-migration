-- R5 : Analyse de fiabilité de Ferrari par circuit (Top 20)
SELECT c.name AS nom_circuit,
       s.status AS cause_abandon,
       COUNT(*) AS nb_abandons
FROM ergastf1.results res
JOIN ergastf1.constructors con ON con.constructorid = res.constructorid
JOIN ergastf1.races r ON r.raceid = res.raceid
JOIN ergastf1.circuits c ON c.circuitid = r.circuitid
JOIN ergastf1.status s ON s.statusid = res.statusid
WHERE con.constructorref = 'ferrari'
  AND s.status NOT IN ('Finished', 'Lapped')
  AND s.status NOT LIKE '+%Lap%'
GROUP BY c.name, s.status
ORDER BY nb_abandons DESC, nom_circuit ASC
LIMIT 20;
