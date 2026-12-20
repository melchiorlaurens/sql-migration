-- R1 : Consultation d'un Grand Prix (Monaco 2021)
SELECT r.year, r.round, r.name AS nom_course, r.date,
       c.name AS nom_circuit, c.location, c.country,
       res.positionorder, res.grid, res.points, res.laps, res."time",
       d.forename || ' ' || d.surname AS nom_pilote, d.code,
       con.name AS nom_constructeur, s.status
FROM ergastf1.races r
JOIN ergastf1.circuits c ON c.circuitid = r.circuitid
JOIN ergastf1.results res ON res.raceid = r.raceid
JOIN ergastf1.drivers d ON d.driverid = res.driverid
JOIN ergastf1.constructors con ON con.constructorid = res.constructorid
JOIN ergastf1.status s ON s.statusid = res.statusid
WHERE r.year = 2021 AND r.name = 'Monaco Grand Prix'
ORDER BY res.positionorder;
