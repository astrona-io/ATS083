---
exam_objectives:
- Installing and Configuring CNI Plugins
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. The cluster was created without a network plugin and uses the pod network `10.244.0.0/16`. The DaemonSet `cni-plugins` in `kube-system` has copied the reference CNI plugins v1.9.1 to `/opt/cni/bin` on both nodes, but `/etc/cni/net.d` is empty.

Both nodes are `NotReady`, and the CoreDNS pods are `Pending`. The namespace `starfleet-083-010-02-01` exists and is empty.
