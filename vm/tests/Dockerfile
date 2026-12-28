# Clients for the smoke test, see ../dev-kit/deploy.sh
ARG BASE_IMAGE=python:3.12-slim
FROM ${BASE_IMAGE}
ARG PIP_INDEX_URL=https://pypi.org/simple
COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -i "$PIP_INDEX_URL" -r /tmp/requirements.txt
COPY *.py *.robot /tests/
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["robot", "--outputdir", "/results", "-v", "VALUES:/values.yaml", "/tests/smoke.robot"]
