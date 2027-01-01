# A lancer pour executer uniquement la partie api, 
# sans les capteurs (qui empêchent le lancement depuis un autre appareil que le raspberry)
import uvicorn

from api.main import app

uvicorn.run(app)