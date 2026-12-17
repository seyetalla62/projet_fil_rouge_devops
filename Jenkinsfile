pipeline {
    agent any

    options {
        timeout(time: 30, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    triggers {
        githubPush()
    }

    parameters {
        booleanParam(name: 'FORCE_FAILURE', defaultValue: false,
                     description: "Démonstration : fait échouer le smoke test de l'API pour vérifier l'arrêt du pipeline et la notification d'échec")
    }

    environment {
        DOCKERHUB_USER = 'talla04'
        IMAGE_TAG      = "${env.BUILD_NUMBER}"
        K8S_NAMESPACE  = 'fil-rouge'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo "Job ${env.JOB_NAME} - build #${env.BUILD_NUMBER} - dépôt récupéré"
                sh 'git log -1 --oneline'
            }
        }

        stage('Préparation de la configuration') {
            steps {
                // Le .env vient du credential Jenkins (Secret file) : il n'est jamais commité
                withCredentials([file(credentialsId: 'fil-rouge-env', variable: 'ENV_FILE')]) {
                    sh 'cp "$ENV_FILE" .env && chmod 600 .env'
                }
            }
        }

        stage('Build des images') {
            steps {
                sh 'docker compose build'
                sh 'docker image ls --filter "reference=*/fil-rouge-*"'
            }
        }

        stage('Push sur Docker Hub') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_TOKEN')]) {
                    sh '''
                        echo "$DH_TOKEN" | docker login -u "$DH_USER" --password-stdin
                        docker push "$DOCKERHUB_USER/fil-rouge-backend:$IMAGE_TAG"
                        docker push "$DOCKERHUB_USER/fil-rouge-frontend:$IMAGE_TAG"
                    '''
                }
            }
        }

        stage('Kubernetes : Secret et manifestes') {
            steps {
                withCredentials([
                    file(credentialsId: 'kubeconfig-local', variable: 'KUBECONFIG'),
                    file(credentialsId: 'fil-rouge-env', variable: 'ENV_FILE')
                ]) {
                    sh '''
                        set -e
                        kubectl cluster-info
                        # Ordre : Namespace, configuration, Secret, puis les charges de travail
                        kubectl apply -f k8s/00-namespace.yaml
                        kubectl apply -f k8s/01-configmap.yaml
                        kubectl -n "$K8S_NAMESPACE" create secret generic fil-rouge-secret \
                            --from-env-file="$ENV_FILE" --dry-run=client -o yaml | kubectl apply -f -
                        kubectl apply -f k8s/10-mongo.yaml
                        kubectl apply -f k8s/20-backend.yaml
                        kubectl apply -f k8s/30-frontend.yaml
                    '''
                }
            }
        }

        stage('Kubernetes : images du build') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig-local', variable: 'KUBECONFIG')]) {
                    sh '''
                        set -e
                        kubectl -n "$K8S_NAMESPACE" set image deployment/backend  backend="$DOCKERHUB_USER/fil-rouge-backend:$IMAGE_TAG"
                        kubectl -n "$K8S_NAMESPACE" set image deployment/frontend frontend="$DOCKERHUB_USER/fil-rouge-frontend:$IMAGE_TAG"
                    '''
                }
            }
        }

        stage('Attente des déploiements') {
            steps {
                withCredentials([file(credentialsId: 'kubeconfig-local', variable: 'KUBECONFIG')]) {
                    sh '''
                        set -e
                        kubectl -n "$K8S_NAMESPACE" rollout status statefulset/mongo   --timeout=180s
                        kubectl -n "$K8S_NAMESPACE" rollout status deployment/backend  --timeout=180s
                        kubectl -n "$K8S_NAMESPACE" rollout status deployment/frontend --timeout=180s
                        kubectl -n "$K8S_NAMESPACE" wait --for=condition=Ready pod -l app=mongo    --timeout=120s
                        kubectl -n "$K8S_NAMESPACE" wait --for=condition=Ready pod -l app=backend  --timeout=120s
                        kubectl -n "$K8S_NAMESPACE" wait --for=condition=Ready pod -l app=frontend --timeout=120s
                        kubectl -n "$K8S_NAMESPACE" get pods -o wide
                    '''
                }
            }
        }

        stage('Smoke test') {
            environment {
                SMOKE_API_PATH = "${params.FORCE_FAILURE ? '/api/route-inexistante' : '/api/health'}"
            }
            steps {
                withCredentials([file(credentialsId: 'kubeconfig-local', variable: 'KUBECONFIG')]) {
                    sh '''
                        set -e
                        rm -f health.json
                        NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
                        wait_for() {
                            url="$1"
                            for i in $(seq 1 30); do
                                if curl -fsS -o /dev/null "$url"; then
                                    echo "OK : $url (tentative $i)"
                                    return 0
                                fi
                                echo "Pas encore prêt : $url (tentative $i/30)"
                                sleep 3
                            done
                            echo "ÉCHEC : $url ne répond pas"
                            return 1
                        }
                        echo "Smoke test du frontend : http://$NODE_IP:30080"
                        wait_for "http://$NODE_IP:30080"

                        # Le backend n'a qu'un Service interne : on l'atteint par un port-forward temporaire
                        kubectl -n "$K8S_NAMESPACE" port-forward svc/backend 15000:5000 >/dev/null 2>&1 &
                        PF_PID=$!
                        trap 'kill $PF_PID 2>/dev/null || true' EXIT
                        sleep 2
                        echo "Smoke test de l'API : /api/health via le Service backend"
                        wait_for "http://localhost:15000$SMOKE_API_PATH"
                        curl -fsS "http://localhost:15000$SMOKE_API_PATH" | tee health.json
                        echo
                        grep -q '"status":"ok"' health.json
                    '''
                }
            }
        }
    }

    post {
        always {
            sh 'docker logout || true'
            sh 'rm -f .env health.json'
        }
        success {
            echo "SUCCÈS - Job ${env.JOB_NAME} - build #${env.BUILD_NUMBER} - déployé sur Kubernetes (namespace fil-rouge), images taguées ${env.BUILD_NUMBER}"
            script {
                try {
                    mail to: env.NOTIFY_EMAIL,
                         subject: "[Jenkins] SUCCÈS - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                         body: """Job : ${env.JOB_NAME}
Build : #${env.BUILD_NUMBER}
Résultat : SUCCÈS
Images déployées : ${env.DOCKERHUB_USER}/fil-rouge-backend:${env.BUILD_NUMBER} et ${env.DOCKERHUB_USER}/fil-rouge-frontend:${env.BUILD_NUMBER}
Détails : ${env.BUILD_URL}"""
                } catch (err) {
                    echo "Notification par email impossible : ${err.message}"
                }
            }
        }
        failure {
            echo "ÉCHEC - Job ${env.JOB_NAME} - build #${env.BUILD_NUMBER} - voir la console Jenkins"
            script {
                try {
                    withCredentials([file(credentialsId: 'kubeconfig-local', variable: 'KUBECONFIG')]) {
                        sh 'kubectl -n fil-rouge get pods -o wide || true'
                        sh 'kubectl -n fil-rouge get events --sort-by=.lastTimestamp | tail -15 || true'
                    }
                } catch (err) {
                    echo "Diagnostic Kubernetes indisponible : ${err.message}"
                }
                try {
                    mail to: env.NOTIFY_EMAIL,
                         subject: "[Jenkins] ÉCHEC - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                         body: """Job : ${env.JOB_NAME}
Build : #${env.BUILD_NUMBER}
Résultat : ÉCHEC
Les étapes suivantes ont été interrompues.
Détails : ${env.BUILD_URL}console"""
                } catch (err) {
                    echo "Notification par email impossible : ${err.message}"
                }
            }
        }
    }
}
