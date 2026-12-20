// R2 : Palmarès global des pilotes (Top 20)
MATCH (res:Result)-[:FOR_DRIVER]->(d:Driver)
WITH d,
     count(res) AS courses_courues,
     count(CASE WHEN res.position = 1 THEN 1 END) AS victoires,
     round(sum(res.points)) AS points_totaux
RETURN d.driverId AS driverId,
       d.forename + ' ' + d.surname AS driver_name,
       d.nationality AS nationality,
       courses_courues, victoires, points_totaux
ORDER BY victoires DESC, points_totaux DESC
LIMIT 20;
