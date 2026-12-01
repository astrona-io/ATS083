---
exam_objectives:
- Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. Flannel v0.28.10 runs in the namespace `kube-flannel`, and kube-proxy runs in its default iptables mode on both nodes.

The namespace `starfleet-083-030-02-01` runs the Deployment `probe` (podinfo on TCP port 9898), the Service `probe` on port 9898 and the pod `shuttle` (a curl client). All of them run on the worker node.

After the pods started, someone added two firewall rules on the worker node by hand. Both drop TCP traffic to port 9898, so requests from `shuttle` to the Service time out. No ConfigMap `node-firewall` exists.
