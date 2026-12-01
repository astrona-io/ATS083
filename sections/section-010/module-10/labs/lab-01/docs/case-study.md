---
exam_objectives:
- Installing and Configuring CNI Plugins
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. The DaemonSet `cni-plugins` in `kube-system` has copied the reference CNI plugins v1.9.1 to `/opt/cni/bin` on both nodes. Flannel v0.28.11 runs in the namespace `kube-flannel` and has written `/etc/cni/net.d/10-flannel.conflist` on both nodes.

The namespace `starfleet-083-010-01-01` runs the Deployment `probe` (podinfo on TCP port 9898) on the control-plane node and the Service `probe` on port 9898. The pod `shuttle` (a curl client) is bound to the worker node and stays in `ContainerCreating`.

On the worker node, a second network configuration file, `/etc/cni/net.d/05-old-net.conflist`, is left over from an old network plugin. It names the network `old-net` and calls the plugin `calico`, which is not installed in `/opt/cni/bin`.
