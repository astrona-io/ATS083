#!/usr/bin/env bash
# Reference solution: repair the default route and the MTU of shuttle from the
# node, then record the host end of its veth pair.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-030-01-01}"
namespace=starfleet-083-030-01-01
host_interface="$("$engine" exec "$cluster-worker" bash -c '
  set -euo pipefail
  namespace="$1"
  pod_id="$(crictl pods --name "^shuttle\$" --namespace "^$namespace\$" --state ready -q)"
  container_id="$(crictl ps --pod "$pod_id" --name "^client\$" -q)"
  pid="$(crictl inspect "$container_id" | jq -r .info.pid)"
  gateway="$(ip -4 -o addr show dev cni0 | awk "{print \$4}" | cut -d/ -f1)"
  . /run/flannel/subnet.env
  nsenter -t "$pid" -n ip route replace default via "$gateway" dev eth0
  nsenter -t "$pid" -n ip link set dev eth0 mtu "$FLANNEL_MTU"
  peer_index="$(nsenter -t "$pid" -n ip -o link show dev eth0 | sed -n "s/^[0-9]*: eth0@if\([0-9]*\):.*/\1/p")"
  ip -o link | awk -F": " -v index_number="$peer_index" "\$1 == index_number {split(\$2, name, \"@\"); print name[1]}"
' bash "$namespace")"
kubectl -n "$namespace" create configmap shuttle-path --from-literal=host-interface="$host_interface" --dry-run=client -o yaml | kubectl apply -f -
