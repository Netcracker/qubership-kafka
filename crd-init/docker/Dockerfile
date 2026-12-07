# Package mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base image
# resolves through the Docker daemon registry mirror and stays literal here.
#
# Internal build example:
#   docker build \
#     --build-arg APK_MAIN_REPO=<mirror>/alpine/v3.24/main \
#     --build-arg APK_COMMUNITY_REPO=<mirror>/alpine/v3.24/community \
#     --build-arg PIP_INDEX_URL=<mirror>/api/pypi/simple \
#     --build-arg PIP_TRUSTED_HOST=<mirror-host> \
#     -t qubership-kafka-crd-init .
ARG APK_MAIN_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/main
ARG APK_COMMUNITY_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/community
ARG PIP_INDEX_URL=https://pypi.org/simple
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

FROM python:3.14.8-alpine3.24

ARG APK_MAIN_REPO
ARG APK_COMMUNITY_REPO
ARG PIP_INDEX_URL
ARG PIP_EXTRA_INDEX_URL
ARG PIP_TRUSTED_HOST

ENV PIP_INDEX_URL=${PIP_INDEX_URL} \
    PIP_EXTRA_INDEX_URL=${PIP_EXTRA_INDEX_URL} \
    PIP_TRUSTED_HOST=${PIP_TRUSTED_HOST}

ENV CRD_INIT_HOME=/opt/crd-init
USER 0

COPY docker/requirements.txt requirements.txt

COPY docker/run.sh ${CRD_INIT_HOME}/run.sh

RUN printf '%s\n%s\n' "${APK_MAIN_REPO}" "${APK_COMMUNITY_REPO}" > /etc/apk/repositories && \
    apk add --update --no-cache bash build-base apk-tools
RUN pip install --no-cache-dir --upgrade pip==26.2.1 \
    && pip install --no-cache-dir "setuptools==80.10.2" "jaraco.context==6.1.0" "jaraco.text==4.2.0" "wheel==0.46.2" \
    && pip install --no-cache-dir -r requirements.txt

# Upgrade base Alpine packages to pull patched versions (e.g., binutils).
RUN apk upgrade --no-cache --available

COPY crds ${CRD_INIT_HOME}/crds
COPY crd-init.py ${CRD_INIT_HOME}/crd-init.py

RUN chmod 777 ${CRD_INIT_HOME}/run.sh
RUN chmod -R 777 ${CRD_INIT_HOME}/crds

WORKDIR ${CRD_INIT_HOME}
USER 1000:0
CMD ["/bin/sh","-ec","${CRD_INIT_HOME}/run.sh"]