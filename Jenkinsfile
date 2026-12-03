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

    environment {
        DOCKERHUB_USER       = 'talla04'
        IMAGE_TAG            = "${env.BUILD_NUMBER}"
        COMPOSE_PROJECT_NAME = 'filrouge-ci'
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

        stage('Deploy') {
            steps {
                sh 'docker compose down -v --remove-orphans || true'
                sh 'docker compose up -d'
                sh 'docker compose ps'
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    set -e
                    rm -f health.json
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
                    echo "Smoke test du frontend : http://localhost:3000"
                    wait_for http://localhost:3000
                    echo "Smoke test de l'API : http://localhost:5000/api/health"
                    wait_for http://localhost:5000/api/health
                    curl -fsS http://localhost:5000/api/health | tee health.json
                    echo
                    grep -q '"status":"ok"' health.json
                '''
            }
        }

        stage('Push sur Docker Hub') {
            when {
                expression { currentBuild.currentResult == 'SUCCESS' }
            }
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
    }

    post {
        always {
            // Nettoyage : arrêt de la pile, déconnexion de Docker Hub, suppression des fichiers sensibles
            sh 'docker compose down -v --remove-orphans || true'
            sh 'docker logout || true'
            sh 'rm -f .env health.json'
        }
        success {
            echo "SUCCÈS - Job ${env.JOB_NAME} - build #${env.BUILD_NUMBER} - images publiées avec le tag ${env.BUILD_NUMBER}"
            script {
                try {
                    mail to: env.NOTIFY_EMAIL,
                         subject: "[Jenkins] SUCCÈS - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                         body: """Job : ${env.JOB_NAME}
Build : #${env.BUILD_NUMBER}
Résultat : SUCCÈS
Images publiées : ${env.DOCKERHUB_USER}/fil-rouge-backend:${env.BUILD_NUMBER} et ${env.DOCKERHUB_USER}/fil-rouge-frontend:${env.BUILD_NUMBER}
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
                    mail to: env.NOTIFY_EMAIL,
                         subject: "[Jenkins] ÉCHEC - ${env.JOB_NAME} #${env.BUILD_NUMBER}",
                         body: """Job : ${env.JOB_NAME}
Build : #${env.BUILD_NUMBER}
Résultat : ÉCHEC
Aucune image n'a été publiée sur Docker Hub.
Détails : ${env.BUILD_URL}console"""
                } catch (err) {
                    echo "Notification par email impossible : ${err.message}"
                }
            }
        }
    }
}
