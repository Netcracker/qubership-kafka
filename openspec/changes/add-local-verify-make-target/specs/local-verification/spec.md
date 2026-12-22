# Spec Delta

## Purpose

Lets contributors and agents run the repository's CI image build locally with
one command before submitting a change, without waiting for GitHub Actions.

## ADDED Requirements

### Requirement: Single local verification command
The repository root SHALL provide a `make verify` command that runs `act`
from the repository root with no workflow or job arguments of its own, so the
workflow, job and runner options are taken from `.actrc` (currently the
`multiplatform_build` job of `.github/workflows/build.yml`). The command MUST
exit non-zero when the run fails.

#### Scenario: Build job runs locally
- **WHEN** a user runs `make verify` from the repository root with Docker available
- **THEN** `act` runs the `multiplatform_build` job of `.github/workflows/build.yml` selected by `.actrc`
- **AND** the runner options from `.actrc` are applied

#### Scenario: Selection follows .actrc
- **WHEN** the workflow or job in `.actrc` is changed
- **THEN** `make verify` runs the newly configured workflow or job without changes to the `Makefile`

#### Scenario: Run failure is reported
- **WHEN** the run fails under `act`, for example because Docker is not available
- **THEN** `make verify` exits with a non-zero status

### Requirement: Existing act installation is reused
When an `act` executable is already available on the machine, `make verify`
SHALL use it as-is, regardless of its version, and MUST NOT download or
install another copy.

#### Scenario: act on PATH
- **WHEN** `act` is found on the user's PATH
- **THEN** `make verify` runs that `act`
- **AND** nothing is downloaded or written to `./bin`

#### Scenario: act previously installed locally
- **WHEN** `act` is not on PATH but `./bin/act` exists and runs
- **THEN** `make verify` runs `./bin/act` without reinstalling it

### Requirement: Pinned act installed only when absent
When no working `act` is found, `make verify` SHALL install exactly the
version set by `ACT_VERSION` into `./bin` from that version's official install
script, then continue with the build. The version MUST be overridable on the
command line.

#### Scenario: No act on the machine
- **WHEN** neither PATH nor `./bin` provides a working `act`
- **THEN** `make verify` installs `act` at `ACT_VERSION` into `./bin`
- **AND** runs the build job with the installed copy

#### Scenario: Version override
- **WHEN** a user runs `make verify ACT_VERSION=<tag>` on a machine without `act`
- **THEN** the `<tag>` release of `act` is installed

### Requirement: Local secrets are not committed
The repository SHALL ignore the `.secrets` file that `act` reads secrets
from, so that tokens supplied for local runs cannot be committed by accident.

#### Scenario: Secrets file is ignored
- **WHEN** a user creates `.secrets` in the repository root
- **THEN** `git status` does not list it as an untracked file

### Requirement: Agent guidance references the command
`AGENTS.md` SHALL instruct contributors to run `make verify` from the
repository root before submitting a change, and SHALL state its prerequisites
(Docker) and where local secrets go.

#### Scenario: Guidance present
- **WHEN** an agent reads `AGENTS.md`
- **THEN** it finds a Local Verification section naming `make verify`, the Docker prerequisite and the `.secrets` file
