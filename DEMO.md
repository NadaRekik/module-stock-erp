# Démonstration (environ 5 minutes)

Préparation : `python manage.py demo`, puis `python manage.py runserver`.
Se connecter sur /admin/, puis ouvrir /operations/.
Les numéros ci-dessous sont ceux de la première démonstration (DEMO-1).

1. **Tableau de bord** : montrer les compteurs.
2. **Transfert** : nouveau transfert de 10 DEMO-1, DEPOT-1 vers MAGASIN-1, sans lot.
   Valider et envoyer (« En transit »), saisir 10 reçus, confirmer. Montrer l'historique.
3. **Inventaire** : nouvel inventaire. Sans générer la fiche, ajouter DEMO-1,
   DEPOT-1, quantité comptée 38 (théorique : 40). Terminer : « À recompter ».
   Terminer de nouveau avec 38 : « À valider ». Valider les écarts.
4. **Sortie** (/sorties/) : sortir 35 DEMO-1 et confirmer. Le stock passe à 15,
   sous le minimum de 20 : une proposition de 100 est créée.
5. **Réapprovisionnement** : ouvrir la proposition, saisir le fournisseur et la date,
   valider et envoyer.
6. **Tableau de bord** : montrer les dernières actions.

Limites à connaître : le stock n'est pas corrigé après l'inventaire (Ajustement),
et une sortie ne diminue pas la quantité de l'emplacement.
