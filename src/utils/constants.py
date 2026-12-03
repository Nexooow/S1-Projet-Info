import sys
from pathlib import Path

# Constantes relatives aux chemins

ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT / "src"

DATABASE_PATH = ROOT / "data" / "database.db"
MIGRATIONS_PATH = Path(__file__).resolve().parent / "migrations"

# Constantes relatives au PIN des différents capteurs

MOTOR_PIN = 12
SERIAL_RFID_READER_PORT = "/dev/ttyAMA0"