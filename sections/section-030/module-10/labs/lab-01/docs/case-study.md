---
exam_objectives:
- Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. Flannel v0.28.10 runs in the namespace `kube-flannel` with the VXLAN backend and writes the pod MTU to `/run/flannel/subnet.env` on each node. The bridge `cni0` on each node holds the gateway address of that node's pod subnet.

The namespace `starfleet-083-030-01-01` runs the Deployment `probe` (podinfo on TCP port 9898), the Service `probe` on port 9898 and the pod `shuttle` (a curl client, container `client`). All of them run on the worker node. The `shuttle` container runs as a normal user without the `NET_ADMIN` capability, so it cannot change its own interfaces or routes.

After `shuttle` started, someone changed its network namespace from the node: they deleted its default route and set the MTU of its `eth0` to 1280. No ConfigMap `shuttle-path` exists.
