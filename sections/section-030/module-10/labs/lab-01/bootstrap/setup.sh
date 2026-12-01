#!/usr/bin/env bash
# Starting state: flannel, the probe Service and the shuttle pod. Then, from
# the node, the bootstrap removes the default route of shuttle and sets a wrong
# MTU on its eth0, so shuttle can no longer reach the Service.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-030-01-01}"
namespace=starfleet-083-030-01-01
wrong_mtu=1280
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

# Remember the running pod, so the graders can tell a repair from a new pod.
uid="$(kubectl -n "$namespace" get pod shuttle -o jsonpath='{.metadata.uid}')"
kubectl annotate namespace "$namespace" "astrona.io/shuttle-uid=$uid" --overwrite

# The control-plane node is tainted, so shuttle runs on the worker node.
node="$(kubectl -n "$namespace" get pod shuttle -o jsonpath='{.spec.nodeName}')"
if [[ "$node" != "$cluster-worker" ]]; then
  printf 'shuttle runs on %s, expected %s\n' "$node" "$cluster-worker" >&2
  exit 1
fi
"$engine" exec "$cluster-worker" bash -c '
  set -euo pipefail
  namespace="$1" wrong_mtu="$2"
  . /run/flannel/subnet.env
  if [[ "$FLANNEL_MTU" == "$wrong_mtu" ]]; then
    echo "flannel already uses MTU $wrong_mtu; the lab needs another value" >&2
    exit 1
  fi
  pod_id="$(crictl pods --name "^shuttle\$" --namespace "^$namespace\$" --state ready -q)"
  container_id="$(crictl ps --pod "$pod_id" --name "^client\$" -q)"
  pid="$(crictl inspect "$container_id" | jq -r .info.pid)"
  nsenter -t "$pid" -n ip route del default
  nsenter -t "$pid" -n ip link set dev eth0 mtu "$wrong_mtu"
' bash "$namespace" "$wrong_mtu"
