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
#     --build-arg PIP_TRUSTED_HOST=<mirror-host> \
#     -t qubership-kafka-monitoring .
ARG APK_REPO=""
ARG GOPROXY=https://proxy.golang.org,direct
ARG GOSUMDB=sum.golang.org
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

FROM golang:1.27.2-alpine3.24 as builder

ARG APK_REPO
ARG GOPROXY
ARG GOSUMDB

ENV GOPROXY=${GOPROXY} \
    GOSUMDB=${GOSUMDB}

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
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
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

FROM telegraf:1.40.2-alpine

ARG APK_REPO
ARG PIP_INDEX_URL
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

ENV PIP_INDEX_URL=${PIP_INDEX_URL} \
    PIP_EXTRA_INDEX_URL=${PIP_EXTRA_INDEX_URL} \
    PIP_TRUSTED_HOST=${PIP_TRUSTED_HOST}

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
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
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

RUN rm /usr/lib/python3.14/EXTERNALLY-MANAGED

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
