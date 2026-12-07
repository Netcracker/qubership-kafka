# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base image
# resolves through the Docker daemon registry mirror and stays literal here.
# The Apache Kafka distribution is already a build argument (KAFKA_DISTRO_URL),
# so only apk, Maven and JFrog need overrides.
#
# Internal build example:
#   docker build \
#     --build-arg APK_MAIN_REPO=<mirror>/alpine/v3.24/main \
#     --build-arg APK_COMMUNITY_REPO=<mirror>/alpine/v3.24/community \
#     --build-arg MAVEN_REPO_URL=<mirror>/maven-public \
#     --build-arg LINKEDIN_ARTIFACTORY_URL=<mirror>/linkedin-artifactory \
#     --build-arg KAFKA_DISTRO_URL=<mirror>/kafka/kafka_2.13-4.3.1.tgz \
#     -t qubership-docker-kafka-4 .
ARG APK_MAIN_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/main
ARG APK_COMMUNITY_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/community
ARG MAVEN_REPO_URL=https://repo1.maven.org/maven2
ARG LINKEDIN_ARTIFACTORY_URL=https://linkedin.jfrog.io/artifactory

FROM eclipse-temurin:21-jdk-alpine-3.24

ARG APK_MAIN_REPO
ARG APK_COMMUNITY_REPO
ARG MAVEN_REPO_URL
ARG LINKEDIN_ARTIFACTORY_URL

ENV KAFKA_HOME=/opt/kafka \
    KAFKA_DATA_DIRS=/var/opt/kafka/data \
    KAFKA_LOG_DIRS=/opt/kafka/logs \
    KAFKA_WORK=/tmp/kafka \
    KAFKA_CTL_CONFIG=/opt/kafka/bin/kafkactl.yml \
    KCAT_CONFIG=/opt/kafka/bin/kcat.properties

WORKDIR /

# Install misc tools
RUN set -x \
    && printf '%s\n%s\n' "${APK_MAIN_REPO}" "${APK_COMMUNITY_REPO}" > /etc/apk/repositories \
    && apk add --update --no-cache \
        bash \
        shadow \
        netcat-openbsd \
        tini \
        rsync \
        grep \
        ca-certificates \
        curl \
        wget \
        jattach \
        kcat \
        iputils \
        util-linux \
        apk-tools \
        ncdu \
        coreutils \
        openssl \
    && ln -sf /usr/bin/kcat /usr/bin/kafkacat \
    && rm -rf /var/cache/apk/*

# Add unpriviliged user
RUN set -x \
    && groupadd -r kafka --gid=1000 \
    && useradd -s /bin/bash -r -g kafka --uid=1000 kafka \
    && usermod -a -G 0 kafka

ARG KAFKA_VERSION=4.3.1
ARG DISTRO_NAME=kafka_2.13-${KAFKA_VERSION}
ARG KAFKA_DISTRO_URL="https://downloads.apache.org/kafka/${KAFKA_VERSION}/${DISTRO_NAME}.tgz"
# Download Apache Kafka and install
RUN set -x \
    && export DISTR_DIR="$(mktemp -d)" \
    && wget \
        -nv \
        -O ${DISTR_DIR}/${DISTRO_NAME}.tgz \
        "${KAFKA_DISTRO_URL}" \
    && tar -zxf ${DISTR_DIR}/${DISTRO_NAME}.tgz -C ${DISTR_DIR} \
    && mkdir -p ${KAFKA_HOME} \
    && mv ${DISTR_DIR}/${DISTRO_NAME}/* ${KAFKA_HOME} \
    && rm -rf ${DISTR_DIR}

ARG TMP_DIR="/tmp"
ARG TARGETARCH
# Download and install async-profiler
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

# Download kafkactl
ARG KAFKACTL_VERSION="5.21.0"

RUN set -x \
    && wget \
        -nv \
        -O /tmp/kafkactl.tar.gz \
        "https://github.com/deviceinsight/kafkactl/releases/download/v${KAFKACTL_VERSION}/kafkactl_${KAFKACTL_VERSION}_linux_${TARGETARCH}.tar.gz" \
    && tar -zxvf /tmp/kafkactl.tar.gz -C /usr/bin \
    && chmod +x /usr/bin/kafkactl \
    && rm -f /tmp/kafkactl.tar.gz

#Download Cruise Control Metric Reporter
ENV CC_VERSION=2.5.146
RUN set -x \
    && wget \
        -nv \
        -O ${KAFKA_HOME}/libs/cruise-control-metrics-reporter-${CC_VERSION}.jar \
        "${LINKEDIN_ARTIFACTORY_URL}/cruise-control/com/linkedin/cruisecontrol/cruise-control-metrics-reporter/${CC_VERSION}/cruise-control-metrics-reporter-${CC_VERSION}.jar"

ARG PROMETHEUS_JMX_EXPORTER_VERSION="1.1.0"
# Download jmx_prometheus_javaagent
RUN set -x \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${KAFKA_HOME}/libs/jmx_prometheus_javaagent-${PROMETHEUS_JMX_EXPORTER_VERSION}.jar \
        "https://github.com/prometheus/jmx_exporter/releases/download/${PROMETHEUS_JMX_EXPORTER_VERSION}/jmx_prometheus_javaagent-${PROMETHEUS_JMX_EXPORTER_VERSION}.jar"

ARG JERSEY_VERSION="2.39.1"
ARG HK2_VER="2.6.1"
ARG JAXRS_VER="2.1.1"
ARG JAXB_API_VER="2.3.1"
ARG JAXB_RT_VER="2.3.8"
ARG ACT_VER="1.2.2"
ARG ANN_VER="1.3.2"
ARG INJECT_VER="1"

RUN set -eux \
  && wget -nv -O ${KAFKA_HOME}/libs/javax.ws.rs-api-${JAXRS_VER}.jar \
       "${MAVEN_REPO_URL}/javax/ws/rs/javax.ws.rs-api/${JAXRS_VER}/javax.ws.rs-api-${JAXRS_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/jersey-client-${JERSEY_VERSION}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/jersey/core/jersey-client/${JERSEY_VERSION}/jersey-client-${JERSEY_VERSION}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/jersey-common-${JERSEY_VERSION}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/jersey/core/jersey-common/${JERSEY_VERSION}/jersey-common-${JERSEY_VERSION}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/jersey-hk2-${JERSEY_VERSION}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/jersey/inject/jersey-hk2/${JERSEY_VERSION}/jersey-hk2-${JERSEY_VERSION}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/hk2-api-${HK2_VER}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/hk2/hk2-api/${HK2_VER}/hk2-api-${HK2_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/hk2-locator-${HK2_VER}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/hk2/hk2-locator/${HK2_VER}/hk2-locator-${HK2_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/hk2-utils-${HK2_VER}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/hk2/hk2-utils/${HK2_VER}/hk2-utils-${HK2_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/aopalliance-repackaged-${HK2_VER}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/hk2/external/aopalliance-repackaged/${HK2_VER}/aopalliance-repackaged-${HK2_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/javax.annotation-api-${ANN_VER}.jar \
       "${MAVEN_REPO_URL}/javax/annotation/javax.annotation-api/${ANN_VER}/javax.annotation-api-${ANN_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/javax.inject-${INJECT_VER}.jar \
       "${MAVEN_REPO_URL}/javax/inject/javax.inject/${INJECT_VER}/javax.inject-${INJECT_VER}.jar"

RUN set -eux \
  && rm -f ${KAFKA_HOME}/libs/jaxb-core-*.jar ${KAFKA_HOME}/libs/jaxb-impl-*.jar \
  && wget -nv -O ${KAFKA_HOME}/libs/jaxb-api-${JAXB_API_VER}.jar \
       "${MAVEN_REPO_URL}/javax/xml/bind/jaxb-api/${JAXB_API_VER}/jaxb-api-${JAXB_API_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/jaxb-runtime-${JAXB_RT_VER}.jar \
       "${MAVEN_REPO_URL}/org/glassfish/jaxb/jaxb-runtime/${JAXB_RT_VER}/jaxb-runtime-${JAXB_RT_VER}.jar" \
  && wget -nv -O ${KAFKA_HOME}/libs/jakarta.activation-${ACT_VER}.jar \
       "${MAVEN_REPO_URL}/com/sun/activation/jakarta.activation/${ACT_VER}/jakarta.activation-${ACT_VER}.jar"

ARG NIMBUS_VER=9.37.4
ARG JSON_SMART_VER=2.4.11
ARG ACCESSORS_SMART_VER=2.4.11
ARG JCIP_VER=1.0

RUN set -eux \
 && wget -nv -O ${KAFKA_HOME}/libs/nimbus-jose-jwt-${NIMBUS_VER}.jar \
      "${MAVEN_REPO_URL}/com/nimbusds/nimbus-jose-jwt/${NIMBUS_VER}/nimbus-jose-jwt-${NIMBUS_VER}.jar" \
 && wget -nv -O ${KAFKA_HOME}/libs/json-smart-${JSON_SMART_VER}.jar \
      "${MAVEN_REPO_URL}/net/minidev/json-smart/${JSON_SMART_VER}/json-smart-${JSON_SMART_VER}.jar" \
 && wget -nv -O ${KAFKA_HOME}/libs/accessors-smart-${ACCESSORS_SMART_VER}.jar \
      "${MAVEN_REPO_URL}/net/minidev/accessors-smart/${ACCESSORS_SMART_VER}/accessors-smart-${ACCESSORS_SMART_VER}.jar" \
 && wget -nv -O ${KAFKA_HOME}/libs/jcip-annotations-${JCIP_VER}-1.jar \
      "${MAVEN_REPO_URL}/net/jcip/jcip-annotations/${JCIP_VER}/jcip-annotations-${JCIP_VER}.jar"



RUN rm -f ${KAFKA_HOME}/libs/commons-beanutils-1.9.4.jar \
    && wget -nv -O ${KAFKA_HOME}/libs/commons-beanutils-1.11.0.jar \
       "${MAVEN_REPO_URL}/commons-beanutils/commons-beanutils/1.11.0/commons-beanutils-1.11.0.jar"

ARG KAFKA_SECURITY_OAUTH_VERSION=0.12.0-4.1.0
# Kafka Security OAuth dependencies
RUN set -x \
    && wget -nv -O ${KAFKA_HOME}/libs/kafka-security-oauth-server-${KAFKA_SECURITY_OAUTH_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/qubership/kafka-security/kafka-security-oauth-server/${KAFKA_SECURITY_OAUTH_VERSION}/kafka-security-oauth-server-${KAFKA_SECURITY_OAUTH_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/kafka-security-oauth-client-${KAFKA_SECURITY_OAUTH_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/qubership/kafka-security/kafka-security-oauth-client/${KAFKA_SECURITY_OAUTH_VERSION}/kafka-security-oauth-client-${KAFKA_SECURITY_OAUTH_VERSION}.jar"

RUN apk add --update --upgrade --no-cache \
    pcre2 curl gnutls libcurl jq openssl libcrypto3 binutils libssl3
  
# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

ARG NETTY_VER=4.1.129.Final
RUN set -eux; \
  KAFKA_LIB=/opt/kafka/libs; \
  cd "$KAFKA_LIB"; \
  for a in \
    netty-buffer \
    netty-codec \
    netty-common \
    netty-handler \
    netty-resolver \
    netty-transport \
    netty-transport-classes-epoll \
    netty-transport-native-epoll \
    netty-transport-native-unix-common \
  ; do \
    curl -fL -o "${a}-${NETTY_VER}.jar" \
      "${MAVEN_REPO_URL}/io/netty/${a}/${NETTY_VER}/${a}-${NETTY_VER}.jar"; \
  done; \
  rm -f netty-*-4.1.125.Final.jar;

# Copy config and script files
COPY docker/config/ ${KAFKA_HOME}/config/
COPY docker/kafka-health.sh ${KAFKA_HOME}/bin
COPY docker/get-kraft-migration-status.sh ${KAFKA_HOME}/bin
COPY docker/get-cluster-id.sh ${KAFKA_HOME}/bin
COPY docker/kafka-partitions.sh ${KAFKA_HOME}/bin
COPY docker/kafka-consumer-group-checker.sh ${KAFKA_HOME}/bin
COPY docker/kafka-partition-logs.sh ${KAFKA_HOME}/bin
COPY 4/docker-entrypoint.sh /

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

# Symlink runtime-generated CLI config files from the classic bin/ location to
# their actual runtime path under ${KAFKA_WORK}/bin/ (populated by the entrypoint).
# The symlinks themselves are read-only image data; only their targets need a
# writable mount (the /tmp emptyDir).  This keeps all documented CLI commands
# like --command-config bin/adminclient.properties working without modification.
RUN ln -s ${KAFKA_WORK}/bin/adminclient.properties ${KAFKA_HOME}/bin/adminclient.properties \
    && ln -s ${KAFKA_WORK}/bin/kcat.properties ${KAFKA_HOME}/bin/kcat.properties \
    && ln -s ${KAFKA_WORK}/bin/kafkacat.properties ${KAFKA_HOME}/bin/kafkacat.properties \
    && ln -s ${KAFKA_WORK}/bin/kafkactl.yml ${KAFKA_HOME}/bin/kafkactl.yml

USER 1000:0
WORKDIR ${KAFKA_HOME}

# Expose the ports and set up volumes for the data and logs directories
EXPOSE 9092 8081
VOLUME ["${KAFKA_DATA_DIRS}", "${KAFKA_LOG_DIRS}"]

ENTRYPOINT ["/sbin/tini" ,"--", "/docker-entrypoint.sh"]
CMD ["start"]
