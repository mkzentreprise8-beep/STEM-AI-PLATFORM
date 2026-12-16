# STEM 0.10.17 — Affichage progressif des réponses

## Objectif
Afficher les réponses textuelles de STEM au fur et à mesure de leur génération, au lieu d'attendre le texte complet.

## Modifications
- `backend/stem_brain.py` : ajout de `reflechir_stream()` utilisant le flux natif `client.models.generate_content_stream()` de Gemini.
- `backend/stem_api.py` : ajout de `POST /app/chat/stream`, protégé par l'authentification utilisateur et diffusant les fragments en Server-Sent Events (SSE).
- `app.py` : ajout de `POST /web/chat/stream`, proxy authentifié qui relaie le flux sans le mettre en mémoire tampon.
- `frontend/static/js/app.js` : lecture du flux avec `ReadableStream`, rendu progressif du texte et indicateur discret de génération.
- `frontend/templates/index.html` : mise à jour du paramètre de cache JavaScript.
- `frontend/static/css/style.css` : curseur animé discret pendant la génération.

## Comportement conservé
- Le chat texte utilise le streaming natif.
- Les analyses de fichiers gardent leur endpoint JSON et leur fonctionnement existant.
- Les règles de langue, de compte, de quota et de sauvegarde des conversations sont conservées.
- Une réponse complète est enregistrée après la fin de la génération. Une réponse interrompue n'est pas enregistrée comme complète.
- Les réponses déterministes sur l'identité et la spécialité de STEM conservent leur logique existante.

## Tests locaux
- Compilation Python des trois modules modifiés : réussie.
- Vérification syntaxique JavaScript : réussie.
- Import et enregistrement des routes Web et API centrale : réussis avec SDK Gemini simulé.
- Test unitaire du flux du cerveau avec fragments simulés : réussi.
- Test de format SSE : réussi.

## À valider après déploiement
- Présence de `google-genai` dans l'environnement déployé (déjà déclaré dans `requirements.txt`).
- Transmission réelle des fragments par Gemini et Render, sans buffering intermédiaire.
- Vérification depuis un navigateur/mobile et contrôle des journaux Render.
