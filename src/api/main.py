import uvicorn

from fastapi import FastAPI, Request

from web import web_router

app = FastAPI()
app.include_router(web_router)

if __name__ == "__main__":
    uvicorn.run(app)