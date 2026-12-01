# Install And Configure The CNI Chain On A New Cluster

This new cluster has no working pod network. The pod `probe` in namespace `starfleet-083-010-cap` must run on the worker node with a limit on its incoming traffic.

1. Install flannel v0.28.10 from `https://github.com/flannel-io/flannel/releases/download/v0.28.10/kube-flannel.yml` so both nodes are `Ready`.
2. Make `10-flannel.conflist` the only CNI configuration file in `/etc/cni/net.d` on the worker node.
3. Add the plugin `bandwidth` with the capability `bandwidth` set to `true` after `portmap` in flannel's chain (ConfigMap `kube-flannel-cfg`, key `cni-conf.json`), and get the new list onto both nodes.
4. Run pod `probe` (`ghcr.io/stefanprodan/podinfo:6.15.0`, port 9898) on the worker node with the annotation `kubernetes.io/ingress-bandwidth: 10M`. The bandwidth plugin must set up a `tbf` queue for it.

Do not change `net-conf.json` or the pod network of the cluster, and do not edit `10-flannel.conflist` by hand.
