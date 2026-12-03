from controllers.DoorLockController import DoorLockController
from controllers.RfidReaderController import RfidReaderController

class MainController:
    """
    Classe principale qui s'occupe de l'intéraction entre les différentes
    classes de contrôle de capteur, des états globaux du casier et autres.
    """

    def __init__(self):
        self.rfid = RfidReaderController(self)
        self.door_lock = DoorLockController(self)

    def stop (self):
        """
        Appelé quand le processus s'arrête.
        S'occupe de fermer / réinitialiser les états du casier.
        """
        self.door_lock.stop()