# Registry override for internal builds. The default is public quay.io, so
# `docker build .` without arguments is unchanged. This image is a local codegen
# tool, not a shipped artifact.
#
# Internal build example:
#   docker build --build-arg QUAY_REGISTRY=<mirror>/quay.io -t operator-sdk-ext .
ARG QUAY_REGISTRY=quay.io

FROM ${QUAY_REGISTRY}/operator-framework/operator-sdk:v1.42@sha256:b7378eb179b97fbdf1ff1304e86f62e9ff9f9c2d0089464111ce8eddd39e2013

RUN microdnf install -y --nodocs \
    gcc \
    git \
    && microdnf clean all

ENTRYPOINT ["/bin/bash"]