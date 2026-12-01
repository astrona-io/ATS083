---
exam_objectives:
- Configuring Multi-interface Pods
---
# Starting Environment

The cluster has two nodes and runs Kubernetes v1.35.0. The reference CNI plugins v1.9.1, including `macvlan`, `static` and `tuning`, are in `/opt/cni/bin` on both nodes. Flannel v0.28.10 is the default network with the pod range `10.244.0.0/16`, and Multus v4.3.1 runs as the DaemonSet `kube-multus-ds` in `kube-system`. Each node's primary interface is `eth0`. The namespace `starfleet-083-050-01-02` is empty.
