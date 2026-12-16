# Phase 10.5 — Résilience du chat

- Ajout d’un mécanisme de repli vers `/app/chat` si `/app/chat/stream` renvoie HTTP 404.
- Conservation du format SSE attendu par le navigateur.
- Ajout de journaux plus explicites pour diagnostiquer une URL API incorrecte ou un service API non à jour.
- Aucun changement au moteur STEM, à la base de données, à l’authentification ou à l’interface de chat.

Important : `STEM_API_URL` doit toujours pointer vers le service Render qui héberge `backend/stem_api.py`.
