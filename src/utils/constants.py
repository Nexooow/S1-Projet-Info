import sys
from pathlib import Path

CASIER_ID = 1 # Identifiant représentant le casier (Encore une fois, ce casier est unique, mais est utilisé dans le scénario ou plusieurs casiers sont actifs)

# Constantes relatives aux chemins

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"

DATABASE_PATH = ROOT / "data" / "database.sqlite"
MIGRATIONS_PATH = SRC_DIR / "database" / "migrations"

# Constantes relatives à l'authentification

DUREE_SESSION = 60 * 60 * 24 # Durée avant expiration du token (ici 1 jour)

# Constantes relatives au PIN des différents capteurs

MOTOR_PIN = 12
SCREEN_BUS_ID = 1 # Identifiant du BUS pour communiquer avec l'écran.

SCREEN_DEFAULT_COLOR = (50, 50, 150)
SCREEN_ERROR_COLOR = (150, 50, 50)
SCREEN_SUCCESS_COLOR = (50, 150, 50)

# Contient les messages affichés à l'écran à l'issu d'un passage de carte.
# ATTENTION: Ne supporte pas les caractères spéciaux
MESSAGE_SUCCES_ECRAN = "Acces autorise."
MESSAGES_ECRAN = {
    "CARTE_INCONNUE": "Cette carte\nn'est pas reconnue.",
    "CARTE_DESACTIVEE": "Cette carte est désactivee.",
    "AUCUNE_RESERVATION": "Aucune reservation en cours.",
    "CASIER_INDISPONIBLE": "Ce casier n'est pas disponible.",
    "HORS_CRENEAU": "Il n'y a pas de réservation sur ce créneau.",
    "INCONNU": "Une erreur d'origine inconnue est survenue.",
}

# Duty cycles calibrés du servomoteur
DUTY_CYCLE_PORTE = {
    "FERME": 6.5,
    "OUVERT": 1,
}
