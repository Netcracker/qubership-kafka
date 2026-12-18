FROM telegraf:1.40.4-alpine@sha256:cf86d98a43dc341ef551f0ed9e7d0e77363ef8be1de2fb6de4fb4103fb415da1

ENV KMM_MONITORING_HOME=/opt/kafka-mirror-maker-monitoring \
    MONITORING_LOGS=/tmp/monitoring/logs

RUN mkdir -p ${KMM_MONITORING_HOME}

COPY docker/config/requirements.txt ${KMM_MONITORING_HOME}/requirements.txt
COPY exec-scripts/ ${KMM_MONITORING_HOME}/exec-scripts/

# Set the Alpine version to 3.24
RUN echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/main" > /etc/apk/repositories && \
    echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/community" >> /etc/apk/repositories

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
