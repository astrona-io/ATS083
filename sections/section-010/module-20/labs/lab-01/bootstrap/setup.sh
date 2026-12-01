#!/usr/bin/env bash
# Installs the reference CNI plugins on both nodes and creates the lab
# namespace. No network plugin is installed, so both nodes stay NotReady.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$bootstrap_directory/manifests/cni-plugins.yaml"
kubectl -n kube-system rollout status daemonset/cni-plugins --timeout=300s
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-010-02-01}"
# flannel exits at start when /proc/sys/net/bridge/bridge-nf-call-iptables
# is missing. The kind nodes share the host kernel and mount /lib/modules,
# so load the br_netfilter module once from the control-plane node.
"$engine" exec "$cluster-control-plane" sh -c \
  'test -e /proc/sys/net/bridge/bridge-nf-call-iptables || modprobe br_netfilter'
kubectl apply -f "$bootstrap_directory/manifests/namespace.yaml"
