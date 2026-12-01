---
exam_objectives:
- Managing IPAM and Pod CIDR Allocation
---
# Starting Environment

The cluster has two nodes and runs flannel with the IPv4 pod network `10.244.0.0/16`. It has no IPv6 range. The namespace `starfleet-083-020-01-02` runs the Deployment `beacon` with two podinfo pods (label `app: beacon`, port 9898), the Service `lantern` with `ipFamilyPolicy: SingleStack` in front of them, and the client pod `shuttle`.
