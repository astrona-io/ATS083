#!/usr/bin/env bash
# Installs the reference CNI plugins on both nodes but no network plugin,
# leaves a stale CNI configuration file on the worker node and creates the
# lab namespace. The control-plane node stays NotReady.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-010-cap}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$bootstrap_directory/manifests/cni-plugins.yaml"
kubectl -n kube-system rollout status daemonset/cni-plugins --timeout=300s
# flannel exits at start when /proc/sys/net/bridge/bridge-nf-call-iptables
# is missing. The kind nodes share the host kernel and mount /lib/modules,
# so load the br_netfilter module once from the control-plane node.
"$engine" exec "$cluster-control-plane" sh -c \
  'test -e /proc/sys/net/bridge/bridge-nf-call-iptables || modprobe br_netfilter'
"$engine" exec -i "$cluster-worker" sh -c 'cat > /etc/cni/net.d/05-old-net.conflist' < "$bootstrap_directory/05-old-net.conflist"
kubectl apply -f "$bootstrap_directory/manifests/namespace.yaml"
