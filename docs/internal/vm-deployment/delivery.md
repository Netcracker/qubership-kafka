# CI and GitOps delivery for Kafka VMs

## Stage 1 — test locally

Use [the Windows dev-kit or the Linux runner](../../../vm/README.md).
The same deploy.py and Ansible roles run in CI. The vm-checks GitHub
workflow builds the runner, checks the packaged Ansible playbook and runs
the placement and template tests on VM-related pull requests.

## Stage 2 - package the installer

Use vm/Dockerfile to build the Ansible runner. Pin the runner, Kafka,
AKHQ and Monitoring images for each release. A delivery system such as
[Git System Follower](https://github.com/Netcracker/qubership-git-system-follower)
can install a GitLab pipeline that runs the installer. Use the runner
image for the job and set KAFKA_VM_KAFKA_IMAGE, KAFKA_VM_AKHQ_IMAGE
and KAFKA_VM_MONITORING_IMAGE to the runtime image references.

## Stage 3 - deploy the cluster

Use GitLab Settings → CI/CD → Variables in the generated project.
Create protected File variables with expansion disabled. Keep the
deployment branch protected. The runner must reach every VM over SSH.

| File variable | Content |
| --- | --- |
| KAFKA_VALUES | Site YAML from [installation](install.md). Omit dockerImage fields and vm.sshKey |
| KAFKA_SSH_KEY | OpenSSH private key |
| KAFKA_KNOWN_HOSTS | Verified SSH host keys for all VMs |

Run a new web pipeline on that branch, choose OPERATION and start the
manual job. Use install initially, verify for checks, services for placement
and upgrade after an image change. The three image variables override local image settings. Ansible uses the resolved references in Compose.
The GitLab runner needs pull access to its image. Docker on each destination
VM needs access to its own images or preloaded copies.

No site values commit is required. Updating a File variable alone does
not deploy anything. This is a Git-managed pipeline with manual deployment.
GSF manages the generated files. For a release change, update the pipeline, review the generated image references and run upgrade.
