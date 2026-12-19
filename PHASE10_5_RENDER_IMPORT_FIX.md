# STEM 0.10.18 — Correctif Render

Le déploiement Render utilise `uvicorn stem_api:app`. Les modules Python du backend sont donc disponibles à la racine du dépôt.

Le package `education/` est placé à la racine, au même niveau que `stem_api.py` et `stem_brain.py`, afin de satisfaire les imports `from education...`. Les modules backend originaux sont conservés dans `backend/` pour traçabilité.
