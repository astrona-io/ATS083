#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-040-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/service-probe.yaml"
# dnsPolicy, dnsConfig and hostNetwork cannot change on a running pod: delete and create again.
kubectl -n starfleet-083-040-cap delete pod shuttle beacon --ignore-not-found --wait=true
kubectl apply -f "$solution_directory/pod-shuttle.yaml"
kubectl apply -f "$solution_directory/pod-beacon.yaml"
kubectl -n starfleet-083-040-cap wait --for=condition=Ready pod/shuttle pod/beacon --timeout=180s
