# Design

## Context

The repository had no root `Makefile`; `operator/Makefile` covers only
operator codegen and unit tests. An `.actrc` already exists and targets the
build workflow (`-W .github/workflows/build.yml -j multiplatform_build`) with
an amd64 container architecture and the `catthehacker/ubuntu:act-latest`
runner image. Developers use Windows (Git Bash), Linux and macOS. `bin` is
already listed in `.gitignore`.

## Goals / Non-Goals

**Goals:**
- One command, no prior setup beyond Docker.
- Reproducible `act` version when the tool has to be installed.
- Respect a developer's existing `act` installation.

**Non-Goals:**
- Running the super-linter or test pipeline workflows locally (tried and
  dropped: they need GitHub tokens and remote state, and are not reliable
  offline).
- Running `go fmt`, `go vet` or `go test`; those stay in `operator/Makefile`.
- Enforcing an exact `act` version on machines that already have one.

## Decisions

- **`.actrc` is the single source of the workflow, job and runner
  options.** The target runs plain `act` from the repository root, so what
  `make verify` runs is changed in one place and plain `act` and
  `make verify` behave the same. Alternative: pass `-W`/`-j` in the target
  too — rejected because it duplicates `.actrc` and the two could drift.
- **Lookup order: PATH, then `./bin/act`, then install.** Uses
  `command -v act` at parse time and falls back to `$(LOCALBIN)/act`. A
  working copy is detected by running `act --version`. Alternative: always
  use a pinned copy in `./bin` and reinstall on version mismatch — rejected
  at the user's request; existing installations must be left alone.
- **Install via the official `install.sh` fetched from the `ACT_VERSION`
  tag**, not `master`, with `curl --proto '=https' --tlsv1.2`. The script
  handles OS/arch detection including Windows. Alternatives: `go install`
  (requires Go, builds from source) or package managers (differ per OS).
- **`ROOT_DIR ?= $(CURDIR)`, `LOCALBIN ?= $(ROOT_DIR)/bin`.** `CURDIR` is
  built into make, needs no subshell and follows `make -C`. `act` must run
  from the repository root to find `.actrc` and `.secrets`, so the target
  `cd`s into `ROOT_DIR`.
- **Installation kept as a separate `act` prerequisite target** so
  `verify`'s recipe stays a single command.

## Risks / Trade-offs

- [`make -f path/Makefile` from another directory resolves `ROOT_DIR` to the
  caller's directory] → Documented usage is from the repository root;
  `make -C <repo>` works.
- [A pre-installed `act` of a different version may behave differently] →
  Accepted by design; users can remove it or point `ACT=` at another binary.
- [Piping a remote script into `bash`] → Script is fetched over HTTPS from
  the pinned release tag of the upstream project.
- [Removing or editing `-W`/`-j` in `.actrc` changes what `make verify`
  runs, up to running every workflow] → Intended; `.actrc` is the
  documented place to configure it.
- [Full build is slow and needs Docker with enough resources] → Inherent to
  reproducing CI; documented as a prerequisite.
