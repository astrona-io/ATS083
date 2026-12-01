---
exam_objectives:
- Managing IPAM and Pod CIDR Allocation
---
# Starting Environment

The cluster has two nodes, a control-plane node and a worker node, and runs flannel as its network plugin with the pod network `10.244.0.0/16`. The control-plane node keeps its `NoSchedule` taint. The namespace `starfleet-083-020-01-01` exists and is empty.
