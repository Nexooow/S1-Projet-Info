import hashlib
import hmac
import os
import secrets
import time

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from database import run

def hash_password (password: str, salt: bytes | None = None) -> bytes:
    salt = salt if salt else os.urandom(16)
    key = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt + key

def compare_password (password: str, hashed_password: bytes) -> bool:
    salt = hashed_password[:16]
    return hmac.compare_digest(
        hash_password(password, salt),
        hashed_password
    )

def generate_session_token() -> str:
    return secrets.token_urlsafe(32)

def hash_token (token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()

bearer = HTTPBearer()

def utilisateur_courant(creds: HTTPAuthorizationCredentials = Depends(bearer)):
    utilisateur = run(
        """
        SELECT utilisateurs.id, utilisateurs.nom, utilisateurs.prenom, 
               utilisateurs.email, utilisateurs.role
        FROM sessions
        JOIN utilisateurs ON utilisateurs.id = sessions.user_id
        WHERE token_hash = ? AND expires_at > ?
        """,
        (hash_token(creds.credentials), int(time.time()))
    ).fetchone()
    if utilisateur is None:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")
    return {
        "id": utilisateur[0],
        "nom": utilisateur[1],
        "prenom": utilisateur[2],
        "email": utilisateur[3],
        "role": utilisateur[4],
    }

def admin (creds: HTTPAuthorizationCredentials = Depends(bearer)):
    utilisateur = utilisateur_courant(creds)
    assert utilisateur is not None
    if utilisateur["role"] != "ADMIN":
        raise HTTPException(403, detail="Forbidden")
    return utilisateur
