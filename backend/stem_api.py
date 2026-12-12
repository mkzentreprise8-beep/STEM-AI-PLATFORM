
# ==========================================================
# STEM - CENTRAL API
# VERSION 1.7.3
# CONNECTEE A STEM BRAIN 2.5.5
# COMPATIBLE STEM DATABASE 2.4.1+
# FASTAPI / PYDROID 3 / RENDER
# ==========================================================

import asyncio
import os
import sys
import logging
import secrets
import base64
import hashlib
import hmac
import json
import time
import re

from uuid import uuid4
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict

from fastapi import (
    FastAPI,
    HTTPException,
    Header,
    Body,
    Query,
    Depends,
    UploadFile,
    File,
    Form
)

from pydantic import BaseModel, Field


# ==========================================================
# IMPORT STEM BRAIN
# ==========================================================

try:
    from . import stem_brain as brain
except ImportError:
    import stem_brain as brain


# ==========================================================
# CONFIGURATION
# ==========================================================

API_VERSION = "1.8.0"

BRAIN_VERSION = getattr(
    brain,
    "VERSION",
    "2.4.3"
)

DATABASE_VERSION = getattr(
    brain,
    "DATABASE_VERSION",
    "2.4.0"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s"
)

logger = logging.getLogger("STEM_AI")


# ==========================================================
# AUTHENTIFICATION
# ==========================================================

JWT_ISSUER = "stem-ai"
JWT_AUDIENCE = "stem-ai-app"

JWT_LIFETIME_SECONDS = int(
    os.getenv("JWT_LIFETIME_SECONDS", "2592000")
)

PBKDF2_ITERATIONS = 310000

LOGIN_ATTEMPTS = {}
LOGIN_WINDOW_SECONDS = 300
LOGIN_MAX_ATTEMPTS = 8


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(
        value + "=" * (-len(value) % 4)
    )


def _jwt_secret() -> bytes:

    secret = os.getenv(
        "JWT_SECRET_KEY",
        ""
    ).strip()

    if len(secret) < 32:
        raise HTTPException(
            status_code=503,
            detail="Configuration JWT invalide."
        )

    return secret.encode("utf-8")


def _hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS
    )

    return "pbkdf2_sha256${}${}${}".format(
        PBKDF2_ITERATIONS,
        _b64url_encode(salt),
        _b64url_encode(digest)
    )


def _verify_password(password: str, stored: str) -> bool:

    try:

        algorithm, rounds, salt_text, digest_text = stored.split("$", 3)

        if algorithm != "pbkdf2_sha256":
            return False

        iterations = int(rounds)

        if iterations < 100000 or iterations > 2000000:
            return False

        expected = _b64url_decode(digest_text)

        actual = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            _b64url_decode(salt_text),
            iterations
        )

        return hmac.compare_digest(actual, expected)

    except Exception:
        return False


def _create_access_token(user: dict):

    now = int(time.time())

    expires = now + max(
        900,
        min(JWT_LIFETIME_SECONDS, 2592000)
    )

    jti = uuid4().hex

    header = {
        "alg": "HS256",
        "typ": "JWT"
    }

    payload = {
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "sub": str(user["id"]),
        "role": str(user.get("role") or "user"),
        "jti": jti,
        "iat": now,
        "exp": expires
    }

    head = _b64url_encode(
        json.dumps(
            header,
            separators=(",", ":"),
            sort_keys=True
        ).encode("utf-8")
    )

    body = _b64url_encode(
        json.dumps(
            payload,
            separators=(",", ":"),
            sort_keys=True
        ).encode("utf-8")
    )

    signing_input = f"{head}.{body}".encode("ascii")

    signature = hmac.new(
        _jwt_secret(),
        signing_input,
        hashlib.sha256
    ).digest()

    token = (
        f"{head}.{body}."
        f"{_b64url_encode(signature)}"
    )

    expires_at = datetime.fromtimestamp(
        expires,
        timezone.utc
    ).isoformat()

    return token, jti, expires_at


def _decode_access_token(token: str) -> dict:

    try:

        parts = token.split(".")

        if len(parts) != 3:
            raise ValueError("JWT invalide.")

        head, body, signature = parts

        expected = hmac.new(
            _jwt_secret(),
            f"{head}.{body}".encode("ascii"),
            hashlib.sha256
        ).digest()

        if not hmac.compare_digest(
            expected,
            _b64url_decode(signature)
        ):
            raise ValueError("Signature invalide.")

        header = json.loads(
            _b64url_decode(head)
        )

        payload = json.loads(
            _b64url_decode(body)
        )

        now = int(time.time())

        if header.get("alg") != "HS256":
            raise ValueError("Algorithme invalide.")

        if header.get("typ") != "JWT":
            raise ValueError("Type JWT invalide.")

        if payload.get("iss") != JWT_ISSUER:
            raise ValueError("Émetteur invalide.")

        if payload.get("aud") != JWT_AUDIENCE:
            raise ValueError("Audience invalide.")

        if int(payload.get("exp", 0)) <= now:
            raise ValueError("Jeton expiré.")

        if int(payload.get("iat", 0)) > now + 60:
            raise ValueError("Date du jeton invalide.")

        if not payload.get("jti") or not payload.get("sub"):
            raise ValueError("Claims JWT manquants.")

        return payload

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=401,
            detail="Session invalide ou expirée."
        )


def _parse_session_expiry(value):

    if not value:
        raise HTTPException(
            status_code=401,
            detail="Date d'expiration de session absente."
        )

    try:

        if isinstance(value, datetime):
            expiry = value
        else:
            expiry = datetime.fromisoformat(
                str(value).replace("Z", "+00:00")
            )

        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)

        return expiry.astimezone(timezone.utc)

    except Exception:

        raise HTTPException(
            status_code=401,
            detail="Date de session invalide."
        )


# ==========================================================
# OUTILS INTERNES
# ==========================================================

def obtenir_base():

    db = getattr(
        brain,
        "db",
        None
    )

    if db is None:
        raise HTTPException(
            status_code=503,
            detail="Base de données non initialisée."
        )

    return db


def obtenir_methode(objet, noms):

    for nom in noms:

        methode = getattr(
            objet,
            nom,
            None
        )

        if callable(methode):
            return methode

    return None


def appeler_brain(noms, *args, **kwargs):

    methode = obtenir_methode(
        brain,
        noms
    )

    if methode is None:

        logger.error(
            "Méthode STEM Brain introuvable : %s",
            noms
        )

        raise HTTPException(
            status_code=503,
            detail="Fonction STEM Brain indisponible."
        )

    try:

        return methode(
            *args,
            **kwargs
        )

    except HTTPException:
        raise

    except PermissionError:

        logger.warning(
            "Accès refusé par STEM Brain : %s",
            noms
        )

        raise HTTPException(
            status_code=403,
            detail="Accès interdit à cette conversation."
        )

    except ValueError as erreur:

        raise HTTPException(
            status_code=400,
            detail=str(erreur)
        )

    except Exception:

        logger.exception(
            "Erreur dans STEM Brain : %s",
            noms
        )

        raise HTTPException(
            status_code=500,
            detail="Erreur pendant le traitement de la demande."
        )


def obtenir_champ(objet, *noms, default=None):

    if isinstance(objet, dict):

        for nom in noms:

            if nom in objet:
                return objet[nom]

    else:

        for nom in noms:

            valeur = getattr(
                objet,
                nom,
                None
            )

            if valeur is not None:
                return valeur

    return default


def verifier_utilisateur_id(user_id):

    user_id = str(user_id).strip()

    if not user_id or len(user_id) > 64:
        raise HTTPException(
            status_code=400,
            detail="Identifiant utilisateur invalide."
        )

    return user_id


def convertir_user_id(user_id):

    user_id = verifier_utilisateur_id(user_id)

    try:
        return int(user_id)

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="L'identifiant utilisateur doit être numérique."
        )


def exiger_champ(donnees, champ):

    valeur = donnees.get(champ)

    if valeur is None or str(valeur).strip() == "":
        raise HTTPException(
            status_code=422,
            detail=f"Champ obligatoire : {champ}"
        )

    return valeur


def obtenir_conversation_id(conversation):

    if conversation is None:
        return None

    if isinstance(conversation, (int, str)):
        return conversation

    return obtenir_champ(
        conversation,
        "id",
        "conversation_id",
        "conversationId"
    )


def verifier_plan(plan):

    plan = str(plan).strip().upper()

    if plan not in (
        "FREE",
        "PLUS",
        "PREMIUM",
        "PRO"
    ):
        raise HTTPException(
            status_code=400,
            detail="Plan invalide."
        )

    return plan


def verifier_devise(currency):

    currency = str(currency).strip().upper()

    if currency not in (
        "USD",
        "CDF",
        "EUR"
    ):
        raise HTTPException(
            status_code=400,
            detail="Devise non prise en charge."
        )

    return currency


def verifier_duree(plan, duration_days):

    if duration_days is None:

        durees_defaut = {
            "FREE": 0,
            "PLUS": 7,
            "PREMIUM": 30,
            "PRO": 30
        }

        return durees_defaut[plan]

    try:
        duration_days = int(duration_days)

    except (ValueError, TypeError):

        raise HTTPException(
            status_code=400,
            detail="Durée invalide."
        )

    durees_autorisees = {
        "FREE": [0],
        "PLUS": [7, 14],
        "PREMIUM": [30],
        "PRO": [30]
    }

    if duration_days not in durees_autorisees[plan]:
        raise HTTPException(
            status_code=400,
            detail="Durée non autorisée pour ce plan."
        )

    return duration_days


def obtenir_utilisateur_existant(user_id):

    user_id = convertir_user_id(user_id)

    utilisateur = appeler_brain(
        ["obtenir_utilisateur"],
        user_id
    )

    if not utilisateur:
        raise HTTPException(
            status_code=404,
            detail="Utilisateur introuvable."
        )

    return utilisateur


def obtenir_whatsapp_id(utilisateur):

    whatsapp_id = obtenir_champ(
        utilisateur,
        "whatsapp_id",
        "phone",
        "telephone"
    )

    if not whatsapp_id:
        raise HTTPException(
            status_code=404,
            detail="Identifiant utilisateur introuvable."
        )

    return whatsapp_id


def _public_user(user: dict) -> dict:

    return {
        "id": user["id"],
        "name": user.get("display_name"),
        "email": user.get("email"),
        "role": user.get("role", "user"),
        "status": user.get("status", "active")
    }


# ==========================================================
# AUTHENTIFICATION BEARER
# ==========================================================

def _authenticate_bearer(
    authorization: str = Header(default="")
):

    if not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Jeton Bearer obligatoire."
        )

    token = authorization[7:].strip()

    payload = _decode_access_token(token)

    db = obtenir_base()

    session = db.get_auth_session(
        payload["jti"]
    )

    if not session or session.get("revoked_at"):
        raise HTTPException(
            status_code=401,
            detail="Session révoquée ou inexistante."
        )

    if int(session["user_id"]) != int(payload["sub"]):
        raise HTTPException(
            status_code=401,
            detail="Session invalide."
        )

    if session.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Compte suspendu."
        )

    expiry = _parse_session_expiry(
        session.get("expires_at")
    )

    if expiry <= datetime.now(timezone.utc):
        raise HTTPException(
            status_code=401,
            detail="Session expirée."
        )

    return {
        "id": int(session["user_id"]),
        "whatsapp_id": session["whatsapp_id"],
        "display_name": session["display_name"],
        "email": session["email"],
        "role": session["role"],
        "status": session["status"],
        "jti": payload["jti"]
    }


def _require_app_user(
    authorization: str = Header(default="")
):
    return _authenticate_bearer(authorization)


def _require_app_admin(
    authorization: str = Header(default="")
):

    user = _authenticate_bearer(authorization)

    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Droits administrateur requis."
        )

    return user


# ==========================================================
# LIMITATION DES TENTATIVES DE CONNEXION
# ==========================================================

def _check_login_rate_limit(email: str):

    key = str(email or "").strip().lower()

    now = time.time()

    attempts = [
        stamp
        for stamp in LOGIN_ATTEMPTS.get(key, [])
        if now - stamp < LOGIN_WINDOW_SECONDS
    ]

    if len(attempts) >= LOGIN_MAX_ATTEMPTS:
        raise HTTPException(
            status_code=429,
            detail="Trop de tentatives. Réessaie dans quelques minutes."
        )

    attempts.append(now)

    LOGIN_ATTEMPTS[key] = attempts


# ==========================================================
# SECURITE API
# ==========================================================

def verifier_cle_api(api_key: str):

    cle_attendue = os.getenv(
        "STEM_API_KEY",
        ""
    ).strip()

    if not cle_attendue:
        raise HTTPException(
            status_code=503,
            detail="Configuration de sécurité absente."
        )

    if not api_key or not secrets.compare_digest(
        api_key.strip(),
        cle_attendue
    ):
        raise HTTPException(
            status_code=401,
            detail="Accès non autorisé."
        )


def verifier_cle_admin(admin_key: str):

    cle_attendue = os.getenv(
        "STEM_ADMIN_KEY",
        ""
    ).strip()

    if not cle_attendue:
        raise HTTPException(
            status_code=503,
            detail="Clé administrateur non configurée."
        )

    if not admin_key or not secrets.compare_digest(
        admin_key.strip(),
        cle_attendue
    ):
        raise HTTPException(
            status_code=403,
            detail="Accès administrateur refusé."
        )


# ==========================================================
# INITIALISATION DU CERVEAU
# ==========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):

    logger.info(
        "Initialisation de STEM API %s...",
        API_VERSION
    )

    try:

        initialisation = brain.initialiser_client(
            demander_saisie=(
                os.getenv(
                    "STEM_ENV",
                    "development"
                ).lower() != "production"
                and sys.stdin.isatty()
            )
        )

        if not initialisation:
            raise RuntimeError(
                "Impossible d'initialiser le client Gemini. "
                "Vérifie GEMINI_API_KEY."
            )

        obtenir_base()

        if os.getenv(
            "STEM_ENV",
            "development"
        ).lower() == "production":
            _jwt_secret()

        logger.info(
            "STEM initialisé avec succès."
        )

        yield

    except Exception:

        logger.exception(
            "Erreur pendant l'initialisation de STEM."
        )

        raise

    finally:

        logger.info(
            "Arrêt de STEM..."
        )

        try:

            db = getattr(
                brain,
                "db",
                None
            )

            if db is not None:
                db.close()

                logger.info(
                    "Base de données fermée."
                )

        except Exception:

            logger.exception(
                "Erreur pendant la fermeture de la base."
            )


# ==========================================================
# APPLICATION FASTAPI
# ==========================================================

app = FastAPI(
    title="STEM API",
    description=(
        "API centrale de STEM. "
        "Gestion de l'intelligence artificielle, "
        "des utilisateurs, abonnements et paiements."
    ),
    version=API_VERSION,
    lifespan=lifespan
)


# ==========================================================
# MODELES DE DONNEES
# ==========================================================

class ChatRequest(BaseModel):

    whatsapp_id: str = Field(
        min_length=1,
        max_length=64
    )

    nom: str = Field(
        default="Utilisateur",
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=12000
    )


class ChatResponse(BaseModel):

    service: str
    user: str
    response: str


class RegisterRequest(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=100
    )

    email: str = Field(
        min_length=5,
        max_length=254
    )

    password: str = Field(
        min_length=10,
        max_length=128
    )


class LoginRequest(BaseModel):

    email: str = Field(
        min_length=5,
        max_length=254
    )

    password: str = Field(
        min_length=1,
        max_length=128
    )


class AdminControlLoginRequest(BaseModel):

    whatsapp_id: str = Field(min_length=6, max_length=32)


class AppChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=12000
    )


# ==========================================================
# AUTHENTIFICATION DE L'APPLICATION
# ==========================================================

def _promouvoir_admin_configure(db, user):
    admin_email = os.getenv("STEM_ADMIN_EMAIL", "").strip().lower()
    if admin_email and str(user.get("email") or "").lower() == admin_email and user.get("role") != "admin":
        db.definir_role_utilisateur(user["id"], "admin")
        user = db.get_user_by_email(admin_email) or user
    return user


@app.post("/auth/register")
def auth_register(data: RegisterRequest):

    email = data.email.strip().lower()
    name = data.name.strip()

    if not re.fullmatch(
        r"[^@\s]+@[^@\s]+\.[^@\s]+",
        email
    ):
        raise HTTPException(
            status_code=422,
            detail="Adresse e-mail invalide."
        )

    if len(name) < 2:
        raise HTTPException(
            status_code=422,
            detail="Nom invalide."
        )

    if (
        data.password.strip() != data.password
        or len(data.password) < 10
    ):
        raise HTTPException(
            status_code=422,
            detail="Le mot de passe doit contenir au moins 10 caractères sans espaces aux extrémités."
        )

    db = obtenir_base()

    if db.get_user_by_email(email):
        raise HTTPException(
            status_code=409,
            detail="Cette adresse e-mail est déjà utilisée."
        )

    try:

        user = db.create_app_user(
            email,
            _hash_password(data.password),
            name
        )

    except Exception as erreur:

        logger.exception(
            "Échec création compte."
        )

        if (
            "unique" in str(erreur).lower()
            or "duplicate" in str(erreur).lower()
        ):
            raise HTTPException(
                status_code=409,
                detail="Cette adresse e-mail est déjà utilisée."
            )

        raise HTTPException(
            status_code=500,
            detail="Création du compte impossible."
        )

    user = _promouvoir_admin_configure(db, user)
    token, jti, expires_at = _create_access_token(user)

    db.create_auth_session(
        user["id"],
        jti,
        expires_at
    )

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_at": expires_at,
        "user": _public_user(user)
    }


@app.post("/auth/login")
def auth_login(data: LoginRequest):

    email = data.email.strip().lower()

    _check_login_rate_limit(email)

    db = obtenir_base()

    user = db.get_user_by_email(email)

    if (
        not user
        or not user.get("password_hash")
        or not _verify_password(
            data.password,
            user["password_hash"]
        )
    ):
        raise HTTPException(
            status_code=401,
            detail="Identifiants incorrects."
        )

    user = _promouvoir_admin_configure(db, user)

    if user.get("status") != "active":
        raise HTTPException(
            status_code=403,
            detail="Compte suspendu."
        )

    LOGIN_ATTEMPTS.pop(email, None)

    token, jti, expires_at = _create_access_token(user)

    db.create_auth_session(
        user["id"],
        jti,
        expires_at
    )

    return {
        "access_token": token,
        "token_type": "Bearer",
        "expires_at": expires_at,
        "user": _public_user(user)
    }


@app.post("/auth/logout")
def auth_logout(
    user: dict = Depends(_require_app_user)
):

    obtenir_base().revoke_auth_session(
        user["jti"]
    )

    return {
        "status": "logged_out"
    }


@app.get("/auth/me")
def auth_me(
    user: dict = Depends(_require_app_user)
):

    return {
        "user": _public_user(user)
    }


# ==========================================================
# ADMINISTRATION DES COMPTES — ACCÈS STRICTEMENT ADMIN
# ==========================================================

@app.post("/admin/control/login")
async def admin_control_login(
    payload: AdminControlLoginRequest,
    x_admin_key: str = Header(default="", alias="X-Admin-Key")
):
    """Connexion admin par numéro propriétaire + clé API admin.

    La clé n'est jamais renvoyée au navigateur ni enregistrée en base.
    """
    supplied_number = re.sub(r"\s+", "", payload.whatsapp_id or "")
    _check_login_rate_limit("admin:" + supplied_number)
    verifier_cle_admin(x_admin_key)

    admin_number = os.getenv("ADMIN_WHATSAPP_ID", "0981588571").strip()
    expected_number = re.sub(r"\s+", "", admin_number)

    if not expected_number or not secrets.compare_digest(supplied_number, expected_number):
        raise HTTPException(status_code=403, detail="Identifiants administrateur invalides.")

    admin_email = os.getenv("STEM_ADMIN_EMAIL", "").strip().lower()
    if not admin_email:
        raise HTTPException(status_code=503, detail="STEM_ADMIN_EMAIL doit être configuré dans le service API.")

    db = obtenir_base()
    user = db.get_user_by_email(admin_email)
    if not user:
        raise HTTPException(status_code=404, detail="Compte propriétaire introuvable. Crée d'abord ce compte sur STEM.")
    if user.get("status") != "active":
        raise HTTPException(status_code=403, detail="Le compte administrateur est désactivé.")

    if user.get("role") != "admin":
        db.definir_role_utilisateur(user["id"], "admin")
        user = db.get_user_by_email(admin_email) or user

    token, jti, expires_at = _create_access_token(user)
    db.create_auth_session(user["id"], jti, expires_at)

    return {"access_token": token, "token_type": "bearer", "user": _public_user(user)}


@app.get("/admin/overview")
def admin_overview(user: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    stats = db.get_user_statistics()
    return {"statistics": stats, "admin": {"id": user["id"], "email": user["email"]}}


@app.get("/admin/users")
def admin_users(q: str = Query(default="", max_length=120), user: dict = Depends(_require_app_admin)):
    rows = obtenir_base().administrer_liste_utilisateurs(q)
    return {"users": rows, "total": len(rows)}


@app.patch("/admin/users/{user_id}")
def admin_update_user(user_id: int, data: Dict[str, Any] = Body(...), admin: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    target = db.get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    if target.get("role") == "admin" and user_id != admin["id"]:
        raise HTTPException(status_code=403, detail="Modification d'un autre administrateur interdite.")
    try:
        if "email" in data or "name" in data:
            db.administrer_modifier_compte(user_id, data.get("email") if "email" in data else None,
                                           data.get("name") if "name" in data else None)
        if "status" in data:
            db.administrer_statut_compte(user_id, str(data["status"]))
        if "plan" in data:
            plan = str(data["plan"]).upper()
            if plan not in ("FREE", "PLUS", "PREMIUM", "PRO"):
                raise ValueError("Formule invalide.")
            appeler_brain(["changer_abonnement"], user_id, plan,
                          str(data.get("currency", "USD")).upper(), data.get("duration_days"))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    logger.warning("ADMIN_ACTION actor=%s target=%s fields=%s", admin["id"], user_id, sorted(data.keys()))
    return {"status": "updated", "user": db.get_user_by_id(user_id)}


@app.post("/admin/users/{user_id}/reset-password")
def admin_reset_password(user_id: int, data: Dict[str, Any] = Body(...), admin: dict = Depends(_require_app_admin)):
    password = str(data.get("password", ""))
    if len(password) < 12 or password.strip() != password:
        raise HTTPException(status_code=422, detail="Le nouveau mot de passe doit contenir au moins 12 caractères sans espaces aux extrémités.")
    db = obtenir_base()
    target = db.get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    if target.get("role") == "admin":
        raise HTTPException(status_code=403, detail="Réinitialisation d'un autre administrateur interdite.")
    db.administrer_definir_mot_de_passe(user_id, _hash_password(password))
    logger.warning("ADMIN_PASSWORD_RESET actor=%s target=%s", admin["id"], user_id)
    return {"status": "password_reset_sessions_revoked"}


@app.post("/admin/users/{user_id}/revoke-sessions")
def admin_revoke_sessions(user_id: int, admin: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    if not db.get_user_by_id(user_id):
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    db.revoke_all_auth_sessions(user_id)
    logger.warning("ADMIN_REVOKE_SESSIONS actor=%s target=%s", admin["id"], user_id)
    return {"status": "sessions_revoked"}


# ==========================================================
# API PRIVEE POUR L'APPLICATION WEB / MOBILE
# ==========================================================

@app.post("/app/chat")
def app_chat(
    data: AppChatRequest,
    user: dict = Depends(_require_app_user)
):

    message = data.message.strip()

    if not message:
        raise HTTPException(
            status_code=422,
            detail="Message vide."
        )

    try:

        answer = brain.reflechir(
            message,
            user["whatsapp_id"],
            user["display_name"] or "Utilisateur"
        )

        if answer is None:
            raise RuntimeError(
                "Aucune réponse du Brain."
            )

        return {
            "service": "STEM",
            "response": str(answer),
            "user": _public_user(user)
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Erreur /app/chat."
        )

        raise HTTPException(
            status_code=500,
            detail="Erreur interne de STEM."
        )


@app.post("/app/analyze")
async def app_analyze(
    file: UploadFile = File(...),
    message: str = Form("Analyse ce fichier et explique son contenu."),
    user: dict = Depends(_require_app_user)
):
    """Analyse un fichier pour le compte authentifié, sans exposer d'identifiant client."""
    allowed_types = {
        "image/jpeg", "image/png", "image/webp", "image/heic", "image/heif",
        "application/pdf", "text/plain", "text/markdown", "application/json", "text/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/mp3",
        "audio/wav", "audio/x-wav", "audio/aac", "audio/flac",
        "video/mp4", "video/mpeg", "video/mov", "video/quicktime", "video/webm"
    }
    mime_type = (file.content_type or "application/octet-stream").lower().split(";")[0].strip()
    extension = (file.filename or "").lower().rsplit(".", 1)[-1]
    extension_mime = {
        "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp",
        "heic": "image/heic", "heif": "image/heif", "pdf": "application/pdf",
        "txt": "text/plain", "md": "text/markdown", "json": "application/json", "csv": "text/csv",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "webm": "audio/webm", "ogg": "audio/ogg", "opus": "audio/ogg", "m4a": "audio/mp4",
        "mp3": "audio/mpeg", "wav": "audio/wav", "aac": "audio/aac", "flac": "audio/flac",
        "mp4": "video/mp4", "mov": "video/quicktime"
    }
    if mime_type in ("", "application/octet-stream"):
        mime_type = extension_mime.get(extension, mime_type)
    if mime_type == "image/jpg":
        mime_type = "image/jpeg"
    if mime_type not in allowed_types and extension in extension_mime:
        mime_type = extension_mime[extension]
    if mime_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail="Format non pris en charge. Formats acceptés : images, PDF, TXT, CSV, audio et vidéos MP4/WEBM/MOV."
        )
    contenu = await file.read(15 * 1024 * 1024 + 1)
    if not contenu:
        raise HTTPException(status_code=422, detail="Le fichier est vide.")
    if len(contenu) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Le fichier dépasse la limite de 15 Mo.")
    try:
        logger.info("Analyse multimédia reçue : type=%s taille=%s octets", mime_type, len(contenu))
        # Gemini utilise un appel synchrone : l'exécuter dans un thread évite
        # de bloquer la boucle événementielle FastAPI pendant l'analyse audio.
        answer = await asyncio.to_thread(
            brain.analyser_media,
            contenu,
            mime_type,
            file.filename or "fichier",
            message,
            user["whatsapp_id"],
            user.get("display_name") or "Utilisateur"
        )
        logger.info("Analyse multimédia terminée : type=%s", mime_type)
        return {"service": "STEM", "response": str(answer), "user": _public_user(user)}
    except HTTPException:
        raise
    except Exception:
        logger.exception("Erreur /app/analyze (type=%s).", mime_type)
        raise HTTPException(status_code=500, detail="Erreur interne pendant l'analyse du fichier.")
    finally:
        await file.close()


@app.post("/app/academy/certificates")
def academy_issue_certificate(
    data: Dict[str, Any] = Body(...),
    user: dict = Depends(_require_app_user)
):
    course_id = str(data.get("course_id", "")).strip()
    # Le serveur contrôle le catalogue et le seuil : le navigateur ne peut
    # pas choisir librement un intitulé ni déclarer une réussite arbitraire.
    courses = {
        "ia-fondamentaux-01": {
            "title": "Les fondamentaux de l'intelligence artificielle",
            "max_score": 3
        }
    }
    course = courses.get(course_id)
    if not course:
        raise HTTPException(status_code=400, detail="Formation inconnue.")
    correct_answers = [0, 1, 1]
    answers = data.get("answers")
    if not isinstance(answers, list) or len(answers) != len(correct_answers):
        raise HTTPException(status_code=400, detail="Réponses d'évaluation incomplètes.")
    try:
        normalized_answers = [int(value) for value in answers]
    except (TypeError, ValueError):
        raise HTTPException(status_code=400, detail="Réponses d'évaluation invalides.")
    score = sum(
        answer == correct
        for answer, correct in zip(normalized_answers, correct_answers)
    )
    if score != course["max_score"]:
        raise HTTPException(
            status_code=403,
            detail="L'évaluation finale n'a pas été réussie."
        )

    db = obtenir_base()
    code = "STEM-" + datetime.now(timezone.utc).strftime("%Y") + "-" + uuid4().hex[:12].upper()
    try:
        certificate = db.create_academy_certificate(
            user["id"], code, course_id, course["title"],
            user.get("display_name") or "Apprenant",
            score, course["max_score"]
        )
    except Exception:
        logger.exception("Échec d'enregistrement du certificat Academy.")
        raise HTTPException(status_code=500, detail="Enregistrement du certificat impossible.")

    return {
        "status": "issued",
        "certificate": certificate,
        "verification_path": "/certificates/verify/" + certificate["certificate_code"]
    }


@app.get("/certificates/verify/{certificate_code}")
def academy_verify_certificate(certificate_code: str):
    if not re.fullmatch(r"STEM-[0-9]{4}-[A-F0-9]{12}", certificate_code or ""):
        raise HTTPException(status_code=404, detail="Certificat introuvable.")
    certificate = obtenir_base().get_academy_certificate(certificate_code)
    if not certificate or certificate.get("status") != "valid":
        raise HTTPException(status_code=404, detail="Certificat invalide ou introuvable.")
    return {
        "status": "valid",
        "issuer": "STEM — MKZ ENTREPRISE",
        "certificate": certificate,
        "recognition": "Attestation interne de réussite STEM Academy ; elle ne constitue pas un diplôme ni une accréditation externe."
    }


@app.get("/app/profile")
def app_profile(
    user: dict = Depends(_require_app_user)
):

    return {
        "user": _public_user(user)
    }


@app.put("/app/profile")
def app_update_profile(
    data: Dict[str, Any] = Body(...),
    user: dict = Depends(_require_app_user)
):

    name = str(
        data.get("name", "")
    ).strip()

    if not name or len(name) > 100:
        raise HTTPException(
            status_code=422,
            detail="Nom invalide."
        )

    ok = obtenir_base().update_user_profile(
        user["id"],
        name
    )

    if not ok:
        raise HTTPException(
            status_code=404,
            detail="Compte introuvable."
        )

    return {
        "status": "updated",
        "user": {
            **_public_user(user),
            "name": name
        }
    }


@app.get("/app/subscription")
def app_subscription(
    user: dict = Depends(_require_app_user)
):

    subscription = appeler_brain(
        ["obtenir_informations_abonnement"],
        user["id"]
    )

    return {
        "subscription": subscription
    }


@app.get("/app/usage")
def app_usage(
    user: dict = Depends(_require_app_user)
):

    usage = appeler_brain(
        ["obtenir_utilisation"],
        user["id"]
    )

    return {
        "usage": usage
    }


# ==========================================================
# HISTORIQUE PRIVE PAR COMPTE
# ==========================================================

@app.get("/app/history")
def app_history(
    limit: int = Query(
        default=50,
        ge=1,
        le=200
    ),
    user: dict = Depends(_require_app_user)
):

    # Conversation déterminée exclusivement par le JWT.
    conversation = appeler_brain(
        ["obtenir_conversation"],
        user["whatsapp_id"],
        "private"
    )

    conversation_id = obtenir_conversation_id(
        conversation
    )

    if conversation_id is None:
        return {
            "total": 0,
            "history": []
        }

    # Le propriétaire est transmis à STEM Brain.
    # La base doit vérifier la propriété avant la lecture.
    history = appeler_brain(
        ["obtenir_historique_brut"],
        conversation_id,
        limit,
        user_id=user["id"]
    ) or []

    return {
        "total": len(history),
        "history": history
    }


@app.delete("/app/history")
def app_clear_history(
    user: dict = Depends(_require_app_user)
):

    # Nettoyage limité au compte authentifié.
    return supprimer_historique_interne(
        user["id"]
    )


# ==========================================================
# MEMOIRE PRIVEE DE L'APPLICATION
# ==========================================================

@app.get("/app/memory")
def app_memory(
    user: dict = Depends(_require_app_user)
):

    memories = appeler_brain(
        ["obtenir_memoires_brutes"],
        user["id"]
    ) or []

    return {
        "total": len(memories),
        "memories": memories
    }


@app.post("/app/memory")
def app_save_memory(
    data: Dict[str, Any] = Body(...),
    user: dict = Depends(_require_app_user)
):

    key = str(
        data.get("key", "")
    ).strip()

    value = str(
        data.get("value", "")
    ).strip()

    if (
        not key
        or len(key) > 100
        or not value
        or len(value) > 2000
    ):
        raise HTTPException(
            status_code=422,
            detail="Données mémoire invalides."
        )

    result = appeler_brain(
        ["enregistrer_memoire"],
        user["id"],
        key,
        value
    )

    return {
        "status": "saved",
        "result": result
    }


@app.put("/app/memory/{memory_key}")
def app_update_memory(
    memory_key: str,
    data: Dict[str, Any] = Body(...),
    user: dict = Depends(_require_app_user)
):

    value = str(
        data.get("value", "")
    ).strip()

    if not memory_key.strip() or len(memory_key) > 100:
        raise HTTPException(
            status_code=422,
            detail="Clé mémoire invalide."
        )

    if not value or len(value) > 2000:
        raise HTTPException(
            status_code=422,
            detail="Valeur mémoire invalide."
        )

    result = appeler_brain(
        ["modifier_memoire"],
        user["id"],
        memory_key,
        value
    )

    return {
        "status": "updated",
        "key": memory_key,
        "result": result
    }


@app.delete("/app/memory/{memory_key}")
def app_delete_memory(
    memory_key: str,
    user: dict = Depends(_require_app_user)
):

    result = appeler_brain(
        ["supprimer_memoire"],
        user["id"],
        memory_key
    )

    return {
        "status": "deleted",
        "result": result
    }


# ==========================================================
# ROUTE D'ACCUEIL
# ==========================================================

@app.get("/")
def accueil():

    return {
        "service": "STEM",
        "status": "online",
        "version": API_VERSION,
        "brain_version": BRAIN_VERSION,
        "database_version": DATABASE_VERSION,
        "message": "Bienvenue sur STEM API",
        "creator": "MKZ ENTREPRISE"
    }


# ==========================================================
# VERIFICATION DU SERVEUR
# ==========================================================

@app.get("/health")
def verifier_serveur():

    return {
        "status": "healthy",
        "service": "STEM",
        "version": API_VERSION,
        "date": datetime.now(
            timezone.utc
        ).isoformat()
    }


# ==========================================================
# INFORMATIONS SYSTEME
# ==========================================================

@app.get("/system/info")
def system_info(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    db = obtenir_base()

    return {
        "service": "STEM",
        "version": API_VERSION,
        "brain_version": BRAIN_VERSION,
        "database_version": DATABASE_VERSION,
        "database_configured": db is not None,
        "database_engine": (
            "PostgreSQL"
            if getattr(db, "is_postgres", False)
            else "SQLite"
        ),
        "brain_loaded": brain is not None,
        "gemini_initialized": getattr(
            brain,
            "client",
            None
        ) is not None,
        "date": datetime.now(
            timezone.utc
        ).isoformat()
    }


# ==========================================================
# VERIFICATION DE LA BASE DE DONNEES
# ==========================================================

@app.get("/database/health")
def verifier_base(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    try:

        db = obtenir_base()

        resultat = db.health_check()

        if (
            not resultat
            or resultat.get("status") != "connected"
        ):
            raise RuntimeError(
                "Base non connectée."
            )

        return {
            **resultat,
            "database": "STEM",
            "date": datetime.now(
                timezone.utc
            ).isoformat()
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Erreur de vérification de la base."
        )

        raise HTTPException(
            status_code=503,
            detail="Base de données indisponible."
        )


# ==========================================================
# ROUTE PRINCIPALE DE CONVERSATION
# ==========================================================

@app.post(
    "/chat",
    response_model=ChatResponse
)
def discuter(
    donnees: ChatRequest,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    whatsapp_id = donnees.whatsapp_id.strip()
    nom = donnees.nom.strip() or "Utilisateur"
    message = donnees.message.strip()

    if not whatsapp_id or not message:
        raise HTTPException(
            status_code=400,
            detail="Identifiant et message obligatoires."
        )

    obtenir_base()

    try:

        reponse = brain.reflechir(
            message,
            whatsapp_id,
            nom
        )

        if reponse is None:
            raise RuntimeError(
                "Aucune réponse du cerveau."
            )

        return ChatResponse(
            service="STEM",
            user=nom,
            response=str(reponse)
        )

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Erreur pendant le traitement du message."
        )

        raise HTTPException(
            status_code=500,
            detail="Erreur interne de STEM."
        )


# ==========================================================
# PLANS ET TARIFS
# ==========================================================

@app.get("/plans")
def obtenir_plans():

    return {
        "currency": "USD",
        "plans": {
            "FREE": {
                "price": 0,
                "duration_days": None,
                "daily_limit": 50
            },
            "PLUS": {
                "prices": [
                    {
                        "amount": 1.99,
                        "duration_days": 7
                    },
                    {
                        "amount": 7.99,
                        "duration_days": 14
                    }
                ],
                "daily_limit": 500
            },
            "PREMIUM": {
                "price": 25,
                "duration_days": 30,
                "daily_limit": 2000
            },
            "PRO": {
                "price": 35,
                "duration_days": 30,
                "daily_limit": None
            }
        }
    }


# ==========================================================
# UTILISATEURS
# ==========================================================

@app.get("/users")
def liste_utilisateurs(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    utilisateurs = appeler_brain(
        ["obtenir_tous_utilisateurs"]
    ) or []

    return {
        "total": len(utilisateurs),
        "users": utilisateurs
    }


@app.get("/users/{user_id}")
def informations_utilisateur(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    utilisateur = obtenir_utilisateur_existant(
        user_id
    )

    return {
        "user": utilisateur
    }


@app.get("/users/{user_id}/profile")
def profil_utilisateur(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    utilisateur = obtenir_utilisateur_existant(
        user_id
    )

    return {
        "user_id": user_id,
        "profile": utilisateur
    }


@app.put("/users/{user_id}/profile")
def modifier_profil_utilisateur(
    user_id: str,
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    utilisateur = obtenir_utilisateur_existant(
        user_id
    )

    nom = str(
        exiger_champ(donnees, "display_name")
    ).strip()

    if not nom or len(nom) > 100:
        raise HTTPException(
            status_code=400,
            detail="Nom invalide."
        )

    resultat = appeler_brain(
        ["modifier_profil", "modifier_profil_utilisateur"],
        convertir_user_id(user_id),
        nom
    )

    return {
        "status": "updated",
        "user": (
            resultat
            if resultat is not None
            else utilisateur
        )
    }


# ==========================================================
# ABONNEMENTS
# ==========================================================

@app.get("/subscriptions")
def liste_abonnements(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    utilisateurs = appeler_brain(
        ["obtenir_tous_utilisateurs"]
    ) or []

    abonnements = []

    for utilisateur in utilisateurs:

        user_id = obtenir_champ(
            utilisateur,
            "id",
            "user_id"
        )

        if user_id is None:
            continue

        abonnement = appeler_brain(
            ["obtenir_informations_abonnement"],
            int(user_id)
        )

        abonnements.append({
            "user_id": user_id,
            "subscription": abonnement
        })

    return {
        "total": len(abonnements),
        "subscriptions": abonnements
    }


@app.get("/subscriptions/{user_id}")
def abonnement_utilisateur(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    abonnement = appeler_brain(
        ["obtenir_informations_abonnement"],
        convertir_user_id(user_id)
    )

    return {
        "user_id": user_id,
        "subscription": abonnement
    }


# ==========================================================
# QUOTAS ET UTILISATION
# ==========================================================

@app.get("/usage")
def utilisation_generale(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    utilisateurs = appeler_brain(
        ["obtenir_tous_utilisateurs"]
    ) or []

    rapport = []

    for utilisateur in utilisateurs:

        user_id = obtenir_champ(
            utilisateur,
            "id",
            "user_id"
        )

        if user_id is None:
            continue

        utilisation = appeler_brain(
            ["obtenir_utilisation"],
            int(user_id)
        )

        rapport.append({
            "user_id": user_id,
            "usage": utilisation
        })

    return {
        "total_users": len(rapport),
        "usage": rapport
    }


@app.get("/usage/{user_id}")
def utilisation_utilisateur(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    utilisation = appeler_brain(
        ["obtenir_utilisation"],
        convertir_user_id(user_id)
    )

    return {
        "user_id": user_id,
        "usage": utilisation
    }


# ==========================================================
# HISTORIQUE DES CONVERSATIONS
# ==========================================================

@app.get("/chat/history/{user_id}")
def historique_conversation(
    user_id: str,
    limite: int = Query(
        default=50,
        ge=1,
        le=500
    ),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    utilisateur = obtenir_utilisateur_existant(
        user_id
    )

    whatsapp_id = obtenir_whatsapp_id(
        utilisateur
    )

    conversation = appeler_brain(
        ["obtenir_conversation"],
        whatsapp_id,
        "private"
    )

    conversation_id = obtenir_conversation_id(
        conversation
    )

    if conversation_id is None:
        return {
            "user_id": user_id,
            "total": 0,
            "history": []
        }

    historique = appeler_brain(
        ["obtenir_historique_brut"],
        conversation_id,
        limite,
        user_id=convertir_user_id(user_id)
    ) or []

    return {
        "user_id": user_id,
        "conversation_id": conversation_id,
        "total": len(historique),
        "history": historique
    }


# ==========================================================
# SUPPRESSION SECURISEE DE L'HISTORIQUE
# ==========================================================

def supprimer_historique_interne(user_id):

    utilisateur = obtenir_utilisateur_existant(
        user_id
    )

    whatsapp_id = obtenir_whatsapp_id(
        utilisateur
    )

    conversation = appeler_brain(
        ["obtenir_conversation"],
        whatsapp_id,
        "private"
    )

    conversation_id = obtenir_conversation_id(
        conversation
    )

    if conversation_id is None:
        return {
            "status": "success",
            "message": "Aucune conversation à réinitialiser."
        }

    resultat = appeler_brain(
        ["nettoyer_conversation"],
        conversation_id,
        convertir_user_id(user_id)
    )

    return {
        "status": "success",
        "result": resultat
    }


@app.delete("/chat/history/{user_id}")
def supprimer_historique(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    return supprimer_historique_interne(
        user_id
    )


@app.post("/chat/reset")
def reinitialiser_conversation(
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    user_id = exiger_champ(
        donnees,
        "user_id"
    )

    return supprimer_historique_interne(
        user_id
    )


# ==========================================================
# MEMOIRE UTILISATEUR
# ==========================================================

@app.get("/memory/{user_id}")
def obtenir_memoires_utilisateur(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    memoires = appeler_brain(
        ["obtenir_memoires_brutes"],
        convertir_user_id(user_id)
    ) or []

    return {
        "user_id": user_id,
        "total": len(memoires),
        "memories": memoires
    }


@app.post("/memory/{user_id}")
def enregistrer_memoire_utilisateur(
    user_id: str,
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    cle = str(
        exiger_champ(donnees, "key")
    ).strip()

    valeur = str(
        exiger_champ(donnees, "value")
    ).strip()

    if not cle or len(cle) > 100:
        raise HTTPException(
            status_code=400,
            detail="Clé de mémoire invalide."
        )

    if not valeur or len(valeur) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Valeur de mémoire invalide."
        )

    resultat = appeler_brain(
        ["enregistrer_memoire"],
        convertir_user_id(user_id),
        cle,
        valeur
    )

    return {
        "status": "saved",
        "user_id": user_id,
        "key": cle,
        "result": resultat
    }


@app.put("/memory/{user_id}/{memory_key}")
def modifier_memoire_utilisateur(
    user_id: str,
    memory_key: str,
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    valeur = str(
        exiger_champ(donnees, "value")
    ).strip()

    if not memory_key.strip():
        raise HTTPException(
            status_code=400,
            detail="Clé de mémoire obligatoire."
        )

    if len(memory_key) > 100 or not valeur or len(valeur) > 2000:
        raise HTTPException(
            status_code=400,
            detail="Données de mémoire invalides."
        )

    resultat = appeler_brain(
        ["modifier_memoire"],
        convertir_user_id(user_id),
        memory_key,
        valeur
    )

    return {
        "status": "updated",
        "user_id": user_id,
        "key": memory_key,
        "result": resultat
    }


@app.delete("/memory/{user_id}")
def supprimer_toutes_memoires(
    user_id: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    resultat = appeler_brain(
        ["supprimer_toutes_memoires"],
        convertir_user_id(user_id)
    )

    return {
        "status": "success",
        "message": "Mémoires utilisateur supprimées.",
        "result": resultat
    }


@app.delete("/memory/{user_id}/{memory_key}")
def supprimer_memoire_precise(
    user_id: str,
    memory_key: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    obtenir_utilisateur_existant(user_id)

    resultat = appeler_brain(
        ["supprimer_memoire"],
        convertir_user_id(user_id),
        memory_key
    )

    return {
        "status": "success",
        "memory_key": memory_key,
        "result": resultat
    }


# ==========================================================
# PAIEMENTS
# ==========================================================

@app.post("/payments")
def creer_paiement_api(
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    user_id = convertir_user_id(
        exiger_champ(donnees, "user_id")
    )

    plan = verifier_plan(
        exiger_champ(donnees, "plan")
    )

    if plan == "FREE":
        raise HTTPException(
            status_code=400,
            detail="Le plan FREE ne nécessite aucun paiement."
        )

    currency = verifier_devise(
        exiger_champ(donnees, "currency")
    )

    reference = str(
        exiger_champ(donnees, "reference")
    ).strip()

    method = str(
        exiger_champ(donnees, "method")
    ).strip()

    if not reference or len(reference) > 150:
        raise HTTPException(
            status_code=400,
            detail="Référence de paiement invalide."
        )

    if not method or len(method) > 100:
        raise HTTPException(
            status_code=400,
            detail="Méthode de paiement invalide."
        )

    duration_days = verifier_duree(
        plan,
        donnees.get("duration_days")
    )

    tarifs_usd = {
        ("PLUS", 7): 1.99,
        ("PLUS", 14): 7.99,
        ("PREMIUM", 30): 25.00,
        ("PRO", 30): 35.00
    }

    amount = donnees.get("amount")

    if currency == "USD":

        montant_attendu = tarifs_usd.get(
            (plan, duration_days)
        )

        if montant_attendu is None:
            raise HTTPException(
                status_code=400,
                detail="Combinaison plan et durée invalide."
            )

        if amount is not None:

            try:
                montant_envoye = round(
                    float(amount),
                    2
                )

            except (ValueError, TypeError):

                raise HTTPException(
                    status_code=400,
                    detail="Montant invalide."
                )

            if montant_envoye != montant_attendu:
                raise HTTPException(
                    status_code=400,
                    detail="Le montant ne correspond pas au tarif officiel."
                )

        amount = montant_attendu

    else:

        if amount is None:
            raise HTTPException(
                status_code=400,
                detail="Un montant est obligatoire pour cette devise."
            )

        try:
            amount = float(amount)

        except (ValueError, TypeError):

            raise HTTPException(
                status_code=400,
                detail="Montant invalide."
            )

        if amount <= 0:
            raise HTTPException(
                status_code=400,
                detail="Le montant doit être positif."
            )

    obtenir_utilisateur_existant(user_id)

    resultat = appeler_brain(
        ["creer_paiement"],
        user_id,
        plan,
        currency,
        reference,
        method,
        duration_days,
        amount
    )

    return {
        "status": "created",
        "payment": resultat
    }


@app.get("/payments/{reference}")
def verifier_paiement(
    reference: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    )
):

    verifier_cle_api(api_key)

    reference = reference.strip()

    if not reference:
        raise HTTPException(
            status_code=400,
            detail="Référence obligatoire."
        )

    paiement = appeler_brain(
        ["obtenir_paiement"],
        reference
    )

    if not paiement:
        raise HTTPException(
            status_code=404,
            detail="Paiement introuvable."
        )

    return {
        "payment": paiement
    }


@app.get("/admin/payments")
def liste_paiements(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    ),
    tous: bool = False
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    if tous:

        paiements = appeler_brain(
            ["obtenir_tous_paiements"]
        )

    else:

        paiements = appeler_brain(
            ["obtenir_paiements_en_attente"]
        )

    paiements = paiements or []

    return {
        "total": len(paiements),
        "payments": paiements
    }


@app.post("/admin/payments/{reference}/validate")
def valider_paiement_admin(
    reference: str,
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    reference = reference.strip()

    if not reference:
        raise HTTPException(
            status_code=400,
            detail="Référence obligatoire."
        )

    resultat = appeler_brain(
        ["valider_paiement"],
        reference
    )

    return {
        "status": "processed",
        "result": resultat
    }


# ==========================================================
# ADMINISTRATION
# ==========================================================

@app.get("/admin/dashboard")
def tableau_de_bord(
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    statistiques = appeler_brain(
        ["obtenir_statistiques_utilisateurs"]
    )

    tableau = appeler_brain(
        ["obtenir_tableau_de_bord"]
    )

    return {
        "service": "STEM",
        "version": API_VERSION,
        "date": datetime.now(
            timezone.utc
        ).isoformat(),
        "statistics": statistiques,
        "dashboard": tableau
    }


@app.post("/admin/subscriptions")
def administrer_abonnement(
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    user_id = convertir_user_id(
        exiger_champ(donnees, "user_id")
    )

    plan = verifier_plan(
        exiger_champ(donnees, "plan")
    )

    currency = verifier_devise(
        donnees.get("currency", "USD")
    )

    duration_days = verifier_duree(
        plan,
        donnees.get("duration_days")
    )

    obtenir_utilisateur_existant(user_id)

    resultat = appeler_brain(
        ["modifier_plan_utilisateur"],
        user_id,
        plan,
        currency,
        duration_days
    )

    return {
        "status": "updated",
        "user_id": user_id,
        "plan": plan,
        "result": resultat
    }


@app.put("/admin/users/{user_id}/plan")
def modifier_plan_utilisateur_api(
    user_id: str,
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    user_id = convertir_user_id(user_id)

    plan = verifier_plan(
        exiger_champ(donnees, "plan")
    )

    currency = verifier_devise(
        donnees.get("currency", "USD")
    )

    duration_days = verifier_duree(
        plan,
        donnees.get("duration_days")
    )

    obtenir_utilisateur_existant(user_id)

    resultat = appeler_brain(
        ["modifier_plan_utilisateur"],
        user_id,
        plan,
        currency,
        duration_days
    )

    return {
        "status": "updated",
        "user_id": user_id,
        "plan": plan,
        "result": resultat
    }


@app.put("/admin/users/{whatsapp_id}/status")
def modifier_statut_utilisateur_api(
    whatsapp_id: str,
    donnees: Dict[str, Any] = Body(...),
    api_key: str = Header(
        default="",
        alias="X-API-Key"
    ),
    admin_key: str = Header(
        default="",
        alias="X-Admin-Key"
    )
):

    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)

    statut = str(
        exiger_champ(donnees, "status")
    ).strip().lower()

    if statut not in (
        "active",
        "suspended"
    ):
        raise HTTPException(
            status_code=400,
            detail="Statut invalide. Valeurs : active ou suspended."
        )

    resultat = appeler_brain(
        [
            "modifier_statut_utilisateur",
            "changer_statut_utilisateur"
        ],
        whatsapp_id,
        statut
    )

    return {
        "status": "updated",
        "whatsapp_id": whatsapp_id,
        "result": resultat
    }


# ==========================================================
# DEMARRAGE LOCAL - PYDROID 3
# ==========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(
            os.getenv("PORT", "8000")
        ),
        reload=False,
        workers=1,
        log_level="info"
    )
