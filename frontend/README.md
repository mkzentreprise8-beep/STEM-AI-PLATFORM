# STEM AI — Démarrage Pydroid 3

## 1. Installer les dépendances
Dans le terminal Pydroid 3 :
`pip install -r requirements.txt`

## 2. Démarrer le site
Depuis le dossier STEM_AI :
`uvicorn app:app --host 127.0.0.1 --port 8000`

## 3. Ouvrir dans le navigateur du téléphone
`http://127.0.0.1:8000`

## 4. Vérifier le serveur
`http://127.0.0.1:8000/health`

Cette base est le frontend de la plateforme. Elle ne remplace pas stem_api.py,
stem_brain.py ou stem_database.py. Nous les connecterons après vérification
des routes réellement disponibles dans ton backend.
