# Déploiement Kubernetes

Tout le projet vit dans le namespace `fil-rouge`.

| Fichier | Contenu |
|---|---|
| `00-namespace.yaml` | Namespace dédié |
| `01-configmap.yaml` | Paramètres non sensibles (`MONGO_DB`, `PORT`) |
| `10-mongo.yaml` | StatefulSet MongoDB (1 réplique, volume persistant 1Gi) et Service headless |
| `20-backend.yaml` | Deployment backend (2 réplicas, sondes `/api/health`) et Service ClusterIP |
| `30-frontend.yaml` | Deployment frontend (2 réplicas) et Service NodePort 30080 |
| `examples/secret.example.yaml` | Modèle du Secret, valeurs fictives, jamais appliqué |

## Secret

Aucune valeur sensible n'est dans le dépôt. Le Secret `fil-rouge-secret` est créé
à l'exécution à partir du fichier `.env` (ignoré par Git) :

    kubectl -n fil-rouge create secret generic fil-rouge-secret --from-env-file=.env

Dans le pipeline Jenkins, ce fichier est fourni par le credential `fil-rouge-env`.

## Ordre d'application

Le Namespace et la configuration d'abord, puis la base, puis les applications :

    kubectl apply -f k8s/00-namespace.yaml
    kubectl apply -f k8s/01-configmap.yaml
    # créer le Secret (voir ci-dessus)
    kubectl apply -f k8s/10-mongo.yaml
    kubectl apply -f k8s/20-backend.yaml
    kubectl apply -f k8s/30-frontend.yaml
