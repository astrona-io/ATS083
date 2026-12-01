---
exam_objectives:
- Managing IPAM and Pod CIDR Allocation
---
# Starting Environment

The cluster has two nodes and runs flannel with the reference `host-local` IPAM plugin. The node IPAM controller gives each node its own pod range, and the API server hands out Service addresses from the range of the ServiceCIDR `kubernetes`. The namespace `starfleet-083-020-cap` runs the Deployment `probe` with one pod on the worker node. After an earlier runtime crash, the worker still keeps one `host-local` reservation that no sandbox owns.
