pipeline {
    agent {
        label 'fa23-bse-041-linux'
    }

    triggers {
        githubPush()
    }

    options {
        buildDiscarder(logRotator(numToKeepStr: '20'))
        disableConcurrentBuilds()
    }

    environment {
        IMAGE_NAME     = 'csc418-portal'
        CONTAINER_NAME = 'portal-app'
        PORTAL_URL     = 'http://host.docker.internal:5000'
    }

    stages {
        stage('Docker Check') {
            steps {
                script {
                    env.IMAGE_TAG = sh(script: 'git rev-parse --short HEAD', returnStdout: true).trim()
                }
                sh '''
                    rm -f docker-result.xml
                    echo "Commit SHA / Image Tag: ${IMAGE_NAME}:${IMAGE_TAG}"
                    docker version
                    docker compose version
                '''
            }
        }

        stage('Build') {
            steps {
                sh '''
                    docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" -t "${IMAGE_NAME}:latest" .
                '''
            }
        }

        stage('Test with Docker') {
            steps {
                sh '''
                    rm -f docker-result.xml
                    CID_NAME="portal-test-docker-${BUILD_NUMBER}"
                    docker rm -f "${CID_NAME}" >/dev/null 2>&1 || true
                    RC=0
                    docker run --name "${CID_NAME}" \
                        -e DATA_DIR=/tmp/test-data \
                        "${IMAGE_NAME}:${IMAGE_TAG}" \
                        pytest -v --junitxml=/tmp/result.xml || RC=$?
                    docker cp "${CID_NAME}:/tmp/result.xml" docker-result.xml >/dev/null 2>&1 || true
                    docker rm -f "${CID_NAME}" >/dev/null 2>&1 || true
                    exit "${RC}"
                '''
            }
        }

        stage('Test with Compose') {
            steps {
                sh '''
                    IMAGE_NAME="${IMAGE_NAME}" IMAGE_TAG="${IMAGE_TAG}" \
                        docker compose -f compose.yaml --profile test run --rm test
                '''
            }
        }

        stage('Deploy') {
            steps {
                sh '''
                    IMAGE_NAME="${IMAGE_NAME}" IMAGE_TAG="${IMAGE_TAG}" \
                        docker compose -f compose.yaml up -d --no-build portal
                '''
            }
        }

        stage('Push to Docker Hub') {
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'dockerhub-creds',
                    usernameVariable: 'DH_USER',
                    passwordVariable: 'DH_PASS'
                )]) {
                    sh '''
                        REPO_USER=$(echo "${DH_USER}" | tr '[:upper:]' '[:lower:]')
                        set +x
                        echo "${DH_PASS}" | docker login -u "${DH_USER}" --password-stdin
                        set -x
                        docker tag "${IMAGE_NAME}:${IMAGE_TAG}" "${REPO_USER}/${IMAGE_NAME}:${IMAGE_TAG}"
                        docker tag "${IMAGE_NAME}:${IMAGE_TAG}" "${REPO_USER}/${IMAGE_NAME}:latest"
                        docker push "${REPO_USER}/${IMAGE_NAME}:${IMAGE_TAG}"
                        docker push "${REPO_USER}/${IMAGE_NAME}:latest"
                        echo "Docker Hub Image URL: https://hub.docker.com/r/${REPO_USER}/${IMAGE_NAME}"
                    '''
                }
            }
            post {
                always {
                    sh 'docker logout >/dev/null 2>&1 || true'
                }
            }
        }

        stage('Health Check') {
            steps {
                sh '''
                    HEALTHY=0
                    for i in $(seq 1 18); do
                        STATUS=$(docker inspect -f '{{.State.Health.Status}}' "${CONTAINER_NAME}" 2>/dev/null || echo "missing")
                        echo "Attempt ${i}/18: ${CONTAINER_NAME} health = ${STATUS}"
                        if [ "${STATUS}" = "healthy" ]; then
                            if python3 -c "import urllib.request; body = urllib.request.urlopen('${PORTAL_URL}/health', timeout=5).read().decode(); print('Health response:', body); assert 'ok' in body"; then
                                HEALTHY=1
                                break
                            fi
                        fi
                        sleep 5
                    done
                    if [ "${HEALTHY}" -ne 1 ]; then
                        echo "ERROR: ${CONTAINER_NAME} did not become healthy in time."
                        docker logs --tail 30 "${CONTAINER_NAME}" || true
                        exit 1
                    fi
                    curl -fsS -o /dev/null -w "GET ${PORTAL_URL}/ -> HTTP %{http_code}\n" "${PORTAL_URL}/"
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true, testResults: 'docker-result.xml'
            echo "Pipeline completed with result: ${currentBuild.currentResult}"
        }
    }
}