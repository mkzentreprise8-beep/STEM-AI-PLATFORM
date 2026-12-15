# STEM 0.10.17 — PHASE 7 CHANGELOG

## STEM KNOWLEDGE ENGINE

- Ajout d’une base documentaire multidomaine avec domaine, titre, contenu, source, URL, date de publication, date de vérification et indice de confiance.
- Ajout d’une recherche locale par termes dans les connaissances publiées.
- Ajout d’API authentifiées pour rechercher les connaissances et d’API administrateur pour publier, consulter et archiver les entrées.
- Ajout du contexte documentaire à la construction du prompt STEM.
- Ajout de règles de réponse : provenance, citation du titre/source, distinction faits/hypothèses et signalement de l’incertitude.
- Déduplication des entrées par empreinte SHA-256 ; archivage non destructif.

## Limites explicites

- La Phase 7 ne met pas en place un robot d’exploration Internet ni un réentraînement autonome du modèle. Les sources doivent être ajoutées et vérifiées par un administrateur.
- La recherche `/app/knowledge/search` interroge uniquement la base documentaire STEM ; elle ne constitue pas une recherche Web en direct.
- Les migrations et tests locaux doivent être validés avant déploiement. Le comportement PostgreSQL/Render doit être testé sur l’environnement de préproduction avant mise en production.

## Complément d’intégration — console web

- Ajout de l’onglet « Base de connaissances » dans la console administrateur.
- Ajout du formulaire de publication avec domaine, titre, source, URL, date, contenu et indice de confiance.
- Ajout de la liste des entrées et de l’archivage non destructif depuis la console.
- Ajout des routes proxy web protégées par la session utilisateur ; les autorisations administrateur restent vérifiées par l’API centrale.
- Ajout des événements `knowledge.published` et `knowledge.archived` au journal d’audit administrateur.
- Le contenu documentaire reste traité comme une donnée non fiable dans le prompt du modèle ; il ne peut pas remplacer les instructions système.

## Tests locaux complémentaires

- Compilation Python des modules modifiés : réussie.
- Vérification syntaxique JavaScript de la console : réussie.
- Test SQLite isolé : création, insertion, recherche et archivage réussis.
- Import réel de l’API non validé dans cet environnement, car la dépendance `google-genai` n’y est pas installée.
- PostgreSQL/Render et parcours navigateur complet restent à tester en préproduction.
