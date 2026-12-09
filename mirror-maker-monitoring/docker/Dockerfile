# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base image
# resolves through the Docker daemon registry mirror and stays literal here.
#
# Internal build example:
#   docker build \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg PIP_INDEX_URL=<mirror>/api/pypi/simple \
#     --build-arg PIP_TRUSTED_HOST=<mirror-host> \
#     -t qubership-kafka-mirror-maker-monitoring .
ARG APK_REPO=""
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

FROM telegraf:1.40.2-alpine

ARG APK_REPO
ARG PIP_INDEX_URL
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

ENV PIP_INDEX_URL=${PIP_INDEX_URL} \
    PIP_EXTRA_INDEX_URL=${PIP_EXTRA_INDEX_URL} \
    PIP_TRUSTED_HOST=${PIP_TRUSTED_HOST}

ENV KMM_MONITORING_HOME=/opt/kafka-mirror-maker-monitoring \
    MONITORING_LOGS=/tmp/monitoring/logs

RUN mkdir -p ${KMM_MONITORING_HOME}

COPY docker/config/requirements.txt ${KMM_MONITORING_HOME}/requirements.txt
COPY exec-scripts/ ${KMM_MONITORING_HOME}/exec-scripts/

RUN set -eu; \
    if [ -n "$APK_REPO" ]; then \
      alpine_release="$(cat /etc/alpine-release)"; \
      apk_mirror="${APK_REPO%/}/v${alpine_release%.*}"; \
      printf '%s\n' "$apk_mirror/main" "$apk_mirror/community" > /etc/apk/repositories; \
    fi

# Install misc. tools
RUN set -x \
    && apk add --upgrade --no-cache \
        tini \
        python3 \
        apk-tools \
        gettext

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

RUN rm /usr/lib/python3.14/EXTERNALLY-MANAGED

RUN set -x \
    && python3 -m ensurepip \
    && rm -r /usr/lib/python*/ensurepip \
    && pip3 install --upgrade pip setuptools \
    && pip3 install -r ${KMM_MONITORING_HOME}/requirements.txt \
    && chmod -R 777 ${KMM_MONITORING_HOME}/exec-scripts

USER 1000:0
WORKDIR ${KMM_MONITORING_HOME}

ENTRYPOINT ["/sbin/tini", "--", "/entrypoint.sh"]
CMD ["telegraf"]
