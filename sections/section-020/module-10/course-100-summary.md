# Summary

A Kubernetes cluster gives every pod a unique IP address by splitting the work into two levels. The cluster CIDR is one large block, for example `10.244.0.0/16`. The node IPAM controller in the kube-controller-manager cuts it into smaller blocks and writes one block into `spec.podCIDR` of each new Node object. The flags `--allocate-node-cidrs`, `--cluster-cidr` and `--node-cidr-mask-size` control this work.

With a `/16` cluster CIDR and a `/24` node mask, the cluster can hold 256 node ranges, and each range has 254 host addresses. A node keeps its range for its whole life, and the field cannot be changed on an existing node. The pod network, the node network and the Service network are three separate ranges that must not overlap.

The network plugin does not choose the range. flannel runs with `--kube-subnet-mgr`, reads `spec.podCIDR` of its own node and writes the result to `/run/flannel/subnet.env` on the node. The plugin reads that file when a pod starts. The value `Network` in the ConfigMap `kube-flannel-cfg` must name the same block as the cluster CIDR. To check an address problem, read the Node for its range, the Pod for its node and address, and the flannel configuration for the routed network. Pods with `hostNetwork: true` use the node address and are the exception.

A dual-stack cluster sets two comma-separated ranges on the API server (`--service-cluster-ip-range`), the controller manager (`--cluster-cidr`) and kube-proxy, and sizes the node ranges with `--node-cidr-mask-size-ipv4` and `--node-cidr-mask-size-ipv6`. The plural fields `spec.podCIDRs`, `status.podIPs` and `spec.clusterIPs` then hold one entry per family, and the single fields repeat the first entry. A Service asks for families with `ipFamilyPolicy` and orders them with `ipFamilies`. On a single-stack cluster, `PreferDualStack` falls back to one address, while `RequireDualStack` is rejected.

Key facts to remember:

- The node IPAM controller cuts node ranges from the cluster CIDR; `spec.podCIDR` is set once.
- flannel copies the range of its node into `/run/flannel/subnet.env`.
- A pod address lies inside the range of its node, except for `hostNetwork` pods.
- Read the plural fields `podCIDRs`, `podIPs` and `clusterIPs` to see every family.
- `ipFamilyPolicy` defaults to `SingleStack`; the primary family of a Service cannot change.

<!-- astrona:playground:destroy -->
