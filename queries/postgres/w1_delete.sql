-- Suppression du Grand Prix de test
BEGIN;

DELETE FROM ergastf1.results WHERE raceid = 9999;
DELETE FROM ergastf1.races WHERE raceid = 9999;

COMMIT;
