from datetime import datetime

def formatter_date_iso (date_iso: str | None = None) -> str:
    """
    Permet de transformer une date au format iso en chaîne de caractères au format HH:MM.
    :param date_iso: Une date optionnelle, si aucune date n'est fournie, la date actuelle est utilisée.
    :return: Date au format HH:MM
    """
    date = datetime.fromisoformat(date_iso) if date_iso else datetime.now()
    return date.strftime("%H:%M")