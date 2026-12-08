pipeline {
    agent any

    options {
        timeout(time: 20, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    parameters {
        choice(name: 'MARKER', choices: ['smoke', 'smoke or regression', 'regression'], description: '执行范围：仅冒烟(3条) / 冒烟+全量(7条) / 仅回归(4条)')
    }

    environment {
        API_USER_PHONE   = credentials('user-center-phone')
        API_USER_PWD     = credentials('user-center-password')
        PYTHONIOENCODING = 'utf-8'
        APP_IMAGE        = "shop-app:${BUILD_NUMBER}"
        TEST_IMAGE       = "shop-test:${BUILD_NUMBER}"
        APP_CONTAINER    = "shop-app-${BUILD_NUMBER}"
        NET_NAME         = "shop-net-${BUILD_NUMBER}"
    }

    triggers {
        cron('H 2 * * *')
    }

    stages {
        stage('构建镜像') {
            steps {
                sh '''
                  rm -rf report && mkdir -p report/allure-raw
                  docker build -f app/Dockerfile -t "${APP_IMAGE}" -t shop-app:latest ./app
                  docker build -f Dockerfile.test -t "${TEST_IMAGE}" -t shop-test:latest .
                '''
            }
        }

        stage('启动被测网站') {
            steps {
                sh '''
                  docker rm -f "${APP_CONTAINER}" 2>/dev/null || true
                  docker network rm "${NET_NAME}" 2>/dev/null || true
                  docker network create "${NET_NAME}"

                  docker run -d \
                    --name "${APP_CONTAINER}" \
                    --network "${NET_NAME}" \
                    --network-alias demo-app \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    "${APP_IMAGE}"

                  READY=0
                  for i in $(seq 1 15); do
                    if docker exec "${APP_CONTAINER}" python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/health', timeout=2)" >/dev/null 2>&1; then
                      READY=1
                      break
                    fi
                    sleep 1
                  done
                  if [ "${READY}" -ne 1 ]; then
                    echo "被测网站启动超时！"
                    docker logs "${APP_CONTAINER}" || true
                    exit 1
                  fi
                  echo "被测网站健康检查通过！"
                '''
            }
        }

        stage('冒烟测试') {
            when {
                expression { (params.MARKER ?: 'smoke') != 'regression' }
            }
            steps {
                sh '''
                  TEST_CONTAINER="shop-smoke-${BUILD_NUMBER}"
                  docker rm -f "${TEST_CONTAINER}" 2>/dev/null || true

                  TEST_EXIT=0
                  docker run --name "${TEST_CONTAINER}" \
                    --network "${NET_NAME}" \
                    -e BASE_URL="http://demo-app:5000" \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    "${TEST_IMAGE}" \
                    python -m pytest -m smoke --alluredir=/app/report/allure-raw || TEST_EXIT=$?

                  docker cp "${TEST_CONTAINER}:/app/report/allure-raw/." ./report/allure-raw/ || true
                  docker rm -f "${TEST_CONTAINER}" || true
                  exit ${TEST_EXIT}
                '''
            }
        }

        stage('全量回归') {
            when {
                expression { (params.MARKER ?: 'smoke') != 'smoke' }
            }
            steps {
                sh '''
                  TEST_CONTAINER="shop-reg-${BUILD_NUMBER}"
                  TARGET_MARKER="${MARKER:-regression}"
                  if [ "${TARGET_MARKER}" = "smoke or regression" ]; then
                    RUN_EXPR="regression and not smoke"
                  else
                    RUN_EXPR="${TARGET_MARKER}"
                  fi

                  docker rm -f "${TEST_CONTAINER}" 2>/dev/null || true

                  TEST_EXIT=0
                  docker run --name "${TEST_CONTAINER}" \
                    --network "${NET_NAME}" \
                    -e BASE_URL="http://demo-app:5000" \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    "${TEST_IMAGE}" \
                    python -m pytest -m "${RUN_EXPR}" --alluredir=/app/report/allure-raw || TEST_EXIT=$?

                  docker cp "${TEST_CONTAINER}:/app/report/allure-raw/." ./report/allure-raw/ || true
                  docker rm -f "${TEST_CONTAINER}" || true

                  if [ "${TEST_EXIT}" -eq 5 ]; then
                    TEST_EXIT=0
                  fi
                  exit ${TEST_EXIT}
                '''
            }
        }
    }

    post {
        always {
            allure([
                includeProperties: false,
                reportBuildPolicy: 'ALWAYS',
                results: [[path: 'report/allure-raw']]
            ])
            archiveArtifacts artifacts: 'report/**', allowEmptyArchive: true
            sh '''
              docker rm -f "${APP_CONTAINER}" 2>/dev/null || true
              docker network rm "${NET_NAME}" 2>/dev/null || true
              docker rmi -f "${APP_IMAGE}" "${TEST_IMAGE}" 2>/dev/null || true
            '''
            echo "本次构建：${currentBuild.currentResult}，耗时 ${currentBuild.durationString}"
        }
        success {
            echo '测试全部通过，质量门禁放行！'
        }
        failure {
            echo "存在失败用例，已阻断发布！报告：${env.BUILD_URL}allure"
        }
    }
}
