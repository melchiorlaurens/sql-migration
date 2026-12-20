// W2 : Renommage de Ferrari
MATCH (c:Constructor {constructorRef: 'ferrari'})
SET c.name = 'Scuderia Ferrari HP';
