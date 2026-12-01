---
exam_objectives:
- Installing and Configuring CNI Plugins
---
# Starting Environment

The cluster has two nodes: a control-plane node and a worker node. It was created without a network plugin and uses the pod network `10.244.0.0/16`. The DaemonSet `cni-plugins` in `kube-system` has copied the reference CNI plugins v1.9.1, including `bandwidth`, to `/opt/cni/bin` on both nodes. Flannel is not installed.

The control-plane node is `NotReady`, because `/etc/cni/net.d` on it is empty. The worker node has one file, `/etc/cni/net.d/05-old-net.conflist`, left over from an old network plugin. It calls the plugin `calico`, which is not installed. Pods that the scheduler places on the worker node, such as CoreDNS, stay in `ContainerCreating`. The namespace `starfleet-083-010-cap` exists and is empty.
