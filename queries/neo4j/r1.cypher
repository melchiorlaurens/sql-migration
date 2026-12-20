// R1 : Consultation d'un Grand Prix (Monaco 2021)
MATCH (r:Race {year: 2021, name: 'Monaco Grand Prix'})-[:HELD_AT]->(c:Circuit)
MATCH (res:Result)-[:IN_RACE]->(r)
MATCH (res)-[:FOR_DRIVER]->(d:Driver)
MATCH (res)-[:FOR_CONSTRUCTOR]->(con:Constructor)
MATCH (res)-[:HAS_STATUS]->(s:Status)
RETURN r.year AS year, r.round AS round, r.name AS nom_course, r.date AS date,
       c.name AS nom_circuit, c.location AS location, c.country AS country,
       res.positionOrder AS positionOrder, res.grid AS grid, res.points AS points,
       res.laps AS laps, res.time AS time,
       d.forename + ' ' + d.surname AS nom_pilote, d.code AS code,
       con.name AS nom_constructeur, s.status AS status
ORDER BY res.positionOrder;
