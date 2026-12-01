---
exam_objectives:
- Troubleshooting Pod Connectivity (DNS, pod-to-pod)
---
# Starting Environment

The cluster has two nodes and uses flannel as its network plugin. CoreDNS runs normally behind the Service `kube-dns` in `kube-system`.

The namespace `starfleet-083-040-01-02` runs two podinfo pods, `nav` and `helm`, with the label `app: crew` and a container port named `http` on 9898. They set no `hostname` or `subdomain`, and no Service selects them. The client pod `shuttle` (image `curlimages/curl:8.22.0`) runs in the same namespace.
