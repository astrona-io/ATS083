---
exam_objectives:
- Troubleshooting Pod Connectivity (DNS, pod-to-pod)
---
# Starting Environment

The cluster has two nodes and uses flannel as its network plugin. CoreDNS runs normally behind the Service `kube-dns` in `kube-system`.

The namespace `starfleet-083-040-cap` runs the Deployment `probe` (podinfo, two replicas, label `app: probe`, container port `http` on 9898), the Service `probe` on port 9898 and two client pods with the image `curlimages/curl:8.22.0`. `shuttle` is pinned to the control-plane node and uses a custom resolver. `beacon` uses the network of its node (`hostNetwork: true`). The client pod `drifter` runs in `outpost-083-040-cap`.
