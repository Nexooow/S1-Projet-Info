import datetime as dt
import secrets
import sqlite3
import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field, model_validator, EmailStr

from api.auth import hash_password, compare_password, hash_token, utilisateur_courant
from utils.constants import CASIER_ID, DUREE_SESSION
from database import run, get_value

auth_router = APIRouter(prefix="/api/auth", tags=["authentification"])

class Inscription(BaseModel):
    nom: str
    prenom: str

    email: EmailStr
    password: str

@auth_router.post("/register")
def signup(data: Inscription):
    try:
        run(
            """
            INSERT INTO utilisateurs (nom, prenom, email, mot_de_passe)
            VALUES (?, ?, ?, ?)
            """,
            (data.nom, data.prenom, data.email, hash_password(data.password)),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Cette adresse mail est déjà utilisée.")
    return {"success": True}


class Connexion(BaseModel):
    email: EmailStr
    password: str

@auth_router.post("/login")
def login(data: Connexion):
    utilisateur = get_value(
        "utilisateurs", "id, mot_de_passe",
        "email = ?", (data.email,),
    )
    if not utilisateur or not compare_password(data.password, utilisateur[1]):
        raise HTTPException(401, "Identifiants incorrects")

    token = secrets.token_urlsafe(32)
    run(
        """
        INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)
        """,
        (
            hash_token(token),
            utilisateur[0],
            int(time.time()) + DUREE_SESSION
        ),
    )

    return {
        "access_token": token,
    }

@auth_router.get("/me")
def me (utilisateur = Depends(utilisateur_courant)):
    return {
        "id": utilisateur[0],
        "nom": utilisateur[1],
        "prenom": utilisateur[2],
        "email": utilisateur[3],
        "role": utilisateur[4],
    }