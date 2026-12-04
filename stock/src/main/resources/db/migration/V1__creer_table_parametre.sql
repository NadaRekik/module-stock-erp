CREATE TABLE parametre (
                           code              VARCHAR(100) PRIMARY KEY,
                           valeur            VARCHAR(255) NOT NULL,
                           type              VARCHAR(20)  NOT NULL,
                           valeur_min        DECIMAL(15,2) NULL,
                           valeur_max        DECIMAL(15,2) NULL,
                           valeur_par_defaut VARCHAR(255) NOT NULL,
                           processus         VARCHAR(50)  NOT NULL,
                           unite             VARCHAR(20)  NULL,
                           description       VARCHAR(255) NOT NULL
);

INSERT INTO parametre (code, valeur, type, valeur_min, valeur_max, valeur_par_defaut, processus, unite, description) VALUES
                                                                                                                         ('LOTS_ACTIVE', 'true', 'BOOLEEN', NULL, NULL, 'true', 'Réception', NULL, 'Active la saisie du lot et de la date de péremption'),
                                                                                                                         ('QUALITE_CONTROLE_ACTIF', 'false', 'BOOLEEN', NULL, NULL, 'false', 'Réception', NULL, 'Active le contrôle qualité de la marchandise'),
                                                                                                                         ('SORTIE_SEUIL_VALIDATION', '500', 'ENTIER', 0, 100000, '500', 'Sortie', 'QUANTITE', 'Au-dessus de ce seuil, le responsable doit valider la sortie'),
                                                                                                                         ('AJUSTEMENT_SEUIL_VALIDATION', '20', 'ENTIER', 0, 100000, '20', 'Ajustement', 'QUANTITE', 'Au-dessus de ce seuil, le responsable doit valider l''ajustement');