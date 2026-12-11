// =====================================================================
//  Pipeline DevSecOps – Cuidarte+  (ISY1102 – Evaluación Parcial 5)
//  Jenkins corre en Docker con acceso al socket de Docker del equipo
//  (instalación vista en clases: contenedor "jenkins" + docker.sock).
//
//  Requisitos previos:
//   1. Ambiente QA levantado en el equipo:
//        docker compose -f docker-compose.yml -f qa/docker-compose.qa.yml up -d --build
//   2. SonarQube corriendo en el puerto 9000 y una credencial Jenkins
//      de tipo "Secret text" con id  sonar-token-ep5.
//   3. El código (CodigoFuenteB + carpeta qa + este Jenkinsfile) en un
//      repositorio Git conectado al job  (Pipeline script from SCM).
// =====================================================================
pipeline {
  agent any

  environment {
    HOST      = 'host.docker.internal'
    FRONT_URL = "http://host.docker.internal:3333"
    API_URL   = "http://host.docker.internal:4444"
    SONAR_URL = "http://host.docker.internal:9000"
    // --volumes-from jenkins: los contenedores de cada etapa ven el mismo workspace
    DOCKER_WS = "--volumes-from jenkins"   // el contenedor de Jenkins debe llamarse "jenkins"
  }

  options {
    timestamps()
    timeout(time: 40, unit: 'MINUTES')
    // Sin el checkout implícito: falla al no poder borrar los archivos de root
    // del build anterior. El checkout se hace en la etapa 1, después de limpiar.
    skipDefaultCheckout(true)
  }

  stages {

    stage('1. Checkout') {
      steps {
        // Limpieza con un contenedor root: las etapas con node, python y zap
        // dejan archivos de root que el usuario "jenkins" no puede borrar.
        sh 'docker run --rm ${DOCKER_WS} alpine sh -c "rm -rf ${WORKSPACE}/* ${WORKSPACE}/.[!.]* 2>/dev/null; true"'
        checkout scm
        sh 'mkdir -p qa/reports && chmod 777 qa/reports'
      }
    }

    stage('2. Secretos en el código (Gitleaks)') {
      steps {
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          sh '''
            docker run --rm ${DOCKER_WS} -w ${WORKSPACE} zricethezav/gitleaks:latest \
              detect --no-git --source ${WORKSPACE} \
              --report-format json --report-path ${WORKSPACE}/qa/reports/gitleaks.json \
              --exit-code 1
          '''
        }
      }
    }

    stage('3. Dependencias vulnerables (npm audit – SCA)') {
      steps {
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          sh '''
            docker run --rm ${DOCKER_WS} -w ${WORKSPACE} node:20-alpine sh -c "
              cd BACKEND  && npm audit --json > ../qa/reports/npm-audit-backend.json;  A=\\$?;
              cd ../FRONTEND && npm audit --json > ../qa/reports/npm-audit-frontend.json; B=\\$?;
              exit \\$((A+B))"
          '''
        }
      }
    }

    stage('4. Análisis estático (SonarQube – SAST)') {
      steps {
        // Quality Gate rechazado = UNSTABLE, para que igual corran las pruebas y ZAP
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          withCredentials([string(credentialsId: 'sonar-token-ep5', variable: 'SONAR_TOKEN')]) {
            sh '''
              docker run --rm ${DOCKER_WS} -w ${WORKSPACE} \
                -e SONAR_HOST_URL=${SONAR_URL} -e SONAR_TOKEN=${SONAR_TOKEN} \
                sonarsource/sonar-scanner-cli \
                -Dsonar.projectBaseDir=${WORKSPACE} \
                -Dsonar.qualitygate.wait=true
            '''
          }
        }
      }
    }

    stage('5. Verificar ambiente QA') {
      steps {
        sh '''
          docker run --rm curlimages/curl -sf ${API_URL}/        > /dev/null
          docker run --rm curlimages/curl -sf ${FRONT_URL}/login > /dev/null
          echo "Frontend y API disponibles"
        '''
      }
    }

    stage('6. Pruebas automatizadas (Selenium + API)') {
      steps {
        sh 'docker network create qa-net || true'
        sh 'docker rm -f selenium-qa || true'
        sh 'docker run -d --name selenium-qa --network qa-net --shm-size=2g --add-host=host.docker.internal:host-gateway selenium/standalone-chrome:latest'
        sh 'sleep 15'
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          sh '''
            docker run --rm ${DOCKER_WS} -w ${WORKSPACE} --network qa-net \
              -e FRONT_URL=${FRONT_URL} -e API_URL=${API_URL} \
              -e SELENIUM_REMOTE=http://selenium-qa:4444/wd/hub -e HEADLESS=1 \
              --add-host=host.docker.internal:host-gateway \
              python:3.12-slim sh -c "
                cd qa && pip install -q -r requirements.txt &&
                pytest --junitxml=reports/junit.xml --html=reports/pruebas.html --self-contained-html"
          '''
        }
      }
      post {
        always {
          sh 'docker rm -f selenium-qa || true'
          junit allowEmptyResults: true, testResults: 'qa/reports/junit.xml'
        }
      }
    }

    stage('7. Escaneo dinámico (OWASP ZAP – DAST)') {
      steps {
        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
          sh '''
            docker run --rm ${DOCKER_WS} -w ${WORKSPACE} --user root zaproxy/zap-stable bash -c "
              mkdir -p /zap/wrk &&
              zap-baseline.py -t ${FRONT_URL} -r zap-frontend.html -J zap-frontend.json -I ;
              zap-baseline.py -t ${API_URL}   -r zap-api.html      -J zap-api.json      -I ;
              cp /zap/wrk/zap-* ${WORKSPACE}/qa/reports/"
          '''
        }
      }
    }
  }

  post {
    always {
      archiveArtifacts artifacts: 'qa/reports/**', allowEmptyArchive: true
      echo 'Reportes archivados: Gitleaks, npm audit, pytest (Selenium + API) y ZAP.'
    }
    unstable { echo 'Pipeline INESTABLE: existen hallazgos de seguridad o pruebas fallidas. Revisar reportes.' }
    failure  { echo 'Pipeline FALLIDO: Quality Gate de SonarQube rechazado o ambiente no disponible.' }
  }
}
