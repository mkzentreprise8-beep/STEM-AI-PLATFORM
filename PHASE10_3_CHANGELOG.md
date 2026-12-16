# STEM 0.10.18 — Phase 10.3 : Préparation des cours

## Ajouts
- Création et consultation de fiches de leçon depuis l’espace enseignant.
- Champs : titre, matière, niveau, langue, classe facultative, durée, objectifs, contenu, matériel et état (brouillon/prête).
- Stockage associé au compte enseignant connecté ; rattachement à une classe uniquement si elle appartient à cet enseignant.
- Routes API authentifiées `/app/education/lessons` et relais web `/web/education/lessons`.
- Migration additive `education_10_3_0`, sans suppression ni modification des données existantes.

## Limites
- Pas encore de génération automatique de leçon par IA, d’export PDF, d’évaluation ou de diffusion aux élèves.
- Le statut « prête » signifie que l’enseignant l’a marquée comme prête ; il ne constitue pas une validation officielle du programme.
- Déploiement Render et PostgreSQL hébergé à vérifier après sauvegarde.
