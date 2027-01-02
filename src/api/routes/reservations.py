import datetime as dt
import sqlite3

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator

from api.auth import utilisateur_courant
from utils.constants import CASIER_ID
from database import main as db

from datetime import datetime, timezone, timedelta

reservations_router = APIRouter(prefix="/api/reservations", tags=["reservations"])


class ReservationIn(BaseModel):
    utilisateur_id: int = Field(gt=0)
    date_debut: dt.datetime
    date_fin: dt.datetime

    @model_validator(mode="after")
    def verifier_dates(self):
        if self.date_fin <= self.date_debut:
            raise ValueError("La date de fin doit être posterieure à la date de début.")
        return self


class ReservationOut(BaseModel):
    id: int
    utilisateur_id: int
    date_debut: dt.datetime
    date_fin: dt.datetime
    statut: str


def isoformat_js(dt: datetime):
    return (
        dt.astimezone(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


@reservations_router.get("", response_model=list[ReservationOut])
def get_reservations(
    utilisateur: dict[str, int | str] = Depends(utilisateur_courant),
):
    cur_fetch = db.get_values(
        "reservations",
        "id,utilisateur_id,date_debut,date_fin,statut",
        where="statut IN ('ATTENTE', 'EN_COURS')",
        order_by="date_debut",
    )
    return [
        {
            "id": r[0],
            "utilisateur_id": r[1],
            "date_debut": r[2],
            "date_fin": r[3],
            "statut": r[4],
        }
        for r in cur_fetch
    ]


@reservations_router.post(
    "", response_model=ReservationOut, status_code=status.HTTP_201_CREATED
)
def add_reservation(
    reservation: ReservationIn,
    utilisateur: dict[str, int | str] = Depends(utilisateur_courant),
):
    if reservation.utilisateur_id != utilisateur["id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez réserver que pour votre propre compte.",
        )

    date_debut = reservation.date_debut.isoformat(sep=" ")
    date_fin = reservation.date_fin.isoformat(sep=" ")

    try:
        # Pour savoir si y'a des reservation dans la même période.
        count_resa_casier = db.count(
            "reservations",
            "casier_id = ? AND statut IN ('ATTENTE', 'EN_COURS') AND date_debut < ? AND date_fin > ?",
            params=(
                CASIER_ID,
                date_fin,
                date_debut,
            ),
        )

        if count_resa_casier > 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ce casier est déjà réservé sur cette période.",
            )

        try:
            # Pour savoir si l'utilisateur a atteint la limite de reservations (5)
            date_actuelle = isoformat_js(datetime.now() - timedelta(days=1))
            count_resa_utilisateur = db.count(
                "reservations",
                "utilisateur_id = ? AND statut IN ('ATTENTE', 'EN_COURS') AND date_debut >= ?",
                params=(
                    utilisateur['id'],
                    date_actuelle,
                ),
            )

            if count_resa_utilisateur >= 5:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Vous avez déjà atteint la limite de réservation pour les prochains jours.",
                )
            
        except sqlite3.IntegrityError:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Impossible de créer cette réservation.",
                )

        # On doit vérifier si l'user est dans la base.
        user = list(
            db.get_values(
                "utilisateurs",
                "id",
                where="id = ?",
                params=(reservation.utilisateur_id,),
            )
        )
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable."
            )
    

        # * On peut verifier l'existence d'un casier et si le casier est actif casier,
        # * Mais puisque nous disposons d'un unique casier on peut s'en passer.

        # Ajout de la cellule de reservation :
        cursor = db.run(
            """
            INSERT INTO reservations (utilisateur_id, casier_id, date_debut, date_fin, statut)
            VALUES (?, ?, ?, ?, ?)
        """,
            [reservation.utilisateur_id, CASIER_ID, date_debut, date_fin, "ATTENTE"],
        )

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
            detail="Impossible de créer cette réservation.",
        )


@reservations_router.delete("/{reservation_id}", status_code=status.HTTP_204_NO_CONTENT)
def cancel_reservation(
    reservation_id: int,
    utilisateur: dict[str, int | str] = Depends(utilisateur_courant),
):
    cursor = db.run(
        """
        UPDATE reservations
        SET statut = 'ANNULE'
        WHERE id = ?
        AND utilisateur_id = ?
        AND statut IN ('ATTENTE', 'EN_COURS')
        """,
        (reservation_id, utilisateur["id"]),
    )

    if cursor.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Réservation introuvable ou déjà terminée.",
        )
