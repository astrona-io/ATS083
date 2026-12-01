# Summary

A node reports `NotReady` when the container runtime finds no valid CNI configuration. The kubelet reads the network state from the runtime and puts it in the `Ready` condition of the node. The node lifecycle controller then adds the `not-ready` taint, and the scheduler keeps ordinary pods away from the node.

Without a network plugin, only pods that use the network of the node still run. These are the static pods of the control plane and DaemonSets that set `hostNetwork: true` and tolerate the taints. CoreDNS and every normal pod stay `Pending`. A `Pending` pod has not been scheduled; a pod in `ContainerCreating` has reached a node and waits for the runtime.

A network plugin installer is usually such a DaemonSet. Flannel runs one pod on each node. Two init containers copy the `flannel` binary into `/opt/cni/bin` and the configuration into `/etc/cni/net.d/10-flannel.conflist`, and the main container runs `flanneld`. The runtime then finds the configuration, the node becomes `Ready`, and pods get addresses. Flannel takes the range of each node from `spec.podCIDR`, writes it to `/run/flannel/subnet.env` and carries traffic between nodes in a VXLAN overlay, which wraps a pod packet in a UDP packet between the nodes.

The chain on each node is a copy of the key `cni-conf.json` in the ConfigMap `kube-flannel-cfg`. To change it, you edit the ConfigMap, restart the DaemonSet so that `install-cni` runs again, and check the file on every node. Only pods created after that get the new chain. A chained plugin such as `bandwidth` goes after the plugin that creates the interface, and it needs a capability to receive data from the pod.

- The `NotReady` message names the missing CNI configuration.
- `hostNetwork` pods run without a pod network.
- One `kubectl apply` of a pinned manifest installs flannel; its pod network must match the pod subnet of the cluster.
- A cross-node request proves the overlay works; a `Ready` node does not.
- A ConfigMap change reaches the nodes only when the flannel pods restart.
- `kubernetes.io/ingress-bandwidth` and `kubernetes.io/egress-bandwidth` give a pod a `tbf` queue through the `bandwidth` plugin.

<!-- astrona:playground:destroy -->
