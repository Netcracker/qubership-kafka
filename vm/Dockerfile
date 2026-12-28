# The installer with all its tools: docker run ... qubership-kafka-vm apply --values /site/values.yaml
ARG BASE_IMAGE=python:3.14-alpine
FROM ${BASE_IMAGE}
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_TRUSTED_HOST=pypi.org
ARG APK_REPOSITORY=
WORKDIR /app
COPY requirements.txt ./
RUN if [ -n "$APK_REPOSITORY" ]; then printf '%s/main\n%s/community\n' "$APK_REPOSITORY" "$APK_REPOSITORY" > /etc/apk/repositories; fi \
    && apk add --no-cache bash openssh-client-default \
    && pip install --no-cache-dir -i "$PIP_INDEX_URL" --trusted-host "$PIP_TRUSTED_HOST" -r requirements.txt
# Every file by name: this directory also holds private keys on developer machines.
COPY product.yaml deploy.py values.example.yaml README.md ./
COPY config ./config
COPY playbooks ./playbooks
COPY components ./components
COPY common ./common
RUN chmod +x deploy.py
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["./deploy.py"]
CMD ["--help"]
