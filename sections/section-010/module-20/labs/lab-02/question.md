# Add The Bandwidth Plugin To The Flannel Chain

Pods in namespace `starfleet-083-010-02-02` must be able to ask for a bandwidth limit. The flannel chain on this cluster has no plugin that applies one.

1. In the ConfigMap `kube-flannel-cfg` (key `cni-conf.json`), add the plugin `bandwidth` with the capability `bandwidth` set to `true` after `portmap`. Keep the network name `cbr0`.
2. Make flannel write the new list to `/etc/cni/net.d/10-flannel.conflist` on both nodes.
3. Run pod `tender` (`curlimages/curl:8.22.0`, kept running with a sleep loop) with the annotations `kubernetes.io/ingress-bandwidth: 10M` and `kubernetes.io/egress-bandwidth: 10M`.
4. The bandwidth plugin must have set up a `tbf` queue for `tender` on its node.

Do not edit the files in `/etc/cni/net.d` by hand, and do not change `net-conf.json`.
