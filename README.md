
# STEM

**Smart Technology, Evolving Mind — L’intelligence qui évolue avec vous.**

STEM est une plateforme d'intelligence artificielle développée par **MKZ ENTREPRISE**. Elle vise à proposer un assistant intelligent accessible depuis le Web et, progressivement, depuis plusieurs plateformes connectées à un backend central.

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
Cerveau central de STEM.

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

Version de référence : `2.4.1`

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

Version de référence : `1.7.3`

### Web Platform
Interface destinée aux utilisateurs.

Technologies :
- HTML
- CSS
- JavaScript
- FastAPI
- Jinja2

Version de référence de `app.py` : `0.10.7`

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
STEM_ADMIN_EMAIL
ADMIN_WHATSAPP_ID
GEMINI_API_KEY
DATABASE_URL
```

`STEM_ADMIN_EMAIL` doit être l'adresse exacte du compte propriétaire STEM.
`ADMIN_WHATSAPP_ID` est le numéro autorisé pour la connexion administrateur
(par défaut : `0981588571`). `STEM_ADMIN_KEY` est le code API privé demandé
sur `/admin/login`. Ne jamais intégrer cette clé dans le code frontend.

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
| `/web/chat` | Communication Web avec STEM |
| `/platform/info` | Informations de la plateforme |
| `/discover` | Découverte, intégration à finaliser |
| `/description` | Présentation de STEM |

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
| STEM BRAIN | 2.5.5 |
| STEM DATABASE | 2.4.1 |
| STEM API | 1.7.3 |
| Web Platform / app.py | 0.10.9 |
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

**STEM est en développement.**

L'objectif est de construire une plateforme IA indépendante, évolutive et accessible sur plusieurs canaux, reposant sur un cerveau central et une gestion unifiée des utilisateurs.

---

**STEM PLATFORM**

Développé par **MKZ ENTREPRISE**.

## STEM 0.8.0 — STEM Academy et interface conversationnelle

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


## Version 0.10.3 — voix et paramètres
- Paramètres locaux : langue de conversation, personnalité et vitesse de synthèse vocale.
- Sélecteur de langue déplacé dans les paramètres.
- Mode Live : délais de reprise de l'écoute réduits. La reconnaissance et la synthèse restent dépendantes du navigateur et ne constituent pas un streaming audio bidirectionnel natif.
- Détection MIME de secours à partir de l'extension lorsque le navigateur Android ne renseigne pas correctement le type du fichier.
- Diagnostics multimédias plus explicites côté analyse Gemini.


## Version 0.10.3 — Identité et expérience vocale

- Identité de marque STEM : Smart Technology, Evolving Mind.
- Signature : « L’intelligence qui évolue avec vous. »
- Identité publique du créateur : MKZ ENTREPRISE uniquement ; aucune identité personnelle ne doit être exposée.
- Mode Live déplacé dans les paramètres.
- Nouveau raccourci vocal dans la barre de saisie pour lancer une conversation audio.
- Langue, personnalité et vitesse vocale restent configurables dans les paramètres.


## Version 0.10.6 — compréhension des fichiers et affichage des pièces jointes

- Correction du traitement des types MIME lorsque le navigateur Android ne fournit pas le type du fichier.
- Analyse des images, PDF (y compris transmission native des PDF scannés), TXT, Markdown, JSON et CSV.
- Extraction du texte des documents DOCX, XLSX et PPTX avant analyse par le modèle.
- Aperçu miniature des images sélectionnées et cartes de pièces jointes plus propres dans les messages.
- Métadonnées des pièces jointes conservées dans l'historique local ; le contenu binaire des fichiers n'est pas archivé.
- Limite de téléversement conservée à 15 Mo.

Dépendances ajoutées : `pypdf`, `python-docx`, `openpyxl` et `python-pptx`. Le déploiement doit réinstaller `requirements.txt`.


## Version 0.10.7 — voix, sessions et historique

- La barre de composition conserve un seul bouton micro pour enregistrer un message vocal ; le bouton Live utilise une icône de forme d'onde plus discrète et le haut-parleur de lecture a été retiré de cette barre.
- La transcription de secours par reconnaissance vocale est envoyée automatiquement à la fin de la dictée.
- La discussion active est sauvegardée avant l'ouverture d'une nouvelle conversation. À chaque chargement de la plateforme, l'écran reste vierge et les discussions précédentes restent dans l'historique local du compte.
- La session web conserve le jeton d'accès dans le cookie de session signé, HttpOnly et sécurisé en HTTPS, plutôt que dans un dictionnaire en mémoire qui disparaît au redémarrage du serveur.
- Le jeton API peut durer jusqu'à 30 jours. La variable `JWT_LIFETIME_SECONDS` accepte au maximum `2592000` secondes (30 jours).

Après déploiement, chaque utilisateur devra se connecter une fois pour établir le nouveau cookie persistant. Une déconnexion volontaire, la révocation du jeton ou son expiration demandera une nouvelle connexion.


## Version 0.10.9 — assistant multidisciplinaire

- Le cerveau central adopte une consigne généraliste : STEM ne doit plus être
  présenté ni orienté comme un assistant réservé à la programmation.
- Domaines explicitement couverts : éducation, sciences, histoire, géographie,
  technologie, entrepreneuriat, gestion, finance générale, langues, communication,
  santé générale, droit général, administration, ingénierie, agriculture, arts,
  carrière et vie quotidienne.
- Les réponses à enjeu médical, juridique ou financier doivent rester prudentes,
  distinguer l'information générale d'un avis professionnel et signaler les limites.
- L'interface d'accueil présente STEM comme un assistant multidisciplinaire.

### STEM Academy et statut des certificats

La version de base contient une formation introductive à l'IA et un certificat
imprimable après réussite du questionnaire. Dans cette version, la progression
et le numéro du certificat restent enregistrés dans le navigateur de l'apprenant.
Le certificat est une attestation interne locale : il n'est pas encore enregistré
dans la base centrale et son authenticité ne peut pas encore être vérifiée
publiquement par QR code ou depuis un autre appareil.

La prochaine étape Academy doit ajouter :
- un catalogue de formations par domaine et niveau ;
- des évaluations et seuils de réussite propres à chaque formation ;
- l'enregistrement central des certificats dans PostgreSQL/SQLite ;
- un identifiant unique vérifiable et une page publique de vérification ;
- un QR code pointant vers cette page ;
- une distinction explicite entre attestation STEM et certification délivrée
  avec un organisme partenaire.

Aucune certification institutionnelle ou accréditation externe ne doit être
revendiquée avant la conclusion et la vérification d'un partenariat réel.

**Version de travail : 0.10.9 — évolution multidisciplinaire initiale.**


### Registre central des attestations — version 0.10.9

La réussite de la formation IA est maintenant enregistrée dans la base centrale
de STEM API. Le serveur vérifie les réponses de l'évaluation, attribue une
référence `STEM-AAAA-XXXXXXXXXXXX` et expose une route publique de vérification :
`/certificates/verify/{reference}`. La page Web `/certificates/verify/{reference}`
affiche les informations de validation. Un même compte ne reçoit qu'une seule
référence par formation.

Le certificat reste une **attestation interne de réussite STEM Academy**.
La vérification prouve qu'il figure dans le registre STEM ; elle ne lui confère
pas une reconnaissance universitaire, étatique ou professionnelle externe.
Un QR code est généré pour chaque certificat et pointe vers sa page de vérification publique.


### Déploiement 0.10.9 — deux services

Cette mise à jour du registre de certificats nécessite que **la Web Platform et
la STEM API centrale** exécutent toutes les deux le code 0.10.9/1.7.3 fourni
dans cette archive :

- Service Web : commande de démarrage `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Service API centrale : depuis la racine du projet,
  `uvicorn backend.stem_api:app --host 0.0.0.0 --port $PORT`

Le service API doit conserver ses variables `GEMINI_API_KEY`, `STEM_API_KEY`,
`JWT_SECRET_KEY` et `DATABASE_URL`. Le service Web doit conserver `STEM_API_URL`,
`STEM_API_KEY` et `SESSION_SECRET`. La table `academy_certificates` est créée
automatiquement au démarrage de la base ; ne supprime pas la base de production.

Si seul le service Web est mis à jour, l'émission et la vérification centrale
des certificats ne fonctionneront pas tant que l'API centrale n'aura pas été
mise à jour elle aussi.


## Correctif 0.10.9 — traitement audio et pièces jointes

- Délai navigateur dédié aux fichiers porté à 260 secondes, distinct du délai des messages texte.
- Délai de transfert plateforme/API porté à 240 secondes.
- Appel Gemini synchrone exécuté dans un thread côté API pour ne pas bloquer la boucle événementielle FastAPI.
- Journaux ajoutés aux étapes de réception, d'envoi au modèle et de retour d'analyse (sans enregistrer le contenu audio).
- Les erreurs de requête sont maintenant affichées dans la conversation et la pièce jointe reste disponible pour une nouvelle tentative.

Ce correctif améliore le chemin de traitement et le diagnostic ; un essai sur Render avec un véritable enregistrement reste nécessaire pour confirmer le fonctionnement de bout en bout.


## Version 0.10.10 — dictée vocale convertie en texte

- Pendant l'enregistrement au microphone, le navigateur tente une reconnaissance vocale continue selon la langue sélectionnée.
- Le texte reconnu est affiché dans le champ de message puis envoyé au chat comme un message texte normal, sans joindre le fichier audio.
- Si l'API de reconnaissance vocale du navigateur n'est pas disponible ou ne reconnaît aucune parole, le mécanisme d'envoi audio existant reste disponible comme solution de repli.
- Le bouton microphone conserve son apparence et son fonctionnement d'enregistrement/arrêt.
- Cette fonction dépend de la prise en charge de Web Speech API par le navigateur et de sa connexion au service de reconnaissance. Un essai réel sur Android/Chrome reste nécessaire.

**Version plateforme : 0.10.10.** Les versions BRAIN 2.5.5, API 1.7.3 et DATABASE 2.4.1 ne changent pas dans cette mise à jour.


## Version 0.10.11 — interface noire et interactions tactiles

- Fond noir profond avec une lumière diffuse discrète en arrière-plan.
- Surfaces, barre latérale et champ de saisie assombris sans perdre le contraste du texte.
- Suppression des cadres de focus au clic tactile ; indicateur de focus conservé pour la navigation au clavier.
- Le champ de saisie garde sa forme et sa bordure au focus, sans changement carré ou saut visuel.
- Suppression des transformations brusques au toucher sur les boutons principaux.
- Taille de texte mobile fixée à 16 px dans le champ pour éviter les zooms automatiques intempestifs.
- Aucun changement aux routes API, à la base de données, au traitement vocal, au mode Live ou à l'historique.

**Version plateforme : 0.10.11.** BRAIN 2.5.5, API 1.7.3 et DATABASE 2.4.1 inchangés.

Les vérifications statiques ne remplacent pas un essai sur téléphone Android et sur Render.


## Version 0.10.12 — finition de l'interface et identité publique

- Conservation du thème noir profond et des interactions tactiles fluides.
- En-tête latéral et mobile affichant uniquement « STEM », sans étoile adjacente.
- Renforcement des règles d'identité : seul MKZ ENTREPRISE peut être cité comme créateur/éditeur ; aucune identité personnelle ne doit être reprise depuis le profil, l'historique ou les mémoires.
- Détection élargie des questions sur le créateur pour renvoyer une réponse institutionnelle déterministe.
- Aucune modification volontaire des fonctionnalités de compte, historique, Academy, certificats, pièces jointes, voix, Live ou abonnements.


## Version 0.10.14 — clavier mobile et historique synchronisé

- Ajustement de la hauteur de l'application sur Android avec `visualViewport` afin que le clavier ne fasse plus disparaître la zone de conversation.
- Le champ de saisie ne reçoit plus le focus automatiquement à l'ouverture d'une nouvelle conversation, évitant l'apparition immédiate du clavier.
- Ajout d'une route web authentifiée `/web/history` qui récupère l'historique central via l'API STEM avec le jeton du compte connecté.
- Synchronisation de cet historique dans la liste locale, avec conservation des conversations locales en cas d'indisponibilité réseau.
- L'historique central de l'API actuelle est une chronologie par compte ; les conversations locales déjà séparées restent visibles sur l'appareil où elles ont été créées.
- Vérifications effectuées : compilation Python et contrôle syntaxique JavaScript. Un essai réel sur Android, deux navigateurs et Render reste nécessaire.

**Version plateforme : 0.10.14.** BRAIN 2.5.5, API 1.7.3 et DATABASE 2.4.1 inchangés.


## Version 0.10.14 — Dictée vocale texte

Le bouton microphone utilise la reconnaissance vocale du navigateur pour remplir le champ de message. Il ne crée ni fichier audio temporaire ni pièce jointe et ne déclenche aucun envoi automatique. L’utilisateur envoie le texte avec le bouton flèche. La dictée nécessite un navigateur compatible Web Speech API, une connexion sécurisée HTTPS et l’autorisation du microphone.


## Version 0.10.15 — identité protégée et spécialité multidisciplinaire

- La version 0.10.14 VOICE TO TEXT ONLY est conservée comme base : la dictée
  remplit le champ de texte et seul le bouton d'envoi transmet le message.
- Les questions sur le créateur, y compris « quel est le nom du créateur ? »,
  reçoivent une réponse déterministe : « STEM est développé par MKZ ENTREPRISE. »
- Le nom personnel du créateur ne doit jamais être repris depuis le profil,
  l'historique, les mémoires ou les messages, ni exposé aux autres utilisateurs.
- Les questions sur la spécialité de STEM reçoivent une présentation
  multidisciplinaire couvrant l'apprentissage et les principaux domaines
  d'assistance.
- STEM Academy délivre une attestation interne après réussite d'une évaluation ;
  l'attestation enregistrée dans le registre STEM possède une référence et une
  page de vérification. Elle ne vaut pas diplôme d'État ni accréditation externe.
- Le texte public de présentation affiche STEM (sans « AI ») et décrit son
  caractère multifonctionnel et multidisciplinaire.

**Version plateforme : 0.10.17.** BRAIN 2.5.6 ; API 1.7.3 et DATABASE 2.4.1
conservées. Cette mise à jour ne modifie pas les fonctions de dictée, Live,
comptes, historique, pièces jointes ou abonnements.

---

## Mise à jour STEM 0.10.15 — Abonnement dans les paramètres

La section **Paramètres → Abonnement** permet désormais :
- de consulter la formule active, l'utilisation quotidienne, le quota restant et l'expiration ;
- de choisir une formule pour acheter un abonnement ;
- de sélectionner une formule supérieure à la formule actuelle ;
- d'envoyer une demande de paiement liée au compte connecté.

Les demandes de paiement sont enregistrées en attente et nécessitent une validation administrative. Aucun fournisseur de paiement automatique (Mobile Money, carte bancaire ou autre) n'est connecté dans cette version : l'envoi du formulaire ne débite pas l'utilisateur et n'active pas automatiquement son abonnement.


## Administration sécurisée — version 0.10.17

- Définir `STEM_ADMIN_EMAIL` dans le service Render `stem-ai` avec l'adresse exacte du compte propriétaire STEM.
- Définir `ADMIN_WHATSAPP_ID` dans ce même service (par défaut `0981588571`) et conserver `STEM_ADMIN_KEY` comme code API privé.
- Le compte correspondant à `STEM_ADMIN_EMAIL` doit exister et être actif dans STEM.
- Ouvrir `/admin/login`, saisir le numéro administrateur et la valeur de `STEM_ADMIN_KEY`. La validation est effectuée par l'API centrale; la clé n'est pas conservée dans la session web.
- Après validation, le tableau de bord `/admin` permet de rechercher les comptes, modifier les e-mails et noms, suspendre/réactiver, gérer les abonnements, réinitialiser un mot de passe et révoquer les sessions.
- Les mots de passe ne sont jamais lisibles ni récupérables : seuls leurs hash PBKDF2 sont stockés. Une réinitialisation invalide les sessions actives.
- Garder `STEM_ADMIN_EMAIL`, `JWT_SECRET_KEY`, `STEM_API_KEY` et `SESSION_SECRET` dans les variables d'environnement Render, jamais dans GitHub.
- L'API d'administration exige un JWT valide dont le rôle `admin` est vérifié côté serveur.

## Console administrateur — extension du tableau de bord 0.10.17

La console `/admin` a été organisée autour des sections Vue d'ensemble,
Utilisateurs, Abonnements, Paiements, Intelligence STEM, Vision ordinateur,
Statistiques, Historique et Paramètres.

Fonctions reliées aux API disponibles dans cette archive :
- statistiques de comptes et répartition FREE / PLUS / PREMIUM / PRO ;
- recherche, modification du nom et de l'adresse e-mail, suspension et
  réactivation des comptes ;
- changement de formule et durée autorisée ;
- réinitialisation du mot de passe et révocation des sessions ;
- consultation des paiements et transmission d'une validation des paiements
  en attente depuis une session administrateur JWT.

Limites explicites de cette version : les sections Intelligence STEM, Vision
ordinateur et Historique administratif affichent leur indisponibilité, car
aucune API d'administration dédiée à ces données n'est fournie par le backend
0.10.17. Elles ne présentent donc pas de données simulées.

Pour les paiements, la validation administrative déclenche le traitement
existant du backend. Elle ne constitue pas une intégration automatique avec
M-Pesa, Airtel Money, Orange Money ou Mastercard. Le résultat doit être
contrôlé dans la plateforme après validation.

## Complément STEM 0.10.17 — Administration Phase 1

Cette évolution conserve la base 0.10.17 et ajoute :
- Un journal administratif persistant dans PostgreSQL/SQLite pour les modifications de comptes, réinitialisations de mots de passe, révocations de sessions et demandes de validation de paiements effectuées après cette mise à jour.
- Une consultation du journal depuis la console d'administration.
- Des indicateurs réels d'activité du moteur basés sur les messages enregistrés (volumes aujourd'hui, sur 7 jours et cumul).
- Des indicateurs de plateforme (conversations, sessions non révoquées et paiements par statut).
- Une liste des abonnements existants avec formule, statut, devise, date d'expiration et consommation du jour.

Limites conservées explicitement :
- Les actions antérieures à l'installation du journal ne sont pas reconstituables.
- La rubrique Vision ordinateur attend encore une télémétrie dédiée aux traitements multimodaux ; aucun volume d'analyse fictif n'est affiché.
- Les paramètres de sécurité restent consultatifs : les secrets continuent d'être gérés dans les variables d'environnement Render.
- Les indicateurs IA mesurent les messages enregistrés, pas la qualité des réponses, la latence ni le coût fournisseur.


## Complément STEM 0.10.17 — Administration Phase 2

- Ajout d’une télémétrie multimodale agrégée pour les images, documents, fichiers audio et vidéos.
- Les événements stockent uniquement le type média, le type MIME, l’état technique, la taille, la durée et la date ; aucun nom de fichier, contenu de fichier, identifiant ou adresse e-mail utilisateur n’est ajouté à cette table.
- Nouvel indicateur administrateur `/admin/vision/metrics`, relayé par `/web/admin/vision/metrics`.
- Les statistiques démarrent à l’activation de cette version et ne reconstituent pas l’activité passée. Les réponses textuelles d’erreur produites normalement par le modèle peuvent rester comptées comme requêtes terminées.

## STEM 0.10.17 — Administration Phase 3

Cette phase ajoute une gestion plus complète et traçable des paramètres et des abonnements :

- Paramètre administrateur persistant `registration_enabled` pour autoriser ou suspendre les nouvelles inscriptions. Les comptes existants ne sont pas bloqués.
- Consultation de l'état de configuration (présence des clés API, clé admin et URL de base) sans exposer les valeurs secrètes.
- Liste dédiée des abonnements avec filtre FREE/PLUS/PREMIUM/PRO et pagination côté API et interface.
- Modification d'un abonnement depuis la page Abonnements, avec validation du plan, de la devise et de la durée.
- Journalisation des modifications d'abonnement et du paramètre d'inscription.

Les clés `STEM_ADMIN_KEY`, `STEM_API_KEY` et les autres secrets restent gérés exclusivement dans les variables d'environnement Render. L'intégration d'un prestataire de paiement réel n'est pas incluse dans cette phase. Les routes API nécessitent une session administrateur authentifiée.


## Phase 5 — STEM Academy multidisciplinaire
- Catalogue de quatre formations débutant : IA, culture numérique, Python et cybersécurité.
- Progression locale indépendante par formation et reprise des leçons.
- Évaluations vérifiées côté serveur avec clés de réponse non exposées au navigateur.
- Certificats enregistrés dans le registre existant et vérifiables publiquement.
- Les certificats restent des attestations internes STEM, sans prétention d accréditation externe.


## STEM 0.10.17 — Phase 6 Intelligence Evolution

- Progression STEM Academy centralisée par utilisateur dans SQLite/PostgreSQL.
- Profil d'apprentissage facultatif (centres d'intérêt, niveau, objectifs) avec consentement explicite à la personnalisation.
- Retour volontaire positif/négatif sur les réponses, stocké pour mesurer la qualité.
- Indicateurs d'évolution visibles dans l'administration.
- Les retours ne réentraînent pas automatiquement le modèle : ils constituent des données d'évaluation pour une amélioration contrôlée.
- Les utilisateurs peuvent supprimer leur profil d'apprentissage ; les données de progression restent séparées.


## Phase 7 — STEM KNOWLEDGE ENGINE

La Phase 7 ajoute une base de connaissances documentées multidomaine, une recherche locale, la provenance des sources, un indice de confiance et des outils de gestion dans la console administrateur. Les entrées sont ajoutées par un administrateur et archivées sans suppression définitive. Cette fonctionnalité n’effectue pas de recherche Internet en direct et ne réentraîne pas automatiquement le modèle. Voir `PHASE7_CHANGELOG.md` pour les détails et limites de validation.

## Phase 8 — Advanced Reasoning Engine

Ajout d'une couche de directives adaptatives pour structurer la résolution de problèmes, vérifier les calculs et les unités, comparer des options, diagnostiquer les problèmes techniques et soutenir l'apprentissage. Cette couche s'appuie sur le modèle existant : elle ne constitue pas un réentraînement ni une garantie d'exactitude. Voir `PHASE8_CHANGELOG.md`.


## Phase 9 — Controlled Continuous Learning & Performance Optimization

La Phase 9 ajoute une boucle d'amélioration contrôlée : indicateurs de retours par catégorie, propositions d'amélioration, examen par un administrateur et journalisation des décisions. Une approbation ne change pas automatiquement le modèle ou les connaissances de production. Voir `PHASE9_CHANGELOG.md`.

## Phase 9 — apprentissage continu contrôlé
La console « Intelligence STEM » permet de consulter les retours qualité par domaine, de soumettre des propositions et de les approuver ou rejeter avec une note. Les actions passent par des routes proxy utilisant la session web, puis par les routes centrales protégées administrateur. Une approbation ne modifie pas le modèle et ne lance aucun réentraînement automatique.

### Affichage progressif des réponses
Les conversations texte utilisent un flux Gemini (`generate_content_stream`) relayé par des événements SSE depuis l'API centrale jusqu'au navigateur. La réponse s'affiche au fil de sa génération. Les analyses de fichiers conservent leur route dédiée et leur comportement existant.

---

## STEM 0.10.18 — Phase 10.1 (fondations éducatives)

La Phase 10.1 ajoute un socle éducatif séparé : profils enseignants liés aux comptes STEM existants, établissements et classes avec contrôle de propriété. Les routes sont authentifiées sous `/app/education`.

Routes disponibles :
- `GET /app/education/status`
- `GET /app/education/teacher-profile`
- `PUT /app/education/teacher-profile` — `preferred_language` : `fr`, `ln` ou `sw` ; `institution_name` facultatif.
- `GET /app/education/institutions`
- `POST /app/education/institutions` — `name`, `institution_type` facultatif (`school`, `training_center`, `other`), `province`, `city`.
- `GET /app/education/classes`
- `POST /app/education/classes` — `name`, `education_level` (`primary`, `secondary`, `vocational`, `other`), `language` (`fr`, `ln`, `sw`), `school_year` et `institution_id` facultatifs.

La migration est appliquée au démarrage après l'initialisation de la base existante. Pour l'annuler explicitement, importer `downgrade` depuis `backend.education.education_database` et lui passer l'instance `StemDatabase`. Cette opération supprime les tables et données éducatives de Phase 10.1 uniquement ; effectuer une sauvegarde avant toute annulation.

Les tests locaux se lancent avec `python -m unittest discover -s tests -v`. La réussite locale ne vaut pas validation de Render, PostgreSQL hébergé ou Gemini réel.

## STEM 0.10.18 — Phase 10.2 (espace enseignant)

L'interface enseignant est disponible à `/teacher` après connexion. Elle permet de gérer le profil enseignant, les établissements créés par le compte et les classes de ce compte. Les appels du navigateur passent par les routes `/web/education/*`, qui transmettent la session existante à l'API centrale `/app/education/*`.

Cette étape ne comprend pas encore les leçons, évaluations, dossiers élèves, notes, bulletins, export PDF ni le fonctionnement hors ligne complet. L'espace est conçu d'abord pour l'enseignant ; les élèves n'ont pas besoin d'un téléphone ou d'un compte personnel.


## Phase 10.3 — Préparation des cours

La Phase 10.3 ajoute la création et la consultation de fiches de leçon privées dans l’espace enseignant. Les leçons sont liées au compte enseignant et peuvent être associées à une classe appartenant à ce compte. Voir `PHASE10_3_CHANGELOG.md`.


## Phase 10.5 — Résilience du chat

La plateforme Web tente le streaming via `/app/chat/stream`. Si une ancienne API centrale renvoie HTTP 404 sur cette route, elle utilise `/app/chat` comme solution de compatibilité et renvoie la réponse au navigateur au format SSE. Si les deux routes sont introuvables, le journal Render indique de vérifier `STEM_API_URL` et le déploiement de l’API.

## Phase 10.6 — Assistant pédagogique enseignant

L'espace `/teacher` comprend maintenant un assistant pédagogique : les matières sont regroupées à partir des leçons enregistrées, un enseignant peut sélectionner un cours, demander des pistes d'amélioration et discuter avec STEM. Les propositions privilégient des activités réalisables en classe avec tableau, craie, cahiers, papier et travail en groupe, sans supposer que les élèves disposent d'un téléphone.

Routes ajoutées :
- API centrale authentifiée : `/app/education/advisor`
- Relais de la plateforme Web : `/web/education/advisor`

Les cours sont vérifiés côté serveur pour s'assurer qu'ils appartiennent à l'enseignant connecté. Les conseils générés doivent être vérifiés par l'enseignant et ne remplacent pas les programmes officiels ni sa responsabilité pédagogique.
