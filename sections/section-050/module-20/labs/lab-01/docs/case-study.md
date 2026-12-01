---
exam_objectives:
- Configuring Multi-interface Pods
---
# Starting Environment

The cluster has two nodes and runs Kubernetes v1.35.0, with the reference CNI plugins v1.9.1 in `/opt/cni/bin`, flannel v0.28.10 as the default network (`10.244.0.0/16`) and Multus v4.3.1 as the DaemonSet `kube-multus-ds` in `kube-system`.

In `starfleet-083-050-02-01`, the Deployment and Service `probe` serve podinfo on port `9898`, and the pod `shuttle` is a curl client that reaches it. The same namespace holds the NetworkAttachmentDefinitions `side-net`, `dock-net` and `wharf-net`, and the pods `cutter` and `skiff`. The pod `ferry` runs in `outpost-083-050-02-01`. `ferry`, `cutter` and `skiff` stay in `ContainerCreating`.
