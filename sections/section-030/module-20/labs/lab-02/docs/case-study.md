---
exam_objectives:
- Using Linux Tools (iptables, ip, tcpdump) for Packet-level Issues
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. Flannel v0.28.11 runs in the namespace `kube-flannel`, and kube-proxy runs in its default iptables mode on both nodes. The control-plane node has the `node-role.kubernetes.io/control-plane:NoSchedule` taint, so new pods without a toleration run on the worker node.

The namespace `starfleet-083-030-02-02` runs the Deployment `probe` (podinfo on TCP port 9898, one replica), the Service `probe` on port 9898 and the pod `shuttle` (a curl client). All of them run on the worker node, and requests from `shuttle` to the Service work. No pod `netcheck` exists, and no capture file exists.
