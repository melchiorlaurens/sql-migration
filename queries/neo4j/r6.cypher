// R6 : Coéquipiers directs d'Alonso (1 saut)
MATCH (d1:Driver {surname: 'Alonso'})<-[:FOR_DRIVER]-(r1:Result)-[:IN_RACE]->(race:Race),
      (r1)-[:FOR_CONSTRUCTOR]->(con:Constructor)<-[:FOR_CONSTRUCTOR]-(r2:Result)-[:IN_RACE]->(race),
      (r2)-[:FOR_DRIVER]->(d2:Driver)
WHERE d2 <> d1
RETURN DISTINCT d2.driverId AS driverId,
       d2.forename + ' ' + d2.surname AS nom_pilote
ORDER BY nom_pilote;
