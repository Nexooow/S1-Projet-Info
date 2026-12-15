import uvicorn

from fastapi import FastAPI, Request
from api.routes import api_router

app = FastAPI()
app.include_router(api_router)

app.frontend("/", directory="src/web/")

if __name__ == "__main__":
    uvicorn.run(app)