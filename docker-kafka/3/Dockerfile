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
#     --build-arg KAFKA_DISTRO_URL=<mirror>/kafka/kafka_2.12-3.9.2.tgz \
#     -t qubership-docker-kafka-3 .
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

ARG KAFKA_VERSION=3.9.2
ARG DISTRO_NAME=kafka_2.12-${KAFKA_VERSION}
ARG KAFKA_DISTRO_URL="https://archive.apache.org/dist/kafka/${KAFKA_VERSION}/${DISTRO_NAME}.tgz"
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
ENV CC_VERSION=2.5.141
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
ARG JAXB_VERSION="2.3.0"
ARG KAFKA_SECURITY_OAUTH_VERSION="0.11.0-3.9.1"
# Download OAuth2 dependencies
RUN set -x \
    && wget -nv -O ${KAFKA_HOME}/libs/jersey-media-json-jackson-${JERSEY_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/glassfish/jersey/media/jersey-media-json-jackson/${JERSEY_VERSION}/jersey-media-json-jackson-${JERSEY_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/jersey-entity-filtering-${JERSEY_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/glassfish/jersey/ext/jersey-entity-filtering/${JERSEY_VERSION}/jersey-entity-filtering-${JERSEY_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/nimbus-jose-jwt-9.37.3.jar \
        "${MAVEN_REPO_URL}/com/nimbusds/nimbus-jose-jwt/9.37.3/nimbus-jose-jwt-9.37.3.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/jcip-annotations-1.0-1.jar \
        "${MAVEN_REPO_URL}/net/jcip/jcip-annotations/1.0/jcip-annotations-1.0.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/json-smart-2.4.11.jar \
        "${MAVEN_REPO_URL}/net/minidev/json-smart/2.4.11/json-smart-2.4.11.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/accessors-smart-2.4.11.jar \
        "${MAVEN_REPO_URL}/net/minidev/accessors-smart/2.4.11/accessors-smart-2.4.11.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/asm-9.1.jar \
        "${MAVEN_REPO_URL}/org/ow2/asm/asm/9.1/asm-9.1.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/jaxb-core-${JAXB_VERSION}.jar \
        "${MAVEN_REPO_URL}/com/sun/xml/bind/jaxb-core/${JAXB_VERSION}/jaxb-core-${JAXB_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/jaxb-impl-${JAXB_VERSION}.jar \
        "${MAVEN_REPO_URL}/com/sun/xml/bind/jaxb-impl/${JAXB_VERSION}/jaxb-impl-${JAXB_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/guava-32.0.1-jre.jar \
        "${MAVEN_REPO_URL}/com/google/guava/guava/32.0.1-jre/guava-32.0.1-jre.jar"

RUN rm -f ${KAFKA_HOME}/libs/commons-beanutils-1.9.4.jar \
    && wget -nv -O ${KAFKA_HOME}/libs/commons-beanutils-1.11.0.jar \
       "${MAVEN_REPO_URL}/commons-beanutils/commons-beanutils/1.11.0/commons-beanutils-1.11.0.jar"

RUN rm -f ${KAFKA_HOME}/libs/jose4j-0.9.4.jar \
    && wget -nv -O ${KAFKA_HOME}/libs/jose4j-0.9.6.jar \
       "${MAVEN_REPO_URL}/org/bitbucket/b_c/jose4j/0.9.6/jose4j-0.9.6.jar" \
    && rm -f ${KAFKA_HOME}/libs/commons-lang3-3.12.0.jar \
    && wget -nv -O ${KAFKA_HOME}/libs/commons-lang3-3.18.0.jar \
       "${MAVEN_REPO_URL}/org/apache/commons/commons-lang3/3.18.0/commons-lang3-3.18.0.jar" \
    && rm -f ${KAFKA_HOME}/libs/nimbus-jose-jwt-9.37.3.jar \
    && wget -nv -O ${KAFKA_HOME}/libs/nimbus-jose-jwt-9.37.4.jar \
       "${MAVEN_REPO_URL}/com/nimbusds/nimbus-jose-jwt/9.37.4/nimbus-jose-jwt-9.37.4.jar"

ARG NETTY_VER=4.1.125.Final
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
  rm -f netty-*-4.1.119.Final.jar;


# Kafka Security OAuth dependencies
RUN set -x \
    && wget -nv -O ${KAFKA_HOME}/libs/kafka-security-oauth-server-${KAFKA_SECURITY_OAUTH_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/qubership/kafka-security/kafka-security-oauth-server/${KAFKA_SECURITY_OAUTH_VERSION}/kafka-security-oauth-server-${KAFKA_SECURITY_OAUTH_VERSION}.jar" \
    && wget -nv -O ${KAFKA_HOME}/libs/kafka-security-oauth-client-${KAFKA_SECURITY_OAUTH_VERSION}.jar \
        "${MAVEN_REPO_URL}/org/qubership/kafka-security/kafka-security-oauth-client/${KAFKA_SECURITY_OAUTH_VERSION}/kafka-security-oauth-client-${KAFKA_SECURITY_OAUTH_VERSION}.jar"

# Copy config and script files
COPY docker/config/ ${KAFKA_HOME}/config/
COPY docker/kafka-health.sh ${KAFKA_HOME}/bin
COPY docker/get-kraft-migration-status.sh ${KAFKA_HOME}/bin
COPY docker/get-cluster-id.sh ${KAFKA_HOME}/bin
COPY docker/kafka-partitions.sh ${KAFKA_HOME}/bin
COPY docker/kafka-consumer-group-checker.sh ${KAFKA_HOME}/bin
COPY docker/kafka-partition-logs.sh ${KAFKA_HOME}/bin
COPY 3/docker-entrypoint.sh /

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

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

USER 1000:0
WORKDIR ${KAFKA_HOME}

# Expose the ports and set up volumes for the data and logs directories
EXPOSE 9092 8081
VOLUME ["${KAFKA_DATA_DIRS}", "${KAFKA_LOG_DIRS}"]

ENTRYPOINT ["/sbin/tini" ,"--", "/docker-entrypoint.sh"]
CMD ["start"]