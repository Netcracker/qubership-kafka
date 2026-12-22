# Tasks

## 1. act provisioning

- [x] 1.1 Add root `Makefile` variables `ROOT_DIR`, `LOCALBIN`, `ACT_VERSION` (`v0.2.99`), `ACT_INSTALL_URL` (pinned to the `ACT_VERSION` tag) and `ACT` (PATH first, then `./bin/act`); verify `make -n verify` prints the resolved `act` path
- [x] 1.2 Add the `act` prerequisite target that installs `ACT_VERSION` into `./bin` only when no working `act` is found; verify `make act` on a machine with `act` on PATH prints nothing and downloads nothing
- [x] 1.3 Verify the install path: on a machine without `act`, `make verify` installs `act` into `./bin` and then runs the workflow successfully

## 2. verify target

- [x] 2.1 Add `make verify` running plain `act` from `ROOT_DIR` so the workflow, job and runner options come from `.actrc`; verify `make -n verify` shows `act` with no `-W`/`-j` arguments
- [x] 2.2 Run `make verify` end-to-end: without Docker it fails with a non-zero exit, and with Docker it completes successfully

## 3. Secrets and documentation

- [x] 3.1 Add `.secrets` to `.gitignore`; verify `git check-ignore -v .secrets` matches
- [x] 3.2 Add the "Local Verification" section and the `/Makefile` layout entry to `AGENTS.md`; verify it names `make verify`, the Docker prerequisite and `.secrets`

## Workflow follow-up

- Archive the change after review.
