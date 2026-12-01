#!/usr/bin/env bash
# Reference solution: record the iptables backend of the worker node, delete
# the raw-table rule and the nftables table that drop TCP port 9898.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-02-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-030-02-01}"
namespace=starfleet-083-030-02-01
backend="$("$engine" exec "$cluster-worker" iptables -V | grep -oE '\((nf_tables|legacy)\)' | tr -d '()')"
kubectl -n "$namespace" create configmap node-firewall --from-literal=iptables-backend="$backend" --dry-run=client -o yaml | kubectl apply -f -
"$engine" exec "$cluster-worker" iptables -t raw -D PREROUTING -p tcp --dport 9898 -j DROP
"$engine" exec "$cluster-worker" nft delete table inet node-guard
