from typing import TYPE_CHECKING
import RPi.GPIO as GPIO
import time

from utils.constants import MOTOR_PIN

if TYPE_CHECKING:
    from controllers.MainController import MainController

class DoorLockController(GPIO.PWM):
    """
    Classe qui s'occupe du verrouillage de la porte du casier.
    """

    def __init__(self, parent: "MainController"):
        super().__init__(MOTOR_PIN, 50)

        self._parent = parent
        self.start(0)


    def loop(self):
        """
        Boucle principale
        """
        pass
