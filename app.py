
# ==========================================================
# STEM AI PLATFORM
# VERSION 0.6.0
# CENTRAL BRAIN 2.4.2
# DATABASE 2.5.0
# API 1.5.0
# FASTAPI / PYDROID 3 / RENDER
#
# ARCHITECTURE :
# PUBLIC WEBSITE (CHAT INTERFACE)
# -> WEB PLATFORM -> STEM API
# -> STEM BRAIN -> POSTGRESQL
# ==========================================================

import os
import sys
import uuid
import logging
import secrets

from pathlib import Path
from typing import Optional

import httpx

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, Field


# ==========================================================
# 1. CONFIGURATION GÉNÉRALE
# ==========================================================

PLATFORM_NAME = "STEM AI PLATFORM"

PLATFORM_VERSION = "0.6.0"
BRAIN_VERSION = "2.4.2"
DATABASE_VERSION = "2.5.0"
API_VERSION = "1.5.0"

API_URL = os.getenv(
    "STEM_API_URL",
    "https://stem-ai-j2gm.onrender.com"
).strip().rstrip("/")

API_KEY = os.getenv(
    "STEM_API_KEY",
    ""
).strip()

IS_RENDER = (
    os.getenv("RENDER", "").lower() == "true"
)

HTTPS_ONLY = (
    IS_RENDER
    or os.getenv("HTTPS_ONLY", "false").lower() == "true"
)

SESSION_SECRET = os.getenv(
    "SESSION_SECRET",
    ""
).strip()


# ==========================================================
# 2. JOURNALISATION
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("STEM_PLATFORM")


# ==========================================================
# 3. CONFIGURATION DES SESSIONS
# ==========================================================

if not SESSION_SECRET:

    if IS_RENDER:

        raise RuntimeError(
            "SESSION_SECRET absent. "
            "Configure cette variable dans Render."
        )

    SESSION_SECRET = secrets.token_urlsafe(48)

    logger.warning(
        "Clé de session locale temporaire créée."
    )


# ==========================================================
# 4. LOCALISATION DU PROJET
# ==========================================================

def trouver_dossier_projet():

    candidats = []

    try:
        candidats.append(
            Path(__file__).resolve().parent
        )
    except Exception:
        pass

    try:
        candidats.append(
            Path(sys.argv[0]).resolve().parent
        )
    except Exception:
        pass

    candidats.append(Path.cwd())

    for dossier in candidats:

        for parent in [dossier] + list(dossier.parents):

            if (
                (parent / "app.py").is_file()
                and (parent / "templates").is_dir()
                and (parent / "static").is_dir()
            ):
                return parent

    try:
        return Path(__file__).resolve().parent
    except Exception:
        pass

    raise RuntimeError(
        "STEM-IA-PLATFORM introuvable."
    )


BASE_DIR = trouver_dossier_projet()

TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

logger.info(
    "Projet STEM AI : %s",
    BASE_DIR
)


# ==========================================================
# 5. PRÉPARATION DES DOSSIERS
# ==========================================================

TEMPLATES_DIR.mkdir(
    parents=True,
    exist_ok=True
)

(STATIC_DIR / "css").mkdir(
    parents=True,
    exist_ok=True
)

(STATIC_DIR / "js").mkdir(
    parents=True,
    exist_ok=True
)

(STATIC_DIR / "images").mkdir(
    parents=True,
    exist_ok=True
)


# ==========================================================
# 6. MODÈLE DES REQUÊTES CHAT
# ==========================================================

class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=12000
    )

    conversation_id: Optional[str] = None


# ==========================================================
# 7. APPLICATION FASTAPI
# ==========================================================

app = FastAPI(
    title=PLATFORM_NAME,
    description=(
        "Plateforme officielle STEM AI "
        "connectée au cerveau central."
    ),
    version=PLATFORM_VERSION
)


# ==========================================================
# 8. MIDDLEWARE DES SESSIONS
# ==========================================================

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="stem_session",
    max_age=60 * 60 * 24 * 30,
    same_site="lax",
    https_only=HTTPS_ONLY
)


# ==========================================================
# 9. IDENTITÉ WEB
# ==========================================================

def obtenir_identite_web(request: Request):

    if "stem_user_id" not in request.session:

        request.session["stem_user_id"] = (
            "web_" + uuid.uuid4().hex
        )

    if "stem_user_name" not in request.session:

        request.session["stem_user_name"] = (
            "Utilisateur web"
        )

    return {
        "whatsapp_id": request.session["stem_user_id"],
        "nom": request.session["stem_user_name"]
    }


# ==========================================================
# 10. FICHIERS STATIQUES ET TEMPLATES
# ==========================================================

app.mount(
    "/static",
    StaticFiles(
        directory=str(STATIC_DIR)
    ),
    name="static"
)

templates = Jinja2Templates(
    directory=str(TEMPLATES_DIR)
)


# ==========================================================
# 11. COMMUNICATION AVEC STEM API
# ==========================================================

def obtenir_entetes_api():

    if not API_KEY:

        raise HTTPException(
            status_code=503,
            detail="STEM_API_KEY n'est pas configurée."
        )

    return {
        "accept": "application/json",
        "Content-Type": "application/json",
        "X-API-Key": API_KEY
    }


async def appeler_stem_api(
    methode: str,
    route: str,
    payload: Optional[dict] = None
):

    headers = obtenir_entetes_api()

    try:

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(100.0),
            follow_redirects=True
        ) as client:

            response = await client.request(
                method=methode,
                url=f"{API_URL}{route}",
                json=payload,
                headers=headers
            )

        if response.status_code >= 400:

            logger.error(
                "STEM API erreur HTTP %s sur %s",
                response.status_code,
                route
            )

            raise HTTPException(
                status_code=502,
                detail="STEM API a refusé la requête."
            )

        try:
            return response.json()

        except ValueError:

            raise HTTPException(
                status_code=502,
                detail="Réponse JSON invalide de STEM API."
            )

    except HTTPException:
        raise

    except httpx.TimeoutException:

        logger.exception(
            "Délai dépassé pendant l'appel STEM API."
        )

        raise HTTPException(
            status_code=504,
            detail="STEM API met trop de temps à répondre."
        )

    except httpx.RequestError:

        logger.exception(
            "Connexion à STEM API impossible."
        )

        raise HTTPException(
            status_code=502,
            detail="Impossible de joindre STEM API."
        )


# ==========================================================
# 12. AFFICHAGE DE L'INTERFACE PRINCIPALE
# ==========================================================

def afficher_interface_assistant(request: Request):

    obtenir_identite_web(request)

    fichier_index = TEMPLATES_DIR / "index.html"

    if not fichier_index.is_file():

        raise HTTPException(
            status_code=500,
            detail=(
                "Le fichier templates/index.html "
                "est introuvable."
            )
        )

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "platform_name": "STEM AI",
            "platform_version": PLATFORM_VERSION
        }
    )


# ==========================================================
# 13. ACCUEIL PRINCIPAL
# ==========================================================

@app.get(
    "/",
    response_class=HTMLResponse
)
async def home(request: Request):

    return afficher_interface_assistant(request)


# ==========================================================
# 14. ACCÈS ALTERNATIF À L'ASSISTANT
# ==========================================================

@app.get(
    "/platform",
    response_class=HTMLResponse
)
async def platform(request: Request):

    return afficher_interface_assistant(request)


# ==========================================================
# 15. PAGE DE DESCRIPTION
# ==========================================================

@app.get(
    "/description",
    response_class=HTMLResponse
)
async def description(request: Request):

    obtenir_identite_web(request)

    fichier_description = (
        TEMPLATES_DIR / "description.html"
    )

    if not fichier_description.is_file():

        raise HTTPException(
            status_code=404,
            detail=(
                "Le fichier templates/description.html "
                "est introuvable."
            )
        )

    return templates.TemplateResponse(
        request=request,
        name="description.html",
        context={
            "platform_name": "STEM AI",
            "platform_version": PLATFORM_VERSION
        }
    )


# ==========================================================
# 16. INFORMATIONS DE LA PLATEFORME
# ==========================================================

@app.get("/platform/info")
async def platform_info():

    return {
        "name": PLATFORM_NAME,
        "status": "online",
        "platform_version": PLATFORM_VERSION,
        "brain_version": BRAIN_VERSION,
        "database_version": DATABASE_VERSION,
        "api_version": API_VERSION,
        "api_url": API_URL,
        "api_configured": bool(API_KEY),
        "architecture": "CENTRALIZED",
        "database": "CENTRAL POSTGRESQL",
        "ai": "CENTRAL STEM BRAIN"
    }


# ==========================================================
# 17. ÉTAT DU SERVEUR
# ==========================================================

@app.get("/health")
async def health():

    if not API_KEY:

        return {
            "status": "degraded",
            "app": PLATFORM_NAME,
            "platform_version": PLATFORM_VERSION,
            "api": "not_configured"
        }

    try:

        result = await appeler_stem_api(
            "GET",
            "/health"
        )

        return {
            "status": "ok",
            "app": PLATFORM_NAME,
            "platform_version": PLATFORM_VERSION,
            "brain_version": BRAIN_VERSION,
            "database_version": DATABASE_VERSION,
            "api_version": API_VERSION,
            "central_api": result
        }

    except HTTPException as erreur:

        return {
            "status": "degraded",
            "app": PLATFORM_NAME,
            "platform_version": PLATFORM_VERSION,
            "api_error": erreur.detail
        }


# ==========================================================
# 18. CHAT WEB
# ==========================================================

@app.post("/web/chat")
async def web_chat(
    data: ChatRequest,
    request: Request
):

    message = data.message.strip()

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message vide."
        )

    if len(message) > 12000:

        raise HTTPException(
            status_code=413,
            detail="Message trop long."
        )

    identity = obtenir_identite_web(request)

    payload = {
        "whatsapp_id": identity["whatsapp_id"],
        "nom": identity["nom"],
        "message": message
    }

    try:

        result = await appeler_stem_api(
            "POST",
            "/chat",
            payload
        )

        if not isinstance(result, dict):

            raise HTTPException(
                status_code=502,
                detail="Réponse STEM API invalide."
            )

        answer = (
            result.get("response")
            or result.get("answer")
            or result.get("reply")
        )

        if not answer and isinstance(
            result.get("data"), dict
        ):

            data_result = result["data"]

            answer = (
                data_result.get("response")
                or data_result.get("answer")
                or data_result.get("reply")
            )

        if not answer:

            logger.error(
                "Format de réponse STEM API non reconnu : %s",
                result
            )

            raise HTTPException(
                status_code=502,
                detail="Réponse STEM API non reconnue."
            )

        return {
            "status": "success",
            "service": result.get(
                "service",
                "STEM AI"
            ),
            "user": result.get(
                "user",
                identity["nom"]
            ),
            "answer": answer,
            "response": answer,
            "conversation_id": (
                result.get("conversation_id")
                or data.conversation_id
            )
        }

    except HTTPException:
        raise

    except Exception:

        logger.exception(
            "Erreur pendant le chat web."
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "STEM AI rencontre un problème technique."
            )
        )


# ==========================================================
# 19. DÉMARRAGE LOCAL
# ==========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=False
    )
