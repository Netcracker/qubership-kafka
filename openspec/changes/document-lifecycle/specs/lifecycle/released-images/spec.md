# Spec Delta

## Purpose

A release is only reproducible if the running cluster uses exactly the images that release defines. A component
left on an older image is a silent configuration drift that hides which code is actually in production, so the
deployed images have to be checkable after every install and upgrade.

## ADDED Requirements

### Requirement: Deployed images match the release

Every workload the `kafka` and `kafka-service` charts install SHALL run each of its containers with the image the
installed release defines for that container. A container running any other image tag SHALL be reportable as a
mismatch, naming the workload, the container, the expected image and the image actually in use.

The list of workloads to check, with the expected image of each, SHALL be readable from the deployed
installation rather than assembled by hand, and SHALL cover every component the release installs.

#### Scenario: Deployed images match the release

- **WHEN** the release is installed and the image check runs
- **THEN** each monitored resource's container uses the image tag the release defines

#### Scenario: Changed image tag is reported as a mismatch

- **WHEN** one workload's container is changed to an image tag the release does not define and the image check
  runs
- **THEN** the check fails and names that workload, its container, the expected image and the image in use

## Known Issues

These describe current behaviour that is considered wrong or incomplete. They are not requirements.

- The `Get Image Tag` keyword of `image_tests.robot` reads the third `:`-separated part of the image reference, so
  it only works for images of the form `host:port/name:tag` and fails for `name:tag`.
