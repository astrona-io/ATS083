#!/usr/bin/env bash
# Reference solution: move the stale CNI configuration file on the worker node
# into /root/cni-backup, then wait until the kubelet has created the network
# of the shuttle pod through flannel. Run only by `astrona test`.
set -euo pipefail
context="${ASTRONA_KUBE_CONTEXT:-kind-astro-ats-083-lab-010-01-01}"
if [[ "$(kubectl config current-context)" != "$context" ]]; then
  printf 'Refusing to operate on another Kubernetes context\n' >&2
  exit 1
fi
cluster="${ASTRONA_KIND_CLUSTER:-astro-ats-083-lab-010-01-01}"
engine="${ASTRONA_CONTAINER_ENGINE:-podman}"
"$engine" exec "$cluster-worker" sh -c 'mkdir -p /root/cni-backup && mv /etc/cni/net.d/05-old-net.conflist /root/cni-backup/'
kubectl -n starfleet-083-010-01-01 wait --for=condition=Ready pod/shuttle --timeout=240s
