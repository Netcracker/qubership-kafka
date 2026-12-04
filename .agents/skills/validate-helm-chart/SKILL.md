---
name: validate-helm-chart
description: >
  Runbook that reproduces the Helm lint and Helm template checks of the Kafka and Kafka Service charts locally. Load when changing anything under `operator/charts/`, adding or editing a values profile, or reproducing a failed `Pre-check: Helm Lint` or `Pre-check: Helm Template` check.
---

# Validate the Helm charts

Use this skill after changing anything under `operator/charts/`. It reproduces
the `Pre-check: Helm Lint` and `Pre-check: Helm Template` checks for the `kafka`
and `kafka-service` charts. It needs Helm 3 and a Bash shell (Git Bash on
Windows), but no Kubernetes cluster. Run both steps from the repository root.

## Runbook

1. Lint both charts with their default values:

   ```bash
   helm lint operator/charts/helm/kafka operator/charts/helm/kafka-service
   ```

2. Render each chart with each of its values profiles:

   ```bash
   charts=operator/charts/helm
   (
     status=0
     profiles=$(find "$charts" -mindepth 3 -maxdepth 3 -type f \
       -path '*/values-profiles/*' \( -name '*.yaml' -o -name '*.yml' \) | sort)
     for profile in $profiles; do
       # A profile belongs to the chart that contains its values-profiles/ folder.
       chart=${profile%/values-profiles/*}
       if helm template "${chart##*/}" "$chart" -f "$profile" \
           --api-versions gateway.networking.k8s.io/v1 > /dev/null; then
         echo "PASS $profile"
       else
         echo "FAIL $profile"
         status=1
       fi
     done
     exit "$status"
   )
   ```

Both steps must exit with code 0. The second step renders every profile, even
after one fails, and prints one `PASS` or `FAIL` line for each. Warnings and
`[INFO]` messages do not fail either step.