# STEM 0.10.17 — PHASE 9: CONTROLLED CONTINUOUS LEARNING & PERFORMANCE OPTIMIZATION

## Objectif
Mettre en place une boucle d'amélioration contrôlée fondée sur les retours et les évaluations, avec validation humaine obligatoire avant toute adoption d'une amélioration.

## Modifications
- Ajout de la table `learning_improvement_proposals` sans modification destructive des tables existantes.
- Ajout des méthodes DB pour créer, lister et examiner des propositions d'amélioration.
- Ajout d'une ventilation des retours positifs/négatifs par catégorie.
- Ajout des routes administrateur protégées :
  - `GET /admin/intelligence/quality`
  - `GET /admin/intelligence/improvements`
  - `POST /admin/intelligence/improvements`
  - `POST /admin/intelligence/improvements/{proposal_id}/review`
- Journalisation des créations et décisions dans le journal d'audit administrateur.
- Les décisions acceptées restent des propositions approuvées : elles ne modifient pas automatiquement le modèle, les prompts de production ou les connaissances publiées.

## Garde-fous
- Les retours sont des signaux subjectifs, pas une preuve de vérité.
- Aucune donnée de conversation ou réponse complète n'est copiée dans les propositions par défaut.
- Aucune réutilisation pour entraîner un modèle n'est déclenchée automatiquement.
- L'administrateur doit examiner et décider explicitement.
- Les routes d'administration utilisent la dépendance d'authentification administrateur déjà présente.

## Limites et validation restante
- Tests PostgreSQL, authentification réelle, Gemini et déploiement Render restent à effectuer en environnement de préproduction.


## Interface administrateur — complément
- Ajout des routes proxy web protégées par session pour la qualité, la liste, la création et l’examen des propositions d’amélioration.
- Ajout dans « Intelligence STEM » du tableau de qualité par domaine, du formulaire de proposition, des filtres et des actions d’approbation/rejet avec note administrative.
- Les décisions restent des validations humaines : aucune modification ni aucun réentraînement du modèle n’est déclenché.
- Les routes API centrales restent la source d’autorité et appliquent le contrôle administrateur.

## Affichage progressif des réponses (streaming)
- Ajout d'une génération Gemini en flux avec `generate_content_stream` pour les messages texte.
- Ajout des routes authentifiées `/app/chat/stream` (API centrale) et `/web/chat/stream` (proxy Web) utilisant Server-Sent Events.
- Le navigateur lit le flux et actualise la bulle de réponse au fur et à mesure de l'arrivée des fragments.
- Les messages complets sont enregistrés après génération ; une génération interrompue n'est pas enregistrée comme réponse complète.
- Les analyses de fichiers conservent leur flux JSON existant ; seule la conversation texte utilise le nouveau streaming.
- Les en-têtes anti-buffering et un délai d'attente adapté sont configurés pour le flux.
