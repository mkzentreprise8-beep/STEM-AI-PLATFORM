# STEM 0.10.18 — Phase 10.1 : Fondations éducatives

## Objectif
Poser une base éducative isolée et sécurisée, sans modifier les fonctions existantes de STEM 0.10.17 et sans créer de comptes distincts pour les enseignants.

## Ajouts
- Module `backend/education/` séparé du moteur général.
- Migration `education_10_1_0` avec registre de versions.
- Profil enseignant rattaché à `users.id` ; aucune exigence de numéro WhatsApp supplémentaire.
- Langues initiales configurables : français (`fr`), lingala (`ln`) et swahili (`sw`).
- Registre d'établissements créé et visible uniquement par le compte propriétaire.
- Classes liées à l'enseignant et, facultativement, à un établissement lui appartenant.
- API authentifiée sous `/app/education` : état du module, profil enseignant, établissements et classes.
- Migration réversible : `upgrade(db)` et `downgrade(db)` dans `backend/education/education_database.py`.
- Tests automatisés couvrant l'idempotence, le lien au compte existant, l'isolation par propriétaire et le retour arrière.

## Sécurité et limites
- Toutes les routes éducatives exigent une session Bearer valide.
- Un enseignant ne peut pas rattacher une classe à l'établissement d'un autre compte.
- Aucun dossier élève, note, bulletin, contenu de programme officiel ou certificat scolaire n'est créé dans cette phase.
- Aucun contenu curriculaire congolais n'est inventé ou présenté comme validé.
- La migration inverse supprime les données des seules tables éducatives créées en 10.1 ; sauvegarde recommandée avant exécution.

## Vérifications locales
- Tests Phase 10.1 : 4/4 réussis.
- Compilation syntaxique de tous les fichiers Python : réussie.
- Tests PostgreSQL/Render et appels Gemini réel : non exécutés, donc non déclarés validés.
