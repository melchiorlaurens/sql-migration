// R7 : Coéquipiers à 2 sauts d'Alonso
MATCH (d1:Driver {surname: 'Alonso'})<-[:FOR_DRIVER]-(r1:Result)-[:IN_RACE]->(race1:Race),
      (r1)-[:FOR_CONSTRUCTOR]->(con1:Constructor)<-[:FOR_CONSTRUCTOR]-(r2:Result)-[:IN_RACE]->(race1),
      (r2)-[:FOR_DRIVER]->(d2:Driver)
WHERE d2 <> d1
WITH d1, collect(DISTINCT d2) AS coequipiers_directs
UNWIND coequipiers_directs AS d2
MATCH (d2)<-[:FOR_DRIVER]-(r3:Result)-[:IN_RACE]->(race2:Race),
      (r3)-[:FOR_CONSTRUCTOR]->(con2:Constructor)<-[:FOR_CONSTRUCTOR]-(r4:Result)-[:IN_RACE]->(race2),
      (r4)-[:FOR_DRIVER]->(d3:Driver)
WHERE d3 <> d1 AND NOT d3 IN coequipiers_directs
RETURN DISTINCT d3.driverId AS driverId,
       d3.forename + ' ' + d3.surname AS nom_pilote
ORDER BY nom_pilote;
