from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field, model_validator, EmailStr

from api.auth import (
    hash_password,
    compare_password,
    hash_token,
    utilisateur_courant,
    admin,
)
from utils.constants import CASIER_ID, DUREE_SESSION
from database import run, get_value, reservation_courante

admin_router = APIRouter(prefix="/api/admin", tags=["administration"])
ouvert = True  # TODO: retirer au merge avec main


class StatutCasier(BaseModel):
    identifiant: int
    ouvert: bool
    reserve: bool


@admin_router.get("/statut", response_model=StatutCasier)
def statut(request: Request, admin=Depends(admin)) -> dict[str, int | bool]:
    # ouvert = not request.state.main_controller.door_lock.is_locked()
    reservation = reservation_courante()
    return {
        "identifiant": CASIER_ID,
        "ouvert": ouvert,
        "reserve": reservation is not None,
    }


class VerrouillageOut(BaseModel):
    success: bool = Field(False)
    verrouille: bool = Field(False)
    erreur: Optional[str] = None


@admin_router.post("/ouvrir_porte", response_model=VerrouillageOut)
def ouvrir_casier(request: Request, _=Depends(admin)) -> dict[str, str | bool]:
    # door_lock = request.state.main_controller.door_lock
    # verrouille = door_lock.is_locked()
    global ouvert
    if ouvert:
        return {"success": False, "verrouille": False, "erreur": "ALREADY_OPENED"}
    # door_lock.set_locked(False)
    ouvert = True
    return {
        "success": True,
        "verrouille": False,
    }


@admin_router.post("/fermer_porte", response_model=VerrouillageOut)
def fermer_casier(request: Request, _=Depends(admin)) -> dict[str, str | bool]:
    # door_lock = request.state.main_controller.door_lock
    # verrouille = door_lock.is_locked()
    global ouvert
    if not ouvert:
        return {"success": False, "verrouille": True, "erreur": "ALREADY_LOCKED"}
    # door_lock.set_locked(True)
    ouvert = False
    return {
        "success": True,
        "verrouille": True,
    }
