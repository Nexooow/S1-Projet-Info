-- La table "casiers" n'est pas vraiment utile pour notre projet puisque nous disposons d'un unique casier.
-- Celle-ci représente cependant les différents casiers qu'il peut y avoir dans un contexte ou il y a plusieurs casiers, sur différents lieux.
CREATE TABLE casiers IF NOT EXISTS (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    numero VARCHAR(20) NOT NULL UNIQUE,
    emplacement VARCHAR(150)
    actif INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0, 1)),
);


CREATE TABLE utilisateurs IF NOT EXISTS (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom VARCHAR(100) NOT NULL,
    prenom VARCHAR(100) NOT NULL,
    email VARCHAR(255) NOT NULL,
    mot_de_passe VARCHAR(255) NOT NULL,
    role TEXT NOT NULL DEFAULT 'UTILISATEUR'
        CHECK (role IN ('UTILISATEUR', 'ADMIN')),

    UNIQUE (email)
);

CREATE TABLE cartes IF NOT EXISTS (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uid VARCHAR(32) NOT NULL UNIQUE,
    utilisateur_id INTEGER NOT NULL,
    actif INTEGER NOT NULL DEFAULT 1 CHECK (actif IN (0, 1)),

    FOREIGN KEY (utilisateur_id) REFERENCES utilisateurs (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE
);

CREATE TABLE reservations IF NOT EXISTS (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id INTEGER NOT NULL,
    casier_id INTEGER NOT NULL,
    date_debut DATETIME NOT NULL,
    date_fin DATETIME NOT NULL,
    statut TEXT CHECK (statut IN ('ATTENTE', 'EN_COURS', 'FINI', 'ANNULE')),

    CHECK (date_fin > date_debut),

    FOREIGN KEY (utilisateur_id) REFERENCES utilisateurs (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    FOREIGN KEY (casier_id) REFERENCES casiers (id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT
);

CREATE INDEX id_cartes_utilisateur ON cartes (utilisateur_id) IF NOT EXISTS;
CREATE INDEX id_reservations_utilisateur ON reservations (utilisateur_id) IF NOT EXISTS;
CREATE INDEX id_reservations_casier_periode
    ON reservations (casier_id, date_debut, date_fin) IF NOT EXISTS;

CREATE TABLE passages_cartes IF NOT EXISTS (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    carte_id INTEGER,
    casier_id INTEGER NOT NULL,
    reservation_courante_id INTEGER,
    date_passage DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resultat TEXT NOT NULL CHECK (resultat IN ('SUCCES', 'ECHEC')),
    motif_refus TEXT CHECK (
        motif_refus IN (
            'CARTE_INCONNUE',
            'CARTE_DESACTIVEE',
            'AUCUNE_RESERVATION',
            'CASIER_INDISPONIBLE',
            'HORS_CRENEAU',
            'INCONNU'
        )
    ),
    action TEXT NOT NULL DEFAULT 'AUCUNE'
        CHECK (action IN ('OUVERTURE', 'FERMETURE', 'AUCUNE')),

    FOREIGN KEY (carte_id) REFERENCES cartes (id)
        ON UPDATE CASCADE
        ON DELETE SET NULL,
    FOREIGN KEY (casier_id) REFERENCES casiers (id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    FOREIGN KEY (reservation_courante_id) REFERENCES reservations (id)
);