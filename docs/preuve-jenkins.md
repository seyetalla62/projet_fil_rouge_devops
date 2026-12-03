# Preuves du pipeline Jenkins

Job : `projet_fil_rouge_devops` (Pipeline script from SCM, dépôt GitHub, branche `main`). Pipeline décrit dans le [`Jenkinsfile`](../Jenkinsfile).

Toutes les preuves ci-dessous sont expurgées : aucun mot de passe, jeton, clé JWT ni contenu du fichier `.env` n'y figure. Les adresses email et l'adresse du serveur Jenkins sont masquées sur les captures.

## 1. Historique des builds

Tableau généré à partir des données de Jenkins (le build #2 n'apparaît pas dans l'historique) :

| Build | Date (UTC) | Résultat | Déclenchement |
|---|---|---|---|
| #1 | 01/12/2026 23:53 | SUCCESS | user [8m[0mTalla Seye |
| #3 | 02/12/2026 21:47 | FAILURE | user [8m[0mTalla Seye |
| #4 | 02/12/2026 21:58 | SUCCESS | user [8m[0mTalla Seye |
| #5 | 03/12/2026 20:27 | FAILURE | user [8m[0mTalla Seye |
| #6 | 03/12/2026 21:39 | SUCCESS | user [8m[0mTalla Seye |
| #7 | 03/12/2026 22:20 | SUCCESS | GitHub push by seyetalla62 |
| #8 | 03/12/2026 22:37 | SUCCESS | GitHub push by seyetalla62 |

**Build #1** : réussi, sans publication. Le Jenkinsfile de l'époque ne contenait que Checkout, Préparation de la configuration et Build des images ; les étapes Deploy, Smoke test et Push ont été ajoutées ensuite.

**Builds réussis avec publication sur Docker Hub** : #4, #6, #7 et #8.

**Builds en échec analysés** :

- **#3** : échec à l'étape Deploy, `Bind for 0.0.0.0:5000 failed: port is already allocated`. Une pile lancée à la main occupait les ports 3000 et 5000. Les étapes Smoke test et Push ont été ignorées (`skipped due to earlier failure(s)`), rien n'a été publié. Le build #4 a réussi après libération des ports.
- **#5** : échec à l'étape Smoke test, `curl: (52) Empty reply from server`. L'API venait de démarrer et ne répondait pas encore. L'étape Push a été ignorée (`Stage "Push sur Docker Hub" skipped due to earlier failure(s)`), aucune image n'a été publiée. Correction : commit `1550ce1`, le smoke test attend désormais jusqu'à 30 tentatives (une toutes les 3 secondes). Les builds #6, #7 et #8 ont réussi.

Remarque : dans le Stage View, les étapes ignorées après un échec s'affichent en rouge (Smoke test et Push pour #3, Push pour #5). Seule l'étape réellement en cause (Deploy pour #3, Smoke test pour #5) a échoué ; les suivantes n'ont pas été exécutées.

![Stage View de tous les builds](captures/01-stage-view-succes.png)

## 2. Étapes observées sur un build réussi (#8)

| Étape | Rôle |
|---|---|
| Checkout | Récupération du dépôt (`Started by GitHub push by seyetalla62`) |
| Préparation de la configuration | Copie du credential `fil-rouge-env` (Secret file) en `.env`, masqué dans la console (`****`) |
| Build des images | `docker compose build`, images taguées avec le numéro du build |
| Deploy | `docker compose up -d` : mongo, backend et frontend |
| Smoke test | Frontend et point de santé de l'API |
| Push sur Docker Hub | Connexion avec le credential `dockerhub-creds`, puis publication des deux images |
| Post Actions | Arrêt de la pile (`down -v`), `docker logout`, suppression de `.env` et `health.json`, notification |

## 3. URLs de smoke test

| Cible | URL | Réponse attendue |
|---|---|---|
| Frontend | `http://localhost:3000` | HTTP 200 |
| Point de santé de l'API | `http://localhost:5000/api/health` | `{"status":"ok","db":"connected"}` |

## 4. Tags publiés sur Docker Hub

| Dépôt | Tags |
|---|---|
| [`talla04/fil-rouge-backend`](https://hub.docker.com/r/talla04/fil-rouge-backend) | 4, 6, 7, 8 |
| [`talla04/fil-rouge-frontend`](https://hub.docker.com/r/talla04/fil-rouge-frontend) | 4, 6, 7, 8 |

Le tag est le numéro du build Jenkins. Il n'y a pas de tag pour #1 (pas de publication à l'époque) ni pour les builds en échec (#3 et #5).

![Tags Docker Hub](captures/05-dockerhub-tags.png)

## 5. Notifications

**Succès** (build #8) : email `[Jenkins] SUCCÈS - projet_fil_rouge_devops #8`, avec le job, le numéro du build, le résultat et les images publiées. La console affiche aussi `SUCCÈS - Job ... build #8`.

![Notification de succès](captures/02-notification-succes.png)

**Échec** (build #5) : email `[Jenkins] ÉCHEC - projet_fil_rouge_devops #5`, avec la mention « Aucune image n'a été publiée sur Docker Hub ».

![Console du build en échec](captures/03-build-echec.png)

![Notification d'échec](captures/04-notification-echec.png)

## 6. Déclenchement par webhook

Les builds #7 et #8 ont démarré seuls, déclenchés par un push GitHub (« Started by GitHub push by seyetalla62 ») ; le #8 fait suite au push du commit `f86bfc8` (modification du README). La colonne « Déclenchement » du tableau ci-dessus distingue les builds lancés à la main (`user Talla Seye`) de ceux lancés par le webhook.

![Déclenchement par webhook](captures/06-webhook.png)

Un incident a été résolu pendant la mise en place : le client smee retirait la barre oblique finale de l'adresse, Jenkins répondait par une redirection et la requête POST devenait un GET refusé (erreur 405). Le script [`relay-webhook.py`](relay-webhook.py) renvoie la requête à l'adresse exacte.

## 7. Secrets

- Le fichier `.env` est ignoré par Git. Seul `.env.example`, sans valeur réelle, est publié.
- Les identifiants sont dans les credentials Jenkins (`dockerhub-creds`, `fil-rouge-env`) et jamais dans le Jenkinsfile ni dans le dépôt.
- La console Jenkins masque les credentials (`****`).
