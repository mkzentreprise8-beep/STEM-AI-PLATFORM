
# STEM AI PLATFORM

**Votre intelligence artificielle personnelle.**

STEM AI est une plateforme d'intelligence artificielle développée par **MKZ ENTREPRISE**. Elle vise à proposer un assistant intelligent accessible depuis le Web et, progressivement, depuis plusieurs plateformes connectées à un backend central.

---

## 1. Architecture du projet

```text
STEM-IA-PLATFORM/
├── app.py
├── requirements.txt
├── README.md
│
├── backend/
│   ├── __init__.py
│   ├── stem_api.py
│   ├── stem_brain.py
│   └── stem_database.py
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── description.html
│   └── discover.html
│
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── app.js
```

**Important :** `discover.html` est préparé, mais son intégration effective dans `app.py` reste à réaliser.

---

## 2. Composants principaux

### STEM BRAIN
Cerveau central de STEM AI.

Responsabilités :
- Traitement des demandes.
- Génération des réponses IA.
- Gestion du contexte conversationnel.
- Gestion des abonnements et des quotas.
- Gestion des mémoires.
- Coordination avec la base de données.

Version de référence : `2.5.1`

### STEM DATABASE
Système de stockage des données.

Responsabilités :
- Comptes utilisateurs.
- Conversations et messages.
- Mémoires.
- Abonnements.
- Utilisation et quotas.
- Paiements.
- Sessions d'authentification.

Version de référence : `2.4.0`

### STEM API
Interface centrale permettant aux applications de communiquer avec STEM BRAIN et STEM DATABASE.

Responsabilités :
- Authentification.
- Inscription.
- Gestion des profils.
- Conversations.
- Abonnements.
- Mémoires.
- Historique.
- Administration.

Version de référence : `1.7.0`

### Web Platform
Interface destinée aux utilisateurs.

Technologies :
- HTML
- CSS
- JavaScript
- FastAPI
- Jinja2

Version de référence de `app.py` : `0.10.1`

---

## 3. Fonctionnalités

Fonctionnalités prévues ou développées :

- Interface conversationnelle.
- Création de compte.
- Connexion utilisateur.
- Authentification par session et JWT côté API.
- Gestion des profils.
- Historique des conversations.
- Gestion des mémoires.
- Gestion des abonnements.
- Gestion des quotas.
- Gestion des paiements.
- Interface d'administration côté API.
- Reconnaissance vocale côté navigateur.
- Analyse multimodale des images, photos, captures d’écran, PDF, TXT, CSV, messages audio et vidéos compatibles.
- Reconnaissance descriptive des objets et scènes, extraction de texte visible (OCR), transcription audio et compréhension du contenu vidéo via Gemini.
- Limite d’envoi : 15 Mo par fichier.
- Espace Discover : page préparée, intégration serveur en attente.
- Intégration WhatsApp : évolution prévue.
- Intégration d'autres plateformes : évolution prévue.

Les fonctionnalités doivent être vérifiées individuellement avant d'être annoncées comme opérationnelles en production.

---

## 4. Abonnements

| Offre | Prix | Durée |
|---|---:|---:|
| FREE | Gratuit | Permanent |
| PLUS | 1,99 $ | 7 jours |
| PLUS | 7,99 $ | 14 jours |
| PREMIUM | 25 $ | 30 jours |
| PRO | 35 $ | 30 jours |

### Quotas de référence

| Offre | Quota |
|---|---:|
| FREE | 50 |
| PLUS | 500 |
| PREMIUM | 2 000 |
| PRO | Illimité pendant la période |

Les quotas et les paiements doivent être vérifiés avec la configuration effective du backend.

---

## 5. Technologies utilisées

- Python
- FastAPI
- Uvicorn
- Jinja2
- Google GenAI / Gemini
- SQLite
- PostgreSQL
- Psycopg
- HTML5
- CSS3
- JavaScript

---

## 6. Prérequis

- Python 3.10 ou version ultérieure.
- pip.
- Les fichiers du projet.
- Une clé API Gemini.
- Une base de données configurée.
- Les variables d'environnement nécessaires.

---

## 7. Installation locale

Depuis le dossier racine :

```bash
python -m venv .venv
```

Active l'environnement virtuel.

Installe les dépendances :

```bash
pip install -r requirements.txt
```

Lance la plateforme Web :

```bash
uvicorn app:app --host 0.0.0.0 --port 8000
```

Accède ensuite à :

```text
http://127.0.0.1:8000/platform
```

---

## 8. Configuration des variables d'environnement

Ne place jamais les clés privées directement dans le code source.

### Plateforme Web

Variables attendues :

```text
STEM_API_URL
STEM_API_KEY
SESSION_SECRET
```

### STEM API

Variables attendues :

```text
JWT_SECRET_KEY
STEM_API_KEY
STEM_ADMIN_KEY
GEMINI_API_KEY
DATABASE_URL
```

Les valeurs doivent être configurées dans l'environnement d'exécution.

Ne partage jamais ces secrets publiquement.

---

## 9. Déploiement sur Render

### Build command

```bash
pip install -r requirements.txt
```

### Start command

```bash
uvicorn app:app --host 0.0.0.0 --port $PORT
```

La plateforme Web et l'API centrale peuvent être déployées comme deux services distincts.

Les URL et les clés doivent correspondre entre les deux services.

La base PostgreSQL doit être correctement configurée si elle est utilisée en production.

---

## 10. Routes Web

| Route | Fonction |
|---|---|
| `/` | Page d'accueil ou redirection selon app.py |
| `/login` | Connexion |
| `/register` | Inscription |
| `/logout` | Déconnexion |
| `/platform` | Interface principale |
| `/web/chat` | Communication Web avec STEM AI |
| `/platform/info` | Informations de la plateforme |
| `/discover` | Découverte, intégration à finaliser |
| `/description` | Présentation de STEM AI |

## 11. Routes API

Principales routes de référence :

| Route | Fonction |
|---|---|
| `/auth/register` | Inscription API |
| `/auth/login` | Authentification |
| `/auth/me` | Utilisateur connecté |
| `/auth/logout` | Déconnexion API |
| `/app/chat` | Conversation |
| `/app/profile` | Profil |
| `/app/subscription` | Abonnement |
| `/app/usage` | Utilisation |
| `/app/history` | Historique |
| `/app/memory` | Mémoires |
| `/system/info` | Informations système |
| `/plans` | Offres disponibles |

Consulter `backend/stem_api.py` pour la liste exacte des routes et leurs méthodes HTTP.

---

## 12. Sécurité

Principes à respecter :

- Ne jamais exposer les clés API dans le frontend.
- Utiliser HTTPS en production.
- Conserver les secrets dans les variables d'environnement.
- Protéger les routes privées.
- Vérifier les données reçues côté serveur.
- Utiliser des mots de passe hachés.
- Contrôler les sessions et les jetons d'authentification.
- Ne pas exposer les informations personnelles du créateur.

L'identité publique du créateur est exclusivement :

**MKZ ENTREPRISE**

---

## 13. Points restant à vérifier

Avant la mise en production :

- Vérifier la communication entre Web Platform et STEM API.
- Vérifier STEM BRAIN et Gemini.
- Vérifier SQLite et PostgreSQL.
- Tester inscription, connexion et déconnexion.
- Tester les sessions et leur expiration.
- Tester les abonnements et les quotas.
- Tester les mémoires et l'historique.
- Vérifier les erreurs et les journaux.
- Intégrer et tester Discover.
- Développer l'envoi réel de fichiers.
- Vérifier les déploiements Render.
- Tester la sécurité des routes.

---

## 14. Versions de référence

| Composant | Version |
|---|---|
| STEM BRAIN | 2.4.2 |
| STEM DATABASE | 2.4.0 |
| STEM API | 1.5.0 |
| Web Platform / app.py | 0.7.1 |
| requirements.txt | 1.1.0 |
| Frontend JavaScript | 2.1.1 |
| Interface CSS | 3.1.0 |
| templates/index.html | 1.1.0 |
| templates/login.html | 1.1.0 |
| templates/register.html | 1.1.0 |
| templates/description.html | 1.1.0 |
| Discover | 1.0.0 - intégration en attente |

Ces versions sont les références de travail et ne constituent pas une certification de tests d'intégration.

---

## 15. Statut du projet

**STEM AI est en développement.**

L'objectif est de construire une plateforme IA indépendante, évolutive et accessible sur plusieurs canaux, reposant sur un cerveau central et une gestion unifiée des utilisateurs.

---

**STEM AI PLATFORM**

Développé par **MKZ ENTREPRISE**.

## STEM AI 0.8.0 — STEM Academy et interface conversationnelle

Cette mise à jour ajoute une première formation guidée « Les fondamentaux de
l'intelligence artificielle » (3 leçons et une évaluation finale), un certificat
imprimable après réussite de toutes les questions, une présentation de chat sans
étiquettes de rôle répétitives, un indicateur animé de génération et un stockage
local des conversations/progressions isolé par identifiant de compte.

**Limite importante du certificat 0.8.0 :** la progression et le certificat sont
actuellement enregistrés dans le navigateur de l'utilisateur. Le numéro de
certificat n'est pas encore vérifiable dans une base centrale et le certificat
n'est donc pas une preuve institutionnelle infalsifiable. Pour une délivrance
officielle vérifiable depuis plusieurs appareils, il faudra ajouter l'enregistrement
central côté API/DB et une page publique de vérification.

Le serveur utilise maintenant automatiquement `frontend/templates` et
`frontend/static` lorsque les dossiers racine historiques ne contiennent pas
les ressources attendues. Les bases SQLite de production ne sont pas incluses
et ne doivent pas être remplacées pendant le déploiement.


## Version 0.9.0 — Fichiers, images et voix

- Identité publique du créateur limitée à MKZ ENTREPRISE, avec réponse déterministe aux questions sur le créateur.
- Import d'images, prise de photo depuis les appareils compatibles, analyse de PDF/TXT/CSV et analyse d'enregistrements audio.
- Enregistrement vocal via MediaRecorder avec réduction de bruit/écho lorsque le navigateur le permet ; transcription et analyse réalisées par le cerveau Gemini.
- Les fichiers sont transmis temporairement au serveur, avec authentification, liste de formats autorisés et limite de 15 Mo ; ils ne sont pas conservés comme fichiers téléchargeables.
- Les conversations et résultats d'analyse restent liés au compte authentifié via le cerveau central.

Formats pris en charge : JPEG, PNG, WEBP, GIF, PDF, TXT, CSV et audio WEBM/OGG/MP4/MP3/WAV. Les formats DOCX/XLSX/PPTX ne sont pas encore activés dans cette version.


## Version 0.10.0 — voix et présentation

- Mise en forme sécurisée des réponses STEM (titres, paragraphes, listes et blocs de code).
- Lecture vocale des réponses via la synthèse vocale du navigateur.
- Sélecteur de langue de conversation (langues et locales disponibles selon le navigateur/appareil).
- Mode Live vocal avec reconnaissance vocale et réponses parlées, en alternance.
- Enregistrement de messages vocaux transmis à la route d'analyse audio existante `/web/analyze`.

Limites : les voix, accents et langues réellement disponibles dépendent du navigateur et du système. Le Mode Live de cette version est une conversation vocale en alternance (reconnaissance puis réponse TTS), pas un flux audio bidirectionnel temps réel de type WebRTC. La transcription des notes vocales dépend du fournisseur d'analyse audio déjà configuré côté serveur.
