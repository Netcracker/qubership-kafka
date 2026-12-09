# Registry and mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. Docker Hub base
# images resolve through the Docker daemon registry mirror and stay literal here;
# the ghcr.io base image does not, so its registry is a build argument.
#
# Internal build example:
#   docker build \
#     --build-arg GHCR_REGISTRY=<mirror>/ghcr.io \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg PIP_INDEX_URL=<mirror>/api/pypi/simple \
#     --build-arg PIP_TRUSTED_HOST=<mirror-host> \
#     -t qubership-kafka-backup-daemon .
ARG GHCR_REGISTRY=ghcr.io
ARG APK_REPO=""
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

FROM ${GHCR_REGISTRY}/netcracker/qubership-backup-daemon-go:0.1.28

ARG APK_REPO
ARG PIP_INDEX_URL
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

ENV PIP_INDEX_URL=${PIP_INDEX_URL} \
    PIP_EXTRA_INDEX_URL=${PIP_EXTRA_INDEX_URL} \
    PIP_TRUSTED_HOST=${PIP_TRUSTED_HOST}

ENV KAFKA_HOME=/opt/kafka \
    KAFKA_BACKUP=/opt/kafka/backup-storage

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

COPY backup-daemon.conf /etc/backup-daemon.conf
COPY docker/requirements.txt ${KAFKA_HOME}/requirements.txt
COPY scripts/ ${KAFKA_HOME}/scripts/

RUN set -x \
    && apk add --update --no-cache \
    python3 \
    py3-requests \
    py3-pip \
    && if pip3 install --help | grep -q -- '--break-system-packages'; then PIP_BREAK_FLAG='--break-system-packages'; else PIP_BREAK_FLAG=''; fi \
    && pip3 install --no-cache-dir ${PIP_BREAK_FLAG} setuptools \
    && pip3 install --no-cache-dir ${PIP_BREAK_FLAG} -r ${KAFKA_HOME}/requirements.txt \
    && rm -rf /var/cache/apk/*


# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

RUN chmod +x ${KAFKA_HOME}/scripts/*.py

USER 1000:0
VOLUME ["${KAFKA_BACKUP}"]
