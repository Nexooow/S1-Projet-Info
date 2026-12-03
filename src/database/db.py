import sqlite3
from typing import Any

class DB_Init:
    TABLE_UTILISATEUR = """CREATE TABLE IF NOT EXISTS utilisateurs 
                        (
                        id_utilisateur INTEGER PRIMARY KEY AUTOINCREMENT, 
                        nom VARCHAR(255) NOT NULL,
                        prenom VARCHAR(255) NOT NULL,
                        email VARCHAR(255) NOT NULL UNIQUE,
                        role VARCHAR(16) NOT NULL DEFAULT 'etudiant' CHECK (role in ('etudiant','admin')),
                        uid_nfc VARCHAR(32) UNIQUE, 
                        date_creation DATE DEFAULT CURRENT_DATE,
                        mot_de_passe_hash VARCHAR(255) NOT NULL
                        )
                        """
    TABLE_CASIER = """CREATE TABLE IF NOT EXISTS casier
                    ( 
                    id_casier INTEGER PRIMARY KEY AUTOINCREMENT,
                    est_ouvert BOOL NOT NULL,
                    statut VARCHAR(20) NOT NULL DEFAULT 'disponible' CHECK (statut in ('disponible','reservee','hors service'))
                    )
                    """
    TABLE_RESERVATION = """CREATE TABLE IF NOT EXISTS reservation
                        (
                        id_reservation INTEGER PRIMARY KEY AUTOINCREMENT,
                        id_utilisateur INTEGER NOT NULL,
                        id_casier INTEGER NOT NULL,
                        FOREIGN KEY (id_utilisateur) REFERENCES utilisateurs(id_utilisateur),
                        FOREIGN KEY (id_casier) REFERENCES casier(id_casier),
                        date_debut DATETIME NOT NULL,
                        date_fin DATETIME NOT NULL,
                        statut VARCHAR(20) NOT NULL DEFAULT 'confirme' CHECK (statut in ('confirme','annulee','terminee'))
                        )
                        """
    TABLES = [TABLE_UTILISATEUR, TABLE_CASIER, TABLE_RESERVATION]

    def __init__(self)->None:
        self.con = sqlite3.connect(database="database.db")
        self.cur = self.con.cursor()
        self.con.execute("PRAGMA foreign_keys = ON;")
        for table in DB_Init.TABLES:
            self.run(table)

    def run(self, request:str,params=())->sqlite3.Cursor:
        """Execute une requête SQL avec ses paramètres optionnels, valide la modification et retourne le curseur.

        Args:
            request (str): Requete SQL écrite au format str.
            params (tuple, optional): Paramètre lié à la requete SQL. Defaults to ().

        Returns:
            sqlite3.Cursor: Curseur SQL après exécution de la requête.
        """        
        self.cur.execute(request,params)
        self.con.commit()
        return self.cur
    
    def stop(self)->None:
        """Arrête le curseur ainsi que la connexion à la base de donnée.
        """        
        self.cur.close()
        self.con.close()

    def table_exists(self,table_name:str)->bool:
        """Verifie si la table existe et renvoie un booléen.

        Args:
            table_name (str): Nom de la Table SQL.

        Raises:
            ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.

        Returns:
            bool: un Booléen signifiant True si la table existe et False sinon.
        """        
        if not (isinstance(table_name,str) and table_name.strip()):
            raise ValueError("Table Name is invalid")
        
        cur = self.run(f"""SELECT name FROM sqlite_master WHERE type='table' AND name= ? """,params=(table_name.strip(),))
        return True if cur.fetchone() is not None else False

    def list_table(self)->list:
        """Renvoie une liste qui contient le nom de toutes les tables de notre base de donnée.

        Returns:
            list: Liste des noms de toute les tables de notre base de donnée.
        """        
        return [c[0] for c in self.run(f"""SELECT name FROM sqlite_master WHERE type='table'""").fetchall()]

    def exists(self,table_name:str,column:str = "*",where:str|None = None ,params:tuple|list = ())->bool:
        """Verifie si au moins une ligne d'une table décrite par les conditions imposé par les paramètre de la fonction correspond au critères.

        Args:
            table_name (str): Nom de la Table SQL.
            column (str, optional): Nom de la Colonne souhaité. Defaults to "*".
            where (str | None, optional): Condition imposé dans la requête. Defaults to None.
            params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

        Returns:
            bool: un Booléen signifiant True si au moins une ligne correspond bien au critères et False sinon.
        """        
        return len(self.get_values(table_name,column,where,params)) > 0
    
    def add_cell(self, table_name:str,values:list)->sqlite3.Cursor:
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

        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if not isinstance(values,list) or not values:
            raise ValueError("Values is invalid")
        
        place_holder = ",".join(["?" for _ in values])
        query = f"""INSERT INTO {table_name} VALUES ({place_holder})"""
        return self.run(query,params=values)

    def delete_cells(self,table_name:str,where:str,params: tuple|list = ())->sqlite3.Cursor:
        """Supprime plusieurs cellule.

        Args:
            table_name (str): Nom de la Table SQL.
            where (str): Condition imposé dans la requête.
            params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

        Raises:
            ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
            ValueError: Si la condition est vide ou qu'elle ne contient que des espace.

        Returns:
            sqlite3.Cursor: Curseur SQL après suppression de plusieurs cellule.
        """   

        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if where is None or not where.strip():
            raise ValueError("If statement is invalid")
        query = f'''DELETE FROM {table_name} where {where}'''
        return self.run(query,params)

    def delete_one_cell(self,table_name:str,column:str,value:Any)->sqlite3.Cursor:
        """Supprime une seule cellule.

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
        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if not isinstance(column,str) or not column.strip():
            raise ValueError("column is invalid")
        if value is None:
            return self.delete_cells(table_name,f"{column} IS NULL",params=())
        return self.delete_cells(table_name,f"{column} = ?",params=(value,))

    def count(self, table_name:str, where:str|None,params: tuple|list = ())->int:
        """Permet de compter le nombre de cellule respectant les contraintes imposé par les paramètres de la fonction.

        Args:
            table_name (str): Nom de la Table SQL.
            where (str | None): Condition imposé dans la requête.
            params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

        Raises:
            ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.

        Returns:
            int: Le nombre de cellule respectant les contraintes imposé par les paramètre de la fonction.
        """        
        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if isinstance(where,str) and where.strip():
            cur = self.run(f"""SELECT COUNT(*) FROM {table_name} WHERE {where}""",params=params)
        else:
            cur = self.run(f"""SELECT COUNT(*) FROM {table_name}""")
        row = cur.fetchone()
        return row[0] if row is not None else 0

    def get_values(self,table_name:str,column:str,where:str|None,params:tuple|list = ())->list[Any]:
        """Permet de selectionner toutes les valeurs respectant la contrainte donné en paramètre de la fonction.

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
        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if not isinstance(column,str) or not column.strip():
            raise ValueError("Column Name is invalid")
        
        if isinstance(where,str) and where.strip():
            cur = self.run(f"""SELECT {column} from {table_name} WHERE {where}""",params=params)
        else:
            cur = self.run(f"""SELECT {column} from {table_name}""")
        return [value[0] for value in cur.fetchall()]


    def get_value(self,table_name:str,column:str,where:str|None,params:tuple|list = ())->Any:
        """Permet de selectionner une valeurs respectant la contrainte donné en paramètre de la fonction.

        Args:
            table_name (str): Nom de la Table SQL.
            column (str): Une colonne de la base de donnée.
            where (str | None): Condition imposé dans la requête.
            params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

        Raises:
            ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
            ValueError: Si column n'est pas une chaine de caractère ou ne contenant que des espaces.

        Returns:
            Any: Une valeurs respectant les conditions imposé en paramètre de la fonction.
        """        
        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if not isinstance(column,str) or not column.strip():
            raise ValueError("Column Name is invalid")
        
        if isinstance(where,str) and where.strip():
            cur_v = self.run(f"""SELECT {column} from {table_name} WHERE {where}""",params=params).fetchone()
        else:
            cur_v = self.run(f"""SELECT {column} from {table_name}""").fetchone()
        return cur_v[0] if cur_v is not None else 0

    def update(self,table_name:str,l_col:list[str],where:str|None,params:tuple|list = ())->sqlite3.Cursor:
        """Modification de plusieurs ou une seule cellule selon les contraintes imposé par les paramètres de la fonction.

        Args:
            table_name (str): Nom de la Table SQL.
            l_col (list[str]): Liste de n colonne de la base de donnée.
            where (str | None): Condition imposé dans la requête.
            params (tuple | list, optional): Paramètre lié à la requete SQL. Defaults to ().

        Raises:
            ValueError: Si table_name n'est pas une chaine de caractère ou ne contenant que des espaces.
            ValueError: Si l_col n'est pas une liste, où qu'elle soit vide, où que toute ses valeurs ne soit pas que des str.

        Returns:
            sqlite3.Cursor: Curseur SQL après modification d'un certain ensemble de cellule.
        """        
        if not isinstance(table_name,str) or not table_name.strip():
            raise ValueError("Table Name is invalid")
        if not isinstance(l_col,list) or len(l_col) == 0 or not all(map(lambda val:isinstance(val,str) and val.strip(), l_col)):
            raise ValueError("list of column is invalid")

        col_q = "= ?, ".join(l_col) + "= ?"
        if isinstance(where,str) and where.strip():
            return self.run(f"""UPDATE {table_name} SET {col_q} WHERE {where}""",params=params)
        else:
            return self.run(f"""UPDATE {table_name} SET {col_q}""",params=params)


