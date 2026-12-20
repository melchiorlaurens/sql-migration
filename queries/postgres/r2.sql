-- R2 : Palmarès global des pilotes (Top 20)
SELECT d.driverid, d.forename || ' ' || d.surname AS driver_name, d.nationality,
       COUNT(*) AS courses_courues,
       COUNT(*) FILTER (WHERE res."position" = 1) AS victoires,
       ROUND(SUM(res.points)) AS points_totaux
FROM ergastf1.drivers d
JOIN ergastf1.results res ON res.driverid = d.driverid
GROUP BY d.driverid, d.forename, d.surname, d.nationality
ORDER BY victoires DESC, points_totaux DESC
LIMIT 20;
