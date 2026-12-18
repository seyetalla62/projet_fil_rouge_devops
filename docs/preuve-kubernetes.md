# Preuves du TP4 : orchestration sur Kubernetes

## 1. Cluster utilisé

| Élément | Valeur |
|---|---|
| Cluster | Minikube v1.39.0, nœud unique, pilote Docker |
| Kubernetes | v1.37.0 (client `kubectl` v1.37.4) |
| Hôte | VM Ubuntu 20.04 sous VMware (4 vCPU, environ 6 Go de RAM), qui héberge aussi Jenkins |
| Namespace | `fil-rouge` |
| Registre d'images | Docker Hub, comptes `talla04` (dépôts publics `fil-rouge-backend` et `fil-rouge-frontend`) |
| Accès de Jenkins au cluster | kubeconfig stocké dans le credential `kubeconfig-local` |

## 2. Builds Jenkins

Job : `projet_fil_rouge_devops`. Les builds ci-dessous ont été lancés manuellement (Build Now, Build with Parameters).

| Build | Résultat | Images | Remarque |
|---|---|---|---|
| #12 | SUCCÈS | `talla04/fil-rouge-backend:12`, `talla04/fil-rouge-frontend:12` | build de référence (captures 01 à 04) |
| #13 | ÉCHEC volontaire | `…:13` | lancé avec `FORCE_FAILURE=true` : le smoke test de l'API interroge une route inexistante (captures 05 à 07) |
| #14 | SUCCÈS | `talla04/fil-rouge-backend:14`, `talla04/fil-rouge-frontend:14` | build final, version actuellement déployée |

Dans le build #13, les images `:13` ont été publiées et déployées **avant** l'échec : le sujet impose de pousser les images avant de déployer, et le smoke test vient après le déploiement. L'échec du smoke test interrompt ensuite le pipeline et déclenche la notification d'échec. Le #14 a remis le cluster sur une version validée.

## 3. Ressources observées dans le cluster

Relevé avec `kubectl -n fil-rouge get pods -o wide`, `get statefulset,deployment,svc -o wide` et `get pvc` (capture 04, état après le build #12).

| Ressource | Nom | État observé |
|---|---|---|
| Namespace | `fil-rouge` | `Active` |
| StatefulSet | `mongo` (image `mongo:7`) | `1/1`, pod `mongo-0` en `Running` |
| Deployment | `backend` | `2/2` disponibles, 2 pods `1/1 Running` |
| Deployment | `frontend` | `2/2` disponibles, 2 pods `1/1 Running` |
| Service | `mongo` | `ClusterIP None` (headless), port 27017 |
| Service | `backend` | `ClusterIP`, port 5000 |
| Service | `frontend` | `NodePort`, `80:30080` |
| PersistentVolumeClaim | `data-mongo-0` | `Bound`, 1Gi, classe `standard`, `RWO` |
| ConfigMap | `fil-rouge-config` | paramètres non sensibles (`MONGO_DB`, `PORT`) |
| Secret | `fil-rouge-secret` | créé à l'exécution par le pipeline depuis le credential `fil-rouge-env` (aucune valeur dans le dépôt) |

Les compteurs de redémarrage visibles sur certaines captures (par exemple `mongo-0` : 2 ou 3) viennent du redémarrage de la VM et de Minikube pendant la préparation, pas d'une anomalie applicative.

## 4. Résultat des vérifications

| Vérification | Moyen | Résultat |
|---|---|---|
| Attente des déploiements | `kubectl rollout status` sur `mongo`, `backend`, `frontend` | OK (build #12 et #14) |
| Pods prêts | `kubectl wait --for=condition=Ready` sur les trois composants | OK |
| Smoke test du frontend | requête sur le NodePort 30080 | OK |
| Smoke test du backend | `GET /api/health` via un `port-forward` temporaire, avec contrôle de `"status":"ok"` | OK : la base est jointe par le Service `mongo` |
| Échec du smoke test | build #13 (`FORCE_FAILURE`) : 30 tentatives en `404`, puis `ÉCHEC : … ne répond pas` | le pipeline s'arrête, résultat `FAILURE` |
| Notification console | `echo "SUCCÈS - …"` / `echo "ÉCHEC - …"` | OK dans les deux cas |
| Notification email | `mail` avec nom du job, numéro du build, résultat | reçue pour le #12 (succès) et le #13 (échec) |
| Parcours fonctionnel | inscription, connexion, page de profil | OK (captures 08) |
| Persistance | suppression du pod `mongo-0` puis recréation | le compte de test reste accessible, le PVC garde le même volume (capture 09) |

Note sur le parcours fonctionnel : l'image du frontend contient l'adresse d'API `http://localhost:5000/api`, fixée à la construction. Le parcours a donc été réalisé avec deux tunnels temporaires, `kubectl port-forward svc/frontend 3000:80` et `kubectl port-forward svc/backend 5000:5000`, depuis la VM. Une amélioration possible serait de faire router `/api` par Nginx vers le Service `backend`.

## 5. Captures

Dossier : `docs/captures-k8s/`.

### Build réussi (#12)

Stage View : ![Stage View du build réussi](captures-k8s/01-stage-view-succes.png)

Console : ![Console du build réussi](captures-k8s/02-console-succes.png)

Notification email de succès : ![Email de succès](captures-k8s/03-email-succes.png)

### État du cluster (pods prêts et volume persistant)

![Pods, StatefulSet, Deployments, Services et PVC](captures-k8s/04-cluster-pods-volume.png)

### Build en échec (#13) et notification

Stage View : ![Stage View du build en échec](captures-k8s/05-stage-view-echec.png)

Console : ![Console du build en échec](captures-k8s/06-console-echec.png)

Notification email d'échec : ![Email d'échec](captures-k8s/07-email-echec.png)

### Parcours fonctionnel

![Inscription](captures-k8s/08a-inscription.png)

![Connexion](captures-k8s/08b-connexion.png)

![Profil](captures-k8s/08c-profil.png)

### Persistance après recréation de `mongo-0`

![Persistance](captures-k8s/09-persistance-apres-recreation.png)
