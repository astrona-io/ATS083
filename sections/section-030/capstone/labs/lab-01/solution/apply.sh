#!/usr/bin/env bash
# Reference solution: start netcheck on the host network, repair the default
# route of shuttle, delete the nftables table that drops TCP port 9898, then
# capture the reply from probe to shuttle into /tmp/probe.pcap.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-030-cap}"
namespace=starfleet-083-030-cap
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/pod-netcheck.yaml"
kubectl -n "$namespace" wait --for=condition=Ready pod/netcheck --timeout=180s
"$engine" exec "$cluster-worker" bash -c '
  set -euo pipefail
  namespace="$1"
  pod_id="$(crictl pods --name "^shuttle\$" --namespace "^$namespace\$" --state ready -q)"
  container_id="$(crictl ps --pod "$pod_id" --name "^client\$" -q)"
  pid="$(crictl inspect "$container_id" | jq -r .info.pid)"
  gateway="$(ip -4 -o addr show dev cni0 | awk "{print \$4}" | cut -d/ -f1)"
  nsenter -t "$pid" -n ip route replace default via "$gateway" dev eth0
' bash "$namespace"
"$engine" exec "$cluster-worker" nft delete table inet node-guard
service_ip="$(kubectl -n "$namespace" get service probe -o jsonpath='{.spec.clusterIP}')"
probe_ip="$(kubectl -n "$namespace" get pods -l app=probe -o jsonpath='{.items[0].status.podIP}')"
kubectl -n "$namespace" exec netcheck -- timeout 20 tcpdump -i any -nn -U -c 10 -w /tmp/probe.pcap "tcp port 9898 and host $probe_ip" &
capture_process=$!
sleep 3
kubectl -n "$namespace" exec shuttle -- curl -s -o /dev/null --max-time 5 "http://$service_ip:9898/healthz"
wait "$capture_process" || true
