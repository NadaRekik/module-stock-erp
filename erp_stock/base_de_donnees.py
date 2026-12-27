"""Construit la configuration de la base à partir des variables d'environnement."""
import os

from django.core.exceptions import ImproperlyConfigured

# DB_ENGINE -> (moteur Django, port par défaut, utilisateur par défaut, options)
MYSQL = {
    'charset': 'utf8mb4',
    # Sans mode strict, MySQL tronque les valeurs invalides au lieu de les refuser.
    'init_command': "SET sql_mode='STRICT_TRANS_TABLES'",
}
MOTEURS = {
    'postgresql': ('django.db.backends.postgresql', '5432', 'postgres', {}),
    'mysql': ('django.db.backends.mysql', '3306', 'root', MYSQL),
    'mariadb': ('django.db.backends.mysql', '3306', 'root', MYSQL),
    'oracle': ('django.db.backends.oracle', '1521', 'system', {}),
    'sqlserver': ('mssql', '1433', 'sa', {'driver': 'ODBC Driver 18 for SQL Server'}),
}


def configuration_base(dossier):
    choix = os.environ.get('DB_ENGINE', 'sqlite').strip().lower()
    if choix == 'sqlite':
        return {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': os.environ.get('DB_NAME', dossier / 'db.sqlite3'),
        }
    if choix not in MOTEURS:
        raise ImproperlyConfigured(
            f"DB_ENGINE={choix} inconnu. Valeurs possibles : sqlite, {', '.join(MOTEURS)}."
        )

    moteur, port, utilisateur, options = MOTEURS[choix]
    options = dict(options)
    if choix == 'sqlserver' and os.environ.get('DB_OPTIONS_SUP'):
        options['extra_params'] = os.environ['DB_OPTIONS_SUP']
    return {
        'ENGINE': moteur,
        'NAME': os.environ.get('DB_NAME', 'erp_stock'),
        'USER': os.environ.get('DB_USER', utilisateur),
        'PASSWORD': os.environ.get('DB_PASSWORD', ''),
        'HOST': os.environ.get('DB_HOST', '127.0.0.1'),
        'PORT': os.environ.get('DB_PORT', port),
        'OPTIONS': options,
    }
