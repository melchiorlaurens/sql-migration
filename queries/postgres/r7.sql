-- R7 : Coéquipiers à 2 sauts d'Alonso
SELECT DISTINCT d3.driverid, d3.forename || ' ' || d3.surname AS nom_pilote
FROM ergastf1.drivers d1
JOIN ergastf1.results r1 ON r1.driverid = d1.driverid
JOIN ergastf1.results r2 ON r2.raceid = r1.raceid
                        AND r2.constructorid = r1.constructorid
                        AND r2.driverid <> r1.driverid
JOIN ergastf1.results r3 ON r3.driverid = r2.driverid
JOIN ergastf1.results r4 ON r4.raceid = r3.raceid
                        AND r4.constructorid = r3.constructorid
                        AND r4.driverid <> r3.driverid
JOIN ergastf1.drivers d3 ON d3.driverid = r4.driverid
WHERE d1.surname = 'Alonso'
  AND d3.driverid <> d1.driverid
  AND d3.driverid NOT IN (
      SELECT r2b.driverid
      FROM ergastf1.results r1b
      JOIN ergastf1.results r2b ON r2b.raceid = r1b.raceid
                               AND r2b.constructorid = r1b.constructorid
                               AND r2b.driverid <> r1b.driverid
      WHERE r1b.driverid = d1.driverid
  )
ORDER BY nom_pilote;
