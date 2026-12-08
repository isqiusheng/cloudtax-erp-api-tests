pipeline {
    agent any

    options {
        timeout(time: 20, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
        disableConcurrentBuilds()
    }

    parameters {
        choice(name: 'ENV', choices: ['test', 'dev', 'staging'], description: '目标环境（读取 config/env.yaml）')
        string(name: 'BASE_URL', defaultValue: '', description: '可选：覆盖服务地址（留空则按 ENV 读取 config/env.yaml）')
        choice(name: 'MARKER', choices: ['smoke or regression', 'smoke', 'regression'], description: '执行范围：冒烟+全量(28条) / 仅冒烟(4条) / 仅回归(24条)')
        booleanParam(name: 'NOTIFY_ON_FAIL_ONLY', defaultValue: false, description: '仅失败时发送钉钉通知（默认成败都推送）')
    }

    environment {
        API_USER_PHONE   = credentials('user-center-phone')
        API_USER_PWD     = credentials('user-center-password')
        DINGTALK_WEBHOOK = credentials('dingtalk-webhook')
        PYTHONIOENCODING = 'utf-8'
        TEST_IMAGE       = "erp-api-test:${BUILD_NUMBER}"
        SHARED_NET       = 'erp-test-net'
    }

    triggers {
        cron('H 2 * * *')
    }

    stages {
        stage('构建测试镜像') {
            steps {
                sh '''
                  rm -rf report && mkdir -p report/allure-raw
                  docker network inspect "${SHARED_NET}" >/dev/null 2>&1 || docker network create "${SHARED_NET}"
                  docker build -t "${TEST_IMAGE}" -t erp-api-test:latest .
                '''
            }
        }

        stage('冒烟测试') {
            when {
                expression { (params.MARKER ?: 'smoke or regression') != 'regression' }
            }
            steps {
                sh '''
                  TEST_CONTAINER="erp-smoke-${BUILD_NUMBER}"
                  TARGET_ENV="${ENV:-test}"
                  docker rm -f "${TEST_CONTAINER}" 2>/dev/null || true

                  TEST_EXIT=0
                  docker run --name "${TEST_CONTAINER}" \
                    --network "${SHARED_NET}" \
                    -e BASE_URL="${BASE_URL:-}" \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    "${TEST_IMAGE}" \
                    python -m pytest --env="${TARGET_ENV}" -m smoke --alluredir=/app/report/allure-raw || TEST_EXIT=$?

                  docker cp "${TEST_CONTAINER}:/app/report/allure-raw/." ./report/allure-raw/ || true
                  docker rm -f "${TEST_CONTAINER}" || true
                  exit ${TEST_EXIT}
                '''
            }
        }

        stage('全量回归') {
            when {
                expression { (params.MARKER ?: 'smoke or regression') != 'smoke' }
            }
            steps {
                sh '''
                  TEST_CONTAINER="erp-reg-${BUILD_NUMBER}"
                  TARGET_ENV="${ENV:-test}"
                  TARGET_MARKER="${MARKER:-smoke or regression}"
                  if [ "${TARGET_MARKER}" = "smoke or regression" ]; then
                    RUN_EXPR="regression and not smoke"
                  else
                    RUN_EXPR="${TARGET_MARKER}"
                  fi

                  docker rm -f "${TEST_CONTAINER}" 2>/dev/null || true

                  TEST_EXIT=0
                  docker run --name "${TEST_CONTAINER}" \
                    --network "${SHARED_NET}" \
                    -e BASE_URL="${BASE_URL:-}" \
                    -e API_USER_PHONE \
                    -e API_USER_PWD \
                    "${TEST_IMAGE}" \
                    python -m pytest --env="${TARGET_ENV}" -m "${RUN_EXPR}" --alluredir=/app/report/allure-raw || TEST_EXIT=$?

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

            script {
                def result = currentBuild.currentResult ?: 'UNKNOWN'
                def shouldNotify = !(params.NOTIFY_ON_FAIL_ONLY == true && result == 'SUCCESS')
                if (shouldNotify) {
                    withEnv([
                        "BUILD_RESULT=${result}",
                        "BUILD_DURATION=${currentBuild.durationString.replace(' and counting', '')}"
                    ]) {
                        sh '''
                          if [ -d report/allure-raw ]; then
                            tar -cf - -C report/allure-raw . | docker run --rm -i \
                              -e DINGTALK_WEBHOOK \
                              -e JOB_NAME \
                              -e BUILD_NUMBER \
                              -e BUILD_URL \
                              -e BUILD_RESULT \
                              -e BUILD_DURATION \
                              -e TARGET_MARKER="${MARKER:-smoke or regression}" \
                              "${TEST_IMAGE}" \
                              python scripts/notify_dingtalk.py || true
                          fi
                        '''
                    }
                }
            }

            sh 'docker rmi -f "${TEST_IMAGE}" 2>/dev/null || true'
            echo "本次测试构建：${currentBuild.currentResult}，耗时 ${currentBuild.durationString}"
        }
        success {
            echo '全部财税接口测试通过！'
        }
        failure {
            echo "存在失败用例！请查看 Allure 报告：${env.BUILD_URL}allure"
        }
    }
}
