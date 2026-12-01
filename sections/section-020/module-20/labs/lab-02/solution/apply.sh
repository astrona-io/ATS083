#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-02-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl -n starfleet-083-020-02-02 delete service old-lantern --ignore-not-found --wait=true
kubectl -n starfleet-083-020-02-02 delete service lantern --ignore-not-found --wait=true
# The IPAddress object of the old Service goes away shortly after the Service.
for attempt in $(seq 1 30); do
  kubectl get ipaddress 10.96.0.20 >/dev/null 2>&1 || break
  sleep 2
done
kubectl apply -f "$solution_directory/service-lantern.yaml"
service_cidr="$(kubectl get servicecidr kubernetes -o jsonpath='{.spec.cidrs[0]}')"
static_end="$(python3 - "$service_cidr" <<'BAND'
import ipaddress, sys
network = ipaddress.ip_network(sys.argv[1])
print(network.network_address + min(max(16, network.num_addresses // 16), 256))
BAND
)"
kubectl -n starfleet-083-020-02-02 create configmap service-network \
  --from-literal=service-cidr="$service_cidr" \
  --from-literal=static-band-end="$static_end" \
  --dry-run=client -o yaml | kubectl apply -f -
