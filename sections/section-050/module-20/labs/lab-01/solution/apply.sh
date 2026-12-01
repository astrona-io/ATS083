#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-050-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/networkattachmentdefinition-side-net-outpost.yaml"
kubectl apply -f "$solution_directory/networkattachmentdefinition-dock-net.yaml"
kubectl apply -f "$solution_directory/networkattachmentdefinition-wharf-net.yaml"
kubectl -n outpost-083-050-02-01 delete pod ferry --ignore-not-found --wait=true
kubectl -n starfleet-083-050-02-01 delete pod cutter skiff --ignore-not-found --wait=true
kubectl apply -f "$solution_directory/pod-ferry.yaml"
kubectl apply -f "$solution_directory/pod-cutter.yaml"
kubectl apply -f "$solution_directory/pod-skiff.yaml"
kubectl -n outpost-083-050-02-01 wait --for=condition=Ready pod/ferry --timeout=180s
kubectl -n starfleet-083-050-02-01 wait --for=condition=Ready pod/cutter pod/skiff --timeout=180s
