---
exam_objectives:
- Managing IPAM and Pod CIDR Allocation
---
# Starting Environment

The cluster has two nodes and runs flannel. The API server allocates Service addresses from the range of the ServiceCIDR `kubernetes`. The namespace `starfleet-083-020-02-02` runs the Deployment `lantern` with two podinfo pods (label `app: lantern`, port 9898) and the Service `lantern` with an address the API server picked. The Service `old-lantern` selects no pods and holds the static address `10.96.0.20`.
