pipeline {
    agent any

    options {
        timeout(time: 20, unit: 'MINUTES')
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '10'))
    }

    triggers {
        githubPush()
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                echo "Job ${env.JOB_NAME} - build #${env.BUILD_NUMBER} - dépôt récupéré"
                sh 'git log -1 --oneline'
            }
        }
    }
}
