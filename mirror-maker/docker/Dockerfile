# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base images
# resolve through the Docker daemon registry mirror and stay literal here.
# The Apache Kafka distribution is already a build argument (KAFKA_DISTRO_URL),
# so only apk and Maven need overrides.
#
# Internal build example:
#   docker build \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg MAVEN_REPO_URL=<mirror>/maven-public \
#     --build-arg KAFKA_DISTRO_URL=<mirror>/kafka/kafka_2.13-4.3.1.tgz \
#     -t qubership-docker-kafka-mirror-maker .
ARG APK_REPO=""
ARG MAVEN_REPO_URL=https://repo1.maven.org/maven2

FROM amazoncorretto:17.0.20-alpine3.24@sha256:8d6df138906b635b6e721d7f65e82b6b83e67f9219de77bfdc8b63d79ee45490 AS builder

ARG APK_REPO
ARG MAVEN_REPO_URL

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

RUN set -x \
    && apk add --no-cache maven git

# Resolve Maven plugins and dependencies from the internal mirror. The default is
# Maven Central, which is where the build resolved them from before.
RUN set -eux; \
    mkdir -p /root/.m2; \
    printf '%s\n' \
      '<settings xmlns="http://maven.apache.org/SETTINGS/1.0.0">' \
      '  <mirrors>' \
      '    <mirror>' \
      '      <id>internal-mirror</id>' \
      '      <mirrorOf>*</mirrorOf>' \
      "      <url>${MAVEN_REPO_URL}</url>" \
      '    </mirror>' \
      '  </mirrors>' \
      '</settings>' > /root/.m2/settings.xml

WORKDIR /build

COPY kafka-mm2-extension/pom.xml .
RUN mvn dependency:go-offline

COPY kafka-mm2-extension /build
RUN mvn clean package

FROM eclipse-temurin:21-jdk-alpine-3.24@sha256:c07bb82e004a166b5d3d63b84ad70e2e822f228505e2e0c0b8dfdc2890d22f13

ARG APK_REPO
ARG MAVEN_REPO_URL

ENV KAFKA_HOME=/opt/kafka \
    KAFKA_DATA_DIRS=/var/opt/kafka/data \
    KAFKA_LOG_DIRS=/opt/kafka/logs \
    KMM_WORK=/tmp/mm \
    KAFKA_PLUGINS_DIR=${KAFKA_HOME}/plugins

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

# Install misc tools
RUN set -x \
    && apk add --update --no-cache \
        bash \
        shadow \
        netcat-openbsd \
        jq \
        tini \
        rsync \
        curl \
        grep \
        ca-certificates \
        wget \
        jattach \
        kcat \
        iputils \
        apk-tools \
        coreutils \
        openssl \
    && ln -sf /usr/bin/kcat /usr/bin/kafkacat \
    && rm -rf /var/cache/apk/*

# Add unpriviliged user
RUN set -x \
    && groupadd -r kafka --gid=1000 \
    && useradd -s /bin/bash -r -g kafka --uid=1000 kafka \
    && usermod -a -G 0 kafka

ARG KAFKA_VERSION=4.3.2
ARG DISTRO_NAME=kafka_2.13-${KAFKA_VERSION}
ARG KAFKA_DISTRO_URL="https://downloads.apache.org/kafka/${KAFKA_VERSION}/${DISTRO_NAME}.tgz"
# Download Apache Kafka and install
RUN set -x \
    && export DISTR_DIR="$(mktemp -d)" \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${DISTR_DIR}/${DISTRO_NAME}.tgz \
        "${KAFKA_DISTRO_URL}" \
    && tar -zxf ${DISTR_DIR}/${DISTRO_NAME}.tgz -C ${DISTR_DIR} \
    && mkdir -p ${KAFKA_HOME} \
    && mv ${DISTR_DIR}/${DISTRO_NAME}/* ${KAFKA_HOME} \
    && rm -rf ${DISTR_DIR}

ARG TMP_DIR="/tmp"
ARG TARGETARCH
## Download and install async-profiler
RUN set -x \
    && if [ "${TARGETARCH}" = "amd64" ]; then export AP_ARCH="x64"; \
       elif [ "${TARGETARCH}" = "arm64" ]; then export AP_ARCH="arm64"; \
       else echo "Unsupported architecture: ${TARGETARCH}" && exit 1; fi \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${TMP_DIR}/async-profiler-3.0-linux-${AP_ARCH}.tar.gz \
        "https://github.com/async-profiler/async-profiler/releases/download/v3.0/async-profiler-3.0-linux-${AP_ARCH}.tar.gz" \
    && tar -xzf /tmp/async-profiler-3.0-linux-${AP_ARCH}.tar.gz -C /opt/ \
    && ln -s /opt/async-profiler-3.0-linux-${AP_ARCH}/profiler.sh /usr/local/bin/profiler \
    && rm -f ${TMP_DIR}/async-profiler-3.0-linux-${AP_ARCH}.tar.gz

ARG PROMETHEUS_JMX_EXPORTER_VERSION="1.1.0"
# Download jmx_prometheus_javaagent
RUN set -x \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${KAFKA_HOME}/libs/prometheus-jmx-exporter-${PROMETHEUS_JMX_EXPORTER_VERSION}.jar \
        "https://github.com/prometheus/jmx_exporter/releases/download/${PROMETHEUS_JMX_EXPORTER_VERSION}/jmx_prometheus_javaagent-${PROMETHEUS_JMX_EXPORTER_VERSION}.jar"

# Install Kubernetes config provider
ARG KAFKA_KUBERNETES_CONFIG_PROVIDER_VERSION="1.2.0"
RUN set -x \
    && export DISTR_DIR="$(mktemp -d)" \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${DISTR_DIR}/plugin.tar.gz \
        "https://github.com/strimzi/kafka-kubernetes-config-provider/releases/download/${KAFKA_KUBERNETES_CONFIG_PROVIDER_VERSION}/kafka-kubernetes-config-provider-${KAFKA_KUBERNETES_CONFIG_PROVIDER_VERSION}.tar.gz" \
    && tar -xzf ${DISTR_DIR}/plugin.tar.gz -C ${DISTR_DIR} \
    && mkdir -p ${KAFKA_PLUGINS_DIR}/kafka-kubernetes-config-provider \
    && mv ${DISTR_DIR}/kafka-kubernetes-config-provider-${KAFKA_KUBERNETES_CONFIG_PROVIDER_VERSION}/libs/* ${KAFKA_PLUGINS_DIR}/kafka-kubernetes-config-provider \
    && rm -rf ${DISTR_DIR}

# Add Mirror Maker extension
RUN set -x \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${KAFKA_HOME}/libs/mirror-maker-2-extensions-1.2.0.jar \
        "${MAVEN_REPO_URL}/io/strimzi/mirror-maker-2-extensions/1.2.0/mirror-maker-2-extensions-1.2.0.jar"

# Copy kafka mirror maker extension
COPY --from=builder /build/target/kafka-mm2-extension-*.jar ${KAFKA_HOME}/libs

# Copy config and script files
COPY docker/config/ ${KAFKA_HOME}/config/
COPY docker/health.sh ${KAFKA_HOME}/bin
COPY docker/docker-entrypoint.sh /

# Adapt grants
RUN mkdir -p "${KAFKA_HOME}" \
    && mkdir -p "${KAFKA_DATA_DIRS}" \
    && mkdir -p "${KAFKA_LOG_DIRS}" \
    && chgrp -R 0 "${KAFKA_HOME}" \
    && chgrp -R 0 "${KAFKA_DATA_DIRS}" \
    && chgrp -R 0 "${KAFKA_LOG_DIRS}" \
    && chmod -R g+rw "${KAFKA_HOME}" \
    && chmod -R g+rw "${KAFKA_DATA_DIRS}" \
    && chmod -R g+rw "${KAFKA_LOG_DIRS}" \
    && find "${KAFKA_HOME}" -type d -exec chmod g+x {} + \
    && find "${KAFKA_DATA_DIRS}" -type d -exec chmod g+x {} + \
    && find "${KAFKA_LOG_DIRS}" -type d -exec chmod g+x {} + \
    && chmod +x ${KAFKA_HOME}/bin/*.sh \
    && chmod +x /docker-entrypoint.sh

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

# Upgrade tools from edge to avoid vulnerabilities
RUN apk add --update --upgrade --no-cache \
        pcre2 curl gnutls libcurl jq musl-utils libssl3 libcrypto3 openssl binutils musl-utils

USER 1000:0
WORKDIR ${KAFKA_HOME}

# Expose the ports and set up volumes for the logs directory
VOLUME ["${KAFKA_LOG_DIRS}"]

ENTRYPOINT ["/sbin/tini" ,"--", "/docker-entrypoint.sh"]
CMD ["start"]
