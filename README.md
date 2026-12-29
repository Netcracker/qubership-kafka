The following topics are covered in this chapter:

<!-- TOC -->
* [Kafka Service](#kafka-service)
  * [Repository structure](#repository-structure)
  * [How to start](#how-to-start)
    * [Deploy to k8s](#deploy-to-k8s)
      * [Pure helm](#pure-helm)
    * [Smoke tests](#smoke-tests)
    * [How to debug](#how-to-debug)
      * [Kafka Operator](#kafka-operator)
      * [Kafka-Services Operator](#kafka-services-operator)
    * [How to troubleshoot](#how-to-troubleshoot)
  * [Evergreen strategy](#evergreen-strategy)
  * [Useful links](#useful-links)
  * [AI Agents Information](#ai-agents-information)
<!-- TOC -->

# Kafka Service

## Repository structure

* `./backup-daemon` - directory with the backup daemon used to back up and restore Kafka data.
* `./crd-init` - directory with the image and script that install Custom Resource Definitions.
* `./demo` - directory with `docker-compose` setup to run Kafka and related services locally.
* `./docker-akhq` - directory with the AKHQ (Kafka web UI) Docker image.
* `./docker-cruise-control` - directory with the Cruise Control Docker image.
* `./docker-kafka` - directory with the Kafka 3.x and 4.x Docker images.
* `./docker-transfer` - directory with Dockerfiles of the images used to ship Helm charts and documentation.
* `./docs` - directory containing project documentation.
* `./integration-tests` - directory with Robot Framework integration test cases.
* `./lag-exporter` - directory with the Kafka consumer lag exporter image.
* `./mirror-maker` - directory with the MirrorMaker image and its extension for cross-cluster replication.
* `./mirror-maker-monitoring` - directory with the MirrorMaker monitoring image and metric collection scripts.
* `./monitoring` - directory with the Kafka monitoring image and metric collection scripts.
* `./operator` - directory with operator source code used for running Kafka and related services.

## How to start

### Deploy to k8s

#### Pure helm

1. Build operator and integration tests, if you need non-master versions.
2. Prepare kubeconfig on you host machine to work with target cluster.
3. Prepare `sample.yaml` file with deployment parameters, which should contains custom docker images if it is needed.
4. Store `sample.yaml` file in `operator/charts/helm/kafka` or `operator/charts/helm/kafka-service` directory.
5. Go to `operator/charts/helm/kafka` or `operator/charts/helm/kafka-service` directory.
6. Run the following command if you deploy Kafka only:

     ```sh
     # Run in operator/charts/helm/kafka directory
     helm install kafka ./ -f sample.yaml -n <TARGET_NAMESPACE>
     ```

7. Run the following command if you deploy Kafka's supplementary services only:

     ```sh
     # Run in operator/charts/helm/kafka-service directory
     helm install kafka-service ./ -f sample.yaml -n <TARGET_NAMESPACE>
     ```

Integration tests (including ATP Storage for S3-compatible report upload) are documented in the [Installation guide - Integration Tests](/docs/public/installation.md#integration-tests) section.

### Smoke tests

There is no smoke tests.

### How to debug

#### Kafka Operator

To debug Operator in VSCode you can use `Launch Kafka Operator` configuration which is already defined in 
`.vscode/launch.json` file.

The developer should configure environment variables: 

* `KUBECONFIG` - developer should **need to define** `KUBECONFIG` environment variable
  which should contains path to the kube-config file. It can be defined on configuration level
  or on the level of user's environment variables.
* `WATCH_NAMESPACE` - namespace, in which custom resources should be proceeded.
* `OPERATOR_NAMESPACE` - namespace, where Kafka should be proceeded.

#### Kafka-Services Operator

To debug Operator in VSCode you can use `Launch Kafka-Services Operator` configuration which is already defined in 
`.vscode/launch.json` file.

The developer should configure environment variables: 

* `KUBECONFIG` - developer should **need to define** `KUBECONFIG` environment variable
  which should contains path to the kube-config file. It can be defined on configuration level
  or on the level of user's environment variables.
* `WATCH_NAMESPACE` - namespace, in which custom resources should be proceeded.
* `OPERATOR_NAMESPACE` - namespace, where Kafka-Services should be proceeded.

> **Note:** The `secondaryApiGroup` parameter was added to enable listening to several API groups with the same CR type.

### How to troubleshoot

There are no well-defined rules for troubleshooting, as each task is unique, but there are some tips that can do:

* Deploy parameters.
* Application manifest.
* Logs from all Kafka and Kafka-Services pods: operators, Kafka and others.

Also, developer can take a look on [Troubleshooting guide](/docs/public/troubleshooting.md).

## Evergreen strategy

To keep the component up to date, the following activities should be performed regularly:

* Vulnerabilities fixing.
* Kafka or Kafka supplementary services upgrade.
* Bug-fixing, improvement and feature implementation for operator and other related supplementary services.

## Useful links

* [Installation guide](/docs/public/installation.md) (Helm parameters, including integration tests and ATP Storage).
* [Troubleshooting guide](/docs/public/troubleshooting.md).
* [Architecture Guide](/docs/public/architecture.md).
* [Internal Developer Guide](/docs/internal/developing.md).

## AI Agents Information

[AGENTS.md](/AGENTS.md)
