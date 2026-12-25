# Choisir la base de données

Le code et les migrations sont les mêmes pour toutes les bases. Seules des variables
d'environnement changent. Sans variable, le projet utilise SQLite.

| Base | `DB_ENGINE` | Version minimale | Installation | Testé |
|---|---|---|---|---|
| SQLite | (rien) | 3.37 | `requirements.txt` | oui |
| PostgreSQL | `postgresql` | 15 | `requirements-postgresql.txt` | oui (16) |
| MariaDB | `mariadb` | 10.11 | `requirements-mysql.txt` | oui (10.11) |
| MySQL | `mysql` | 8.4 | `requirements-mysql.txt` | sur 8.0 seulement |
| SQL Server | `sqlserver` | voir mssql-django | `requirements-sqlserver.txt` + pilote ODBC 18 | non |
| Oracle | `oracle` | 19c | `requirements-oracle.txt` | non |

## Étapes

1. Créer une base vide `erp_stock` (en `utf8mb4` pour MySQL et MariaDB).
2. Installer le fichier de dépendances de la base : `pip install -r requirements-postgresql.txt`
3. Définir les variables, par exemple sous Windows PowerShell :

```
$env:DB_ENGINE="postgresql"
$env:DB_NAME="erp_stock"
$env:DB_USER="postgres"
$env:DB_PASSWORD="mot_de_passe"
```

Sous Linux ou macOS : `export DB_ENGINE=postgresql`, etc.

4. Créer les tables et les contraintes : `python manage.py migrate`
5. Vérifier : `python manage.py test`

Variables facultatives : `DB_HOST` (127.0.0.1 par défaut) et `DB_PORT` (port habituel de la base).
Pour un SQL Server local sans certificat : `DB_OPTIONS_SUP="TrustServerCertificate=yes"`.

Ne jamais écrire le mot de passe dans le code ni dans Git.

## Contraintes vérifiées par la base

- **Clés** : chaque table a une clé primaire ; les liens entre tables sont des clés étrangères.
- **Unicité** : référence d'article, code de paramètre, code d'emplacement, numéro de bon,
  numéro de lot par article, stock par emplacement + article + lot, une seule dérogation
  en attente par ligne.
- **Quantités** : stock, seuil, capacité et lots jamais négatifs ; quantité commandée,
  mouvement strictement positifs.
- **Valeurs autorisées** : statuts, unités, états et types.

Les contraintes du module `sorties` restent à ajouter par sa responsable.

- **Cohérence** : bon et date obligatoires dès que la réception est reçue ; décideur et date
  obligatoires pour une dérogation traitée ; emplacement obligatoire pour un rangement.

Restent vérifiées par le code, car elles portent sur plusieurs tables : capacité d'un
emplacement (avec dérogation possible) et appartenance d'un lot à l'article.
