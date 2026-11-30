# Projet fil rouge DevOps : Account Manager (MERN) conteneurisé

Application web de gestion de compte : un utilisateur peut **créer un compte, se connecter, consulter et modifier son profil**. Elle est composée de trois services exécutés avec **Docker Compose**, sans installer Node.js ni MongoDB sur la machine.

| Service | Technologie | Rôle |
|---|---|---|
| `frontend` | React, servi par Nginx | Interface utilisateur, accessible dans le navigateur |
| `backend` | Node.js + Express | API REST (`/api/users/...`), authentification par jeton JWT |
| `mongo` | MongoDB 7 | Base de données, avec un volume pour la persistance |

## Prérequis

- Docker Engine et le plugin Docker Compose v2 (`docker compose version`)
- Git
- Un utilisateur autorisé à utiliser Docker (appartenance au groupe `docker`, sinon préfixer les commandes par `sudo`)
- Les ports **3000** et **5000** libres sur la machine

Testé avec Docker 28.1.1 et Docker Compose v2.35.1 sur Ubuntu 20.04.

## Installation et lancement

```bash
git clone https://github.com/seyetalla62/projet_fil_rouge_devops.git
cd projet_fil_rouge_devops

# 1. Créer le fichier de configuration à partir du modèle
cp .env.example .env

# 2. Remplacer les valeurs par défaut par des secrets réels
sed -i "s/^MONGO_PASSWORD=.*/MONGO_PASSWORD=$(openssl rand -hex 16)/" .env
sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$(openssl rand -hex 32)/" .env

# 3. Construire les images et démarrer les trois services
docker compose up --build -d
```

Le premier démarrage dure quelques minutes (téléchargement des images, construction du frontend).

Application : **http://localhost:3000**
API : http://localhost:5000/api

## Arrêt

| Commande | Effet |
|---|---|
| `docker compose stop` | Arrête les conteneurs sans les supprimer (`docker compose start` les relance) |
| `docker compose down` | Arrête et supprime les conteneurs et le réseau. **Les données sont conservées** dans le volume |
| `docker compose down -v` | Supprime aussi le volume : **tous les comptes sont perdus** |

## Configuration

Tous les réglages passent par des variables d'environnement, définies dans le fichier `.env` (créé à partir de `.env.example`). Le fichier `.env` contient des secrets : il est exclu du dépôt par `.gitignore` et ne doit jamais être publié.

| Variable | Rôle | Défaut dans `.env.example` |
|---|---|---|
| `MONGO_USER` | Utilisateur administrateur de MongoDB | `appuser` |
| `MONGO_PASSWORD` | Mot de passe de cet utilisateur (**à changer**) | `change_me_password` |
| `MONGO_DB` | Nom de la base | `accounts` |
| `JWT_SECRET` | Clé de signature des jetons (**à changer**) | `change_me_to_a_long_random_string` |
| `BACKEND_PORT` | Port publié du backend | `5000` |
| `FRONTEND_PORT` | Port publié du frontend | `3000` |
| `REACT_APP_API_URL` | Adresse de l'API **vue depuis le navigateur** | `http://localhost:5000/api` |

Remarques :

- `REACT_APP_API_URL` est intégrée au JavaScript **au moment de la construction** de l'image. Après l'avoir modifiée, relancer avec `docker compose up --build -d`.
- Pour utiliser l'application depuis un autre poste du réseau, remplacer `localhost` par l'adresse IP de la machine dans `REACT_APP_API_URL`, puis reconstruire.
- `MONGO_USER` et `MONGO_PASSWORD` ne sont lus qu'à la **première création** du volume. Pour les changer ensuite : `docker compose down -v`, puis relancer (les données sont perdues).
- Éviter `docker compose config` sans l'option `--quiet` : la commande affiche les secrets en clair.

## Vérifier que l'application fonctionne

1. **État des services** : `docker compose ps`. Les trois services doivent être démarrés, `mongo` en état `healthy`. Le service `mongo` n'a aucun port publié (accessible uniquement par le backend).
2. **Journaux du backend** : `docker compose logs backend` doit contenir `MongoDB Connected` et `Server running on port 5000`.
3. **Parcours dans le navigateur** (http://localhost:3000) :
   - **Register** : créer un compte (message « Registration Successful! »)
   - **Login** : se connecter, la page « My Account » s'affiche
   - Modifier le nom, **Save Changes** : message « Updated Successfully »
   - **Logout**, puis se reconnecter : le nouveau nom est conservé
   - Ouvrir directement http://localhost:3000/profile : la page s'affiche (pas d'erreur 404)
4. **Persistance des données** :
   ```bash
   docker compose down
   docker compose up -d
   ```
   Se reconnecter avec le même compte : il existe toujours.
5. **Sécurité de l'API** :
   ```bash
   curl -s http://localhost:5000/api/users/profile
   ```
   Réponse attendue : `{"message":"No token provided"}`.

## Dépannage

| Symptôme | Cause probable | Solution |
|---|---|---|
| `permission denied ... docker.sock` | Utilisateur hors du groupe `docker` | `sudo usermod -aG docker $USER`, puis se reconnecter |
| `port is already allocated` | Port 3000 ou 5000 déjà utilisé | Changer `FRONTEND_PORT` ou `BACKEND_PORT` dans `.env` |
| `... manquant dans .env` | Variable obligatoire absente | Compléter `.env` à partir de `.env.example` |
| Le backend redémarre en boucle après un changement de mot de passe | Le volume garde l'ancien mot de passe | `docker compose down -v`, puis relancer |
| Le navigateur n'atteint pas l'API | `REACT_APP_API_URL` ne correspond pas à l'adresse d'accès | Corriger la variable, puis `docker compose up --build -d` |

## Choix de configuration

- **Deux Dockerfiles** : un par application, chacun avec son `.dockerignore` (exclusion de `node_modules`, de `.git` et de tout fichier `.env`, pour qu'aucun secret ne soit copié dans une image).
- **Backend** : image `node:22-alpine`, dépendances installées avec `npm ci` sans les outils de développement, exécution avec l'utilisateur `node` (non root).
- **Frontend** : construction en deux étapes. React est compilé dans une image Node, puis seuls les fichiers produits sont copiés dans une image Nginx. L'image finale ne contient ni Node ni le code source. Nginx redirige toutes les adresses vers `index.html`, nécessaire pour le routage côté navigateur de React.
- **Base de données** : MongoDB 7 avec authentification, volume nommé `mongo_data`, contrôle de santé. Le backend ne démarre qu'une fois la base prête (`depends_on` avec `service_healthy`). La base n'est pas exposée sur la machine hôte.
- **Secrets** : jamais dans le dépôt. Seul `.env.example` est publié, avec des valeurs factices.

## Tests effectués

Test réalisé le 27 novembre 2026 sur une machine virtuelle Ubuntu 20.04, avec `docker compose up --build -d` à partir d'un `.env` créé depuis `.env.example` :

- les trois services démarrent, `mongo` est `healthy` et n'expose aucun port ;
- inscription, connexion, modification du profil, déconnexion et reconnexion fonctionnent dans le navigateur ;
- l'accès direct à `/profile` fonctionne ;
- les comptes survivent à `docker compose down` puis `docker compose up -d` ;
- `.env` est ignoré par Git (`git check-ignore -v .env`).

## Structure du dépôt

```
.
├── backend/            API Express (+ Dockerfile, .dockerignore)
├── frontend/           Application React (+ Dockerfile, nginx.conf, .dockerignore)
├── compose.yaml        Orchestration des trois services
├── .env.example        Modèle de configuration (sans secret)
└── .gitignore
```

## Origine et limites

- L'application d'origine est **PARSHAV-DEV/user_login** (React, Express, MongoDB). Son README indique « Open-source and free to use » mais le dépôt ne contient pas de fichier de licence. Le code applicatif n'a pas été modifié, hormis la lecture du port et de l'URL de l'API depuis des variables d'environnement.
- Les dépendances de départ (notamment Create React App) contiennent des vulnérabilités connues, signalées par `npm audit` : un traitement est prévu lors des étapes de sécurité.
- Le projet ne contient pas encore de tests automatisés.

## Intégration continue avec Jenkins

À chaque mise à jour de la branche `main`, Jenkins récupère le projet et exécute le pipeline déclaratif décrit dans le fichier [`Jenkinsfile`](Jenkinsfile), versionné à la racine du dépôt.

### Job Jenkins

| Paramètre | Valeur |
|---|---|
| Type de job | Pipeline |
| Définition | **Pipeline script from SCM** |
| SCM | Git |
| Dépôt | `https://github.com/seyetalla62/projet_fil_rouge_devops.git` |
| Branche | `*/main` |
| Chemin du script | `Jenkinsfile` |

### Déclenchement

Le job est déclenché par **webhook GitHub** : un événement `push` sur la branche `main` envoie une requête à Jenkins (`/github-webhook/`), qui démarre un build. Jenkins étant local, le webhook passe par un relais public vers la machine qui héberge Jenkins.

### Identifiants (credentials)

Aucun secret n'est stocké dans le dépôt. Les valeurs sensibles sont enregistrées dans les credentials Jenkins :

| Identifiant | Type | Contenu |
|---|---|---|
| `dockerhub-creds` | Username with password | Compte et jeton Docker Hub |
| `fil-rouge-env` | Secret file | Fichier de configuration `.env` fourni à Docker Compose |

### État d'avancement du pipeline

| Étape | État |
|---|---|
| Checkout du dépôt | Fait |
| Préparation de la configuration | À venir |
| Build des images (tag = numéro de build) | À venir |
| Déploiement avec Docker Compose | À venir |
| Smoke tests (frontend et API) | À venir |
| Publication sur Docker Hub | À venir |
| Notifications (console et email) et nettoyage | À venir |
