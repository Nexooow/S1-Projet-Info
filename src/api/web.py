from fastapi import FastAPI, Request, APIRouter, HTTPException
from fastapi.templating import Jinja2Templates

from utils.constants import SRC_DIR

templates = Jinja2Templates(directory=SRC_DIR / "web")
web_router = APIRouter()

# TODO: ajouter les pages
PAGES = {}

@web_router.get("/")
def index(request: Request):
    """
    Rendu de la page principale.
    """
    return templates.TemplateResponse(
        request = request,
        name = "index.html",
        context = {"request": request}
    )

@web_router.get("/{page}")
def render_page(request: Request, page: str):
    """
    Rendu dynamique des pages.
    """
    template_name = PAGES.get(page)
    if template_name is None:
        raise HTTPException(status_code=404, detail="Page not found")

    return templates.TemplateResponse(
        request = request,
        name = template_name,
        context = {"request": request, "page": page}
    )