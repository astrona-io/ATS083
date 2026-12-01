#!/usr/bin/env bash
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-020-cap}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
solution_directory="$(cd "$(dirname "$0")" && pwd)"
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-020-cap}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
kubectl apply -f "$solution_directory/pod-latecomer.yaml"
kubectl -n starfleet-083-020-cap wait --for=condition=Ready pod/latecomer --timeout=180s
kubectl apply -f "$solution_directory/service-relay.yaml"
worker="$(kubectl get nodes -l '!node-role.kubernetes.io/control-plane' -o jsonpath='{.items[0].metadata.name}')"
# A file is stale when the container ID in its first line belongs to no pod
# sandbox on the worker. Keep every file whose sandbox exists (a pod that is
# still starting has a sandbox before the API shows its address) and every
# address a pod on the worker reports; remove the rest.
live_ips="$(kubectl get pods -A --field-selector "spec.nodeName=$worker" -o jsonpath='{range .items[?(@.status.podIP)]}{.status.podIP} {end}')"
"$engine" exec "$cluster-worker" sh -c '
  set -eu
  sandboxes=" $(crictl pods -q --no-trunc | tr "\n" " ") "
  cd /var/lib/cni/networks/cbr0
  for file in *.*.*.*; do
    case " $1 " in *" $file "*) continue ;; esac
    owner="$(head -n 1 "$file" | tr -d "\r")"
    case "$sandboxes" in *" $owner "*) continue ;; esac
    rm -f "$file"
  done' sh "$live_ips"
control_plane_cidr="$(kubectl get nodes -l node-role.kubernetes.io/control-plane -o jsonpath='{.items[0].spec.podCIDR}')"
worker_cidr="$(kubectl get node "$worker" -o jsonpath='{.spec.podCIDR}')"
service_cidr="$(kubectl get servicecidr kubernetes -o jsonpath='{.spec.cidrs[0]}')"
kubectl -n starfleet-083-020-cap create configmap ipam-report \
  --from-literal=control-plane-cidr="$control_plane_cidr" \
  --from-literal=worker-cidr="$worker_cidr" \
  --from-literal=service-cidr="$service_cidr" \
  --dry-run=client -o yaml | kubectl apply -f -
