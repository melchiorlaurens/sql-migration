-- R6 : Coéquipiers directs d'Alonso (1 saut)
SELECT DISTINCT d2.driverid, d2.forename || ' ' || d2.surname AS nom_pilote
FROM ergastf1.drivers d1
JOIN ergastf1.results r1 ON r1.driverid = d1.driverid
JOIN ergastf1.results r2 ON r2.raceid = r1.raceid
                        AND r2.constructorid = r1.constructorid
                        AND r2.driverid <> r1.driverid
JOIN ergastf1.drivers d2 ON d2.driverid = r2.driverid
WHERE d1.surname = 'Alonso'
ORDER BY nom_pilote;
