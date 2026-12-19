# STEM 0.10.18 — Audit de déploiement (Phase 10.5 + correctifs)

## Corrections incluses
- Conservation du mécanisme de récupération du chat de la Phase 10.5.
- Restauration du lien « Espace enseignant » dans la barre latérale, présent en Phase 10.4 mais retiré par erreur dans le fichier `frontend/templates/index.html` de la Phase 10.5.
- Conservation des modules Éducation à la racine (`education/`) et sous `backend/education/`, pour correspondre aux imports de l'API exécutée à la racine et aux imports utilisés par les tests.
- Conservation des modules centraux à la racine et dans `backend/` ; les deux copies ont été comparées et sont identiques.
- Ajout du changelog Phase 10.4 manquant dans l'archive Phase 10.5.

## Vérifications effectuées
- Compilation syntaxique AST de tous les fichiers Python : réussie.
- Tests automatisés du projet : 12 tests réussis.
- Comparaison SHA-256 des copies racine/backend de `stem_api.py`, `stem_brain.py`, `stem_database.py`, `stem_reasoning.py` et `stem.py` : identiques.
- Comparaison des trois fichiers Éducation entre `education/` et `backend/education/` : identiques.
- Présence des imports de l'Éducation et des routes `/app/education` vérifiée dans le code.
- Le dossier de dépendances est déclaré dans `requirements.txt`, notamment `google-genai`, FastAPI, Uvicorn, psycopg et les bibliothèques de documents.

## Limite importante
Le test d'import/démarrage réel de `stem_api` n'a pas pu être validé dans l'environnement d'audit, car la dépendance `google-genai` n'y est pas installée. Le déploiement Render devra confirmer l'installation effective des dépendances et le démarrage Uvicorn. Aucun succès Render n'est revendiqué.

## Paramètre Render attendu pour cette archive
`uvicorn stem_api:app --host 0.0.0.0 --port $PORT`

Build command : `pip install -r requirements.txt`
