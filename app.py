
# ==========================================================
# STEM PLATFORM
# VERSION 0.10.18
# CENTRAL BRAIN 2.5.4
# DATABASE 2.4.1
# API 1.7.2
#
# AUTHENTIFICATION WEB
# LOGIN / REGISTER / LOGOUT
# SESSION JWT COTE SERVEUR
# FASTAPI / PYDROID 3 / RENDER
#
# CREATOR IDENTITY: MKZ ENTREPRISE
# ==========================================================

import os
import sys
import logging
import secrets
import threading
import time
import re
from io import BytesIO

from pathlib import Path
from typing import Optional
from urllib.parse import quote

import httpx

from fastapi import (
    FastAPI,
    Request,
    HTTPException,
    Form,
    UploadFile,
    File
)

from fastapi.responses import (
    HTMLResponse,
    RedirectResponse,
    StreamingResponse,
    JSONResponse
)

from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from starlette.middleware.sessions import SessionMiddleware
from pydantic import BaseModel, Field


# ==========================================================
# 1. CONFIGURATION
# ==========================================================

PLATFORM_NAME = "STEM PLATFORM"

PLATFORM_VERSION = "0.10.18"
BRAIN_VERSION = "2.5.6"
DATABASE_VERSION = "2.4.1"
API_VERSION = "1.7.3"

CREATOR_NAME = "MKZ ENTREPRISE"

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

SESSION_MAX_AGE = 60 * 60 * 24 * 30

# Durée maximale d'une session côté serveur.
WEB_SESSION_TTL = SESSION_MAX_AGE

WEB_SESSIONS = {}
WEB_SESSIONS_LOCK = threading.RLock()


# ==========================================================
# 2. JOURNALISATION
# ==========================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger("STEM_PLATFORM")


# ==========================================================
# 3. SÉCURITÉ DES SESSIONS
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

    return Path(__file__).resolve().parent


BASE_DIR = trouver_dossier_projet()

# Respecte la structure réellement livrée dans le projet :
# frontend/templates et frontend/static. Les dossiers racine
# historiques restent pris en charge s'ils existent déjà.
FRONTEND_DIR = BASE_DIR / "frontend"
TEMPLATES_DIR = (
    BASE_DIR / "templates"
    if (BASE_DIR / "templates" / "index.html").is_file()
    else FRONTEND_DIR / "templates"
)
STATIC_DIR = (
    BASE_DIR / "static"
    if (BASE_DIR / "static" / "css" / "style.css").is_file()
    else FRONTEND_DIR / "static"
)

TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "css").mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "js").mkdir(parents=True, exist_ok=True)
(STATIC_DIR / "image").mkdir(parents=True, exist_ok=True)

logger.info("Projet STEM : %s", BASE_DIR)


# ==========================================================
# 5. MODÈLES
# ==========================================================

class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=12000
    )

    conversation_id: Optional[str] = None
    language: str = Field(default="fr-FR", max_length=20)


# ==========================================================
# 6. APPLICATION FASTAPI
# ==========================================================

app = FastAPI(
    title=PLATFORM_NAME,
    description="Plateforme STEM éditée par MKZ ENTREPRISE.",
    version=PLATFORM_VERSION
)


# ==========================================================
# 7. MIDDLEWARE
# ==========================================================

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET,
    session_cookie="stem_session",
    max_age=SESSION_MAX_AGE,
    same_site="lax",
    https_only=HTTPS_ONLY
)


# ==========================================================
# 8. FICHIERS STATIQUES ET TEMPLATES
# ==========================================================

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static"
)

templates = Jinja2Templates(
    directory=str(TEMPLATES_DIR)
)


# ==========================================================
# 9. NETTOYAGE DES SESSIONS EXPIRÉES
# ==========================================================

def nettoyer_sessions_expirees():

    maintenant = time.time()

    with WEB_SESSIONS_LOCK:

        expirees = [
            session_id
            for session_id, session in WEB_SESSIONS.items()
            if session.get("expires_at", 0) <= maintenant
        ]

        for session_id in expirees:
            WEB_SESSIONS.pop(session_id, None)


# ==========================================================
# 10. OUTILS DE COMMUNICATION API
# ==========================================================

def obtenir_entetes_api(token=None):

    if not API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Service temporairement indisponible."
        )

    headers = {
        "accept": "application/json",
        "Content-Type": "application/json",
        "X-API-Key": API_KEY
    }

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return headers


async def requete_stem_api(
    methode,
    route,
    payload=None,
    token=None,
    extra_headers=None
):

    headers = obtenir_entetes_api(token)
    if extra_headers:
        headers.update(extra_headers)

    try:

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(100.0),
            follow_redirects=False
        ) as client:

            response = await client.request(
                method=methode,
                url=f"{API_URL}{route}",
                json=payload,
                headers=headers
            )

        try:
            data = response.json()
        except ValueError:
            data = {}

        return response.status_code, data

    except httpx.TimeoutException:

        logger.exception("Délai API dépassé.")

        raise HTTPException(
            status_code=504,
            detail="STEM met trop de temps à répondre."
        )

    except httpx.RequestError:

        logger.exception("Connexion API impossible.")

        raise HTTPException(
            status_code=502,
            detail="Connexion à STEM impossible."
        )


async def appeler_stem_api(
    methode,
    route,
    payload=None,
    token=None
):

    status, data = await requete_stem_api(
        methode,
        route,
        payload,
        token
    )

    if status >= 400:

        raise HTTPException(
            status_code=502,
            detail="Une erreur est survenue sur STEM."
        )

    if not isinstance(data, dict):

        raise HTTPException(
            status_code=502,
            detail="Réponse STEM invalide."
        )

    return data


# ==========================================================
# 11. OUTILS DE RÉPONSE API
# ==========================================================

def extraire_valeur(data, *cles):

    if not isinstance(data, dict):
        return None

    for cle in cles:

        valeur = data.get(cle)

        if valeur is not None:
            return valeur

    contenu = data.get("data")

    if isinstance(contenu, dict):

        for cle in cles:

            valeur = contenu.get(cle)

            if valeur is not None:
                return valeur

    return None


def extraire_message_erreur(data):

    if not isinstance(data, dict):
        return "Une erreur est survenue."

    return str(
        data.get("detail")
        or data.get("message")
        or data.get("error")
        or "Une erreur est survenue."
    )


# ==========================================================
# 12. GESTION DES SESSIONS WEB
# ==========================================================

def enregistrer_session_web(request, token, user):
    """Conserve le JWT dans le cookie de session signé et HttpOnly.

    Contrairement au dictionnaire en mémoire, le cookie survit aux
    redémarrages et changements de worker de Render. Le JWT reste vérifié
    par l'API centrale à chaque requête protégée.
    """
    request.session.clear()
    request.session["access_token"] = token
    request.session["user"] = user if isinstance(user, dict) else {}
    request.session["created_at"] = int(time.time())


def obtenir_session_web(request):
    token = request.session.get("access_token")
    if not token:
        return None
    return {
        "token": token,
        "user": request.session.get("user", {}),
        "created_at": request.session.get("created_at", int(time.time()))
    }


def supprimer_session_web(request):
    request.session.clear()


# ==========================================================
# 13. VÉRIFICATION DE L'UTILISATEUR CONNECTÉ
# ==========================================================

async def obtenir_utilisateur_connecte(request):

    session = obtenir_session_web(request)

    if not session:
        return None

    status, result = await requete_stem_api(
        "GET",
        "/auth/me",
        token=session["token"]
    )

    # Le jeton est réellement invalide ou expiré.
    if status in (401, 403):

        supprimer_session_web(request)

        return None

    # Une erreur serveur temporaire ne doit pas
    # supprimer la session de l'utilisateur.
    if status >= 500:

        raise HTTPException(
            status_code=503,
            detail="Le service d'authentification est temporairement indisponible."
        )

    if status != 200:

        raise HTTPException(
            status_code=502,
            detail="Impossible de vérifier la session."
        )

    user = extraire_valeur(
        result,
        "user",
        "account"
    )

    if not isinstance(user, dict):
        user = result

    if not isinstance(user, dict):

        raise HTTPException(
            status_code=502,
            detail="Informations utilisateur invalides."
        )

    request.session["user"] = user
    return user


# ==========================================================
# 14. AFFICHAGE DES PAGES HTML
# ==========================================================

def afficher_page(
    request,
    fichier,
    contexte=None
):

    chemin = TEMPLATES_DIR / fichier

    if not chemin.is_file():

        raise HTTPException(
            status_code=500,
            detail="Une page de la plateforme est indisponible."
        )

    contexte = dict(contexte or {})

    contexte.update({
        "request": request,
        "platform_name": "STEM",
        "platform_version": PLATFORM_VERSION,
        "creator": CREATOR_NAME
    })

    return templates.TemplateResponse(
        request=request,
        name=fichier,
        context=contexte
    )


# ==========================================================
# 15. ACCUEIL ET CONNEXION
# ==========================================================

@app.get("/", response_class=HTMLResponse)
@app.get("/login", response_class=HTMLResponse)
async def login_page(
    request: Request,
    error: Optional[str] = None,
    message: Optional[str] = None
):

    user = await obtenir_utilisateur_connecte(request)

    if user:
        return RedirectResponse(
            "/platform",
            status_code=303
        )

    return afficher_page(
        request,
        "login.html",
        {
            "error": error,
            "message": message
        }
    )


@app.post("/login")
async def login_action(
    request: Request,
    email: str = Form(...),
    password: str = Form(...)
):

    email = email.strip().lower()

    if not email or not password:

        return RedirectResponse(
            "/login?error=" + quote("Informations manquantes."),
            status_code=303
        )

    status, result = await requete_stem_api(
        "POST",
        "/auth/login",
        {
            "email": email,
            "password": password
        }
    )

    if status >= 400:

        return RedirectResponse(
            "/login?error=" + quote(
                "E-mail ou mot de passe incorrect."
            ),
            status_code=303
        )

    token = extraire_valeur(
        result,
        "access_token",
        "token"
    )

    user = extraire_valeur(
        result,
        "user",
        "account"
    )

    if not token:

        logger.error("Jeton absent dans la réponse de connexion.")

        return RedirectResponse(
            "/login?error=" + quote(
                "Impossible de créer la session."
            ),
            status_code=303
        )

    if not isinstance(user, dict):
        user = {}

    enregistrer_session_web(
        request,
        token,
        user
    )

    return RedirectResponse(
        "/platform",
        status_code=303
    )


# ==========================================================
# 16. INSCRIPTION
# ==========================================================

@app.get("/register", response_class=HTMLResponse)
async def register_page(
    request: Request,
    error: Optional[str] = None
):

    user = await obtenir_utilisateur_connecte(request)

    if user:
        return RedirectResponse(
            "/platform",
            status_code=303
        )

    return afficher_page(
        request,
        "register.html",
        {"error": error}
    )


@app.post("/register")
async def register_action(
    request: Request,
    name: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    confirm_password: str = Form(...)
):

    name = name.strip()
    email = email.strip().lower()

    if not name or not email or not password:

        return RedirectResponse(
            "/register?error=" + quote(
                "Tous les champs sont obligatoires."
            ),
            status_code=303
        )

    if len(name) < 2 or len(name) > 100:

        return RedirectResponse(
            "/register?error=" + quote(
                "Le nom doit contenir entre 2 et 100 caractères."
            ),
            status_code=303
        )

    if len(password) < 10 or len(password) > 128:

        return RedirectResponse(
            "/register?error=" + quote(
                "Le mot de passe doit contenir entre 10 et 128 caractères."
            ),
            status_code=303
        )

    if password != confirm_password:

        return RedirectResponse(
            "/register?error=" + quote(
                "Les mots de passe ne correspondent pas."
            ),
            status_code=303
        )

    status, result = await requete_stem_api(
        "POST",
        "/auth/register",
        {
            "name": name,
            "email": email,
            "password": password
        }
    )

    if status >= 400:

        erreur = extraire_message_erreur(result)

        return RedirectResponse(
            "/register?error=" + quote(erreur),
            status_code=303
        )

    # Connexion automatique après inscription.
    login_status, login_result = await requete_stem_api(
        "POST",
        "/auth/login",
        {
            "email": email,
            "password": password
        }
    )

    if login_status >= 400:

        return RedirectResponse(
            "/login?message=" + quote(
                "Compte créé. Connectez-vous maintenant."
            ),
            status_code=303
        )

    token = extraire_valeur(
        login_result,
        "access_token",
        "token"
    )

    user = extraire_valeur(
        login_result,
        "user",
        "account"
    )

    if not token:

        return RedirectResponse(
            "/login?message=" + quote(
                "Compte créé. Connectez-vous maintenant."
            ),
            status_code=303
        )

    if not isinstance(user, dict):
        user = {}

    enregistrer_session_web(
        request,
        token,
        user
    )

    return RedirectResponse(
        "/platform",
        status_code=303
    )


# ==========================================================
# 17. DÉCONNEXION
# ==========================================================

async def effectuer_deconnexion(request: Request):

    session = obtenir_session_web(request)

    if session:

        try:

            await requete_stem_api(
                "POST",
                "/auth/logout",
                token=session["token"]
            )

        except HTTPException:
            logger.warning("Déconnexion API non confirmée.")

    supprimer_session_web(request)

    return RedirectResponse(
        "/login?message=" + quote(
            "Vous êtes déconnecté."
        ),
        status_code=303
    )


@app.get("/logout")
async def logout(request: Request):
    return await effectuer_deconnexion(request)


@app.post("/logout")
async def logout_post(request: Request):
    return await effectuer_deconnexion(request)


# ==========================================================
# 18. ESPACE DE DISCUSSION PROTÉGÉ
# ==========================================================

@app.get("/admin/login", response_class=HTMLResponse)
async def admin_login_page(request: Request):
    session = obtenir_session_web(request)
    if session:
        user = await obtenir_utilisateur_connecte(request)
        if user and user.get("role") == "admin":
            return RedirectResponse("/admin", status_code=303)
    return afficher_page(request, "admin_login.html", {})


@app.post("/admin/login")
async def admin_login_submit(
    request: Request,
    whatsapp_id: str = Form(...),
    admin_key: str = Form(...)
):
    number = re.sub(r"\s+", "", whatsapp_id or "")
    key = (admin_key or "").strip()
    if not number or not key:
        raise HTTPException(status_code=400, detail="Numéro et code API obligatoires.")

    status, data = await requete_stem_api(
        "POST",
        "/admin/control/login",
        {"whatsapp_id": number},
        extra_headers={"X-Admin-Key": key}
    )
    if status >= 400:
        return afficher_page(
            request,
            "admin_login.html",
            {"error": data.get("detail", "Connexion administrateur refusée.")}
        )

    user = data.get("user") or {}
    token = data.get("access_token")
    if not token or user.get("role") != "admin":
        raise HTTPException(status_code=502, detail="Réponse d'authentification administrateur invalide.")

    enregistrer_session_web(request, token, user)
    return RedirectResponse("/admin", status_code=303)


@app.post("/admin/logout")
async def admin_logout(request: Request):
    supprimer_session_web(request)
    return RedirectResponse("/admin/login", status_code=303)


@app.get("/admin", response_class=HTMLResponse)
async def admin_page(request: Request):
    user = await obtenir_utilisateur_connecte(request)
    if not user or user.get("role") != "admin":
        return RedirectResponse("/admin/login", status_code=303)
    return afficher_page(request, "admin.html", {"user": user})


@app.get("/web/admin/overview")
async def web_admin_overview(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/overview", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Accès refusé."))
    return data


@app.get("/web/admin/history")
async def web_admin_history(request: Request, limit: int = 100):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", f"/admin/history?limit={max(1, min(limit, 500))}", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Journal indisponible."))
    return data


@app.get("/web/admin/intelligence/metrics")
async def web_admin_intelligence_metrics(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/intelligence/metrics", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Indicateurs indisponibles."))
    return data


@app.get("/web/admin/knowledge")
async def web_admin_knowledge_list(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/knowledge", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Accès refusé."))
    return data


@app.post("/web/admin/knowledge")
async def web_admin_knowledge_add(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Données JSON invalides.")
    status, data = await requete_stem_api("POST", "/admin/knowledge", payload, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Publication impossible."))
    return data


@app.delete("/web/admin/knowledge/{entry_id}")
async def web_admin_knowledge_archive(request: Request, entry_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("DELETE", f"/admin/knowledge/{entry_id}", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Archivage impossible."))
    return data


@app.get("/web/academy/progress")
async def web_academy_progress(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/app/academy/progress", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Progression indisponible."))
    return data


@app.post("/web/academy/progress")
async def web_save_academy_progress(request: Request, data: dict):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, result = await requete_stem_api("POST", "/app/academy/progress", data, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=result.get("detail", "Progression non enregistrée."))
    return result


@app.get("/web/learning/profile")
async def web_learning_profile(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/app/learning/profile", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Profil indisponible."))
    return data


@app.put("/web/learning/profile")
async def web_update_learning_profile(request: Request, data: dict):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, result = await requete_stem_api("PUT", "/app/learning/profile", data, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=result.get("detail", "Profil non enregistré."))
    return result


@app.delete("/web/learning/profile")
async def web_delete_learning_profile(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, result = await requete_stem_api("DELETE", "/app/learning/profile", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=result.get("detail", "Profil non supprimé."))
    return result


@app.post("/web/brain/feedback")
async def web_brain_feedback(request: Request, data: dict):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, result = await requete_stem_api("POST", "/app/brain/feedback", data, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=result.get("detail", "Retour non enregistré."))
    return result


@app.get("/web/admin/intelligence/evolution")
async def web_admin_intelligence_evolution(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/intelligence/evolution", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Indicateurs indisponibles."))
    return data


@app.get("/web/admin/intelligence/quality")
async def web_admin_intelligence_quality(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/intelligence/quality", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Qualité indisponible."))
    return data


@app.get("/web/admin/intelligence/improvements")
async def web_admin_intelligence_improvements(request: Request, status_filter: str = ""):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    query = f"?status={status_filter}" if status_filter in ("pending", "approved", "rejected") else ""
    status, data = await requete_stem_api("GET", f"/admin/intelligence/improvements{query}", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Propositions indisponibles."))
    return data


@app.post("/web/admin/intelligence/improvements")
async def web_admin_create_intelligence_improvement(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Données JSON invalides.")
    status, data = await requete_stem_api("POST", "/admin/intelligence/improvements", payload, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Création impossible."))
    return data


@app.post("/web/admin/intelligence/improvements/{proposal_id}/review")
async def web_admin_review_intelligence_improvement(request: Request, proposal_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Données JSON invalides.")
    status, data = await requete_stem_api("POST", f"/admin/intelligence/improvements/{proposal_id}/review", payload, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Examen impossible."))
    return data


@app.get("/web/admin/platform/metrics")
async def web_admin_platform_metrics(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/platform/metrics", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Indicateurs indisponibles."))
    return data


@app.get("/web/admin/vision/metrics")
async def web_admin_vision_metrics(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/vision/metrics", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Indicateurs multimédias indisponibles."))
    return data

@app.get("/web/admin/settings")
async def web_admin_settings(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/settings", token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Paramètres indisponibles."))
    return data


@app.patch("/web/admin/settings")
async def web_admin_update_settings(request: Request):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    payload = await request.json()
    status, data = await requete_stem_api("PATCH", "/admin/settings", payload, session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Modification des paramètres impossible."))
    return data


@app.get("/web/admin/subscriptions")
async def web_admin_subscriptions(request: Request, plan: str = "", limit: int = 100, offset: int = 0):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    query = f"/admin/subscriptions?plan={quote(plan[:16])}&limit={max(1,min(limit,200))}&offset={max(0,offset)}"
    status, data = await requete_stem_api("GET", query, token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Liste des abonnements indisponible."))
    return data


@app.put("/web/admin/subscriptions/{user_id}")
async def web_admin_set_subscription(request: Request, user_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    payload = await request.json()
    status, data = await requete_stem_api("PUT", f"/admin/subscriptions/{user_id}", payload, session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Modification de l’abonnement impossible."))
    return data


@app.get("/web/admin/payments")
async def web_admin_payments(request: Request, tous: bool = True):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api(
        "GET", "/admin/app/payments?tous=" + str(tous).lower(), token=session["token"]
    )
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Consultation des paiements impossible."))
    return data


@app.post("/web/admin/payments/{reference}/validate")
async def web_admin_validate_payment(request: Request, reference: str):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    payload = await request.json()
    status, data = await requete_stem_api(
        "POST", "/admin/app/payments/" + quote(reference, safe="") + "/validate", payload, session["token"]
    )
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Validation du paiement impossible."))
    return data


@app.get("/web/admin/users")
async def web_admin_users(request: Request, q: str = ""):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("GET", "/admin/users?q=" + quote(q[:120]), token=session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Accès refusé."))
    return data


@app.patch("/web/admin/users/{user_id}")
async def web_admin_update_user(request: Request, user_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    payload = await request.json()
    status, data = await requete_stem_api("PATCH", f"/admin/users/{user_id}", payload, session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Modification impossible."))
    return data


@app.post("/web/admin/users/{user_id}/reset-password")
async def web_admin_reset_password(request: Request, user_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    payload = await request.json()
    status, data = await requete_stem_api("POST", f"/admin/users/{user_id}/reset-password", payload, session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Réinitialisation impossible."))
    return data


@app.post("/web/admin/users/{user_id}/revoke-sessions")
async def web_admin_revoke_sessions(request: Request, user_id: int):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, data = await requete_stem_api("POST", f"/admin/users/{user_id}/revoke-sessions", {}, session["token"])
    if status >= 400:
        raise HTTPException(status_code=status, detail=data.get("detail", "Révocation impossible."))
    return data


# ==========================================================
# 20. ESPACE ENSEIGNANT — STEM EDUCATION PHASE 10.2
# ==========================================================

@app.get("/teacher", response_class=HTMLResponse)
async def teacher_dashboard(request: Request):
    user = await obtenir_utilisateur_connecte(request)
    if not user:
        return RedirectResponse(url="/login?message=Connectez-vous%20pour%20acc%C3%A9der%20%C3%A0%20l%E2%80%99espace%20enseignant", status_code=303)
    return afficher_page(
        request,
        "education_teacher.html",
        {"user": user},
    )


async def proxy_education_api(request: Request, method: str, endpoint: str, payload=None):
    """Relaye une requête éducative vers l'API centrale sans exposer sa clé."""
    session = obtenir_session_web(request)
    if not session:
        return JSONResponse(
            status_code=401,
            content={"detail": "Connexion requise."},
        )

    status, data = await requete_stem_api(
        method,
        "/app/education/" + endpoint.lstrip("/"),
        payload=payload,
        token=session["token"],
    )
    if data is None:
        data = {"detail": "Réponse vide du service éducatif."}
    return JSONResponse(status_code=status, content=data)


@app.get("/web/education/status")
async def web_education_status(request: Request):
    return await proxy_education_api(request, "GET", "status")


@app.get("/web/education/teacher-profile")
async def web_education_teacher_profile(request: Request):
    return await proxy_education_api(request, "GET", "teacher-profile")


@app.put("/web/education/teacher-profile")
async def web_education_save_teacher_profile(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Corps JSON invalide."})
    if not isinstance(payload, dict):
        return JSONResponse(status_code=422, content={"detail": "Objet JSON attendu."})
    return await proxy_education_api(request, "PUT", "teacher-profile", payload)


@app.get("/web/education/institutions")
async def web_education_institutions(request: Request):
    return await proxy_education_api(request, "GET", "institutions")


@app.post("/web/education/institutions")
async def web_education_create_institution(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Corps JSON invalide."})
    if not isinstance(payload, dict):
        return JSONResponse(status_code=422, content={"detail": "Objet JSON attendu."})
    return await proxy_education_api(request, "POST", "institutions", payload)


@app.get("/web/education/classes")
async def web_education_classes(request: Request):
    return await proxy_education_api(request, "GET", "classes")


@app.post("/web/education/classes")
async def web_education_create_class(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Corps JSON invalide."})
    if not isinstance(payload, dict):
        return JSONResponse(status_code=422, content={"detail": "Objet JSON attendu."})
    return await proxy_education_api(request, "POST", "classes", payload)


@app.get("/web/education/lessons")
async def web_education_lessons(request: Request):
    return await proxy_education_api(request, "GET", "lessons")


@app.post("/web/education/lessons")
async def web_education_create_lesson(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Corps JSON invalide."})
    if not isinstance(payload, dict):
        return JSONResponse(status_code=422, content={"detail": "Objet JSON attendu."})
    return await proxy_education_api(request, "POST", "lessons", payload)


@app.get("/web/education/lessons/{lesson_id}")
async def web_education_get_lesson(request: Request, lesson_id: int):
    return await proxy_education_api(request, "GET", f"lessons/{lesson_id}")


@app.post("/web/education/advisor")
async def web_education_advisor(request: Request):
    try:
        payload = await request.json()
    except Exception:
        return JSONResponse(status_code=400, content={"detail": "Corps JSON invalide."})
    if not isinstance(payload, dict):
        return JSONResponse(status_code=422, content={"detail": "Objet JSON attendu."})
    return await proxy_education_api(request, "POST", "advisor", payload)


@app.get("/platform", response_class=HTMLResponse)
async def platform(request: Request):

    user = await obtenir_utilisateur_connecte(request)

    if not user:

        return RedirectResponse(
            "/login",
            status_code=303
        )

    return afficher_page(
        request,
        "index.html",
        {
            "user": user,
            "user_name": (
                user.get("name")
                or user.get("display_name")
                or "Utilisateur"
            ),
            "user_email": user.get("email", "")
        }
    )


# ==========================================================
# 19. PAGE DE DÉCOUVERTE
# ==========================================================

@app.get("/discover", response_class=HTMLResponse)
@app.get("/description", response_class=HTMLResponse)
async def discover(request: Request):

    user = await obtenir_utilisateur_connecte(request)

    return afficher_page(
        request,
        "description.html",
        {"user": user}
    )


# ==========================================================
# 20. CHAT AUTHENTIFIÉ
# ==========================================================

@app.post("/web/chat")
async def web_chat(
    data: ChatRequest,
    request: Request
):

    message = data.message.strip()
    language_names = {
        "fr-FR": "français", "en-US": "anglais", "es-ES": "espagnol",
        "sw-KE": "swahili", "ln-CD": "lingala", "pt-PT": "portugais",
        "de-DE": "allemand", "it-IT": "italien", "ar-SA": "arabe",
        "zh-CN": "chinois mandarin"
    }
    language_name = language_names.get(data.language, "français")
    message = f"[Consigne de langue : réponds en {language_name}, sauf si l'utilisateur demande explicitement une autre langue.]\n\n{message}"

    if not message:

        raise HTTPException(
            status_code=400,
            detail="Message vide."
        )

    session = obtenir_session_web(request)

    if not session:

        raise HTTPException(
            status_code=401,
            detail="Connexion nécessaire."
        )

    result = await appeler_stem_api(
        "POST",
        "/app/chat",
        {
            "message": message
        },
        token=session["token"]
    )

    answer = extraire_valeur(
        result,
        "response",
        "answer",
        "reply"
    )

    if not answer:

        logger.error("Réponse de chat non reconnue.")

        raise HTTPException(
            status_code=502,
            detail="Réponse STEM non reconnue."
        )

    return {
        "status": "success",
        "service": "STEM",
        "answer": answer,
        "response": answer,
        "conversation_id": data.conversation_id
    }


@app.post("/web/chat/stream")
async def web_chat_stream(data: ChatRequest, request: Request):
    message = data.message.strip()
    language_names = {
        "fr-FR": "français", "en-US": "anglais", "es-ES": "espagnol",
        "sw-KE": "swahili", "ln-CD": "lingala", "pt-PT": "portugais",
        "de-DE": "allemand", "it-IT": "italien", "ar-SA": "arabe",
        "zh-CN": "chinois mandarin"
    }
    if not message:
        raise HTTPException(status_code=400, detail="Message vide.")
    language_name = language_names.get(data.language, "français")
    message = f"[Consigne de langue : réponds en {language_name}, sauf si l'utilisateur demande explicitement une autre langue.]\n\n{message}"

    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")

    headers = obtenir_entetes_api(session["token"])
    headers["Accept"] = "text/event-stream"
    client = httpx.AsyncClient(timeout=httpx.Timeout(300.0), follow_redirects=False)
    try:
        upstream_request = client.build_request(
            "POST", f"{API_URL}/app/chat/stream",
            json={"message": message}, headers=headers
        )
        upstream = await client.send(upstream_request, stream=True)
        if upstream.status_code == 404:
            # Compatibilité avec une API centrale plus ancienne qui expose
            # /app/chat mais pas encore /app/chat/stream.
            await upstream.aclose()
            await client.aclose()
            fallback_status, fallback_data = await requete_stem_api(
                "POST", "/app/chat", {"message": message}, token=session["token"]
            )
            if fallback_status >= 400:
                logger.error(
                    "Chat indisponible : streaming HTTP 404, fallback /app/chat HTTP %s (API_URL=%s)",
                    fallback_status, API_URL
                )
                raise HTTPException(
                    status_code=502,
                    detail=(
                        "Le service de conversation STEM est introuvable. "
                        "Vérifiez STEM_API_URL et le déploiement du service API."
                    )
                )
            answer = extraire_valeur(fallback_data, "response", "answer", "reply")
            if not isinstance(answer, str) or not answer.strip():
                raise HTTPException(
                    status_code=502,
                    detail="L'API STEM n'a pas retourné de réponse exploitable."
                )

            async def fallback_events():
                yield "data: " + __import__("json").dumps(
                    {"type": "chunk", "text": answer}, ensure_ascii=False
                ) + "\n\n"
                yield "data: " + __import__("json").dumps({"type": "done"}) + "\n\n"

            return StreamingResponse(
                fallback_events(), media_type="text/event-stream",
                headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"}
            )
        if upstream.status_code >= 400:
            body = await upstream.aread()
            status_code = upstream.status_code
            await upstream.aclose()
            await client.aclose()
            try:
                error_data = __import__("json").loads(body.decode("utf-8"))
                detail = error_data.get("detail", "Erreur sur le service STEM.")
            except Exception:
                detail = "Erreur sur le service STEM."
            logger.error("API STEM HTTP %s sur %s/app/chat/stream : %s", status_code, API_URL, detail)
            raise HTTPException(status_code=status_code, detail=detail)
    except HTTPException:
        raise
    except httpx.TimeoutException:
        await client.aclose()
        raise HTTPException(status_code=504, detail="STEM met trop de temps à répondre.")
    except httpx.RequestError:
        await client.aclose()
        logger.exception("Connexion streaming à STEM impossible.")
        raise HTTPException(status_code=502, detail="Connexion à STEM impossible.")

    async def relay():
        try:
            async for chunk in upstream.aiter_raw():
                if chunk:
                    yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(
        relay(), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no", "Connection": "keep-alive"}
    )


@app.get("/web/history")
async def web_history(request: Request):
    """Expose l'historique central du compte connecté, jamais celui d'un autre compte."""
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")

    result = await appeler_stem_api(
        "GET",
        "/app/history?limit=200",
        token=session["token"]
    )
    history = extraire_valeur(result, "history", "messages")
    if not isinstance(history, list):
        history = []
    return {"status": "success", "history": history, "total": len(history)}


@app.get("/web/subscription")
async def web_subscription(request: Request):
    """Retourne uniquement l'abonnement et le quota du compte connecté."""
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")

    subscription = await appeler_stem_api(
        "GET", "/app/subscription", token=session["token"]
    )
    usage = await appeler_stem_api(
        "GET", "/app/usage", token=session["token"]
    )
    plans = await appeler_stem_api("GET", "/plans")

    return {
        "status": "success",
        "subscription": extraire_valeur(subscription, "subscription") or {},
        "usage": extraire_valeur(usage, "usage") or {},
        "plans": extraire_valeur(plans, "plans") or {}
    }


@app.post("/web/subscription/payment")
async def web_subscription_payment(request: Request):
    """Crée une demande de paiement pour l'utilisateur authentifié uniquement."""
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")

    try:
        payload = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Données de paiement invalides.")

    if not isinstance(payload, dict):
        raise HTTPException(status_code=400, detail="Données de paiement invalides.")

    # L'identifiant utilisateur est obtenu à partir du JWT vérifié, jamais du navigateur.
    me = await appeler_stem_api("GET", "/auth/me", token=session["token"])
    user = extraire_valeur(me, "user") or {}
    user_id = user.get("id")
    if not user_id:
        raise HTTPException(status_code=401, detail="Session utilisateur invalide.")

    payment_payload = {
        "user_id": user_id,
        "plan": payload.get("plan"),
        "currency": payload.get("currency", "USD"),
        "amount": payload.get("amount"),
        "duration_days": payload.get("duration_days"),
        "method": payload.get("method"),
        "reference": payload.get("reference")
    }
    status, result = await requete_stem_api(
        "POST", "/payments", payment_payload, token=session["token"]
    )
    if status >= 400:
        raise HTTPException(
            status_code=status,
            detail=extraire_message_erreur(result)
        )
    return result


@app.post("/web/analyze")
async def web_analyze(
    request: Request,
    file: UploadFile = File(...),
    message: str = Form("Analyse ce fichier et explique son contenu."),
    language: str = Form("fr-FR")
):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")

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
    allowed_types = {
        # Images : analyse visuelle, objets, scènes, texte et graphiques
        "image/jpeg", "image/png", "image/webp", "image/heic", "image/heif",
        # Documents et données textuelles
        "application/pdf", "text/plain", "text/markdown", "application/json", "text/csv",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        # Audio : transcription et compréhension du contenu parlé
        "audio/webm", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/mp3",
        "audio/wav", "audio/x-wav", "audio/aac", "audio/flac",
        # Vidéo : compréhension des scènes et événements visibles
        "video/mp4", "video/mpeg", "video/mov", "video/quicktime", "video/webm"
    }
    if mime_type not in allowed_types and extension in extension_mime:
        mime_type = extension_mime[extension]
    if mime_type not in allowed_types:
        raise HTTPException(status_code=415, detail="Format non pris en charge. Formats acceptés : images, PDF, DOCX, XLSX, PPTX, TXT, CSV, JSON, audio et vidéos MP4/WEBM/MOV.")

    contenu = await file.read(15 * 1024 * 1024 + 1)
    if not contenu:
        raise HTTPException(status_code=422, detail="Le fichier est vide.")
    if len(contenu) > 15 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Le fichier dépasse la limite de 15 Mo.")

    language_names = {"fr-FR":"français", "en-US":"anglais", "es-ES":"espagnol", "sw-KE":"swahili", "ln-CD":"lingala", "pt-PT":"portugais", "de-DE":"allemand", "it-IT":"italien", "ar-SA":"arabe", "zh-CN":"chinois mandarin"}
    message = f"[Consigne de langue : réponds en {language_names.get(language, 'français')}.]\n\n{message}"
    headers = obtenir_entetes_api(session["token"])
    try:
        logger.info("Analyse fichier démarrée : nom=%s type=%s taille=%s octets", file.filename or "fichier", mime_type, len(contenu))
        async with httpx.AsyncClient(timeout=httpx.Timeout(240.0), follow_redirects=False) as client:
            response = await client.post(
                f"{API_URL}/app/analyze",
                headers={key: value for key, value in headers.items() if key.lower() != "content-type"},
                data={"message": message},
                files={"file": (file.filename or "fichier", contenu, mime_type)}
            )
        try:
            result = response.json()
        except ValueError:
            result = {}
        if response.status_code >= 400:
            detail = result.get("detail") if isinstance(result, dict) else None
            raise HTTPException(status_code=response.status_code, detail=detail or "L'analyse du fichier a échoué.")
        logger.info("Réponse API analyse reçue : statut=%s type=%s", response.status_code, mime_type)
        answer = extraire_valeur(result, "response", "answer", "reply")
        if not answer:
            raise HTTPException(status_code=502, detail="Réponse d'analyse non reconnue.")
        return {"status": "success", "service": "STEM", "answer": answer, "response": answer}
    except httpx.TimeoutException:
        logger.exception("Délai dépassé pendant le transfert/analyse du fichier (%s).", mime_type)
        raise HTTPException(status_code=504, detail="L'analyse a dépassé le délai autorisé. Réessaie avec un fichier plus court ou plus léger.")
    except httpx.RequestError:
        logger.exception("Connexion API impossible pendant l'analyse du fichier (%s).", mime_type)
        raise HTTPException(status_code=502, detail="Connexion au cerveau STEM impossible. Réessaie dans quelques instants.")
    finally:
        await file.close()


# ==========================================================
# 21. STEM ACADEMY — CERTIFICATS
# ==========================================================

@app.post("/web/academy/certificates")
async def web_issue_academy_certificate(
    request: Request,
    data: dict
):
    session = obtenir_session_web(request)
    if not session:
        raise HTTPException(status_code=401, detail="Connexion nécessaire.")
    status, result = await requete_stem_api(
        "POST",
        "/app/academy/certificates",
        data,
        token=session["token"]
    )
    if status >= 400:
        detail = result.get("detail", "Émission du certificat impossible.") if isinstance(result, dict) else "Émission du certificat impossible."
        raise HTTPException(status_code=status, detail=detail)
    return result


@app.get("/certificates/qr/{certificate_code}")
async def academy_certificate_qr(request: Request, certificate_code: str):
    if not re.fullmatch(r"STEM-[0-9]{4}-[A-F0-9]{12}", certificate_code or ""):
        raise HTTPException(status_code=404, detail="Certificat introuvable.")
    try:
        import qrcode
        verify_url = str(request.base_url).rstrip("/") + "/certificates/verify/" + certificate_code
        image = qrcode.make(verify_url)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        buffer.seek(0)
        return StreamingResponse(buffer, media_type="image/png")
    except ImportError:
        raise HTTPException(status_code=503, detail="Génération du QR code indisponible.")


@app.get("/certificates/verify/{certificate_code}", response_class=HTMLResponse)
async def verify_academy_certificate(certificate_code: str):
    if not re.fullmatch(r"STEM-[0-9]{4}-[A-F0-9]{12}", certificate_code or ""):
        raise HTTPException(status_code=404, detail="Certificat introuvable.")
    status, result = await requete_stem_api(
        "GET",
        f"/certificates/verify/{certificate_code}"
    )
    if status >= 400 or not isinstance(result, dict) or result.get("status") != "valid":
        return HTMLResponse(
            "<!doctype html><html lang='fr'><meta charset='utf-8'><title>Vérification STEM</title><body><h1>Certificat non valide</h1><p>Ce numéro n'a pas été retrouvé dans le registre STEM.</p></body></html>",
            status_code=404
        )
    cert = result.get("certificate", {})
    safe = lambda value: (str(value or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;"))
    issued = safe(cert.get("issued_at", ""))
    page = (
        "<!doctype html><html lang='fr'><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width, initial-scale=1'>"
        "<title>Vérification du certificat STEM</title>"
        "<body style='font-family:Arial,sans-serif;max-width:760px;margin:8vh auto;padding:24px;color:#222'>"
        "<p style='letter-spacing:3px'>STEM ACADEMY</p><h1>Certificat authentique</h1>"
        "<p>Ce certificat figure dans le registre officiel des attestations internes STEM Academy.</p>"
        f"<h2>{safe(cert.get('learner_name'))}</h2>"
        f"<p>Formation : <strong>{safe(cert.get('course_title'))}</strong></p>"
        f"<p>Résultat : {safe(cert.get('score'))}/{safe(cert.get('max_score'))}</p>"
        f"<p>Référence : <strong>{safe(cert.get('certificate_code'))}</strong></p>"
        f"<p>Date d'émission : {issued}</p>"
        "<p><strong>Émetteur : STEM — MKZ ENTREPRISE</strong></p>"
        f"<p style='color:#666'>{safe(result.get('recognition'))}</p>"
        "</body></html>"
    )
    return HTMLResponse(page)


# ==========================================================
# 22. INFORMATIONS DE LA PLATEFORME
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
        "api_configured": bool(API_KEY),
        "architecture": "CENTRALIZED",
        "database": "CENTRAL DATABASE",
        "ai": "CENTRAL STEM BRAIN",
        "creator": CREATOR_NAME
    }


# ==========================================================
# 22. ÉTAT DU SERVEUR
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

    except HTTPException:

        return {
            "status": "degraded",
            "app": PLATFORM_NAME,
            "platform_version": PLATFORM_VERSION,
            "api": "unavailable"
        }


# ==========================================================
# 23. DÉMARRAGE LOCAL
# ==========================================================

if __name__ == "__main__":

    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8000")),
        reload=False
    )
