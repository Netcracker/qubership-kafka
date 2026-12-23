# Registry and mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base images
# resolve through the Docker daemon registry mirror and stay literal here.
#
# Internal build example:
#   docker build \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg GOPROXY=<mirror>/api/go \
#     --build-arg GOSUMDB=off \
#     --build-arg PIP_INDEX_URL=<mirror>/api/pypi/simple \
#     -t qubership-kafka-monitoring .
#
# APK_REPO is used by both stages, so its default stays in the global scope and
# each stage imports it.
ARG APK_REPO=""
# The telegraf base image ships outdated Alpine. ALPINE_VER selects the Alpine branch
# the apk repositories below point at, and `apk upgrade` moves the packages to it.
# An empty value keeps the base image's release.
ARG ALPINE_VER="3.24"

FROM golang:1.27.5-alpine3.25@sha256:8a75a689dd0c842764e6df05ff6d8a06fd2c2824f3668352f747bef28e6b39fa as builder

ARG APK_REPO
ARG ALPINE_VER
ARG GOPROXY=https://proxy.golang.org,direct
ARG GOSUMDB=sum.golang.org

WORKDIR /workspace
# Copy the Go Modules manifests
COPY go.mod go.mod
COPY go.sum go.sum
# cache deps before building and copying source so that we don't need to re-download as much
# and so that source changes don't invalidate our downloaded layer
RUN go mod download

# Copy the go source
COPY main.go main.go

RUN set -eu; \
    if [ -n "$APK_REPO" ] || [ -n "$ALPINE_VER" ]; then \
      apk_branch="v$(echo "${ALPINE_VER:-$(cat /etc/alpine-release)}" | sed 's/^v//' | cut -d. -f1,2)"; \
      apk_root="${APK_REPO%/}"; \
      if [ -z "$apk_root" ]; then \
        apk_root="$(sed -En '1{s#/v[0-9][0-9.]*/(main|community)/?$##;p;}' /etc/apk/repositories)"; \
      fi; \
      if [ -z "$apk_root" ]; then \
        echo "cannot read the apk repository root from /etc/apk/repositories, set APK_REPO" >&2; \
        exit 1; \
      fi; \
      printf '%s\n' "$apk_root/$apk_branch/main" "$apk_root/$apk_branch/community" > /etc/apk/repositories; \
    fi

# Install misc tools
RUN set -x \
    && apk add --update --no-cache \
        gcc \
        musl-dev

# Tests
#RUN go test -v ./...
# Build
RUN GOOS=linux GOARCH=amd64 GO111MODULE=on go build -tags musl -a -o additional-metrics main.go

FROM telegraf:1.41.0-alpine@sha256:f25ea28084d19bf15374caa21efbe165c2a14f0916ccc09a61fc7a1889311c25

ARG APK_REPO
ARG ALPINE_VER
ARG PIP_INDEX_URL=https://pypi.org/simple

ENV KAFKA_MONITORING_HOME=/opt/kafka-monitoring \
    KAFKA_CTL_CONFIG=/tmp/monitoring/kafkactl.yml \
    USER=1000 \
    MONITORING_LOGS=/tmp/monitoring/logs

WORKDIR /
COPY --from=builder --chown=${USER_UID} /workspace/additional-metrics .

RUN mkdir -p ${KAFKA_MONITORING_HOME}

COPY docker/config/requirements.txt ${KAFKA_MONITORING_HOME}/requirements.txt
COPY exec-scripts/ ${KAFKA_MONITORING_HOME}/exec-scripts/
COPY docker/docker-entrypoint.sh /docker-entrypoint.sh

RUN chmod +x /docker-entrypoint.sh



RUN set -eu; \
    if [ -n "$APK_REPO" ] || [ -n "$ALPINE_VER" ]; then \
      apk_branch="v$(echo "${ALPINE_VER:-$(cat /etc/alpine-release)}" | sed 's/^v//' | cut -d. -f1,2)"; \
      apk_root="${APK_REPO%/}"; \
      if [ -z "$apk_root" ]; then \
        apk_root="$(sed -En '1{s#/v[0-9][0-9.]*/(main|community)/?$##;p;}' /etc/apk/repositories)"; \
      fi; \
      if [ -z "$apk_root" ]; then \
        echo "cannot read the apk repository root from /etc/apk/repositories, set APK_REPO" >&2; \
        exit 1; \
      fi; \
      printf '%s\n' "$apk_root/$apk_branch/main" "$apk_root/$apk_branch/community" > /etc/apk/repositories; \
    fi


RUN set -x \
    && apk add --update --no-cache \
         bash \
         shadow \
         python3 \
         python3-dev \
         tini \
         vim \
         rsync \
         apk-tools \
         build-base \
         librdkafka-dev

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

# The marker path follows the Python version the base image ships, so -f keeps
# this step valid when no marker is present.
RUN rm -f /usr/lib/python3*/EXTERNALLY-MANAGED

# Install misc tools
RUN set -x \
    && python3 -m ensurepip \
    && rm -r /usr/lib/python*/ensurepip \
    && pip3 install --upgrade pip setuptools \
    && pip3 install -r ${KAFKA_MONITORING_HOME}/requirements.txt \
    && chmod -R 777 ${KAFKA_MONITORING_HOME} \
    && python3 -m unittest discover -s ${KAFKA_MONITORING_HOME}/exec-scripts -p "test_*.py" \
    && rm -fr ${KAFKA_MONITORING_HOME}/exec-scripts/test_*.py \
    && rm -rf /var/cache/apk/*

ARG TMP_DIR="/tmp"
ARG KAFKACTL_VERSION="5.21.0"
RUN set -x \
    && wget \
        -nv \
        -O /tmp/kafkactl.tar.gz \
        "https://github.com/deviceinsight/kafkactl/releases/download/v${KAFKACTL_VERSION}/kafkactl_${KAFKACTL_VERSION}_linux_amd64.tar.gz" \
    && tar -zxvf /tmp/kafkactl.tar.gz -C /usr/bin \
    && chmod +x /usr/bin/kafkactl \
    && rm -f /tmp/kafkactl.tar.gz
USER 1000:0
WORKDIR ${KAFKA_MONITORING_HOME}

ENTRYPOINT ["/docker-entrypoint.sh"]
