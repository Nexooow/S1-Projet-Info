import RPi.GPIO as GPIO
import uvicorn

from api.main import app
from controllers.MainController import MainController
from utils.constants import MOTOR_PIN

# Initialisation des différents capteurs et actionneurs
GPIO.setmode(GPIO.BCM)
GPIO.setup(MOTOR_PIN, GPIO.OUT)

if __name__ == "__main__":

    main = MainController()
    uvicorn.run(app)

    main.stop()
    GPIO.cleanup()