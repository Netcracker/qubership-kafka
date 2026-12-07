# Registry and mirror overrides for internal builds. The defaults are the public
# upstreams, so `docker build .` without arguments is unchanged. The base images
# resolve through the Docker daemon registry mirror and stay literal here.
#
# Internal build example:
#   docker build \
#     --build-arg APK_MAIN_REPO=<mirror>/alpine/v3.24/main \
#     --build-arg APK_COMMUNITY_REPO=<mirror>/alpine/v3.24/community \
#     --build-arg GOPROXY=<mirror>/api/go \
#     --build-arg GOSUMDB=off \
#     -t qubership-kafka-operator .
ARG APK_MAIN_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/main
ARG APK_COMMUNITY_REPO=https://dl-cdn.alpinelinux.org/alpine/v3.24/community
ARG GOPROXY=https://proxy.golang.org,direct
ARG GOSUMDB=sum.golang.org

# Build the manager binary
FROM --platform=$BUILDPLATFORM golang:1.27.2-alpine3.24 as builder
ARG BUILDPLATFORM
ARG TARGETOS
ARG TARGETARCH
ARG GOPROXY
ARG GOSUMDB

ENV GOPROXY=${GOPROXY} \
    GOSUMDB=${GOSUMDB}

WORKDIR /workspace
# Copy the Go Modules manifests
COPY go.mod go.mod
COPY go.sum go.sum
# cache deps before building and copying source so that we don't need to re-download as much
# and so that source changes don't invalidate our downloaded layer
RUN go mod download

# Copy the go source
COPY main.go main.go
COPY api api/
COPY controllers controllers/
COPY util util/
COPY cfg cfg/
COPY workers workers/

# Tests
RUN CGO_ENABLED=0 go test -v ./...
# Build
RUN CGO_ENABLED=0 GOOS=${TARGETOS} GOARCH=${TARGETARCH} GO111MODULE=on go build -a -o manager main.go

# Use distroless as minimal base image to package the manager binary
# Refer to https://github.com/GoogleContainerTools/distroless for more details
FROM alpine:3.24

ARG APK_MAIN_REPO
ARG APK_COMMUNITY_REPO

ENV USER_UID=1001 \
    USER_NAME=kafka-service-operator \
    GROUP_NAME=kafka-service-operator

WORKDIR /
COPY --from=builder --chown=${USER_UID} /workspace/manager .

RUN printf '%s\n%s\n' "${APK_MAIN_REPO}" "${APK_COMMUNITY_REPO}" > /etc/apk/repositories

RUN set -x \
    && apk add --upgrade --no-cache \
        curl

# Avoiding vulnerabilities
RUN set -x \
    && apk add --upgrade --no-cache apk-tools

# Upgrade all tools to avoid vulnerabilities
RUN set -x && apk upgrade --no-cache --available

RUN addgroup ${GROUP_NAME} && adduser -D -G ${GROUP_NAME} -u ${USER_UID} ${USER_NAME}
USER ${USER_UID}

ENTRYPOINT ["/manager"]
