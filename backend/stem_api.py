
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

from fastapi.responses import StreamingResponse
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


class AdminPaymentVerificationRequest(BaseModel):
    """Validation manuelle uniquement après vérification hors plateforme."""
    provider_transaction_id: str = Field(min_length=3, max_length=150)
    confirmation: str = Field(min_length=10, max_length=40)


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

    if not db.obtenir_parametres_admin().get("registration_enabled", True):
        raise HTTPException(status_code=403, detail="Les nouvelles inscriptions sont temporairement désactivées.")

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

@app.get("/admin/app/payments")
def admin_app_payments(tous: bool = True, user: dict = Depends(_require_app_admin)):
    """Paiements consultables depuis le tableau de bord avec session admin JWT."""
    paiements = (appeler_brain(["obtenir_tous_paiements"]) if tous
                 else appeler_brain(["obtenir_paiements_en_attente"])) or []
    return {"total": len(paiements), "payments": paiements}


@app.post("/admin/app/payments/{reference}/validate")
def admin_app_validate_payment(
    reference: str,
    payload: AdminPaymentVerificationRequest,
    user: dict = Depends(_require_app_admin)
):
    """Activation manuelle après contrôle effectif du reçu chez l'opérateur."""
    reference = str(reference or "").strip()
    transaction_id = payload.provider_transaction_id.strip()
    if not reference:
        raise HTTPException(status_code=400, detail="Référence STEM obligatoire.")
    if payload.confirmation.strip() != "PAIEMENT_VERIFIE":
        raise HTTPException(status_code=400, detail="Confirmation explicite requise : PAIEMENT_VERIFIE.")
    if not transaction_id:
        raise HTTPException(status_code=400, detail="Identifiant de transaction opérateur obligatoire.")
    result = appeler_brain(["valider_paiement"], reference, transaction_id, user["id"])
    ok = bool(result and result[0])
    obtenir_base().enregistrer_action_admin(
        user["id"], "payment.manually_verified" if ok else "payment.manual_verification_failed",
        "payment", reference,
        {"provider_transaction_id": transaction_id, "result": str(result)[:500]}
    )
    logger.warning("ADMIN_PAYMENT_MANUAL_VERIFY actor=%s reference=%s success=%s", user["id"], reference, ok)
    return {"status": "paid" if ok else "not_activated", "result": result}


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


@app.get("/admin/history")
def admin_history(limit: int = Query(default=100, ge=1, le=500), user: dict = Depends(_require_app_admin)):
    rows = obtenir_base().obtenir_journal_admin(limit)
    return {"total": len(rows), "events": rows}


@app.get("/admin/intelligence/metrics")
def admin_intelligence_metrics(user: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    return {"metrics": db.obtenir_indicateurs_intelligence(),
            "provider": os.getenv("STEM_AI_PROVIDER", "gemini"),
            "model": os.getenv("STEM_GEMINI_MODEL", "non renseigne"),
            "api_key_configured": bool(os.getenv("GEMINI_API_KEY", "").strip())}


@app.get("/admin/platform/metrics")
def admin_platform_metrics(user: dict = Depends(_require_app_admin)):
    return obtenir_base().obtenir_indicateurs_plateforme()


@app.get("/admin/vision/metrics")
def admin_vision_metrics(user: dict = Depends(_require_app_admin)):
    return obtenir_base().obtenir_indicateurs_multimedia()

@app.get("/admin/settings")
def admin_get_settings(user: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    settings = db.obtenir_parametres_admin()
    return {"settings": settings, "environment": {
        "api_key_configured": bool(os.getenv("STEM_API_KEY", "").strip()),
        "admin_key_configured": bool(os.getenv("STEM_ADMIN_KEY", "").strip()),
        "database_configured": bool(os.getenv("DATABASE_URL", "").strip()),
    }}


@app.patch("/admin/settings")
def admin_update_settings(data: Dict[str, Any] = Body(...), user: dict = Depends(_require_app_admin)):
    allowed = {"registration_enabled"}
    if not data or set(data.keys()) - allowed:
        raise HTTPException(status_code=422, detail="Paramètre non autorisé.")
    value = data.get("registration_enabled")
    if not isinstance(value, bool):
        raise HTTPException(status_code=422, detail="registration_enabled doit être un booléen.")
    db = obtenir_base()
    previous = db.obtenir_parametres_admin().get("registration_enabled", True)
    db.definir_parametre_admin("registration_enabled", value, user["id"])
    db.enregistrer_action_admin(user["id"], "settings.registration_updated", "setting", "registration_enabled",
                                {"before": previous, "after": value})
    return {"status": "updated", "settings": db.obtenir_parametres_admin()}


@app.get("/admin/subscriptions")
def admin_list_subscriptions(plan: str = Query(default="", max_length=16),
                             limit: int = Query(default=100, ge=1, le=200),
                             offset: int = Query(default=0, ge=0),
                             user: dict = Depends(_require_app_admin)):
    try:
        return obtenir_base().administrer_liste_abonnements(plan, limit, offset)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@app.put("/admin/subscriptions/{user_id}")
def admin_set_subscription(user_id: int, data: Dict[str, Any] = Body(...),
                           admin: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    target = db.get_user_by_id(user_id)
    if not target:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    plan = str(data.get("plan", "")).upper()
    if plan not in ("FREE", "PLUS", "PREMIUM", "PRO"):
        raise HTTPException(status_code=422, detail="Formule invalide.")
    currency = str(data.get("currency", "USD")).upper()
    if currency not in ("USD", "CDF", "EUR"):
        raise HTTPException(status_code=422, detail="Devise invalide.")
    duration = data.get("duration_days", {"FREE": 0, "PLUS": 7, "PREMIUM": 30, "PRO": 30}[plan])
    allowed = {"FREE": (0,), "PLUS": (7, 14), "PREMIUM": (30,), "PRO": (30,)}
    if isinstance(duration, bool) or not isinstance(duration, int) or duration not in allowed[plan]:
        raise HTTPException(status_code=422, detail="Durée non autorisée pour cette formule.")
    previous = db.get_subscription(user_id) or {"plan": "FREE", "status": "active"}
    try:
        result = appeler_brain(["changer_abonnement"], user_id, plan, currency, duration)
    except Exception:
        logger.exception("Échec modification abonnement admin user=%s", user_id)
        raise HTTPException(status_code=500, detail="La modification de l’abonnement a échoué.")
    current = db.get_subscription(user_id) or {"plan": plan}
    db.enregistrer_action_admin(admin["id"], "subscription.updated", "user", user_id,
        {"before": {"plan": previous.get("plan", "FREE"), "status": previous.get("status")},
         "after": {"plan": plan, "currency": currency, "duration_days": duration}})
    return {"status": "updated", "user_id": user_id, "subscription": current, "result": result}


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
    audit_details = {"fields": sorted(data.keys())}
    if "plan" in data:
        audit_details["subscription"] = {"plan": str(data.get("plan")).upper(),
            "currency": str(data.get("currency", "USD")).upper(),
            "duration_days": data.get("duration_days")}
    db.enregistrer_action_admin(admin["id"], "user.updated", "user", user_id, audit_details)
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
    db.enregistrer_action_admin(admin["id"], "user.password_reset", "user", user_id)
    logger.warning("ADMIN_PASSWORD_RESET actor=%s target=%s", admin["id"], user_id)
    return {"status": "password_reset_sessions_revoked"}


@app.post("/admin/users/{user_id}/revoke-sessions")
def admin_revoke_sessions(user_id: int, admin: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    if not db.get_user_by_id(user_id):
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    db.revoke_all_auth_sessions(user_id)
    db.enregistrer_action_admin(admin["id"], "user.sessions_revoked", "user", user_id)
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


@app.post("/app/chat/stream")
def app_chat_stream(
    data: AppChatRequest,
    user: dict = Depends(_require_app_user)
):
    message = data.message.strip()
    if not message:
        raise HTTPException(status_code=422, detail="Message vide.")

    def events():
        try:
            for fragment in brain.reflechir_stream(
                message,
                user["whatsapp_id"],
                user.get("display_name") or "Utilisateur"
            ):
                yield "data: " + json.dumps({"type": "chunk", "text": fragment}, ensure_ascii=False) + "\n\n"
            yield "data: " + json.dumps({"type": "done"}) + "\n\n"
        except Exception:
            logger.exception("Erreur dans /app/chat/stream.")
            yield "data: " + json.dumps({"type": "error", "message": "STEM rencontre un problème technique pendant la génération."}, ensure_ascii=False) + "\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"}
    )


def _multimodal_kind(mime_type: str) -> str:
    mime = str(mime_type or "").lower()
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("audio/"):
        return "audio"
    if mime.startswith("video/"):
        return "video"
    if mime in {"application/pdf", "text/plain", "text/markdown", "application/json", "text/csv"} or "officedocument" in mime:
        return "document"
    return "other"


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
    started_at = time.monotonic()
    media_kind = _multimodal_kind(mime_type)
    telemetry_recorded = False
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
        try:
            obtenir_base().enregistrer_evenement_multimedia(
                media_kind, mime_type, "completed", len(contenu),
                int((time.monotonic() - started_at) * 1000)
            )
            telemetry_recorded = True
        except Exception:
            # La télémétrie ne doit jamais interrompre une analyse réussie.
            logger.exception("Échec d'enregistrement de la télémétrie multimédia terminée.")
        logger.info("Analyse multimédia terminée : type=%s", mime_type)
        return {"service": "STEM", "response": str(answer), "user": _public_user(user)}
    except HTTPException:
        if not telemetry_recorded:
            try:
                obtenir_base().enregistrer_evenement_multimedia(
                    media_kind, mime_type, "failed", len(contenu),
                    int((time.monotonic() - started_at) * 1000)
                )
            except Exception:
                logger.exception("Impossible d'enregistrer la télémétrie multimédia.")
        raise
    except Exception:
        if not telemetry_recorded:
            try:
                obtenir_base().enregistrer_evenement_multimedia(
                    media_kind, mime_type, "failed", len(contenu),
                    int((time.monotonic() - started_at) * 1000)
                )
            except Exception:
                logger.exception("Impossible d'enregistrer la télémétrie multimédia.")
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
        "ia-fondamentaux-01": {"title": "Les fondamentaux de l'intelligence artificielle", "correct_answers": [0, 1, 1]},
        "culture-numerique-01": {"title": "Culture numérique et outils essentiels", "correct_answers": [1, 0, 2]},
        "python-debutant-01": {"title": "Premiers pas en Python", "correct_answers": [0, 2, 1]},
        "cybersecurite-01": {"title": "Les bases de la cybersécurité", "correct_answers": [2, 1, 0]}
    }
    course = courses.get(course_id)
    if not course:
        raise HTTPException(status_code=400, detail="Formation inconnue.")
    correct_answers = course["correct_answers"]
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
    if any(answer < 0 or answer > 2 for answer in normalized_answers):
        raise HTTPException(status_code=400, detail="Réponse d'évaluation hors limites.")
    if score != len(correct_answers):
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
            score, len(correct_answers)
        )
    except Exception:
        logger.exception("Échec d'enregistrement du certificat Academy.")
        raise HTTPException(status_code=500, detail="Enregistrement du certificat impossible.")

    db.save_academy_progress(
        user["id"], course_id, 3, status="completed",
        score=score, max_score=len(correct_answers)
    )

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
# STEM INTELLIGENCE EVOLUTION — APPRENTISSAGE ET FEEDBACK
# ==========================================================

ACADEMY_COURSE_IDS = {
    "ia-fondamentaux-01", "culture-numerique-01",
    "python-debutant-01", "cybersecurite-01"
}


@app.get("/app/academy/progress")
def app_academy_progress(user: dict = Depends(_require_app_user)):
    db = obtenir_base()
    return {"progress": db.get_academy_progress(user["id"]),
            "certificates": db.get_user_academy_certificates(user["id"])}


@app.post("/app/academy/progress")
def app_save_academy_progress(data: Dict[str, Any] = Body(...),
                              user: dict = Depends(_require_app_user)):
    course_id = str(data.get("course_id", "")).strip()
    if course_id not in ACADEMY_COURSE_IDS:
        raise HTTPException(status_code=400, detail="Formation inconnue.")
    try:
        lessons = int(data.get("completed_lessons", 0))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="Progression invalide.")
    if lessons < 0 or lessons > 3:
        raise HTTPException(status_code=422, detail="Progression hors limites.")
    result = obtenir_base().save_academy_progress(user["id"], course_id, lessons)
    return {"status": "saved", "progress": result}


@app.get("/app/learning/profile")
def app_learning_profile(user: dict = Depends(_require_app_user)):
    return {"profile": obtenir_base().get_learning_profile(user["id"])}


@app.put("/app/learning/profile")
def app_update_learning_profile(data: Dict[str, Any] = Body(...),
                                user: dict = Depends(_require_app_user)):
    allowed = {"interests", "skill_level", "learning_goals", "personalization_enabled"}
    if set(data) - allowed:
        raise HTTPException(status_code=422, detail="Champ de profil non autorisé.")
    interests = data.get("interests", [])
    goals = data.get("learning_goals", [])
    level = str(data.get("skill_level", "beginner"))
    enabled = data.get("personalization_enabled", False)
    if not isinstance(interests, list) or len(interests) > 20 or any(not isinstance(x, str) or len(x) > 60 for x in interests):
        raise HTTPException(status_code=422, detail="Centres d'intérêt invalides.")
    if not isinstance(goals, list) or len(goals) > 10 or any(not isinstance(x, str) or len(x) > 160 for x in goals):
        raise HTTPException(status_code=422, detail="Objectifs d'apprentissage invalides.")
    if level not in ("beginner", "intermediate", "advanced", "professional"):
        raise HTTPException(status_code=422, detail="Niveau invalide.")
    if not isinstance(enabled, bool):
        raise HTTPException(status_code=422, detail="Le consentement doit être booléen.")
    profile = obtenir_base().save_learning_profile(user["id"], interests, level, goals, enabled)
    return {"status": "saved", "profile": profile}


@app.delete("/app/learning/profile")
def app_delete_learning_profile(user: dict = Depends(_require_app_user)):
    obtenir_base().delete_learning_profile(user["id"])
    return {"status": "deleted"}


@app.post("/app/brain/feedback")
def app_brain_feedback(data: Dict[str, Any] = Body(...),
                       user: dict = Depends(_require_app_user)):
    rating = str(data.get("rating", ""))
    category = str(data.get("category", "general"))
    comment = data.get("comment")
    if rating not in ("positive", "negative"):
        raise HTTPException(status_code=422, detail="Évaluation invalide.")
    if comment is not None and (not isinstance(comment, str) or len(comment) > 500):
        raise HTTPException(status_code=422, detail="Commentaire trop long ou invalide.")
    obtenir_base().record_brain_feedback(user["id"], rating, category, comment)
    return {"status": "recorded"}


@app.get("/admin/intelligence/evolution")
def admin_intelligence_evolution(user: dict = Depends(_require_app_admin)):
    return {"metrics": obtenir_base().get_brain_evolution_metrics()}


# ==========================================================
# STEM CONTROLLED CONTINUOUS LEARNING — PHASE 9
# Human-reviewed improvement proposals; no automatic retraining.
# ==========================================================

@app.get("/admin/intelligence/quality")
def admin_intelligence_quality(user: dict = Depends(_require_app_admin)):
    db = obtenir_base()
    return {
        "metrics": db.get_brain_evolution_metrics(),
        "by_category": db.get_brain_feedback_quality_breakdown(),
        "notice": "Les évaluations sont des signaux indicatifs, pas une preuve de vérité."
    }

@app.get("/admin/intelligence/improvements")
def admin_intelligence_improvements(status: str = Query(default=None), user: dict = Depends(_require_app_admin)):
    if status is not None and status not in ("pending", "approved", "rejected"):
        raise HTTPException(status_code=422, detail="Statut invalide.")
    return {"proposals": obtenir_base().list_learning_improvement_proposals(status, 200)}

@app.post("/admin/intelligence/improvements")
def admin_create_intelligence_improvement(data: Dict[str, Any] = Body(...), user: dict = Depends(_require_app_admin)):
    allowed = {"category", "title", "description", "evidence_count"}
    if set(data) - allowed:
        raise HTTPException(status_code=422, detail="Champs non autorisés.")
    category = str(data.get("category", "general")).strip()
    title = str(data.get("title", "")).strip()
    description = str(data.get("description", "")).strip()
    try:
        evidence_count = int(data.get("evidence_count", 0))
    except (TypeError, ValueError):
        raise HTTPException(status_code=422, detail="Nombre de preuves invalide.")
    if not category or len(category) > 60 or not title or len(title) > 180 or not description or len(description) > 3000 or evidence_count < 0:
        raise HTTPException(status_code=422, detail="Proposition invalide.")
    db = obtenir_base()
    proposal = db.create_learning_improvement_proposal(category, title, description, evidence_count, user["id"])
    db.enregistrer_action_admin(user["id"], "intelligence.improvement_created", "improvement_proposal", proposal.get("id"), {"category": category, "evidence_count": evidence_count})
    return {"status": "pending_review", "proposal": proposal}

@app.post("/admin/intelligence/improvements/{proposal_id}/review")
def admin_review_intelligence_improvement(proposal_id: int, data: Dict[str, Any] = Body(...), user: dict = Depends(_require_app_admin)):
    if set(data) - {"decision", "note"}:
        raise HTTPException(status_code=422, detail="Champs non autorisés.")
    decision = str(data.get("decision", ""))
    note = data.get("note")
    if decision not in ("approved", "rejected") or (note is not None and (not isinstance(note, str) or len(note) > 1000)):
        raise HTTPException(status_code=422, detail="Décision ou note invalide.")
    db = obtenir_base()
    if not db.review_learning_improvement_proposal(proposal_id, decision, note, user["id"]):
        raise HTTPException(status_code=404, detail="Proposition introuvable ou déjà examinée.")
    db.enregistrer_action_admin(user["id"], "intelligence.improvement_reviewed", "improvement_proposal", proposal_id, {"decision": decision})
    return {"status": decision, "id": proposal_id, "model_changed": False}




# ==========================================================
# STEM KNOWLEDGE ENGINE — PHASE 7
# Connaissances documentées, recherche et provenance
# ==========================================================

@app.get("/app/knowledge/search")
def app_knowledge_search(q: str = Query(..., min_length=2, max_length=300),
                        domain: str = Query(default=None, max_length=80),
                        user: dict = Depends(_require_app_user)):
    entries = obtenir_base().search_knowledge(q, domain=domain, limit=6)
    return {"query": q, "results": entries, "notice": "Les résultats sont issus de la base documentaire STEM et ne représentent pas une recherche Internet en direct."}

@app.get("/admin/knowledge")
def admin_knowledge_list(user: dict = Depends(_require_app_admin)):
    return {"entries": obtenir_base().list_knowledge_entries(200)}

@app.post("/admin/knowledge")
def admin_knowledge_add(data: Dict[str, Any] = Body(...), user: dict = Depends(_require_app_admin)):
    allowed={"domain","title","content","source_name","source_url","published_at","confidence"}
    if set(data)-allowed:
        raise HTTPException(status_code=422, detail="Champs de connaissance non autorisés.")
    domain=str(data.get("domain", "")).strip().lower()
    title=str(data.get("title", "")).strip()
    content=str(data.get("content", "")).strip()
    source_name=str(data.get("source_name", "")).strip()
    source_url=data.get("source_url")
    published_at=data.get("published_at")
    confidence=data.get("confidence", 0.75)
    if not domain or len(domain)>80 or not title or len(title)>240 or not content or len(content)>12000 or not source_name or len(source_name)>200:
        raise HTTPException(status_code=422, detail="Domaine, titre, contenu ou source invalide.")
    if source_url is not None and (not isinstance(source_url,str) or len(source_url)>1000 or not source_url.startswith(("https://","http://"))):
        raise HTTPException(status_code=422, detail="URL de source invalide.")
    if published_at is not None and (not isinstance(published_at,str) or len(published_at)>40):
        raise HTTPException(status_code=422, detail="Date de publication invalide.")
    try: confidence=float(confidence)
    except (TypeError,ValueError): raise HTTPException(status_code=422, detail="Indice de confiance invalide.")
    if not 0.0 <= confidence <= 1.0:
        raise HTTPException(status_code=422, detail="La confiance doit être comprise entre 0 et 1.")
    db = obtenir_base()
    entry = db.add_knowledge_entry(domain,title,content,source_name,source_url,published_at,confidence,user["id"])
    db.enregistrer_action_admin(user["id"], "knowledge.published", "knowledge_entry", entry.get("id"),
                               {"domain": domain, "title": title, "source_name": source_name, "confidence": confidence})
    return {"status":"published", "entry": entry}

@app.delete("/admin/knowledge/{entry_id}")
def admin_knowledge_archive(entry_id: int, user: dict = Depends(_require_app_admin)):
    if entry_id <= 0: raise HTTPException(status_code=422, detail="Identifiant invalide.")
    db = obtenir_base()
    if not db.archive_knowledge_entry(entry_id): raise HTTPException(status_code=404, detail="Entrée introuvable.")
    db.enregistrer_action_admin(user["id"], "knowledge.archived", "knowledge_entry", entry_id, {})
    return {"status":"archived", "id":entry_id}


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
    payload: AdminPaymentVerificationRequest,
    api_key: str = Header(default="", alias="X-API-Key"),
    admin_key: str = Header(default="", alias="X-Admin-Key")
):
    verifier_cle_api(api_key)
    verifier_cle_admin(admin_key)
    reference = reference.strip()
    if not reference:
        raise HTTPException(status_code=400, detail="Référence obligatoire.")
    if payload.confirmation.strip() != "PAIEMENT_VERIFIE":
        raise HTTPException(status_code=400, detail="Confirmation explicite requise : PAIEMENT_VERIFIE.")
    resultat = appeler_brain(["valider_paiement"], reference, payload.provider_transaction_id.strip(), None)
    return {"status": "paid" if resultat and resultat[0] else "not_activated", "result": resultat}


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
# STEM EDUCATION — PHASE 10.1
# ==========================================================

try:
    from .education.education_api import create_education_router
except (ImportError, ValueError):
    from education.education_api import create_education_router

app.include_router(
    create_education_router(
        get_db=brain.obtenir_base,
        require_user=_require_app_user,
        brain=brain,
    )
)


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
