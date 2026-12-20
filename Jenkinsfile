pipeline {
    agent {
        label 'fa23-bse-041-linux'
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    environment {
        RECEIVER_URL = 'http://host.docker.internal:5001/report'
        PYTHONUNBUFFERED = '1'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh '''
                    echo "Checked out revision:"
                    git log -1 --oneline
                '''
            }
        }

        stage('Environment Check') {
            steps {
                sh '''
                    echo "========================================"
                    echo "Job Name     : ${JOB_NAME}"
                    echo "Build Number : ${BUILD_NUMBER}"
                    echo "Agent Name   : ${NODE_NAME}"
                    echo "Agent Labels : ${NODE_LABELS}"
                    echo "Workspace    : ${WORKSPACE}"
                    echo "Hostname     : $(hostname)"
                    echo "Python       : $(python3 --version)"
                    echo "Receiver URL : ${RECEIVER_URL}"
                    echo "========================================"
                '''
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/pip install --upgrade pip
                    .venv/bin/pip install -r requirements.txt
                '''
            }
        }

        stage('Test') {
            steps {
                catchError(buildResult: 'FAILURE', stageResult: 'FAILURE') {
                    sh '''
                        rm -f result.xml test-report.json email-body.txt
                        .venv/bin/pytest -v --junitxml=result.xml
                    '''
                }
            }
        }

        stage('Generate Report') {
            steps {
                sh '''
                    .venv/bin/python scripts/make_report.py --generate
                    echo "----- test-report.json -----"
                    cat test-report.json
                '''
            }
        }

        stage('Archive Artifacts') {
            steps {
                archiveArtifacts artifacts: 'result.xml, test-report.json, email-body.txt',
                                 fingerprint: true,
                                 allowEmptyArchive: true
            }
        }

        stage('Send Report') {
            steps {
                sh '''
                    .venv/bin/python scripts/make_report.py --send
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'result.xml'
            echo "Pipeline completed with result: ${currentBuild.currentResult}"
        }
    }
}
