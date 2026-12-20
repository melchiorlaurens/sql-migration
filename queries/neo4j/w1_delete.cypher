// W1 : Suppression du résultat de test
MATCH (r:Race {raceId: 1132})<-[:IN_RACE]-(res:Result {resultId: 99901})
DETACH DELETE res;
