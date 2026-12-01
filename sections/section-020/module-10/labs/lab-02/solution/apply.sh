#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-01-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/service-beacon.yaml"
kubectl -n starfleet-083-020-01-02 patch service lantern --type merge -p '{"spec":{"ipFamilyPolicy":"PreferDualStack"}}'
worker="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')"
worker_cidrs="$(kubectl get node "$worker" -o jsonpath='{.spec.podCIDRs[*]}' | tr ' ' ',')"
shuttle_ips="$(kubectl -n starfleet-083-020-01-02 get pod shuttle -o jsonpath='{.status.podIPs[*].ip}' | tr ' ' ',')"
kubectl -n starfleet-083-020-01-02 create configmap family-report \
  --from-literal=worker-pod-cidrs="$worker_cidrs" \
  --from-literal=shuttle-pod-ips="$shuttle_ips" \
  --dry-run=client -o yaml | kubectl apply -f -
