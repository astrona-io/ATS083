---
exam_objectives:
- Troubleshooting Pod Connectivity (DNS, pod-to-pod)
---
# Starting Environment

The cluster has two nodes and uses flannel as its network plugin. CoreDNS runs normally behind the Service `kube-dns` in `kube-system`.

The namespace `starfleet-083-040-01-01` runs the Deployment `probe` (podinfo, label `app: probe`) and the Service `probe`, which listens on port 9898. It also runs two client pods with the image `curlimages/curl:8.22.0`: `shuttle`, which uses `dnsPolicy: Default`, and `beacon`, which uses the network of its node (`hostNetwork: true`) with `dnsPolicy: ClusterFirst`. The namespace `outpost-083-040-01-01` is empty.
