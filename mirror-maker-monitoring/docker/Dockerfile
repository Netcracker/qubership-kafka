# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base image
# resolves through the Docker daemon registry mirror and stays literal here.
#
# Internal build example:
#   docker build \
#     --build-arg APK_REPO=<mirror>/alpine \
#     --build-arg PIP_INDEX_URL=<mirror>/api/pypi/simple \
#     -t qubership-kafka-mirror-maker-monitoring .
FROM telegraf:1.40.2-alpine@sha256:4a62bd294bf2f4c1e3781194fe7b625b7e527244eeb31afd5758227914a16229

ARG APK_REPO=""
# The telegraf base image ships outdated Alpine. ALPINE_VER selects the Alpine branch
# the apk repositories below point at, and `apk upgrade` moves the packages to it.
# An empty value keeps the base image's release.
ARG ALPINE_VER="3.24"
ARG PIP_INDEX_URL=https://pypi.org/simple

ENV KMM_MONITORING_HOME=/opt/kafka-mirror-maker-monitoring \
    MONITORING_LOGS=/tmp/monitoring/logs

RUN mkdir -p ${KMM_MONITORING_HOME}

COPY docker/config/requirements.txt ${KMM_MONITORING_HOME}/requirements.txt
COPY exec-scripts/ ${KMM_MONITORING_HOME}/exec-scripts/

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

# Install misc. tools
RUN set -x \
    && apk add --upgrade --no-cache \
        tini \
        python3 \
        apk-tools \
        gettext

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

# The marker path follows the Python version the base image ships, so -f keeps
# this step valid when no marker is present.
RUN rm -f /usr/lib/python3*/EXTERNALLY-MANAGED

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
