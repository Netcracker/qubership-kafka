FROM ghcr.io/netcracker/qubership-backup-daemon-go:0.1.32

ENV KAFKA_HOME=/opt/kafka \
    KAFKA_BACKUP=/opt/kafka/backup-storage



RUN echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/main" > /etc/apk/repositories && \
    echo "https://dl-cdn.alpinelinux.org/alpine/v3.24/community" >> /etc/apk/repositories

COPY backup-daemon.conf /etc/backup-daemon.conf
COPY docker/requirements.txt ${KAFKA_HOME}/requirements.txt
COPY scripts/ ${KAFKA_HOME}/scripts/

RUN set -x \
    && apk add --update --no-cache \
    python3 \
    py3-requests \
    py3-pip \
    && if pip3 install --help | grep -q -- '--break-system-packages'; then PIP_BREAK_FLAG='--break-system-packages'; else PIP_BREAK_FLAG=''; fi \
    && pip3 install --no-cache-dir ${PIP_BREAK_FLAG} --upgrade pip==26.2.2 \
    && pip3 install --no-cache-dir ${PIP_BREAK_FLAG} setuptools \
    && pip3 install --no-cache-dir ${PIP_BREAK_FLAG} -r ${KAFKA_HOME}/requirements.txt \
    && rm -rf /var/cache/apk/*


# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

RUN chmod +x ${KAFKA_HOME}/scripts/*.py

USER 1000:0
VOLUME ["${KAFKA_BACKUP}"]
