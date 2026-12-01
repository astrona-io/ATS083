---
exam_objectives:
- Troubleshooting Pod Connectivity (DNS, pod-to-pod)
---
# Starting Environment

The cluster has two nodes and uses flannel as its network plugin. Flannel carries traffic between the nodes in a VXLAN tunnel.

The namespace `starfleet-083-040-02-01` runs the Deployment `probe` (podinfo, two replicas, label `app: probe`, container port `http` on 9898), the Service `probe` on port 9898 and the client pod `shuttle`. `shuttle` is pinned to the control-plane node, and the probe pods run on the worker node, so every request crosses the node boundary. The client pod `drifter` runs in `outpost-083-040-02-01`. Both clients use the image `curlimages/curl:8.22.0`.
