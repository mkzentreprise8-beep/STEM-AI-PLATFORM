# STEM 0.10.18 — Phase 10.6 : Assistant pédagogique enseignant

## Objectif
Ajouter, dans `/teacher`, un espace de travail pédagogique après la création des classes et des leçons. L'enseignant peut parcourir ses matières, sélectionner un cours, demander des suggestions et discuter avec STEM au sujet de sa préparation pédagogique.

## Fonctionnalités
- Regroupement des matières à partir des leçons enregistrées par l'enseignant.
- Sélection d'un cours et transmission de son contenu, de ses objectifs, de son niveau, de sa durée et de son matériel à l'assistant.
- Suggestions pédagogiques ciblées : objectifs observables, exemples contextualisés, activités sans téléphone pour les élèves, différenciation et évaluation formative.
- Discussion avec STEM depuis l'espace enseignant, avec historique de session côté interface.
- Route authentifiée `/app/education/advisor` et relais Web `/web/education/advisor`.
- Vérification que le cours demandé appartient bien à l'enseignant connecté.
- Rappel explicite que les suggestions doivent être vérifiées et que l'enseignant garde la décision pédagogique finale.

## Corrections complémentaires
- Correction du conflit d'identifiants HTML entre le champ d'état de la leçon et le message de statut d'enregistrement.
- Correction de la reconstruction de la liste des classes : le chargement des leçons ne vide plus le sélecteur de classe.
- Conservation des correctifs Phase 10.5 : imports racine pour Render, dossier `education/` à la racine, copies `backend/` synchronisées et récupération du chat préservée.

## Limites et validation
- Les suggestions sont générées par le cerveau STEM existant ; elles ne certifient pas automatiquement la conformité à un programme officiel.
- Le contenu pédagogique doit être vérifié par l'enseignant et confronté aux documents officiels applicables.
- Les tests automatisés existants passent ; un test de démarrage complet avec les dépendances de production et les variables Render reste nécessaire.
