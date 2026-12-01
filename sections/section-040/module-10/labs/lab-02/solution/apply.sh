#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-040-01-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/service-crew.yaml"
# hostname and subdomain cannot change on a running pod: delete and create again.
kubectl -n starfleet-083-040-01-02 delete pod nav helm --ignore-not-found --wait=true
kubectl apply -f "$solution_directory/pod-nav.yaml"
kubectl apply -f "$solution_directory/pod-helm.yaml"
kubectl -n starfleet-083-040-01-02 wait --for=condition=Ready pod/nav pod/helm --timeout=180s
