#!/usr/bin/env bash
# Installs the reference CNI plugins and flannel, starts the probe pod on the
# control-plane node, then leaves a stale CNI configuration file on the worker
# node that sorts before flannel's file. The shuttle pod on the worker node
# then cannot get a network, because the runtime calls the missing plugin
# calico.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-010-01-01}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
bootstrap_directory="$(cd "$(dirname "$0")" && pwd)"
download_checked() {
  local url="$1" checksum="$2" target="$3"
  curl --fail --silent --show-error --location --retry 5 --retry-all-errors --retry-delay 5 --max-time 120 "$url" -o "$target"
  python3 - "$target" "$checksum" <<'CHECKSUM'
import hashlib, sys
assert hashlib.sha256(open(sys.argv[1], 'rb').read()).hexdigest() == sys.argv[2], 'Checksum differs'
CHECKSUM
}
work_directory="$(mktemp -d)"
trap 'rm -rf "$work_directory"' EXIT
kubectl apply -f "$bootstrap_directory/manifests/cni-plugins.yaml"
kubectl -n kube-system rollout status daemonset/cni-plugins --timeout=300s
# flannel exits at start when /proc/sys/net/bridge/bridge-nf-call-iptables
# is missing. The kind nodes share the host kernel and mount /lib/modules,
# so load the br_netfilter module once from the control-plane node.
"$engine" exec "$cluster-control-plane" sh -c \
  'test -e /proc/sys/net/bridge/bridge-nf-call-iptables || modprobe br_netfilter'
download_checked "https://github.com/flannel-io/flannel/releases/download/v0.28.11/kube-flannel.yml" "bc9e5462c8d09ee79d5bf29cefd9e31a6da109fbdebc358cca957d4ea0328133" "$work_directory/kube-flannel.yml"
kubectl apply -f "$work_directory/kube-flannel.yml"
kubectl -n kube-flannel rollout status daemonset/kube-flannel-ds --timeout=300s
kubectl wait --for=condition=Ready nodes --all --timeout=180s
kubectl -n kube-system rollout status deployment/coredns --timeout=300s
sed "s/CONTROL_PLANE_NODE/$cluster-control-plane/" "$bootstrap_directory/manifests/start.yaml" | kubectl apply -f -
kubectl -n starfleet-083-010-01-01 rollout status deployment/probe --timeout=180s
"$engine" exec "$cluster-worker" rm -rf /root/cni-backup
"$engine" exec -i "$cluster-worker" sh -c 'cat > /etc/cni/net.d/05-old-net.conflist' < "$bootstrap_directory/05-old-net.conflist"
sed "s/WORKER_NODE/$cluster-worker/" "$bootstrap_directory/manifests/shuttle.yaml" | kubectl apply -f -
