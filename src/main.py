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

    # Ajoute au state de fastapi le MainController,
    # ce qui nous permet d'intéragir avec les "controlleurs" de capteurs depuis les routes API.
    app.state.main_controller = main

    main.init_loop()

    try:
        # host sur 0.0.0.0 pour pouvoir y accéder depuis d'autres appareils.
        uvicorn.run(app, host="0.0.0.0", port=8000)
    finally:
        try:
            main.stop()
        finally:
            GPIO.cleanup()