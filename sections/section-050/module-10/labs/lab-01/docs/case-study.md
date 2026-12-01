---
exam_objectives:
- Configuring Multi-interface Pods
---
# Starting Environment

The cluster has two nodes and runs Kubernetes v1.37.0. The reference CNI plugins v1.9.1 are in `/opt/cni/bin` on both nodes, flannel v0.28.11 is the default network with the pod range `10.244.0.0/16`, and Multus v4.3.2 runs as the DaemonSet `kube-multus-ds` in `kube-system`. The namespace `starfleet-083-050-01-01` is empty: no NetworkAttachmentDefinition and no pod exist yet.
