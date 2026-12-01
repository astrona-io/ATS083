#!/usr/bin/env bash
# Reference solution: add the bandwidth plugin to the flannel chain, restart
# the flannel DaemonSet so install-cni writes the new conflist on both nodes,
# then start the pod tender with bandwidth limits. Run only by `astrona test`.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-02-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/configmap-kube-flannel-cfg.yaml"
kubectl -n kube-flannel rollout restart daemonset/kube-flannel-ds
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
kubectl apply -f "$solution_directory/pod-tender.yaml"
kubectl -n starfleet-083-010-02-02 wait --for=condition=Ready pod/tender --timeout=180s
