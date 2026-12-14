
import datetime as dt
import sqlite3

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, model_validator

from database import main as db
from utils.constants import SRC_DIR

templates = Jinja2Templates(directory=SRC_DIR / "web")

web_router = APIRouter()
api_router = APIRouter(prefix="/api/reservations", tags=["reservations"])

CASIER_ID = 1
PAGES: dict[str, str] = {}


class ReservationIn(BaseModel):
    utilisateur_id: int = Field(gt=0)
    date_debut: dt.datetime
    date_fin: dt.datetime

    @model_validator(mode="after")
    def verifier_dates(self):
        if self.date_fin <= self.date_debut:
            raise ValueError(
                "La date de fin doit être posterieure à la date de début."
            )
        return self

class ReservationOut(BaseModel):
    id: int
    utilisateur_id: int
    date_debut: dt.datetime
    date_fin: dt.datetime
    statut: str

@api_router.get("", response_model=list[ReservationOut])
def get_reservations():
    cur_fetch = db.get_values("reservations","id,utilisateur_id,casier_id,date_debut,date_fin,statut" 
                              , where="statut = ?", params=("EN_COURS",), order_by="date_debut")
    return [
        {
            "id": r[0],
            "utilisateur_id": r[1],
            "date_debut": r[3],
            "date_fin": r[4],
            "statut": r[5],
        }
        for r in cur_fetch
    ]

@api_router.post(
    "",
    response_model=ReservationOut,
    status_code=status.HTTP_201_CREATED
)
def add_reservation(reservation: ReservationIn):

    date_debut = reservation.date_debut.isoformat(sep=" ")
    date_fin = reservation.date_fin.isoformat(sep=" ")

    try:
        # Pour savoir si y'a des reservation dans la même période.
        count_resa = db.count("reservations","casier_id = ? AND statut IN ('ATTENTE', 'EN_COURS') AND date_debut < ? AND date_fin > ?",params=(
            CASIER_ID,
            date_fin,
            date_debut,
        ))

        if count_resa > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ce casier est déjà réservé sur cette période."
            )

        # On doit vérifier si l'user est dans la base. 
        cursor = db.get_values("utilisateurs","id",where="id = ?",params=(reservation.utilisateur_id,))
        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Utilisateur introuvable."
            )

        #* On peut verifier l'existence d'un casier et si le casier est actif casier,
        #* Mais puisque nous disposons d'un unique casier on peut s'en passer.

        # Ajout de la cellule de reservation : 
        cursor = db.add_cell("reservations",[reservation.utilisateur_id,CASIER_ID,date_debut,date_fin,"ATTENTE"])

        return {
            "id": cursor.lastrowid,
            "utilisateur_id": reservation.utilisateur_id,
            "date_debut": reservation.date_debut,
            "date_fin": reservation.date_fin,
            "statut": "ATTENTE",
        }

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Impossible de créer cette réservation."
        )


@api_router.delete(
    "/{reservation_id}",
    status_code=status.HTTP_204_NO_CONTENT
)
def cancel_reservation(reservation_id: int):
    cursor = db.run(
        """
        UPDATE reservations
        SET statut = 'ANNULE'
        WHERE id = ?
        AND statut IN ('ATTENTE', 'EN_COURS')
        """,
        (reservation_id,)
    )

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réservation introuvable ou déjà terminée."
        )

@web_router.get("/")
def index(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html"
    )

@web_router.get("/{page}")
def render_page(request: Request, page: str):

    template_name = PAGES.get(page)

    if template_name is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Page not found"
        )

    return templates.TemplateResponse(
        request=request,
        name=template_name,
        context={"page": page}
    )
