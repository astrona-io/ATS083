#!/usr/bin/env bash
# Reference solution: start netcheck on the host network of the worker node,
# then capture the request from shuttle to the probe pod and the reply into
# /tmp/probe.pcap while shuttle sends one request to the probe Service.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-030-02-02}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
namespace=starfleet-083-030-02-02
solution_directory="$(cd "$(dirname "$0")" && pwd)"
kubectl apply -f "$solution_directory/pod-netcheck.yaml"
kubectl -n "$namespace" wait --for=condition=Ready pod/netcheck --timeout=180s
service_ip="$(kubectl -n "$namespace" get service probe -o jsonpath='{.spec.clusterIP}')"
probe_ip="$(kubectl -n "$namespace" get pods -l app=probe -o jsonpath='{.items[0].status.podIP}')"
kubectl -n "$namespace" exec netcheck -- timeout 20 tcpdump -i any -nn -U -c 10 -w /tmp/probe.pcap "tcp port 9898 and host $probe_ip" &
capture_process=$!
sleep 3
kubectl -n "$namespace" exec shuttle -- curl -s -o /dev/null --max-time 5 "http://$service_ip:9898/healthz"
wait "$capture_process" || true
