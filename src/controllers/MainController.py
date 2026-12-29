from threading import Event, Thread

from controllers.DoorLockController import DoorLockController
from controllers.RfidReaderController import RfidReaderController
from controllers.ScreenController import ScreenController
from utils import CASIER_ID
from utils.time import formatter_date_iso

from database import run, reservation_courante, prochaine_reservation


class MainController:
    """
    Classe principale qui s'occupe de l'intéraction entre les différentes
    classes de contrôle de capteur, des états globaux du casier et autres.
    """

    def __init__(self):
        print("Initialisation de la classe MainController")
        self.stop_event = Event()
        self.threads: list[Thread] = []

        self.door_lock = DoorLockController(self)
        self.screen = ScreenController(self)
        self.rfid = RfidReaderController(self)

    def init_loop(self):
        """
        Initialise les threads (qui eux gèrent les boucles).
        Les threads permettent d'executer des instructions sans interrompre le processus courant.
        Concrètement, cela permet de servir les pages API, tout en ayant les classes controlleurs en parallèle.
        """
        self.threads = [
            Thread(
                args=(self.stop_event,),
                target=self.main_loop,
                daemon=True,
                name="mainController"
            ),
            Thread(
                args=(self.stop_event,),
                target=self.rfid.loop,
                daemon=True,
                name="rfidReader"
            ),
            Thread(
                args=(self.stop_event,),
                target=self.screen.loop,
                daemon=True,
                name="screen"
            ),
        ]

        for thread in self.threads:
            thread.start()

    def main_loop(self, stop_event: Event) -> None:
        """
        Boucle qui s'occupe de la vérification des états, tels que les réservations,
        la mise à jour de l'affichage et la fin des réservations.
        """
        reservation_precedente = None
        while not stop_event.is_set():
            reservation = reservation_courante()
            if (
                reservation_precedente is not None
                and (
                    reservation is None
                    or reservation[0] != reservation_precedente[0]
                )
            ):
                self._terminer_reservation(reservation_precedente)
                reservation_precedente = reservation_courante

            self._actualiser_affichage(reservation)
            stop_event.wait(1)

    def _terminer_reservation(self, reservation: tuple) -> None:
        """
        Méthode interne qui s'occupe de la gestion de la porte lorsqu'une réservation se fini.
        La porte reste fermée uniquement dans le cas où la prochaine réservation a été faite par le même utilisateur.
        :param reservation:
        :return:
        """
        reservation_suivante = prochaine_reservation(apres=reservation[2])
        if (
            reservation_suivante is not None
            and reservation_suivante[1] == reservation[1]
        ):
            return
        self.door_lock.set_locked(False)

    def _actualiser_affichage(self, reservation: tuple | None) -> None:
        """
        Méthode interne qui met à jour l'affichage selon les réservations actuelles (ou prochaines).
        :param reservation:
        :return:
        """
        if reservation is not None:
            self.screen.set_lines([
                "Reservation en cours",
                f"Fin: {formatter_date_iso(reservation[2])}"
            ])
        else:
            reservation_suivante = prochaine_reservation()
            if reservation_suivante is None:
                self.screen.set_lines([
                    "Aucune reservation", ""
                ])
                return

            self.screen.set_lines([
                "Prochaine reservation",
                f"Debut: {formatter_date_iso(reservation_suivante[2])}"
            ])

    def stop(self):
        """
        Appelé quand le processus s'arrête.
        S'occupe de fermer / réinitialiser les états du casier.
        """
        self.stop_event.set()

        for thread in self.threads:
            thread.join()

        self.door_lock.stop()
        self.screen.stop()