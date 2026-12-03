from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from controllers.MainController import MainController

class RfidReaderController:
    """
    Classe qui s'occupe du lecteur RFID.
    """

    def __init__(self, parent: "MainController"):
        self._parent = parent

    def loop(self):
        """
        Boucle principale
        """
        pass