#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-050-01-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/networkattachmentdefinition-static-net.yaml"
kubectl apply -f "$solution_directory/pod-beacon.yaml"
kubectl apply -f "$solution_directory/pod-marker.yaml"
kubectl -n starfleet-083-050-01-02 wait --for=condition=Ready pod/beacon pod/marker --timeout=180s
