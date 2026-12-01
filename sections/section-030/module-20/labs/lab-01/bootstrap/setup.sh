#!/usr/bin/env bash
# Starting state: flannel, the probe Service and the shuttle pod. Then, on the
# worker node, the bootstrap adds an iptables rule in the raw table and an
# nftables table that both drop TCP port 9898, so the Service stops working.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-030-02-01}"
namespace=starfleet-083-030-02-01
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
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl -n "$namespace" rollout status deployment/probe --timeout=180s
kubectl -n "$namespace" wait --for=condition=Ready pod/shuttle --timeout=120s

# The control-plane node is tainted, so the lab pods run on the worker node.
for pod in shuttle "$(kubectl -n "$namespace" get pods -l app=probe -o jsonpath='{.items[0].metadata.name}')"; do
  node="$(kubectl -n "$namespace" get pod "$pod" -o jsonpath='{.spec.nodeName}')"
  if [[ "$node" != "$cluster-worker" ]]; then
    printf '%s runs on %s, expected %s\n' "$pod" "$node" "$cluster-worker" >&2
    exit 1
  fi
done
"$engine" exec "$cluster-worker" iptables -t raw -I PREROUTING -p tcp --dport 9898 -j DROP
"$engine" exec "$cluster-worker" nft add table inet node-guard
"$engine" exec "$cluster-worker" nft add chain inet node-guard forward '{ type filter hook forward priority filter; policy accept; }'
"$engine" exec "$cluster-worker" nft add rule inet node-guard forward tcp dport 9898 drop
