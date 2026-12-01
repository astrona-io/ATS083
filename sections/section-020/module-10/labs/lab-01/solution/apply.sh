#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/pod-relay-worker.yaml"
kubectl apply -f "$solution_directory/pod-relay-cp.yaml"
kubectl -n starfleet-083-020-01-01 wait --for=condition=Ready pod/relay-worker pod/relay-cp --timeout=180s
args=()
for node in $(kubectl get nodes -o jsonpath='{.items[*].metadata.name}'); do
  args+=(--from-literal="$node=$(kubectl get node "$node" -o jsonpath='{.spec.podCIDR}')")
done
kubectl -n starfleet-083-020-01-01 create configmap node-ranges "${args[@]}" --dry-run=client -o yaml | kubectl apply -f -
