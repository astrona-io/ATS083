#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-040-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
# dnsPolicy and hostNetwork cannot change on a running pod: delete and create again.
kubectl -n starfleet-083-040-01-01 delete pod shuttle beacon --ignore-not-found --wait=true
kubectl apply -f "$solution_directory/pod-shuttle.yaml"
kubectl apply -f "$solution_directory/pod-beacon.yaml"
kube_dns_ip="$(kubectl -n kube-system get service kube-dns -o jsonpath='{.spec.clusterIP}')"
sed "s/<KUBE_DNS_IP>/$kube_dns_ip/" "$solution_directory/pod-lookout.yaml" | kubectl apply -f -
kubectl -n starfleet-083-040-01-01 wait --for=condition=Ready pod/shuttle pod/beacon --timeout=180s
kubectl -n outpost-083-040-01-01 wait --for=condition=Ready pod/lookout --timeout=180s
