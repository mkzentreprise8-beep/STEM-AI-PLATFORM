# STEM 0.10.18 — Phase 10.2 : Espace enseignant

## Objectif
Rendre les fondations éducatives de Phase 10.1 accessibles depuis l'interface web/mobile, sans créer de comptes séparés et sans modifier les fonctions existantes de STEM.

## Ajouts
- Page authentifiée `/teacher`, adaptée aux écrans mobiles.
- Consultation et modification du profil enseignant (français, lingala, swahili).
- Création et consultation des établissements appartenant au compte connecté.
- Création et consultation des classes appartenant à l'enseignant connecté.
- Relais web sous `/web/education/*` vers l'API centrale `/app/education/*`.
- Le relais transmet le jeton de session existant et la clé API reste côté serveur.
- Les réponses et codes HTTP de l'API centrale sont conservés par le relais web.
- Les champs affichés dans les listes sont insérés comme texte, pas comme HTML, afin d'éviter l'interprétation de contenu fourni par l'utilisateur.

## Limites fonctionnelles
- Cette phase ne crée pas encore les leçons, exercices, évaluations, notes, dossiers élèves ou bulletins.
- Aucun accès personnel au téléphone n'est demandé aux élèves ; l'interface est destinée à l'enseignant.
- Le fonctionnement hors ligne complet, la synchronisation, l'impression PDF et l'intégration de programmes officiels ne sont pas inclus.
- Les contenus curriculaires ne sont pas inventés ni présentés comme validés par le ministère.

## Vérifications locales
- Compilation Python : réussie.
- Tests Phase 10.1 : 5/5 réussis.
- Tests Phase 10.2 : ajoutés pour l'enregistrement des routes, le refus sans session et le relais authentifié.
- Render, PostgreSQL hébergé et appels réels entre les deux services : non testés.
