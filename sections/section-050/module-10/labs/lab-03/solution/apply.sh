#!/usr/bin/env bash
# Reference solution: create backend-net and gateway, then record the MAC
# address of back0 in gateway and of eth0 on the node that runs gateway.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-050-01-03}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
namespace=starfleet-083-050-01-03
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/networkattachmentdefinition-backend-net.yaml"
kubectl apply -f "$solution_directory/pod-gateway.yaml"
kubectl -n "$namespace" wait --for=condition=Ready pod/gateway --timeout=180s
back0_mac="$(kubectl -n "$namespace" exec gateway -- cat /sys/class/net/back0/address)"
node="$(kubectl -n "$namespace" get pod gateway -o jsonpath='{.spec.nodeName}')"
node_mac="$("$engine" exec "$node" cat /sys/class/net/eth0/address)"
kubectl -n "$namespace" create configmap ipvlan-check \
  --from-literal=back0-mac="$back0_mac" --from-literal=node-mac="$node_mac" \
  --dry-run=client -o yaml | kubectl apply -f -
