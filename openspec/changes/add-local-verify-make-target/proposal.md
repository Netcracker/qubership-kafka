# Proposal

## Why

Contributors and AI agents can only find out whether their changes break the
image build by pushing and waiting for GitHub Actions. A single local entry
point that runs the same build workflow shortens that feedback loop and
gives `AGENTS.md` one concrete command to require before submitting.

## What Changes

- Add a root `Makefile` with one user-facing target, `make verify`, that runs
  [act](https://github.com/nektos/act) locally with everything configured by
  `.actrc` (currently the `multiplatform_build` job of
  `.github/workflows/build.yml` and the runner options).
- `make verify` uses any `act` already available on the machine. Only when
  none is found does it install the pinned version (`ACT_VERSION`, currently
  `v0.2.99`) into `./bin`, which is already git-ignored.
- Add `.secrets` (the file `act` reads secrets from by default) to
  `.gitignore` so local tokens cannot be committed.
- Add a "Local Verification" section to `AGENTS.md` and list the root
  `Makefile` in the repository layout.

No existing behavior, chart, CRD or workflow changes. Not breaking.

## Capabilities

### New Capabilities

- `local-verification`: Running the repository's CI build workflow locally
  through a single `make verify` command, including provisioning of the
  `act` tool and protection of local secrets.

### Modified Capabilities

None.

## Impact

- New file: `Makefile` (repository root).
- Modified: `.gitignore`, `AGENTS.md`.
- Uses the existing `.actrc` and `.github/workflows/build.yml` unchanged.
- New developer dependency: Docker (required by `act`); `curl` and `bash`
  only when `act` has to be installed.
- `operator/Makefile` is unaffected.
