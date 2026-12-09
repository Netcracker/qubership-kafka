# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base image
# resolves through the Docker daemon registry mirror and stays literal here.
# Gradle reads MAVEN_REPO_URL and GRADLE_PLUGIN_PORTAL_URL from the environment;
# the vendored build files under docker/config resolve them with public fallbacks.
#
# Internal build example:
#   docker build \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg MAVEN_REPO_URL=<mirror>/maven-public \
#     --build-arg GRADLE_PLUGIN_PORTAL_URL=<mirror>/gradle-plugins \
#     -t qubership-docker-cruise-control .
ARG APK_REPO=""
ARG MAVEN_REPO_URL=https://repo1.maven.org/maven2
ARG GRADLE_PLUGIN_PORTAL_URL=https://plugins.gradle.org/m2

FROM eclipse-temurin:21-jdk-alpine-3.24 AS builder

ARG APK_REPO
ARG MAVEN_REPO_URL
ARG GRADLE_PLUGIN_PORTAL_URL

ENV MAVEN_REPO_URL=${MAVEN_REPO_URL} \
    GRADLE_PLUGIN_PORTAL_URL=${GRADLE_PLUGIN_PORTAL_URL}

ENV CC_VERSION=2.5.146

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

RUN set -x \
    && apk add --update --no-cache \
      git \
      wget \
      gradle \
      tar

RUN set -x \
    && wget \
        --no-check-certificate \
        -nv \
        -O /tmp/cruise-control.tar.gz \
        "https://github.com/linkedin/cruise-control/archive/refs/tags/${CC_VERSION}.tar.gz" \
    && tar -zxvf /tmp/cruise-control.tar.gz --transform "s/cruise-control-${CC_VERSION}/cruise-control/" -C / \
    && rm -f /tmp/cruise-control.tar.gz

WORKDIR cruise-control

COPY docker/config/build.gradle build.gradle
COPY docker/config/build/build.gradle buildSrc/build.gradle
COPY docker/config/gradle.properties gradle.properties
COPY docker/config/settings.gradle settings.gradle

RUN git init
# Compile and remove leftover directories
RUN gradle jar :cruise-control:jar --stacktrace   \
    && rm -rf cruise-control-core cruise-control-metrics-reporter cruise-control-client

RUN set -x \
    && wget \
        --no-check-certificate \
        -nv \
        -O /tmp/cruise-control-ui.tar.gz \
        "https://github.com/linkedin/cruise-control-ui/releases/download/v0.4.0/cruise-control-ui-0.4.0.tar.gz" \
    && tar -zxvf /tmp/cruise-control-ui.tar.gz -C /cruise-control \
    && rm -f /tmp/cruise-control-ui.tar.gz
# --------------- Final stage ---------------
FROM eclipse-temurin:21-jdk-alpine-3.24

ARG APK_REPO

RUN mkdir -p /cruise-control

ENV KAFKA_CTL_CONFIG=/cruise-control/kafkactl.yml
ENV USER=1001

WORKDIR cruise-control

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

RUN set -x \
    && apk add --update --no-cache \
      openssl \
      bash \
      curl

COPY --from=builder cruise-control .

COPY docker/docker-entrypoint.sh docker-entrypoint.sh

RUN chmod +x docker-entrypoint.sh
RUN chmod -R 777 cruise-control

# Ensure Cruise Control writable for logs
RUN chmod a+rw -R .

ARG TMP_DIR="/tmp"

# Download kafkactl
ARG KAFKACTL_VERSION=5.21.0
ARG TARGETARCH

RUN set -x \
    && TMP_DIR=$(mktemp -d) \
    && wget \
        --no-check-certificate \
        -nv \
        -O ${TMP_DIR}/kafkactl.tar.gz \
        "https://github.com/deviceinsight/kafkactl/releases/download/v${KAFKACTL_VERSION}/kafkactl_${KAFKACTL_VERSION}_linux_${TARGETARCH}.tar.gz" \
    && tar -zxvf ${TMP_DIR}/kafkactl.tar.gz -C /usr/bin \
    && chmod +x /usr/bin/kafkactl \
    && rm -rf ${TMP_DIR}

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

EXPOSE 9090
USER 1001
ENTRYPOINT ["/cruise-control/docker-entrypoint.sh"]
