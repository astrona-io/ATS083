---
exam_objectives:
- Managing IPAM and Pod CIDR Allocation
---
# Starting Environment

The cluster has two nodes and runs flannel with the reference `host-local` IPAM plugin, which keeps its state in `/var/lib/cni/networks/cbr0` on each node. The namespace `starfleet-083-020-02-01` runs the Deployment `probe` with one pod on the worker node. The Deployment `crew` asks for 3 podinfo pods on the worker node, but none of them has started.
