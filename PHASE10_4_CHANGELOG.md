# STEM 0.10.18 — Phase 10.4 : accès à l’espace enseignant

## Correction
- Ajout du lien « Espace enseignant » dans la barre latérale de `frontend/templates/index.html`.
- Le lien ouvre la route web existante `/teacher`.
- La protection de session déjà présente sur `/teacher` est conservée : les visiteurs non connectés sont redirigés vers la page de connexion.

## Périmètre
- Modification limitée à la navigation et à la documentation.
- Aucun changement apporté aux API, aux données, à l’authentification ou aux fonctions existantes.

## Vérification
- Vérifier que `index.html` contient le lien `teacherSpaceLink` et que sa destination est `/teacher`.
- Tester dans STEM après déploiement avec un compte connecté.
