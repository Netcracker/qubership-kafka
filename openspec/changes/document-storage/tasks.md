# Tasks

## 1. Specs

- [x] 1.1 Sync `storage/persistent-volumes` into `openspec/specs/`. Verify `openspec validate document-storage --strict` and `check_openspec_naming.py` report no errors.

## 2. Link existing tests

- [x] 2.1 No integration test covers this capability.

## 3. Resolve differences

- [ ] 3.1 Confirm the labels-only case (claims created, `emptyDir` mounted). If confirmed, mount the claim when `kafka.storage.labels` is set, with an operator unit test, and add the labels-only case to `broker-volume-claims`. Keep existing deployments working (backward compatible).
- [ ] 3.2 Document the `emptyDir` class name value in `docs/public/installation.md`.

## 4. Cover scenarios without tests

- [ ] 4.1 Operator unit tests for `broker-volume-claims` (class, volumes), `ephemeral-broker-storage` (both scenarios) and `broker-placement-by-node`, if not yet covered.
- [ ] 4.2 Pipeline test case for `volume-expansion/size-increase-grows-broker-volumes` on an expandable storage class.
- [ ] 4.3 Confirm against the operator what happens on a non-expandable storage class and on a lowered `kafka.storage.size`, then make `volume-expansion/storage-class-without-expansion-leaves-the-broker-unchanged` and `volume-shrinking-has-no-effect` match (unit tests are enough).
- [ ] 4.4 Cross-check `volume-expansion` against `storage/pvc-resize`: a claim carrying `pvc-changed-by-job-from` fails the reconcile before expansion runs. Add a scenario to whichever spec is missing it.
