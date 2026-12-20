// W2 : Remise à l'état initial du nom de Ferrari
MATCH (c:Constructor {constructorRef: 'ferrari'})
SET c.name = 'Ferrari';
