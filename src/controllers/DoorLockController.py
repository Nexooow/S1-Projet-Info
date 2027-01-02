import time
from threading import Lock
from typing import TYPE_CHECKING

import RPi.GPIO as GPIO

from utils.constants import DUTY_CYCLE_PORTE, MOTOR_PIN

if TYPE_CHECKING:
    from controllers.MainController import MainController


# class DoorLockController(GPIO.PWM):
#     """
#     Classe qui s'occupe du verrouillage de la porte du casier.
#     """
#
#     def __init__(self, parent: "MainController"):
#         super().__init__(MOTOR_PIN, 50)
#
#         self._parent = parent
#         self._state_lock = Lock()
#
#         self.locked = True
#         self.start(0)
#
#     def is_locked(self) -> bool:
#         with self._state_lock:
#             return self.locked
#
#     def toggle(self) -> bool:
#         with self._state_lock:
#             locked = not self.locked
#             self._move_to_state(locked)
#             self.locked = locked
#             return locked
#
#     def set_locked(self, locked: bool) -> None:
#         with self._state_lock:
#             if self.locked == locked:
#                 return
#             self._move_to_state(locked)
#             self.locked = locked
#
#     def _move_to_state(self, locked: bool) -> None:
#         duty = DUTY_CYCLE_PORTE["FERME" if locked else "OUVERT"]
#         self.ChangeDutyCycle(duty)
#         time.sleep(0.5)
#         self.ChangeDutyCycle(0)


class DoorLockController:
    def __init__(self):
        self.locked = False

    def is_locked(self) -> bool:
        return self.locked

    def toggle(self):
        self.locked = not self.locked

    def set_locked(self, val):
        self.locked = val
