# Summary

Every pod has its own network namespace with its own interfaces, addresses, routes, neighbour table and packet filter rules. The container runtime creates the namespace, and the CNI plugin fills it with the `ADD` command. With flannel, the `bridge` plugin creates a veth pair: `eth0` in the pod, and a `veth` interface on the node that is attached to the bridge `cni0`. `cni0` holds the gateway address of the node's pod range, and `flannel.1` carries packets to the other nodes inside VXLAN.

`ip` shows the namespace it runs in. `kubectl exec` runs it inside the pod, an ephemeral debug container brings it to a pod whose image has none, and `kubectl debug node` runs it in the node's namespace. The answers differ, so always check where a command ran.

`ip link` shows state, MTU and MAC address, and `eth0@ifN` names the interface index of the veth peer. `ip addr` shows the address and prefix. `ip route` shows the default route, the pod network route and the connected route, and `ip route get` shows the kernel's choice for one destination. A pod reaches every ClusterIP through its default route. `ip neigh` shows whether the gateway answered ARP.

From a privileged shell on the node, `crictl pods`, `crictl ps` and `crictl inspect` lead from a pod name to the PID of its container. `nsenter -t <PID> -n` then runs the node's tools in the pod's namespace with the node's rights, so it can repair a route or an MTU that the container itself cannot change. Such a repair lasts only as long as the pod.

Key facts to remember:

- All containers of a pod share one network namespace.
- The pod gateway is the `cni0` address; the pod MTU is `FLANNEL_MTU` in `/run/flannel/subnet.env`.
- The number after `@if` in the pod is the index of the host `veth` on the node.
- `kubectl debug node/...` leaves a `node-debugger-...` pod behind; delete it.

<!-- astrona:playground:destroy -->
