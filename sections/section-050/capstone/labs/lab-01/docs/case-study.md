---
exam_objectives:
- Configuring Multi-interface Pods
---
# Starting Environment

The cluster has two nodes and runs Kubernetes v1.37.0, with the reference CNI plugins v1.9.1 (including `ipvlan`) in `/opt/cni/bin`, flannel v0.28.11 as the default network (`10.244.0.0/16`) and Multus v4.3.2 as the DaemonSet `kube-multus-ds` in `kube-system`. Each node's primary interface is `eth0`.

In `starfleet-083-050-cap`, the Deployment and Service `probe` serve podinfo on port `9898`, and the pod `shuttle` is a curl client that reaches it. The same namespace holds the NetworkAttachmentDefinition `uplink-net` (bridge `up0`, `192.168.80.0/24`) and the pod `relay`, which stays in `ContainerCreating`. The namespace `outpost-083-050-cap` is empty.
