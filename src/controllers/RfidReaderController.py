from typing import TYPE_CHECKING
from mfrc522 import SimpleMFRC522

from database import get_value
from database.main import run, enregistrer_passage, prochaine_reservation
from utils import CASIER_ID
from utils.constants import (
    SCREEN_SUCCESS_COLOR,
    SCREEN_ERROR_COLOR,
    MESSAGES_ECRAN,
    MESSAGE_SUCCES_ECRAN,
)

if TYPE_CHECKING:
    from controllers.MainController import MainController, reservation_courante


class RfidReaderController(SimpleMFRC522):
    """
    Classe qui s'occupe du lecteur RFID.
    """

    def __init__(self, parent: "MainController"):
        super().__init__()
        self._parent = parent

    def loop(self, stop_event) -> None:
        """
        Boucle principale du lecteur RFID.
        """
        while not stop_event.is_set():
            data = self.read_no_block()
            if data[0] is not None:
                self.gerer_passage(data[0])
            stop_event.wait(1)

    def gerer_passage(self, card_uid: int) -> None:
        """
        Vérifie une carte et enregistre le résultat de son passage.
        """
        carte = get_value(
            "cartes", "id, utilisateur_id, actif",
            "uid = ?", (str(card_uid),)
        )
        if carte is None or carte[1] is None:
            self._refus_passage("CARTE_INCONNUE")
            return

        carte_id, utilisateur_id, actif = carte
        if not actif:
            self._refus_passage("CARTE_DESACTIVEE", carte_id=carte_id)
            return

        reservation = reservation_courante()
        if reservation is not None:
            reservation_id, reservation_utilisateur_id = reservation[:2]
            if reservation_utilisateur_id != utilisateur_id:
                self._refus_passage(
                    "AUCUNE_RESERVATION",
                    carte_id=carte_id,
                    reservation_id=reservation_id,
                )
                return
            self._success_passage(carte_id, reservation_id)
            return
        else:
            self._refus_passage(
                "HORS_CRENEAU",
                carte_id=carte_id,
            )
            return

    def _success_passage(self, carte_id: int, reservation_id: int) -> None:
        try:
            locked = self._parent.door_lock.toggle()
        except RuntimeError:
            self._refus_passage(
                "INCONNU",
                carte_id=carte_id,
                reservation_id=reservation_id,
            )
            return

        enregistrer_passage(
            carte_id,
            reservation_id,
            resultat="SUCCES",
            action="FERMETURE" if locked else "OUVERTURE",
        )
        self._parent.screen.set_temporary_message(
            MESSAGE_SUCCES_ECRAN,
            color=SCREEN_SUCCESS_COLOR,
        )

    def _refus_passage(
        self,
        motif: str,
        carte_id: int | None = None,
        reservation_id: int | None = None,
    ) -> None:
        """
        Enregistre un refus et affiche le message associé au motif.
        """
        enregistrer_passage(
            carte_id,
            reservation_id,
            resultat="ECHEC",
            motif_refus=motif,
        )
        self._parent.screen.set_temporary_message(
            MESSAGES_ECRAN[motif],
            color=SCREEN_ERROR_COLOR,
        )
