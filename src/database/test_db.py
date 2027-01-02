
import importlib.util
import sqlite3
import sys
import tempfile
import types
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from pathlib import Path
DOSSIER = Path(__file__).resolve().parent
CHEMIN_MODULE = DOSSIER / "main.py"

USER1 = "Adam Latrous"
USER2 = "Nikolai Schleicher"
USER3 = "Ana Desmars"
AGE_USERS = 18
DATA_USERS = [
    (USER1, AGE_USERS, None),
    (USER2, AGE_USERS, "Carte RFID"),
    (USER3, AGE_USERS, None),
]
ID_USER1 = 1
ID_USER2 = 2
ID_USER3 = 3


class TestDB(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        """
        Initialise l'environnement commun à l'ensemble des tests.

        Cette méthode charge le fichier main.py avec une configuration temporaire
        du module utils.

        Args:
            cls: Classe de test contenant les attributs et ressources communs aux tests.

        Raises:
            FileNotFoundError: Si le fichier main.py est introuvable.
            ImportError: Si le module main.py ne peut pas être chargé correctement.

        Returns:
            None: Cette méthode ne retourne aucune valeur.
        """
        if not CHEMIN_MODULE.is_file():
            raise FileNotFoundError(f"Module introuvable : {CHEMIN_MODULE}")

        cls.dossier_temporaire = tempfile.TemporaryDirectory(
            prefix="tests_database_"
        )
        dossier_temporaire = Path(cls.dossier_temporaire.name)

        faux_utils = types.ModuleType("utils")
        faux_utils.DATABASE_PATH = dossier_temporaire / "base_import.sqlite3"
        faux_utils.MIGRATIONS_PATH = dossier_temporaire / "migrations"
        faux_utils.MIGRATIONS_PATH.mkdir(exist_ok=True)
        faux_utils.CASIER_ID = 42

        specification = importlib.util.spec_from_file_location(
            "_database_module_sous_test", CHEMIN_MODULE
        )
        if specification is None or specification.loader is None:
            raise ImportError(f"Impossible de charger le module : {CHEMIN_MODULE}")

        cls.database = importlib.util.module_from_spec(specification)
        ancien_utils = sys.modules.get("utils")
        sys.modules["utils"] = faux_utils
        try:
            specification.loader.exec_module(cls.database)
        finally:
            if ancien_utils is None:
                sys.modules.pop("utils", None)
            else:
                sys.modules["utils"] = ancien_utils

        cls.connexion_initiale = cls.database.connection

    @classmethod
    def tearDownClass(cls):
        """
        Effectue le nettoyage des ressources temporaires après l'exécution de tout les tests.

        Args:
            cls: Classe de test contenant la connexion initiale et le dossier temporaire.

        Returns:
            None: Cette méthode ne retourne aucune valeur.
        """
        try:
            cls.connexion_initiale.close()
        except sqlite3.Error:
            pass
        cls.dossier_temporaire.cleanup()

    def setUp(self):
        """
        Prépare un environnement de test indépendant.

        Cette méthode initialise une base de données SQLite temporaire en mémoire afin
        d'éviter toute modification de la véritable base de données de l'application.

        Returns:
            None: Cette méthode ne retourne aucune valeur.
        """
        self.connexion = sqlite3.connect(":memory:", check_same_thread=False)
        self.connexion.execute("PRAGMA foreign_keys = ON")
        self.connexion.executescript(
            """
            CREATE TABLE sample (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nom TEXT NOT NULL,
                age INTEGER NOT NULL,
                note TEXT
            );

            CREATE TABLE reservations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                utilisateur_id INTEGER NOT NULL,
                casier_id INTEGER NOT NULL,
                date_debut TEXT NOT NULL,
                date_fin TEXT NOT NULL,
                statut TEXT NOT NULL
            );

            CREATE TABLE passages_cartes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                carte_id INTEGER,
                casier_id INTEGER NOT NULL,
                reservation_courante_id INTEGER,
                resultat TEXT NOT NULL,
                motif_refus TEXT,
                action TEXT NOT NULL
            );
            """
        )
        self.connexion.commit()

        self.database.connection = self.connexion
        self.database.CASIER_ID = 42

    def tearDown(self):
        """
        Ferme la base temporaire utilisée par le test.
        Returns : Cette fonction ne retourne aucune valeur.
        """
        self.connexion.close()


    def ajouter_utilisateurs(self, lignes=None):
        """
        Ajoute des utilisateurs dans la base de données de test directement en SQL.

        Args:
            lignes (list, optional): Liste des utilisateurs à insérer, contenant leur nom, leur âge et leur note.
                Si aucune liste n'est fournie, les utilisateurs définis dans DATA_USERS sont utilisés.
                Defaults to None.

        Returns:
            None: Cette fonction ne retourne aucune valeur.
        """
        if lignes is None:
            lignes = DATA_USERS

        self.connexion.executemany(
            "INSERT INTO sample (nom, age, note) VALUES (?, ?, ?)",
            lignes,
        )
        self.connexion.commit()

    def ajouter_reservation(self,utilisateur_id: int,debut: datetime,fin: datetime,statut: str = "ATTENTE",casier_id: int = 42,) -> int:
        """
        Ajoute une réservation dans la base de données de test sans utiliser les fonctions testées.

        Args:
            utilisateur_id (int): Identifiant de l'utilisateur associé à la réservation.
            debut (datetime): Date et heure de début de la réservation.
            fin (datetime): Date et heure de fin de la réservation.
            statut (str, optional): Statut de la réservation. Defaults to "ATTENTE".
            casier_id (int, optional): Identifiant du casier associé à la réservation. Defaults to 42.

        Returns:
            int: Identifiant unique de la réservation nouvellement créée.
        """
        curseur = self.connexion.execute(
            """INSERT INTO reservations
               (utilisateur_id, casier_id, date_debut, date_fin, statut)
               VALUES (?, ?, ?, ?, ?)""",
            (
                utilisateur_id,
                casier_id,
                debut.strftime("%Y-%m-%d %H:%M:%S"),
                fin.strftime("%Y-%m-%d %H:%M:%S"),
                statut,
            ),
        )
        self.connexion.commit()
        return curseur.lastrowid
    
    def test_run(self):
        """
        Vérifie l'exécution des requêtes SQL avec ou sans paramètres dans la base de données.

        Raises:
            AssertionError: Si le résultat d'une requête, le commit ou le nombre d'enregistrements ne correspond pas aux résultats attendus.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        valeur_avec_apostrophe = "Texte de test : ' OR 1=1 --"
        curseur = self.database.run(
            "INSERT INTO sample (nom, age, note) VALUES (?, ?, ?)",
            (USER1, AGE_USERS, valeur_avec_apostrophe),
        )

        self.assertEqual(curseur.lastrowid, 1)
        self.assertFalse(self.connexion.in_transaction)
        self.assertEqual(
            self.database.run(
                "SELECT nom, age, note FROM sample WHERE id = ?", (1,)
            ).fetchone(),
            (USER1, AGE_USERS, valeur_avec_apostrophe),
        )

        with self.assertRaises(sqlite3.OperationalError):
            self.database.run("SELECT * FROM table_inconnue")

        # Vérifie que le verrou protège la connexion utilisée par plusieur threads
        noms = (USER1,USER2,USER3)

        def ajouter_ligne(numero):
            self.database.run(
                "INSERT INTO sample (nom, age, note) VALUES (?, ?, ?)",
                (noms[numero % len(noms)], AGE_USERS, f"thread-{numero}"),
            )

        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(ajouter_ligne, range(20)))

        self.assertEqual(self.database.count("sample", None), 21)

    def test_get_columns(self):
        """
        Vérifie la récupération des colonnes d'une table de la base de données.

        Raises:
            AssertionError: Si le type de retour ou les colonnes récupérées ne correspondent pas aux résultats attendus.
            ValueError: Si le nom de la table est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        colonnes = self.database.get_columns("sample")

        self.assertIsInstance(colonnes, list)
        self.assertEqual(
            [colonne[1] for colonne in colonnes],
            ["id", "nom", "age", "note"],
        )

        for nom_invalide in ("", "   ", None, 123):
            with self.subTest(table_name=nom_invalide):
                with self.assertRaises(ValueError):
                    self.database.get_columns(nom_invalide)

    def test_add_cell(self):
        """
        Vérifie l'insertion d'un nouvel enregistrement dans une table de la base de données.

        Raises:
            AssertionError: Si l'identifiant généré ou les données enregistrées ne correspondent pas aux valeurs attendues.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        curseur = self.database.add_cell(
            "sample", [USER1, AGE_USERS, None]
        )

        self.assertEqual(curseur.lastrowid, 1)
        self.assertEqual(
            self.connexion.execute(
                "SELECT id, nom, age, note FROM sample WHERE id = 1"
            ).fetchone(),
            (1, USER1, AGE_USERS, None),
        )

    def test_add_cell_validation(self):
        """
        Vérifie la validation des paramètres transmis à la fonction add_cell().

        Raises:
            AssertionError: Si un paramètre invalide n'entraîne pas l'exception attendue.
            ValueError: Lorsque le nom de la table ou la liste de valeurs est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        valeurs_valides = [USER2, AGE_USERS, None]

        for table_invalide in ("", "   ", None, 123):
            with self.subTest(table=table_invalide):
                with self.assertRaises(ValueError):
                    self.database.add_cell(table_invalide, valeurs_valides)

        for valeurs_invalides in ([], (), None, [USER3, AGE_USERS]):
            with self.subTest(valeurs=valeurs_invalides):
                with self.assertRaises(ValueError):
                    self.database.add_cell("sample", valeurs_invalides)

    def test_delete_cells(self):
        """
        Vérifie la suppression de plusieurs enregistrements dans une table selon une condition donne.

        Raises:
            AssertionError: Si le nombre de lignes supprimées ou les enregistrements restants ne correspondent pas aux résultats attendus.
            ValueError: Si le nom de la table ou la condition de suppression est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        self.ajouter_utilisateurs()

        curseur = self.database.delete_cells(
            "sample", "nom != ?", (USER1,)
        )
        self.assertEqual(curseur.rowcount, 2)
        self.assertEqual(
            self.connexion.execute("SELECT nom FROM sample").fetchall(),
            [(USER1,)],
        )

        self.database.delete_cells("sample", "nom = ?", ("Utilisateur inconnu",))
        self.assertEqual(self.database.count("sample", None), 1)

        with self.assertRaises(ValueError):
            self.database.delete_cells("", "nom = ?", (USER1,))
        with self.assertRaises(ValueError):
            self.database.delete_cells("sample", "")
        with self.assertRaises(ValueError):
            self.database.delete_cells("sample", "   ")
        with self.assertRaises(ValueError):
            self.database.delete_cells("sample", None)

    def test_delete_one_cell(self):
        """
        Vérifie la suppression d'un enregistrement à partir de la valeur d'une colonne.

        Raises:
            AssertionError: Si le nombre de lignes supprimées ou le contenu restant ne correspond pas au résultat attendu.
            ValueError: Si le nom de la table ou de la colonne est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        self.ajouter_utilisateurs()

        curseur = self.database.delete_one_cell(
            "sample", "nom", USER2
        )
        self.assertEqual(curseur.rowcount, 1)
        self.assertEqual(
            self.database.count("sample", "nom = ?", (USER2,)), 0
        )

        # Adam et Ana ont une note NULL donc les deux lignes doivent être supprimer
        curseur = self.database.delete_one_cell("sample", "note", None)
        self.assertEqual(curseur.rowcount, 2)
        self.assertEqual(self.database.count("sample", None), 0)

        curseur = self.database.delete_one_cell(
            "sample", "nom", "Utilisateur inconnu"
        )
        self.assertEqual(curseur.rowcount, 0)

        with self.assertRaises(ValueError):
            self.database.delete_one_cell("", "nom", USER1)
        with self.assertRaises(ValueError):
            self.database.delete_one_cell("sample", "", USER1)
        with self.assertRaises(ValueError):
            self.database.delete_one_cell("sample", "   ", USER1)

    def test_count(self):
        """
        Vérifie le comptage du nombre d'enregistrements dans une table de la base de données.

        Raises:
            AssertionError: Si le nombre d'enregistrements retourné ne correspond pas au résultat attendu.
            ValueError: Si le nom de la table est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        self.ajouter_utilisateurs()

        self.assertEqual(self.database.count("sample", None), 3)
        self.assertEqual(
            self.database.count("sample", "nom != ?", (USER1,)), 2
        )
        self.assertEqual(
            self.database.count("sample", "nom != ?", [USER1]), 2
        )
        self.assertEqual(
            self.database.count("sample", "nom = ?", ("Utilisateur inconnu",)),
            0,
        )
        self.assertEqual(self.database.count("sample", ""), 3)
        self.assertEqual(self.database.count("sample", "   "), 3)

        with self.assertRaises(ValueError):
            self.database.count("", None)
        with self.assertRaises(ValueError):
            self.database.count("   ", None)
        with self.assertRaises(ValueError):
            self.database.count(None, None)

    def test_get_values(self):
        """
        Vérifie la récupération de plusieurs valeurs dans une table de la base de données.

        Raises:
            AssertionError: Si les valeurs récupérées, leur ordre ou le résultat ne correspondent pas aux attentes.
            ValueError: Si le nom de la table ou de la colonne est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        lignes = [
            (USER2, AGE_USERS, "Carte RFID"),
            (USER1, AGE_USERS, None),
            (USER3, AGE_USERS, None),
        ]
        self.ajouter_utilisateurs(lignes)

        self.assertEqual(
            self.database.get_values(
                "sample", "nom, age", "age = ?", (AGE_USERS,), "nom DESC"
            ),
            [
                (USER2, AGE_USERS),
                (USER3, AGE_USERS),
                (USER1, AGE_USERS),
            ],
        )
        self.assertEqual(
            self.database.get_values("sample", "nom", order_by="nom ASC"),
            [(USER1,), (USER3,), (USER2,)],
        )
        self.assertEqual(
            self.database.get_values(
                "sample", "nom", "nom = ?", ("Utilisateur inconnu",)
            ),
            [],
        )
        self.assertEqual(
            self.database.get_values("sample", "nom", None),
            [(USER2,), (USER1,), (USER3,)],
        )

        with self.assertRaises(ValueError):
            self.database.get_values("", "nom")
        with self.assertRaises(ValueError):
            self.database.get_values("sample", "")
        with self.assertRaises(ValueError):
            self.database.get_values("sample", "   ")
        with self.assertRaises(ValueError):
            self.database.get_values(None, "nom")

    def test_get_value(self):
        """
        Vérifie la recuperation d'une seule valeur dans une table de la base de données.

        Raises:
            AssertionError: Si la valeur récupérée ne correspond pas au résultat attendu.
            ValueError: Si le nom de la table ou de la colonne est invalide.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        self.ajouter_utilisateurs()

        self.assertEqual(
            self.database.get_value(
                "sample", "nom, age", "nom = ?", (USER2,)
            ),
            (USER2, AGE_USERS),
        )
        self.assertEqual(
            self.database.get_value("sample", "nom", None),
            (USER1,),
        )
        self.assertIsNone(
            self.database.get_value(
                "sample", "nom", "nom = ?", ("Utilisateur inconnu",)
            )
        )
        self.assertEqual(
            self.database.get_value("sample", "nom", "   "),
            (USER1,),
        )

        with self.assertRaises(ValueError):
            self.database.get_value("", "nom", None)
        with self.assertRaises(ValueError):
            self.database.get_value(None, "nom", None)
        with self.assertRaises(ValueError):
            self.database.get_value("sample", "", None)
        with self.assertRaises(ValueError):
            self.database.get_value("sample", "   ", None)

    def test_reservation_courante(self):
        """
        Vérifie la récupération de la réservation actuellement en cours pour le casier.

        Raises:
            AssertionError: Si la réservation récupérée ne correspond pas aux conditions attendues.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        maintenant = datetime.now().replace(microsecond=0)
        fin = maintenant + timedelta(hours=2)

        premiere = self.ajouter_reservation(
            ID_USER1,
            maintenant - timedelta(minutes=30),
            fin,
            "ATTENTE",
        )
        seconde = self.ajouter_reservation(
            ID_USER2,
            maintenant - timedelta(minutes=10),
            fin,
            "EN_COURS",
        )
        self.ajouter_reservation(
            ID_USER3,
            maintenant - timedelta(hours=2),
            maintenant - timedelta(hours=1),
            "EN_COURS",
        )
        self.ajouter_reservation(
            4,
            maintenant - timedelta(minutes=20),
            fin,
            "ANNULEE",
        )
        self.ajouter_reservation(
            5,
            maintenant - timedelta(minutes=20),
            fin,
            "EN_COURS",
            casier_id=999,
        )
        self.ajouter_reservation(
            6,
            maintenant + timedelta(minutes=10),
            maintenant + timedelta(hours=3),
            "EN_COURS",
        )

        self.assertEqual(
            self.database.reservation_courante(),
            (premiere, ID_USER1, fin.strftime("%Y-%m-%d %H:%M:%S")),
        )

        # Une fois la réservation d'Adam terminée, celle de Nikolai devient en cours
        self.connexion.execute(
            "UPDATE reservations SET date_fin = ? WHERE id = ?",
            (
                (maintenant - timedelta(minutes=1)).strftime("%Y-%m-%d %H:%M:%S"),
                premiere,
            ),
        )
        self.connexion.commit()
        self.assertEqual(
            self.database.reservation_courante(),
            (seconde, ID_USER2, fin.strftime("%Y-%m-%d %H:%M:%S")),
        )

        self.connexion.execute(
            "UPDATE reservations SET statut = 'ANNULEE' WHERE id = ?", (seconde,)
        )
        self.connexion.commit()
        self.assertIsNone(self.database.reservation_courante())

    def test_prochaine_reservation(self):
        """
        Vérifie la récupération de la prochaine réservation disponible.

        Raises:
            AssertionError: Si la réservation retournée ne correspond pas aux conditions attendues.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """
        maintenant = datetime.now().replace(microsecond=0)
        debut_adam = maintenant + timedelta(minutes=30)
        debut_nikolai = maintenant + timedelta(hours=1)
        fin = maintenant + timedelta(days=2)

        premiere = self.ajouter_reservation(
            ID_USER1, debut_adam, fin, "ATTENTE"
        )
        seconde = self.ajouter_reservation(
            ID_USER2, debut_nikolai, fin, "EN_COURS"
        )
        self.ajouter_reservation(
            ID_USER3,
            maintenant - timedelta(days=2),
            maintenant - timedelta(days=1),
            "ATTENTE",
        )
        self.ajouter_reservation(4, debut_adam, fin, "ANNULEE")
        self.ajouter_reservation(5, debut_adam, fin, "ATTENTE", casier_id=999)

        self.assertEqual(
            self.database.prochaine_reservation(),
            (premiere, ID_USER1, debut_adam.strftime("%Y-%m-%d %H:%M:%S")),
        )
        self.assertEqual(
            self.database.prochaine_reservation(
                debut_nikolai.strftime("%Y-%m-%d %H:%M:%S")
            ),
            (seconde, ID_USER2, debut_nikolai.strftime("%Y-%m-%d %H:%M:%S")),
        )
        self.assertIsNone(
            self.database.prochaine_reservation(
                (maintenant + timedelta(days=10)).strftime("%Y-%m-%d %H:%M:%S")
            )
        )

    def test_enregistrer_passage(self):
        """
        Vérifie l'enregistrement d'un passage dans la base de données.

        Raises:
            AssertionError: Si les informations enregistrées ne correspondent pas aux valeurs attendues.

        Returns:
            None: Ce test ne retourne aucune valeur.
        """ 
        retour = self.database.enregistrer_passage(
            carte_id=101,
            reservation_id=12,
            resultat="REFUSE",
            motif_refus="Carte inconnue",
            action="AUCUNE",
        )

        self.assertIsNone(retour)
        self.assertEqual(
            self.connexion.execute(
                """SELECT carte_id, casier_id, reservation_courante_id,
                          resultat, motif_refus, action
                   FROM passages_cartes"""
            ).fetchone(),
            (101, 42, 12, "REFUSE", "Carte inconnue", "AUCUNE"),
        )

        self.database.enregistrer_passage(
            carte_id=102,
            reservation_id=None,
            resultat="AUTORISE",
        )
        self.assertEqual(
            self.connexion.execute(
                """SELECT carte_id, casier_id, reservation_courante_id,
                          resultat, motif_refus, action
                   FROM passages_cartes WHERE carte_id = ?""",
                (102,),
            ).fetchone(),
            (102, 42, None, "AUTORISE", None, "AUCUNE"),
        )
        self.assertEqual(
            self.connexion.execute(
                "SELECT COUNT(*) FROM passages_cartes"
            ).fetchone()[0],
            2,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
