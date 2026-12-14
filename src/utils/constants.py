import sys
from pathlib import Path

CASIER_ID = 1 # Identifiant représentant le casier (Encore une fois, ce casier est unique, mais est utilisé dans le scénario ou plusieurs casiers sont actifs)

# Constantes relatives aux chemins

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"

DATABASE_PATH = ROOT / "data" / "database.sqlite"
MIGRATIONS_PATH = SRC_DIR / "database" / "migrations"

# Constantes relatives au PIN des différents capteurs

MOTOR_PIN = 12
SCREEN_BUS_ID = 1 # Identifiant du BUS pour communiquer avec l'écran.