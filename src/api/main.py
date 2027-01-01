import uvicorn
from fastapi import FastAPI

from api.routes.admin import admin_router
from api.routes.auth import auth_router
from api.routes.reservations import reservations_router

app = FastAPI()
app.include_router(auth_router)
app.include_router(reservations_router)
app.include_router(admin_router)

app.frontend("/", directory="src/web/")

if __name__ == "__main__":
    uvicorn.run(app)
