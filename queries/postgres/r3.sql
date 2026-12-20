-- R3 : Tours et arrêts aux stands de Vettel (Bahrain Grand Prix 2021)
SELECT lt.lap AS tour,
       lt."position",
       lt."time" AS temps_tour,
       lt.milliseconds AS temps_tour_ms,
       CASE WHEN ps.stop IS NULL THEN 'Aucun arrêt' ELSE 'Arrêt #' || ps.stop END AS arret_stand,
       CASE WHEN ps.duration IS NULL THEN 'Aucun arrêt' ELSE ps.duration END AS duree_arret
FROM ergastf1.laptimes lt
JOIN ergastf1.races r ON r.raceid = lt.raceid
JOIN ergastf1.drivers d ON d.driverid = lt.driverid
LEFT JOIN ergastf1.pitstops ps
       ON ps.raceid = lt.raceid AND ps.driverid = lt.driverid AND ps.lap = lt.lap
WHERE r.year = 2021
  AND r.name = 'Bahrain Grand Prix'
  AND d.surname = 'Vettel'
ORDER BY lt.lap;
