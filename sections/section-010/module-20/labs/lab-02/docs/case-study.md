---
exam_objectives:
- Installing and Configuring CNI Plugins
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. Both are `Ready`. The DaemonSet `cni-plugins` in `kube-system` has copied the reference CNI plugins v1.9.1, including `bandwidth`, to `/opt/cni/bin` on both nodes.

Flannel v0.28.11 runs in the namespace `kube-flannel`. Its ConfigMap `kube-flannel-cfg` holds the network configuration list `cni-conf.json` with the network name `cbr0` and two plugins: `flannel`, then `portmap`. The init container `install-cni` of the DaemonSet `kube-flannel-ds` has copied that list to `/etc/cni/net.d/10-flannel.conflist` on both nodes. The namespace `starfleet-083-010-02-02` exists and is empty.
