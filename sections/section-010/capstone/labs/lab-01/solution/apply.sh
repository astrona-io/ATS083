#!/usr/bin/env bash
# Reference solution: install flannel v0.28.11, add the bandwidth plugin to
# its chain, restart flannel so both nodes get the new list, move the stale
# CNI configuration file on the worker node out of /etc/cni/net.d and start probe there with an
# ingress bandwidth limit. Run only by `astrona test`.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-010-cap}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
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
kubectl apply -f "$solution_directory/configmap-kube-flannel-cfg.yaml"
kubectl -n kube-flannel rollout restart daemonset/kube-flannel-ds
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
"$engine" exec "$cluster-worker" sh -c 'mkdir -p /root/cni-backup && mv /etc/cni/net.d/05-old-net.conflist /root/cni-backup/'
kubectl wait --for=condition=Ready nodes --all --timeout=180s
worker_node="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')"
sed "s/<WORKER_NODE>/$worker_node/" "$solution_directory/pod-probe.yaml" | kubectl apply -f -
kubectl -n starfleet-083-010-cap wait --for=condition=Ready pod/probe --timeout=240s
