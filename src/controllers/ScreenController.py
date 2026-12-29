from typing import TYPE_CHECKING, Callable
from smbus2 import SMBus
from threading import Lock
import time

from utils import SCREEN_BUS_ID, SCREEN_DEFAULT_COLOR

if TYPE_CHECKING:
    from controllers.MainController import MainController

class ScreenController(SMBus):
    """
    Classe qui s'occupe de l'écran.
    """

    lines_display: list[None | str | Callable[[], str]] = [None, None]
    lines_offset: list[int] = [0, 0]

    temporary_message: tuple[float, list[str], tuple[int, int, int] | None] | None = None

    def __init__(self, parent: "MainController"):

        super().__init__(SCREEN_BUS_ID)
        # Le Lock permet d'éviter les modifications de variables dans un thread
        # pendant que l'autre utilise une de ces variables.
        self._state_lock = Lock()
        self._parent = parent

        self._cmd(0x28)
        self._cmd(0x0C) # Active affichage et désactive l'affichage du curseur
        self._cmd(0x06) # Le curseur se décale à droite automatiquement

        self.write_byte_data(0x62, 0x00, 0x00)
        self.write_byte_data(0x62, 0x01, 0x00)
        self.write_byte_data(0x62, 0x08, 0xAA)

        self.clear()
        self._set_cursor(0, 0)
        self._set_color(*SCREEN_DEFAULT_COLOR)

    def _cmd (self, value: int):
        """
        Méthode interne qui permet d'envoyer des commandes via le BUS à l'écran.
        :param value: Commande à executer.
        :return:
        """
        self.write_byte_data(0x3E, 0x80, value)

    def clear(self):
        """
        Méthode interne qui permet de réinitialiser l'état de l'écran.
        :return:
        """
        self._cmd(0x01)

    def _set_cursor (self, x: int, y: int):
        """
        Méthode interne qui permet de changer la position du curseur.
        :param x:
        :param y:
        :return:
        """
        adresse = (0x80 if y == 0 else 0xC0) + x # Transforme la ligne en commande hexa, puis ajoute la colonne
        self._cmd(adresse)

    def _set_color (self, red: int, green: int, blue: int):
        """
        Méthode interne qui change la couleur de l'écran.
        :param red:
        :param green:
        :param blue:
        :return:
        """
        assert 0 <= red < 256, f"ScreenController.set_color: la couleur rouge doit être comprise entre 0 et 255 (reçu {red})"
        assert 0 <= green < 256, f"ScreenController.set_color: la couleur verte doit être comprise entre 0 et 255 (reçu {green})"
        assert 0 <= blue < 256, f"ScreenController.set_color: la couleur bleu doit être comprise entre 0 et 255 (reçu {blue})"
        self.write_byte_data(0x62, 0x04, red & 0xFF)
        self.write_byte_data(0x62, 0x03, green & 0xFF)
        self.write_byte_data(0x62, 0x02, blue & 0xFF)

    def _show_temporary_message (self):
        """
        Méthode interne qui gère l'affichage du message temporaire.
        :return:
        """
        assert self.temporary_message is not None
        _, lines, color = self.temporary_message

        if color is not None:
            self._set_color(*color)

        for y, line in enumerate(lines):
            self._show_line(y, line)

    def _show_line (self, y, line):
        """
        Méthode interne qui s'occupe de l'affichage de lignes sur l'écran.
        :param y:
        :param line:
        :return:
        """
        self._set_cursor(0, y)

        x = 0

        if len(line) > 16:

            off = self.lines_offset[y]
            for char in line[off: 16 + off]:
                self._set_cursor(x, y)
                self.write_byte_data(0x3E, 0x40, ord(char))
                x += 1
            self.lines_offset[y] += 1

            if off + 16 == len(line):
                self.lines_offset[y] = 0

        else:

            for char in line.ljust(16):
                self.write_byte_data(0x3E, 0x40, ord(char))

    def _show_text (self):
        """
        Méthode interne qui gère l'affichage du texte.
        """
        with self._state_lock:
            if self.temporary_message is not None and self.temporary_message[0] <= time.monotonic():
                self.temporary_message = None
                self.lines_offset = [0, 0]
                self.clear()

            if self.temporary_message is not None:
                self._show_temporary_message()
            else:
                self._set_color(*SCREEN_DEFAULT_COLOR)
                for y, line in enumerate(self.lines_display):
                    if line is None:
                        line = ""
                    elif callable(line):
                        line = line() # Met à jour la ligne dynamique
                    self._show_line(y, line)

    def set_line(self, y: int, text: str | None | Callable[[], str]) -> None:
        """
        Définis le texte sur une ligne (Ligne 1 ou 2).
        """
        assert 0 <= y < 2, f"ScreenController.set_line: ligne {y} invalide"
        with self._state_lock:
            self.lines_display[y] = text
            self.lines_offset[y] = 0
            self.clear()

    def set_lines(self, lines: list[None | str | Callable[[], str]]) -> None:
        """
        Défini plusieurs lignes à afficher.
        :param lines: Les lignes à définir
        :return:
        """
        assert len(lines) == 2, f"ScreenController.set_lines: vous devez donner 2 lignes à afficher (vous en avez donné {len(lines)})"
        with self._state_lock:
            if self.lines_display == lines:
                return
            self.lines_display = lines
            self.lines_offset = [0, 0]
            self.clear()

    def set_temporary_message(self, message: str, color: tuple[int, int, int] | None = None, duration_seconds: int = 3) -> None:
        """
        Défini un message temporaire.
        :param message:
        :param color:
        :param duration_seconds: Durée de l'affichage du message en secondes, trois par défaut.
        :return:
        """
        with self._state_lock:
            self.clear()
            self.temporary_message = (
                time.monotonic() + duration_seconds,
                message.split("\n"),
                color
            )

    def loop(self, stop_event):
        """
        Boucle principale
        """
        print("screen loop")
        while not stop_event.is_set():
            self._show_text()
            stop_event.wait(1.5)
        print("screen loop stop")

    def stop(self):
        """
        Arrête l'écran et coupe les communications du bus.
        :return:
        """
        print("stop")
        self._set_color(0, 0, 0)

        self.clear()
        self.close()
