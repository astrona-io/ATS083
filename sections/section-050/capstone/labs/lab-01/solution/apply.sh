#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-050-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl -n starfleet-083-050-cap delete pod relay --ignore-not-found --wait=true
kubectl apply -f "$solution_directory/pod-relay.yaml"
kubectl apply -f "$solution_directory/networkattachmentdefinition-backend-net.yaml"
kubectl apply -f "$solution_directory/pod-gateway.yaml"
kubectl -n starfleet-083-050-cap wait --for=condition=Ready pod/relay --timeout=180s
kubectl -n outpost-083-050-cap wait --for=condition=Ready pod/gateway --timeout=180s
