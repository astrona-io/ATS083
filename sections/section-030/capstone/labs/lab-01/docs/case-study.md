---
exam_objectives:
- Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. Flannel v0.28.11 runs in the namespace `kube-flannel`, and kube-proxy runs in its default iptables mode on both nodes. The kind node image has `ip`, `iptables`, `nft`, `crictl` and `nsenter`, but no `tcpdump`.

The namespace `starfleet-083-030-cap` runs the Deployment `probe` (podinfo on TCP port 9898), the Service `probe` on port 9898 and the pod `shuttle` (a curl client, container `client`, without the `NET_ADMIN` capability). All of them run on the worker node.

After the pods started, two changes were made by hand on the worker node: the default route of `shuttle` was deleted inside its network namespace, and an nftables rule now drops TCP traffic to port 9898. The image `nicolaka/netshoot:v0.14` is loaded on the nodes; it contains `tcpdump`.
