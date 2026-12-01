#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-020-02-01}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
worker="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')"
# Keep the files of addresses that a pod on the worker still holds; remove the rest.
live_ips="$(kubectl get pods -A --field-selector "spec.nodeName=$worker" -o jsonpath='{range .items[?(@.status.podIP)]}{.status.podIP} {end}')"
"$engine" exec "$cluster-worker" sh -c '
  set -eu
  cd /var/lib/cni/networks/cbr0
  for file in *.*.*.*; do
    case " $1 " in *" $file "*) continue ;; esac
    rm -f "$file"
  done' sh "$live_ips"
kubectl -n starfleet-083-020-02-01 rollout status deployment/crew --timeout=300s
