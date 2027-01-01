import sqlite3
from threading import Lock
from typing import Any
from utils import DATABASE_PATH, MIGRATIONS_PATH, CASIER_ID

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)

connection = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
connection.execute("PRAGMA foreign_keys = ON")

connection_lock = Lock()

for migration_path in sorted(MIGRATIONS_PATH.glob("*.sql")):
    with migration_path.open(encoding="utf-8") as migration_file:
        connection.executescript(migration_file.read())
connection.commit()


def run(request: str, params=()) -> sqlite3.Cursor:
    """
    Execute une requête SQL avec ses paramètres optionnels, valide la modification et retourne le curseur.

    Args:
        request (str): Requete SQL écrite au format str.
        params (tuple, optional): Paramètre lié à la requete SQL. Defaults to ().

    Returns:
        sqlite3.Cursor: Curseur SQL après exécution de la requête.
    """
    with connection_lock:
        cursor = connection.execute(request, params)
        connection.commit()
        return cursor


def get_columns(table_name: str) -> list:
    """Retourne la liste des colonnes d'une table.

    Args:
        table_name (str): Le nom de la table,

    Returns:
        list: Liste des colonnes d'une table.
    """
    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")

    cur = run(f"PRAGMA table_info({table_name})")

    return cur


def add_cell(table_name: str, values: list) -> sqlite3.Cursor:
    """Ajoute une Cellule a la base de donnée.

    Args:
        table_name (str): Nom de la Table SQL.
        values (list): liste de valeur que l'on souhaite ajouter.

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
        ValueError: Si values n'est pas une liste ou qu'elle est vide.

    Returns:
        sqlite3.Cursor: Curseur SQL après ajout de la cellule.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")
    if not isinstance(values, list) or not values:
        raise ValueError("Values is invalid")

    columns = get_columns(table_name=table_name)
    columns = [column for column in columns if column != "id"]

    if len(columns) != len(values):
        raise ValueError("Number of values does not match columns")

    column_name = ",".join([col[1] for col in columns])
    place_holder = ",".join(["?" for _ in values])
    query = f"INSERT INTO {table_name} ({column_name}) VALUES ({place_holder})"

    return run(query, params=values)


def delete_cells(
    table_name: str, where: str, params: tuple | list = ()
) -> sqlite3.Cursor:
    """
    Supprime plusieurs cellules.

    Args:
        table_name (str): Nom de la Table SQL.
        where (str): Condition imposée dans la requête.
        params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
        ValueError: Si la condition est vide ou qu'elle ne contient que des espaces.

    Returns:
        sqlite3.Cursor: Curseur SQL après suppression de plusieurs cellules.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")
    if where is None or not where.strip():
        raise ValueError("If statement is invalid")

    query = f"DELETE FROM {table_name} where {where}"

    return run(query, params)


def delete_one_cell(table_name: str, column: str, value: Any) -> sqlite3.Cursor:
    """
    Supprime une cellule.

    Args:
        table_name (str): Nom de la Table SQL.
        column (str): Une colonne de la base de donnée
        value (Any): Valeur que l'on souhaite supprimer.

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
        ValueError: Si column n'est pas une chaine de caractère ou ne contenant que des espaces.

    Returns:
        sqlite3.Cursor: Curseur SQL après suppression d'une cellule.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")
    if not isinstance(column, str) or not column.strip():
        raise ValueError("column is invalid")

    if value is None:
        return delete_cells(table_name, f"{column} IS NULL", params=())

    return delete_cells(table_name, f"{column} = ?", params=(value,))


def count(table_name: str, where: str | None, params: tuple | list = ()) -> int:
    """
    Permet de compter le nombre de cellule respectant les contraintes imposé par les paramètres de la fonction.

    Args:
        table_name (str): Nom de la Table SQL.
        where (str | None): Condition imposé dans la requête.
        params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.

    Returns:
        int: Le nombre de cellule respectant les contraintes imposé par les paramètre de la fonction.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")

    if isinstance(where, str) and where.strip():
        cur = run(f"SELECT COUNT(*) FROM {table_name} WHERE {where}", params=params)
    else:
        cur = run(f"SELECT COUNT(*) FROM {table_name}")

    row = cur.fetchone()
    return row[0] if row is not None else 0


def get_values(
    table_name: str,
    column: str,
    where: str | None = None,
    params: tuple | list = (),
    order_by: str | None = None,
) -> list[Any]:
    """
    Permet de selectionner toutes les valeurs respectant la contrainte donné en paramètre de la fonction.

    Args:
        table_name (str): Nom de la Table SQL.
        column (str): Une colonne de la base de donnée.
        where (str | None): Condition imposé dans la requête.
        params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
        ValueError: Si column n'est pas une chaine de caractère ou ne contenant que des espaces.

    Returns:
        list[Any]: L'ensemble des valeurs respectant les conditions imposé en paramètre de la fonction.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")
    if not isinstance(column, str) or not column.strip():
        raise ValueError("Column Name is invalid")
    query = f"SELECT {column} FROM {table_name}"
    if isinstance(where, str) and where.strip():
        query += f" WHERE {where}"
    if isinstance(order_by, str) and order_by.strip():
        query += f" ORDER BY {order_by}"

    cur = run(query, params=params)
    return cur.fetchall()


def get_value(
    table_name: str, column: str, where: str | None, params: tuple | list = ()
) -> Any:
    """Permet de selectionner une valeur respectant la contrainte données en paramètre de la fonction.

    Args:
        table_name (str): Nom de la Table SQL.
        column (str): Une colonne de la base de donnée.
        where (str | None): Condition imposée dans la requête.
        params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

    Raises:
        ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
        ValueError: Si column n'est pas une chaine de caractère ou ne contenant que des espaces.

    Returns:
        Any: Une valeur respectant les conditions exigées en paramètre de la fonction.
    """

    if not isinstance(table_name, str) or not table_name.strip():
        raise ValueError("Table Name is invalid")
    if not isinstance(column, str) or not column.strip():
        raise ValueError("Column Name is invalid")

    if isinstance(where, str) and where.strip():
        cur_v = run(
            f"SELECT {column} from {table_name} WHERE {where} LIMIT 1", params=params
        ).fetchone()
    else:
        cur_v = run(f"SELECT {column} from {table_name} LIMIT 1").fetchone()

    return cur_v


# Fonctions utilitaires


def reservation_courante() -> tuple[int, int, str] | None:
    """
    Permet de récupérer la réservation actuelle.
    :return: L'enregistrement de la réservation, composé de son identifiant, de l'identifiant de l'utilisateur et de la date de fin de celle-ci.
    """
    return get_value(
        "reservations",
        "id, utilisateur_id, date_fin",
        """
        casier_id = ?
        AND statut IN ('ATTENTE', 'EN_COURS')
        AND datetime(date_debut) <= datetime('now', 'localtime')
        AND datetime(date_fin) > datetime('now', 'localtime')
        ORDER BY datetime(date_debut), id
        """,
        (CASIER_ID,),
    )


def prochaine_reservation(apres: str | None = None) -> tuple[int, int, str] | None:
    """
    Permet de récupérer la prochaine réservation, ou la réservation suivant une date donnée.
    :param apres: Optionnellement, une date au format ISO.
    :return:
    """
    condition_debut = (
        "datetime(date_debut) > datetime('now', 'localtime')"
        if apres is None
        else "datetime(date_debut) >= datetime(?)"
    )
    params = (CASIER_ID,) if apres is None else (CASIER_ID, apres)
    return get_value(
        "reservations",
        "id, utilisateur_id, date_debut",
        f"""
        casier_id = ?
          AND statut IN ('ATTENTE', 'EN_COURS')
          AND datetime(date_fin) > datetime('now', 'localtime')
          AND {condition_debut}
        ORDER BY datetime(date_debut), id
        """,
        params,
    )


def enregistrer_passage(
    carte_id: int | None,
    reservation_id: int | None,
    resultat: str,
    motif_refus: str | None = None,
    action: str = "AUCUNE",
) -> None:
    run(
        """
        INSERT INTO passages_cartes (
            carte_id, casier_id, reservation_courante_id,
            resultat, motif_refus, action
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (carte_id, CASIER_ID, reservation_id, resultat, motif_refus, action),
    )
    return cur_v[0] if cur_v is not None else 0
