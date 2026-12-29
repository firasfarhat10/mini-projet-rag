-- Création des tables (données fictives, à but pédagogique)
DROP TABLE IF EXISTS mesures;
DROP TABLE IF EXISTS incidents;
DROP TABLE IF EXISTS entreprises;

CREATE TABLE entreprises (
    id            INTEGER PRIMARY KEY,
    nom           TEXT    NOT NULL UNIQUE,
    secteur       TEXT    NOT NULL,
    ville         TEXT    NOT NULL,
    nb_employes   INTEGER NOT NULL CHECK (nb_employes > 0)
);

CREATE TABLE incidents (
    id              INTEGER PRIMARY KEY,
    entreprise_id   INTEGER NOT NULL REFERENCES entreprises(id),
    date_incident   TEXT    NOT NULL,   -- format AAAA-MM-JJ
    type_incident   TEXT    NOT NULL CHECK (type_incident IN
                    ('hameçonnage', 'rançongiciel', 'vol de mot de passe',
                     'fuite de données', 'arnaque au président')),
    gravite         TEXT    NOT NULL CHECK (gravite IN ('faible', 'moyenne', 'élevée')),
    cout_euros      INTEGER NOT NULL CHECK (cout_euros >= 0),
    rancon_payee    INTEGER NOT NULL DEFAULT 0 CHECK (rancon_payee IN (0, 1)),
    jours_arret     INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE mesures (
    id              INTEGER PRIMARY KEY,
    entreprise_id   INTEGER NOT NULL REFERENCES entreprises(id),
    mesure          TEXT    NOT NULL CHECK (mesure IN
                    ('sauvegarde 3-2-1', 'double authentification', 'antivirus',
                     'mises à jour automatiques', 'sensibilisation des employés',
                     'gestionnaire de mots de passe')),
    date_mise_en_place TEXT NOT NULL,
    UNIQUE (entreprise_id, mesure)
);
