#!/usr/bin/env bash
# Reference solution: install flannel v0.28.11 from its release manifest, wait
# for the nodes and CoreDNS, then start probe on the control-plane node and
# shuttle on the worker node. Run only by `astrona test`.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
# GitHub release downloads sometimes fail once with an unusual status code,
# so try the same apply up to five times.
for attempt in 1 2 3 4 5; do
  if kubectl apply -f https://github.com/flannel-io/flannel/releases/download/v0.28.11/kube-flannel.yml; then
    break
  fi
  if [[ "$attempt" == 5 ]]; then
    printf 'Could not apply kube-flannel.yml after 5 tries\n' >&2
    exit 1
  fi
  sleep 5
done
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl -n kube-system rollout status deployment/coredns --timeout=300s
control_plane_node="$(kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].metadata.name}')"
worker_node="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')"
sed -e "s/<CONTROL_PLANE_NODE>/$control_plane_node/" -e "s/<WORKER_NODE>/$worker_node/" "$solution_directory/pods.yaml" | kubectl apply -f -
kubectl -n starfleet-083-010-02-01 wait --for=condition=Ready pod/probe pod/shuttle --timeout=180s
