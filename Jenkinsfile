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
                // Le .env est généré dans le workspace Jenkins : il n'est jamais commité
                sh '''
                    set +x
                    cp .env.example .env
                    sed -i "s/^MONGO_PASSWORD=.*/MONGO_PASSWORD=$(openssl rand -hex 16)/" .env
                    sed -i "s/^JWT_SECRET=.*/JWT_SECRET=$(openssl rand -hex 32)/" .env
                '''
            }
        }

        stage('Build des images') {
            steps {
                sh 'docker compose build'
                sh 'docker image ls --filter "reference=*/fil-rouge-*"'
            }
        }
    }
}
