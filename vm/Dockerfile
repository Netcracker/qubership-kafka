FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends openssh-client \
    && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir ansible-core==2.19.4
WORKDIR /opt/kafka-vm
COPY deploy.py ./
COPY ansible/ ./ansible/
CMD ["python", "deploy.py", "--help"]
