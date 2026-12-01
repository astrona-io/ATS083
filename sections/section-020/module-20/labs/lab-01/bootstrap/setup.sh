#!/usr/bin/env bash
# Creates the starting state of this lab on the empty kind cluster.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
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
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-020-02-01}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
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
kubectl -n local-path-storage rollout status deployment/local-path-provisioner --timeout=300s
kubectl apply -f "$bootstrap_directory/manifests/start.yaml"
kubectl -n starfleet-083-020-02-01 rollout status deployment/probe --timeout=180s
worker_cidr="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].spec.podCIDR}')"
[[ "$worker_cidr" == *.0/24 ]] || { printf 'Unexpected worker range: %s\n' "$worker_cidr" >&2; exit 1; }
prefix="${worker_cidr%.0/24}"
plant_stale() {
  # Each stale file names a free address and holds a container ID that no sandbox has.
  "$engine" exec "$cluster-worker" sh -c '
    set -eu
    directory=/var/lib/cni/networks/cbr0
    mkdir -p "$directory"
    for host in $(seq "$2" "$3"); do
      file="$directory/$1.$host"
      [ -e "$file" ] && continue
      id=$(head -c 32 /dev/urandom | od -An -tx1 | tr -d " \n")
      printf "%s\r\neth0" "$id" > "$file"
    done' sh "$prefix" "$1" "$2"
}
# Fill every free address of the worker range (host-local hands out .2 to .254).
plant_stale 2 254
kubectl apply -f "$bootstrap_directory/manifests/crew.yaml"
