# STEM 0.10.17 — PHASE 8: ADVANCED REASONING ENGINE

## Objectif
Améliorer la qualité du raisonnement et de la résolution de problèmes en ajoutant une couche de directives structurées au cerveau central, tout en conservant le modèle IA existant et les fonctionnalités des Phases 1 à 7.

## Modifications
- Nouveau module isolé `backend/stem_reasoning.py`.
- Classification indicative et non contraignante des demandes : mathématiques, sciences, programmation, décision, diagnostic technique, apprentissage ou général.
- Détection prudente des demandes nécessitant plusieurs étapes.
- Directives adaptatives : clarification des données, séparation faits/hypothèses, vérification logique, contrôle des unités et ordres de grandeur, gestion de l'incertitude.
- Pour les calculs et sciences : données, formule, conversions, calcul utile et contrôle du résultat.
- Pour le diagnostic technique : distinction symptôme/cause, étapes réversibles et interdiction de prétendre avoir exécuté une action non confirmée.
- Pour les décisions : comparaison explicite des critères, coûts, bénéfices, risques et inconnues.
- Pour l'apprentissage : explications progressives et vérification de compréhension.
- Intégration des directives dans la construction du prompt du cerveau central.

## Sécurité et limites
- Le module guide la réponse du modèle; il ne constitue pas un nouveau modèle entraîné et ne garantit pas l'exactitude absolue.
- Aucun réentraînement autonome, collecte supplémentaire de données personnelles ou changement de quota n'est introduit.
- Le raisonnement interne détaillé n'est pas demandé ni exposé : STEM fournit une justification concise et vérifiable.
- Aucune table de base de données, route API, interface d'administration, paiement ou authentification n'est modifiée.
- Les fonctionnalités des Phases 1 à 7 restent présentes.

## Vérifications locales
Les vérifications de syntaxe et les tests unitaires du classificateur/directives doivent réussir avant déploiement. Le fonctionnement Gemini réel, PostgreSQL et Render doit encore être validé en environnement de préproduction.
