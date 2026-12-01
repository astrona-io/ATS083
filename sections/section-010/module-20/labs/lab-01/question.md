# Install Flannel On A Cluster Without A Network Plugin

The two nodes of this cluster are `NotReady` because no network plugin is installed. The reference CNI plugins are already in `/opt/cni/bin` on both nodes.

1. Install flannel v0.28.10 from `https://github.com/flannel-io/flannel/releases/download/v0.28.10/kube-flannel.yml`, so the DaemonSet `kube-flannel-ds` runs on both nodes with the pod network `10.244.0.0/16`.
2. Both nodes must be `Ready`.
3. The Deployment `coredns` in `kube-system` must be available.
4. In namespace `starfleet-083-010-02-01`, run pod `probe` (`ghcr.io/stefanprodan/podinfo:6.15.0`, port 9898) on the control-plane node and pod `shuttle` (`curlimages/curl:8.22.0`, kept running with a sleep loop) on the worker node. `shuttle` must get HTTP 200 from `probe` at its pod address on port 9898.

Do not edit the flannel manifest and do not change the pod network of the cluster.
